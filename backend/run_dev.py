import argparse
import asyncio
import selectors
import sys

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ResolveIT development API.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()

    server = uvicorn.Server(
        uvicorn.Config("app.main:app", host=args.host, port=args.port)
    )
    if sys.platform == "win32":
        loop = asyncio.SelectorEventLoop(selectors.SelectSelector())
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(server.serve())
        finally:
            loop.close()
    else:
        server.run()


if __name__ == "__main__":
    main()
