"use client";

import { SnakeCanvas } from "@/components/SnakeCanvas";
import { useKeyboard } from "@/lib/useKeyboard";
import { useSnakeServer } from "@/lib/useSnakeServer";

const WS_URL =
  process.env.NEXT_PUBLIC_SNAKE_WS_URL ?? "ws://localhost:8765";

export default function Page() {
  const { status, config, state, send } = useSnakeServer(WS_URL);
  useKeyboard(send);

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
        SNAKE&nbsp;·&nbsp;Nokia&nbsp;3310
      </h1>

      <div
        style={{
          fontSize: 12,
          opacity: 0.7,
          display: "flex",
          gap: 12,
          alignItems: "center",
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
        {state && (
          <>
            <span>·</span>
            <span>scene: {state.scene}</span>
            <span>·</span>
            <span>tick: {state.tick_hz.toFixed(1)} Hz</span>
          </>
        )}
      </div>

      {config ? (
        <SnakeCanvas config={config} state={state} />
      ) : (
        <div style={{ opacity: 0.6, padding: 40 }}>
          {status === "open"
            ? "Awaiting init…"
            : status === "connecting"
              ? "Connecting to Python core…"
              : "Disconnected — retrying soon."}
        </div>
      )}

      <div style={{ opacity: 0.6, fontSize: 12, textAlign: "center", maxWidth: 480 }}>
        Arrows or WASD to turn · Enter to start / replay · This UI is a thin
        renderer; rules, ticks, scoring and collisions all execute inside the
        Python <code>core.World</code>.
      </div>
    </main>
  );
}
