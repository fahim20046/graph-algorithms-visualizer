"""Start Graph Explorer.

    python run.py                 normal use: 127.0.0.1 only, first free port from 8765,
                                  opens your browser
    python run.py --port 8766     start looking for a free port at 8766
    python run.py --no-browser    do not open a browser tab

Hosting mode: if the PORT environment variable is set (Render, Railway and similar
hosts set it), the server listens on 0.0.0.0:$PORT so visitors can reach it, never
opens a browser, and refuses graphs that are too big for the online demo.
"""

from __future__ import annotations

import os
import sys
import threading
import webbrowser

from ui.server import HOST, find_free_port, make_server


def main() -> None:
    if sys.version_info < (3, 10):
        sys.exit("Graph Explorer needs Python 3.10 or newer.")

    if os.environ.get("PORT"):
        port = int(os.environ["PORT"])
        server = make_server(port, public=True)
        print(f"Graph Explorer (hosting mode) listening on 0.0.0.0:{port}", flush=True)
    else:
        first = 8765
        if "--port" in sys.argv:
            first = int(sys.argv[sys.argv.index("--port") + 1])
        port = find_free_port(first)
        server = make_server(port)
        url = f"http://{HOST}:{port}/"
        print(f"Graph Explorer running at {url}  (Ctrl+C to stop)")
        # Open the browser slightly later so the server is already accepting requests.
        if "--no-browser" not in sys.argv:
            threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Graph Explorer.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
