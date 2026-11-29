"""CubeBeta/1 startup hook, loaded through the game's existing flash profile."""


def start_editor(root):
    import os
    import shutil
    import subprocess
    import sys

    editor = root / "ortain_root_editor.py"
    if not editor.is_file():
        raise OSError("ORTAIN editor files missing. Install the full flashed build.")
    configured = os.environ.get("ORTAIN_ROOT_PYTHON")
    if configured:
        if not os.path.isabs(configured):
            raise OSError("Set ORTAIN_ROOT_PYTHON to the full path to python.exe.")
        command = [configured]
    elif not getattr(sys, "frozen", False):
        command = [sys.executable]
    elif os.name == "nt":
        launcher = shutil.which("py.exe")
        interpreter = shutil.which("python.exe")
        if launcher:
            command = [launcher, "-3"]
        elif interpreter:
            command = [interpreter]
        else:
            raise OSError("Python unavailable. Set ORTAIN_ROOT_PYTHON to your build Python.")
    else:
        interpreter = shutil.which("python3")
        if not interpreter:
            raise OSError("Python unavailable. Set ORTAIN_ROOT_PYTHON to your build Python.")
        command = [interpreter]

    command += ["-I", str(editor), str(root), "--port", "0", "--game-session"]
    environment = os.environ.copy()
    bundle = getattr(sys, "_MEIPASS", None)
    set_dll_directory = None
    if bundle and os.name == "nt":
        import ctypes

        set_dll_directory = ctypes.windll.kernel32.SetDllDirectoryW
        set_dll_directory(None)
    elif bundle:
        original = environment.pop("LD_LIBRARY_PATH_ORIG", None)
        if original is None:
            environment.pop("LD_LIBRARY_PATH", None)
        else:
            environment["LD_LIBRARY_PATH"] = original
    try:
        return subprocess.Popen(
            command, cwd=root, env=environment, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    finally:
        if set_dll_directory is not None:
            set_dll_directory(bundle)


def on_load(app, userdata):
    from pathlib import Path
    from queue import Empty, SimpleQueue
    import re
    from threading import Thread
    import webbrowser

    import pygame

    # The game's flash runtime supplies game_root. It calls this hook after
    # validating the existing loader profile and loading userdata.
    root = Path(game_root)
    previous_events = app.common_events
    previous_loading = app.fall_update_screen
    messages = SimpleQueue()
    process = None
    url = None

    def read_editor_address(child):
        with child.stdout:
            line = child.stdout.readline().strip()
        messages.put(line)

    def show_editor(address):
        try:
            if webbrowser.open(address):
                return
        except (OSError, webbrowser.Error):
            pass
        app.notify("Could not open your default browser.", 8)

    def open_editor():
        nonlocal process, url
        if process is not None and process.poll() is None:
            if url is not None:
                show_editor(url)
            return
        if process is not None:
            process.stdin.close()
        url = None
        try:
            process = start_editor(root)
        except (OSError, ImportError) as exc:
            app.notify(str(exc), 8)
            return
        Thread(target=read_editor_address, args=(process,), daemon=True).start()
        app.notify("Opening the ORTAIN ROOT editor…")

    def events(incoming):
        nonlocal url
        try:
            address = messages.get_nowait()
        except Empty:
            pass
        else:
            if re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}/#[A-Za-z0-9_-]{43}", address):
                url = address
                show_editor(url)
            else:
                app.notify("ORTAIN editor failed to start. Check Python and folder permissions.", 8)
        for event in list(incoming):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F8:
                incoming.remove(event)
                open_editor()
        return previous_events(incoming)

    def loading(*args, **kwargs):
        if not previous_loading(*args, **kwargs):
            return False
        end = pygame.time.get_ticks() + 1100
        while pygame.time.get_ticks() < end:
            if not app.common_events(pygame.event.get()):
                return False
            screen = app.screen
            width, height = screen.get_size()
            screen.fill((9, 12, 18))
            for font, text, y, color in (
                (app.large, "ORTAIN ROOT", height // 2 - 30, (164, 255, 83)),
                (app.small, "F8 opens the game file editor", height // 2 + 25, (215, 228, 239)),
            ):
                label = font.render(text, True, color)
                screen.blit(label, label.get_rect(center=(width // 2, y)))
            pygame.display.flip()
            app.clock.tick(60)
        return True

    app.common_events = events
    app.fall_update_screen = loading
