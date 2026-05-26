"use client";

import { useEffect, useRef } from "react";
import type { RGB, ServerConfig, StateMessage } from "@/lib/protocol";
import { rgb } from "@/lib/protocol";

interface SnakeCanvasProps {
  config: ServerConfig;
  state: StateMessage | null;
  yourPlayerId: number | null;
}

const FALLBACK_COLORS: RGB[] = [
  [15, 56, 15],
  [130, 40, 40],
  [40, 60, 130],
  [140, 110, 20],
];

function colorForPlayer(
  pid: number,
  palette: Record<string, RGB>,
  fallback: RGB,
): RGB {
  const direct = palette[String(pid)];
  if (direct) return direct;
  if (pid >= 1 && pid <= FALLBACK_COLORS.length) {
    return FALLBACK_COLORS[pid - 1];
  }
  return fallback;
}

export function SnakeCanvas({ config, state, yourPlayerId }: SnakeCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const {
      width,
      height,
      cell_size: cellSize,
      hud_height: hudHeight,
      cols,
      rows,
      segment_padding: segPad,
      food_padding: foodPad,
      draw_grid: drawGrid,
      lcd_bg: bg,
      lcd_fg: fg,
      grid_line: gridColor,
      player_colors: playerColors,
    } = config;

    // Background
    ctx.fillStyle = rgb(bg);
    ctx.fillRect(0, 0, width, height);

    // HUD separator
    ctx.fillStyle = rgb(fg);
    ctx.fillRect(0, hudHeight - 1, width, 1);

    // Optional grid
    if (drawGrid) {
      ctx.strokeStyle = rgb(gridColor);
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let col = 0; col <= cols; col++) {
        const x = col * cellSize + 0.5;
        ctx.moveTo(x, hudHeight);
        ctx.lineTo(x, hudHeight + rows * cellSize);
      }
      for (let row = 0; row <= rows; row++) {
        const y = hudHeight + row * cellSize + 0.5;
        ctx.moveTo(0, y);
        ctx.lineTo(cols * cellSize, y);
      }
      ctx.stroke();
    }

    // HUD: own score (left) + hi (right) + "Px" badge for own player.
    ctx.fillStyle = rgb(fg);
    ctx.font = "bold 18px Consolas, monospace";
    ctx.textBaseline = "top";
    const ownScore =
      yourPlayerId != null ? (state?.scores?.[String(yourPlayerId)] ?? 0) : 0;
    const hiScore = state?.hi_score ?? 0;
    ctx.textAlign = "left";
    const ownLabel =
      yourPlayerId != null
        ? `P${yourPlayerId} ${ownScore.toString().padStart(3, "0")}`
        : `SCORE ${ownScore.toString().padStart(3, "0")}`;
    ctx.fillText(ownLabel, 8, 10);
    ctx.textAlign = "right";
    ctx.fillText(`HI ${hiScore.toString().padStart(3, "0")}`, width - 8, 10);
    ctx.textAlign = "left";

    if (!state) {
      drawCentered(ctx, "CONNECTING…", width, height);
      return;
    }

    // Draw food
    if (state.food) {
      const [fx, fy] = state.food;
      ctx.fillStyle = rgb(fg);
      ctx.fillRect(
        fx * cellSize + foodPad,
        hudHeight + fy * cellSize + foodPad,
        cellSize - 2 * foodPad,
        cellSize - 2 * foodPad,
      );
    }

    // Draw all snakes, each in its slot color. Dead snakes render dimmer.
    for (const [pidStr, body] of Object.entries(state.snakes)) {
      const pid = Number(pidStr);
      const isAlive = state.alive[pidStr] ?? true;
      const baseColor = colorForPlayer(pid, playerColors, fg);
      const color: RGB = isAlive
        ? baseColor
        : ([
            Math.round((baseColor[0] + bg[0]) / 2),
            Math.round((baseColor[1] + bg[1]) / 2),
            Math.round((baseColor[2] + bg[2]) / 2),
          ] as RGB);
      ctx.fillStyle = rgb(color);
      for (let i = 0; i < body.length; i++) {
        const [cx, cy] = body[i];
        ctx.fillRect(
          cx * cellSize + segPad,
          hudHeight + cy * cellSize + segPad,
          cellSize - 2 * segPad,
          cellSize - 2 * segPad,
        );
      }
      // Highlight head with a small inner marker for own snake.
      if (isAlive && pid === yourPlayerId && body.length > 0) {
        const [hx, hy] = body[0];
        const innerPad = segPad + 4;
        ctx.fillStyle = rgb(bg);
        ctx.fillRect(
          hx * cellSize + innerPad,
          hudHeight + hy * cellSize + innerPad,
          cellSize - 2 * innerPad,
          cellSize - 2 * innerPad,
        );
      }
    }

    // Scene overlays
    if (state.scene === "MENU") {
      drawTitle(ctx, "SNAKE", width, height, -60);
      const playerCount = state.connected_players.length;
      const sub =
        playerCount > 1
          ? `${playerCount} PLAYERS READY · PRESS ENTER`
          : "PRESS ENTER";
      drawCentered(ctx, sub, width, height, 20);
      drawCentered(ctx, "ARROWS / WASD TO MOVE", width, height, 50);
    } else if (state.scene === "GAME_OVER") {
      const playerCount = Object.keys(state.snakes).length;
      const winner = pickWinner(state.scores, state.alive);
      const isMultiplayer = playerCount >= 2;

      if (isMultiplayer && winner != null) {
        // Winner-centric headline for multiplayer rounds.
        const winnerColor = colorForPlayer(winner, playerColors, fg);
        ctx.fillStyle = rgb(winnerColor);
        const headline =
          yourPlayerId === winner ? "YOU WIN" : `P${winner} WINS`;
        drawTitle(ctx, headline, width, height, -60);
        ctx.fillStyle = rgb(fg);
        drawCentered(ctx, "GAME OVER", width, height, -10);
        const winnerScore = (state.scores[String(winner)] ?? 0)
          .toString()
          .padStart(3, "0");
        drawCentered(
          ctx,
          `P${winner} SCORE ${winnerScore}`,
          width,
          height,
          20,
        );
      } else {
        // Solo or wipe-out: nobody alive.
        drawTitle(ctx, "GAME OVER", width, height, -60);
        const subtitle =
          winner != null
            ? `P${winner} WINS · ${(state.scores[String(winner)] ?? 0)
                .toString()
                .padStart(3, "0")}`
            : `SCORE ${ownScore.toString().padStart(3, "0")}`;
        drawCentered(ctx, subtitle, width, height, 20);
      }
      drawCentered(ctx, "PRESS ENTER", width, height, 50);
    }
  }, [config, state, yourPlayerId]);

  return (
    <canvas
      ref={canvasRef}
      width={config.width}
      height={config.height}
      style={{
        imageRendering: "pixelated",
        boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
        borderRadius: 8,
      }}
    />
  );
}

