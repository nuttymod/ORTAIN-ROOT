"""Run a trusted game alongside the loopback editor."""
import argparse
import subprocess
import sys
import threading
import webbrowser

from .core import Workspace
from .games import GAMES, profile
from .server import create_server


def command(workspace, target):
    if not target["entry"]:
        raise ValueError("Game not found or ambiguous. Select --game or specify --entry.")
    path = workspace.path(target["entry"])
    if path.suffix.lower() == ".py":
        if target["id"] == "infinite" and path.name.lower() == "app.py" and not workspace.path(
                str(path.relative_to(workspace.root).with_name("infinite_native.dll"))).is_file():
            raise ValueError("Infinite source needs infinite_native.dll beside app.py. "
                             "Use the packaged game or start ortain.server for editing only.")
        return [sys.executable, str(path)]
    return [str(path)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_root")
    parser.add_argument("--entry", help="Relative path to the trusted game executable or script")
    parser.add_argument("--game", choices=["auto", *GAMES], default="auto")
    parser.add_argument("--open", action="store_true", help="Open the editor in your browser")
    args = parser.parse_args()
    try:
        workspace = Workspace(args.game_root)
        target = profile(workspace, args.game, args.entry)
        argv = command(workspace, target)
        server, token = create_server(workspace.root, game=target["id"], entry=target["entry"])
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/#{token}"
        print(target["title"], "• ORTAIN-ROOT-INFINITE v4", url, flush=True)
        if args.open:
            webbrowser.open(url)
        return subprocess.call(argv, cwd=workspace.path(target["entry"]).parent)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    sys.exit(main())
