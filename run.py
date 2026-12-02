"""Start Graph Explorer: python run.py

Starts the local server on 127.0.0.1 (first free port from 8765) and opens the
browser. Press Ctrl+C to stop.
"""

from __future__ import annotations

import sys
import threading
import webbrowser

from ui.server import HOST, find_free_port, make_server


def main() -> None:
    if sys.version_info < (3, 10):
        sys.exit("Graph Explorer needs Python 3.10 or newer.")
    first = 8765
    if "--port" in sys.argv:  # e.g. python run.py --port 8766 (to run next to graph-explorer)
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
