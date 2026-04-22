import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn


HOST = "127.0.0.1"
PORT = 8765


def resource_path(*parts: str) -> str:
    """
    Return an absolute path that works both in normal Python runs
    and after packaging with PyInstaller.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = sys._MEIPASS
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, *parts)


def find_free_port(preferred_port: int) -> int:
    """
    Use the preferred port if available, otherwise pick a free local port.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, preferred_port))
            return preferred_port
        except OSError:
            sock.bind((HOST, 0))
            return sock.getsockname()[1]


def open_browser_when_ready(port: int) -> None:
    """
    Wait briefly, then open the local app in the default browser.
    """
    time.sleep(1.5)
    webbrowser.open(f"http://{HOST}:{port}")


def main() -> None:
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)

    # Basic startup checks to make troubleshooting easier.
    required_paths = [
        resource_path("app.py"),
        resource_path("templates"),
        resource_path("static"),
        resource_path("data"),
    ]
    missing = [p for p in required_paths if not os.path.exists(p)]
    if missing:
        print("Startup failed. Missing required files/folders:")
        for item in missing:
            print(" -", item)
        input("\nPress Enter to exit...")
        raise SystemExit(1)

    port = find_free_port(PORT)
    threading.Thread(target=open_browser_when_ready, args=(port,), daemon=True).start()

    print("=" * 60)
    print("AI Interview Platform is starting...")
    print(f"Local address: http://{HOST}:{port}")
    print("Close this window to stop the program.")
    print("=" * 60)

    uvicorn.run(
        "app:app",
        host=HOST,
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
