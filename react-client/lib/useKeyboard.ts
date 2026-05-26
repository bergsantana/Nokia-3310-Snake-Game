"use client";

import { useEffect } from "react";
import type { ClientMessage } from "./protocol";

const TURN_KEYS: Record<string, "up" | "down" | "left" | "right"> = {
  ArrowUp: "up",
  ArrowDown: "down",
  ArrowLeft: "left",
  ArrowRight: "right",
  w: "up",
  W: "up",
  s: "down",
  S: "down",
  a: "left",
  A: "left",
  d: "right",
  D: "right",
};

export function useKeyboard(send: (message: ClientMessage) => void): void {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const turn = TURN_KEYS[event.key];
      if (turn) {
        event.preventDefault();
        send({ type: "command", turn });
        return;
      }
      if (event.key === "Enter") {
        event.preventDefault();
        send({ type: "command", action: "start" });
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [send]);
}