function pickWinner(
  scores: Record<string, number>,
  alive: Record<string, boolean>,
): number | null {
  // Last survivor wins; if none, fall back to highest score.
  const survivors = Object.entries(alive).filter(([, a]) => a);
  if (survivors.length === 1) {
    return Number(survivors[0][0]);
  }
  const entries = Object.entries(scores);
  if (entries.length <= 1) return null;
  let bestPid: number | null = null;
  let bestScore = -Infinity;
  for (const [pid, score] of entries) {
    if (score > bestScore) {
      bestScore = score;
      bestPid = Number(pid);
    }
  }
  return bestPid;
}

function drawCentered(
  ctx: CanvasRenderingContext2D,
  text: string,
  width: number,
  height: number,
  yOffset: number = 0,
) {
  ctx.textAlign = "center";
  ctx.font = "bold 18px Consolas, monospace";
  ctx.fillText(text, width / 2, height / 2 + yOffset);
  ctx.textAlign = "left";
}

function drawTitle(
  ctx: CanvasRenderingContext2D,
  text: string,
  width: number,
  height: number,
  yOffset: number = 0,
) {
  ctx.textAlign = "center";
  ctx.font = "bold 48px Consolas, monospace";
  ctx.fillText(text, width / 2, height / 2 + yOffset);
  ctx.textAlign = "left";
}
