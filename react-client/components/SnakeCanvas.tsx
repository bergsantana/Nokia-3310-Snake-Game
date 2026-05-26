"use client";

import { useEffect, useRef } from "react";
import type { ServerConfig, StateMessage } from "@/lib/protocol";
import { rgb } from "@/lib/protocol";

interface SnakeCanvasProps {
  config: ServerConfig;
  state: StateMessage | null;
}

export function SnakeCanvas({ config, state }: SnakeCanvasProps) {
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

    // HUD text
    ctx.fillStyle = rgb(fg);
    ctx.font = "bold 18px Consolas, monospace";
    ctx.textBaseline = "top";
    const score = state?.score ?? 0;
    const hiScore = state?.hi_score ?? 0;
    ctx.textAlign = "left";
    ctx.fillText(`SCORE ${score.toString().padStart(3, "0")}`, 8, 10);
    ctx.textAlign = "right";
    ctx.fillText(`HI ${hiScore.toString().padStart(3, "0")}`, width - 8, 10);
    ctx.textAlign = "left";

    if (!state) {
      drawCentered(ctx, "CONNECTING…", width, height);
      return;
    }

    // Draw snake + food
    if (state.snake.length > 0) {
      ctx.fillStyle = rgb(fg);
      for (const [cx, cy] of state.snake) {
        ctx.fillRect(
          cx * cellSize + segPad,
          hudHeight + cy * cellSize + segPad,
          cellSize - 2 * segPad,
          cellSize - 2 * segPad,
        );
      }
    }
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

    // Scene overlays
    if (state.scene === "MENU") {
      drawTitle(ctx, "SNAKE", width, height, -60);
      drawCentered(ctx, "PRESS ENTER", width, height, 20);
      drawCentered(ctx, "ARROWS / WASD TO MOVE", width, height, 50);
    } else if (state.scene === "GAME_OVER") {
      drawTitle(ctx, "GAME OVER", width, height, -60);
      drawCentered(ctx, `SCORE ${score.toString().padStart(3, "0")}`, width, height, 20);
      drawCentered(ctx, "PRESS ENTER", width, height, 50);
    }
  }, [config, state]);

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
