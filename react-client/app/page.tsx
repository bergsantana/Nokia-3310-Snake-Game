"use client";

import { SnakeCanvas } from "@/components/SnakeCanvas";
import { useKeyboard } from "@/lib/useKeyboard";
import { useSnakeServer } from "@/lib/useSnakeServer";
import type { RGB } from "@/lib/protocol";
import { rgb as rgbCss } from "@/lib/protocol";

const WS_URL =
  process.env.NEXT_PUBLIC_SNAKE_WS_URL ?? "ws://localhost:8765";

const FALLBACK_COLORS: RGB[] = [
  [15, 56, 15],
  [130, 40, 40],
  [40, 60, 130],
  [140, 110, 20],
];

export default function Page() {
  const { status, config, state, yourPlayerId, error, send } =
    useSnakeServer(WS_URL);
  useKeyboard(send);

  const palette = config?.player_colors ?? {};
  const colorFor = (pid: number): RGB =>
    palette[String(pid)] ??
    FALLBACK_COLORS[(pid - 1) % FALLBACK_COLORS.length] ??
    [15, 56, 15];

  const scoreEntries: Array<[number, number, boolean, boolean]> = state
    ? Object.keys(state.scores)
        .map((pidStr) => Number(pidStr))
        .sort((a, b) => a - b)
        .map((pid) => [
          pid,
          state.scores[String(pid)] ?? 0,
          state.alive[String(pid)] ?? false,
          state.connected_players.includes(pid),
        ])
    : [];

  return (
    <main
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        minHeight: "100vh",
        gap: 16,
        padding: 24,
      }}
    >
      <h1 style={{ margin: 0, fontSize: 24, letterSpacing: 2 }}>
        SNAKE&nbsp;·&nbsp;Nokia&nbsp;3310&nbsp;·&nbsp;Multiplayer
      </h1>

      <div
        style={{
          fontSize: 12,
          opacity: 0.7,
          display: "flex",
          gap: 12,
          alignItems: "center",
          flexWrap: "wrap",
          justifyContent: "center",
        }}
      >
        <span>server: {WS_URL}</span>
        <span>·</span>
        <span>
          status:&nbsp;
          <strong
            style={{
              color:
                status === "open"
                  ? "#9bbc0f"
                  : status === "connecting"
                    ? "#e0c060"
                    : "#e06060",
            }}
          >
            {status}
          </strong>
        </span>
        {yourPlayerId != null && (
          <>
            <span>·</span>
            <span>
              you:&nbsp;
              <strong style={{ color: rgbCss(colorFor(yourPlayerId)) }}>
                P{yourPlayerId}
              </strong>
            </span>
          </>
        )}
        {state && (
          <>
            <span>·</span>
            <span>scene: {state.scene}</span>
            <span>·</span>
            <span>tick: {state.tick_hz.toFixed(1)} Hz</span>
            <span>·</span>
            <span>players: {state.connected_players.length}</span>
          </>
        )}
      </div>

      {error === "room_full" ? (
        <div style={{ color: "#e06060", padding: 40 }}>
          Room is full. Try again later.
        </div>
      ) : config ? (
        <SnakeCanvas
          config={config}
          state={state}
          yourPlayerId={yourPlayerId}
        />
      ) : (
        <div style={{ opacity: 0.6, padding: 40 }}>
          {status === "open"
            ? "Awaiting init…"
            : status === "connecting"
              ? "Connecting to Python core…"
              : "Disconnected — retrying soon."}
        </div>
      )}

      {scoreEntries.length > 0 && (
        <div
          style={{
            display: "flex",
            gap: 16,
            fontFamily: "Consolas, monospace",
            fontSize: 14,
            opacity: 0.9,
          }}
        >
          {scoreEntries.map(([pid, score, alive, connected]) => (
            <span
              key={pid}
              style={{
                color: rgbCss(colorFor(pid)),
                fontWeight: pid === yourPlayerId ? 700 : 400,
                textDecoration: alive ? "none" : "line-through",
                opacity: connected ? 1 : 0.5,
              }}
              title={
                !connected
                  ? "disconnected"
                  : alive
                    ? "alive"
                    : "eliminated"
              }
            >
              P{pid}: {score.toString().padStart(3, "0")}
            </span>
          ))}
        </div>
      )}

      <div style={{ opacity: 0.6, fontSize: 12, textAlign: "center", maxWidth: 480 }}>
        Arrows or WASD to turn · Enter to start / replay · Up to 4 players share
        the same authoritative <code>core.World</code> on the Python server.
      </div>
    </main>
  );
}
