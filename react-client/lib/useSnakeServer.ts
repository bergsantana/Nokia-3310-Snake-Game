"use client";

import { useEffect, useRef, useState } from "react";
import type {
  ClientMessage,
  ServerConfig,
  ServerMessage,
  StateMessage,
} from "./protocol";

export type ConnectionStatus = "connecting" | "open" | "closed" | "rejected";

export interface SnakeConnection {
  status: ConnectionStatus;
  config: ServerConfig | null;
  state: StateMessage | null;
  yourPlayerId: number | null;
  error: string | null;
  send: (message: ClientMessage) => void;
}

export function useSnakeServer(url: string): SnakeConnection {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const [config, setConfig] = useState<ServerConfig | null>(null);
  const [state, setState] = useState<StateMessage | null>(null);
  const [yourPlayerId, setYourPlayerId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;
    let rejected = false;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (cancelled) return;
      setStatus("connecting");
      const ws = new WebSocket(url);
      socketRef.current = ws;

      ws.onopen = () => {
        if (cancelled) return;
        setStatus("open");
      };

      ws.onmessage = (event) => {
        if (cancelled) return;
        try {
          const message = JSON.parse(event.data) as ServerMessage;
          if (message.type === "init") {
            setConfig(message.config);
            setYourPlayerId(message.your_player_id);
            setError(null);
          } else if (message.type === "state") {
            setState(message);
          } else if (message.type === "error") {
            setError(message.reason);
            setStatus("rejected");
            rejected = true;
          }
        } catch {
          /* ignore malformed frames */
        }
      };

      ws.onclose = () => {
        if (cancelled) return;
        socketRef.current = null;
        if (rejected) return; // do not reconnect after server rejection
        setStatus("closed");
        retryTimer = setTimeout(connect, 1500);
      };

      ws.onerror = () => {
        // onclose will fire next; nothing to do here.
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (retryTimer) clearTimeout(retryTimer);
      socketRef.current?.close();
      socketRef.current = null;
    };
  }, [url]);

  const send = (message: ClientMessage) => {
    const ws = socketRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(message));
    }
  };

  return { status, config, state, yourPlayerId, error, send };
}
