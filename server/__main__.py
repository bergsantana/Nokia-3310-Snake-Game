"""Entry point: ``python -m server``."""

from __future__ import annotations

import argparse
import asyncio

from server.ws_server import serve


def main() -> None:
    parser = argparse.ArgumentParser(description="Snake WebSocket server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        asyncio.run(serve(args.host, args.port))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
