"""Pygame file editor and modal panels. The game owns the window and input."""
from bisect import bisect_right
from textwrap import wrap


class TextBuffer:
    def __init__(self, text=""):
        self.newline = "\r\n" if "\r\n" in text and "\n" not in text.replace("\r\n", "") else "\n"
        self.cursor = 0
        self.selected = False
        self.set_text(text.replace("\r\n", "\n"))

    def set_text(self, text):
        self.text = text
        self.lines = text.split("\n")
        self.starts = [0]
        for line in self.lines[:-1]:
            self.starts.append(self.starts[-1] + len(line) + 1)

    def position(self):
        row = bisect_right(self.starts, self.cursor) - 1
        return row, self.cursor - self.starts[row]

    def place(self, row, column):
        row = max(0, min(row, len(self.lines) - 1))
        self.cursor = self.starts[row] + max(0, min(column, len(self.lines[row])))
        self.selected = False

    def insert(self, value):
        value = value.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
        index = 0 if self.selected else self.cursor
        end = len(self.text) if self.selected else self.cursor
        self.set_text(self.text[:index] + value + self.text[end:])
        self.cursor = index + len(value)
        self.selected = False

    def delete(self, backwards):
        if self.selected:
            self.insert("")
            return
        index = max(0, self.cursor - 1) if backwards else self.cursor
        end = self.cursor if backwards else self.cursor + 1
        self.set_text(self.text[:index] + self.text[end:])
        self.cursor = index


class RootPanel:
    WIDTH, HEIGHT = 1000, 640
    CLOSED = object()
    BACK = object()
    INK = (228, 236, 247)
    MUTED = (153, 174, 194)
    GREEN = (177, 255, 112)
    GOLD = (255, 193, 118)

    def __init__(self, controller):
        self.controller = controller
        self.app = controller.app
        self.canvas = None
        self.text_mode = False
        self.file_index = None
        self.backups = {}

    def setup(self):
        if self.canvas is None:
            self.canvas = pygame.Surface((self.WIDTH, self.HEIGHT))
            self.font = pygame.font.Font(None, 25)
            self.head = pygame.font.Font(None, 52)
            self.code = pygame.font.SysFont("consolas,dejavusansmono,monospace", 17)
            self.cell = max(1, self.code.size("M")[0])
            self.clock = pygame.time.Clock()

    def label(self, value, x, y, *, color=None, font=None):
        face = font or self.font
        self.canvas.blit(face.render(str(value), True, color or self.INK), (x, y))

    def begin(self, title, subtitle):
        self.canvas.fill((11, 17, 26))
        self.buttons = []
        self.label("ORTAIN ROOT / THE CUBE BETA", 34, 26, color=self.GREEN)
        self.label(title, 34, 55, font=self.head)
        self.label(subtitle, 35, 107, color=self.MUTED)
        pygame.draw.line(self.canvas, (52, 70, 87), (34, 143), (966, 143))

    def button(self, title, x, y, width, callback, *, accent=False):
        rect = pygame.Rect(x, y, width, 34)
        pygame.draw.rect(self.canvas, (49, 77, 54) if accent else (32, 45, 63), rect, border_radius=6)
        self.label(title, x + 10, y + 6, color=self.GREEN if accent else self.INK)
        self.buttons.append((rect, callback))

    def show(self):
        screen = self.app.screen
        width, height = screen.get_size()
        scale = min(width / self.WIDTH, height / self.HEIGHT)
        view = pygame.Rect(0, 0, int(self.WIDTH * scale), int(self.HEIGHT * scale))
        view.center = screen.get_rect().center
        screen.fill((6, 9, 13))
        image = self.canvas if view.size == self.canvas.get_size() else pygame.transform.scale(self.canvas, view.size)
        screen.blit(image, view)
        pygame.display.flip()
        return view, scale

    def loop(self, paint, *, key=None, text=None, mouse=None):
        self.setup()
        prior_text = self.text_mode
        repeat = pygame.key.get_repeat()
        self.text_mode = text is not None
        self.set_text_mode()
        pygame.key.set_repeat(350, 45) if self.text_mode else pygame.key.set_repeat()
        try:
            while True:
                paint()
                view, scale = self.show()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return self.CLOSED
                    result = None
                    if event.type == pygame.KEYDOWN:
                        if key is not None:
                            result = key(event)
                        elif event.key == pygame.K_ESCAPE:
                            result = self.BACK
                    elif event.type == pygame.TEXTINPUT and text is not None:
                        result = text(event.text)
                    elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEWHEEL):
                        position = getattr(event, "pos", pygame.mouse.get_pos())
                        point = ((position[0] - view.x) / scale, (position[1] - view.y) / scale)
                        action = None
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            action = next((action for rect, action in self.buttons if rect.collidepoint(point)), None)
                        if action is not None:
                            result = action()
                        elif mouse is not None:
                            result = mouse(event, point)
                    if result is not None:
                        return result
                self.clock.tick(30)
        finally:
            self.text_mode = prior_text
            self.set_text_mode()
            pygame.key.set_repeat(*repeat)

    def set_text_mode(self):
        if self.text_mode:
            pygame.key.start_text_input()
        else:
            pygame.key.stop_text_input()

    def paragraphs(self, lines, y=174):
        for paragraph in lines:
            for line in wrap(str(paragraph), width=87):
                self.label(line, 40, y)
                y += 25
            y += 13

    def dialog(self, title, subtitle, lines, confirm, cancel="Cancel"):
        def paint():
            self.begin(title, subtitle)
            self.paragraphs(lines)
            self.button(confirm, 40, 565, 210, lambda: True, accent=True)
            self.button(cancel, 264, 565, 145, lambda: False)

        def key(event):
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_RETURN and not getattr(event, "repeat", False):
                return True
            return None

        return self.loop(paint, key=key)

    def permission(self, request):
        name, reason, _callback = request
        answer = self.dialog("Permission request", "Deepest access to the game installation", [
            f"Requested by: {name}", f"Reason: {reason}",
            f"Game folder: {self.controller.root}",
            "This access allows reading and changing supported game text files, including source and settings.",
        ], "Accept", "Deny")
        if answer is not True:
            return answer is self.CLOSED
        # Use a second deliberate interaction. Enter from the first prompt cannot grant access.
        answer = self.security_warning(name)
        if answer is True:
            self.controller.grant(request)
        return answer is self.CLOSED

    def security_warning(self, name):
        def paint():
            self.begin("Security warning", "Confirm game installation access")
            self.label("The requester can change game source and configuration.", 40, 166, color=self.GOLD)
            self.paragraphs([
                f"{name} may change the way the game works on the next restart or rebuild. Changes can break the installation or make it fail integrity checks.",
                "Confirm only if you trust this requester. ORTAIN ROOT Settings can revoke its access for the rest of this session.",
            ], y=205)
            self.button("Grant for this session", 40, 565, 220, lambda: True, accent=True)
            self.button("Cancel", 274, 565, 130, lambda: False)

        return self.loop(paint)

    def input(self, title, description, initial="", *, limit=260):
        buffer = TextBuffer(initial)
        buffer.selected = bool(initial)

        def paint():
            self.begin(title, description)
            pygame.draw.rect(self.canvas, (28, 40, 56), (40, 190, 916, 55), border_radius=5)
            display = buffer.text[-85:] + "|"
            self.label(display, 55, 207, color=self.GREEN if buffer.selected else self.INK)
            self.button("Apply", 40, 275, 135, lambda: buffer.text, accent=True)
            self.button("Cancel", 190, 275, 135, lambda: self.BACK)

        def add(value):
            value = value.replace("\n", "").replace("\r", "")
            if buffer.selected or len(buffer.text) + len(value) <= limit:
                buffer.insert(value[:limit])

        def key(event):
            if event.key == pygame.K_ESCAPE:
                return self.BACK
            if event.key == pygame.K_RETURN:
                return buffer.text
            self.edit_key(buffer, event, add)
            return None

        return self.loop(paint, key=key, text=add)

    @staticmethod
    def clipboard_get():
        try:
            if hasattr(pygame.scrap, "get_text"):
                return pygame.scrap.get_text() or ""
            if not pygame.scrap.get_init():
                pygame.scrap.init()
            raw = pygame.scrap.get(pygame.SCRAP_TEXT)
            return raw.rstrip(b"\0").decode("utf-8") if raw else ""
        except (pygame.error, UnicodeError):
            return ""

    @staticmethod
    def clipboard_put(text):
        try:
            if hasattr(pygame.scrap, "put_text"):
                pygame.scrap.put_text(text)
            else:
                if not pygame.scrap.get_init():
                    pygame.scrap.init()
                pygame.scrap.put(pygame.SCRAP_TEXT, text.encode("utf-8") + b"\0")
        except pygame.error:
            pass

    def edit_key(self, buffer, event, insert):
        key = event.key
        if event.mod & pygame.KMOD_CTRL:
            if key == pygame.K_a:
                buffer.selected = True
            elif key in (pygame.K_c, pygame.K_x) and buffer.selected:
                self.clipboard_put(buffer.text)
                if key == pygame.K_x:
                    buffer.insert("")
            elif key == pygame.K_v:
                insert(self.clipboard_get())
            return
        row, column = buffer.position()
        if key == pygame.K_BACKSPACE:
            buffer.delete(True)
        elif key == pygame.K_DELETE:
            buffer.delete(False)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            buffer.cursor = max(0, min(len(buffer.text), buffer.cursor + (-1 if key == pygame.K_LEFT else 1)))
            buffer.selected = False
        elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            offset = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -15, pygame.K_PAGEDOWN: 15}[key]
            buffer.place(row + offset, column)
        elif key == pygame.K_HOME:
            buffer.place(row, 0)
        elif key == pygame.K_END:
            buffer.place(row, len(buffer.lines[row]))
        elif key == pygame.K_TAB:
            insert("    ")
        elif key == pygame.K_RETURN:
            insert("\n")

    def open(self):
        pages = {"editor": self.editor, "cpe": self.cpe_settings,
                 "root": self.root_settings, "optimize": self.optimization}
        page = "editor"
        while page in pages:
            page = pages[page]()
        return page is self.CLOSED

    def navigation(self, active):
        for name, label, x, width in (
            ("editor", "Code editor", 35, 128), ("cpe", "CPE Settings", 172, 152),
            ("root", "ORTAIN ROOT Settings", 333, 223), ("optimize", "Optimization", 565, 156),
        ):
            self.button(label, x, 157, width, lambda name=name: name, accent=active == name)
        self.button("Close / F3", 824, 157, 142, lambda: self.BACK)

    def panel_key(self, event):
        if event.key in (pygame.K_ESCAPE, pygame.K_F3):
            return self.BACK
        return None

    def editor(self):
        try:
            workspace = self.controller.workspace()
            if self.file_index is None:
                self.file_index = workspace.files()
        except (OSError, ValueError) as exc:
            return self.settings_screen("editor", "Code editor", "Game folder unavailable", [], str(exc))
        name, saved, digest = "", "", None
        buffer = TextBuffer()
        status, filter_text = "Select a game file to edit.", ""
        first_file = first_line = first_column = 0
        file_rect = pygame.Rect(35, 277, 294, 292)
        code_rect = pygame.Rect(345, 277, 621, 292)
        visible_files, visible_lines = 13, 14
        filtered = self.file_index

        def filter_files():
            nonlocal filtered
            query = filter_text.casefold()
            filtered = [path for path in self.file_index if query in path.casefold()]

        def dirty():
            return buffer.text != saved

        def confirm_leave(action):
            if not dirty():
                return action
            answer = self.dialog("Unsaved changes", name, ["Close this file and discard the current edits?"], "Discard changes")
            if answer is self.CLOSED:
                return self.CLOSED
            return action if answer is True else None

        def load(path, new=False):
            nonlocal name, buffer, saved, digest, first_line, first_column, status
            answer = confirm_leave(True)
            if answer is not True:
                return answer
            try:
                if new:
                    if workspace.path(path).exists():
                        raise ValueError("File exists. Select it in the file list.")
                    data = {"text": "", "sha256": None}
                else:
                    data = workspace.read(path)
                buffer = TextBuffer(data["text"])
                name, saved, digest = path, buffer.text, data["sha256"]
                first_line = first_column = 0
                status = f"{'New file' if new else 'Opened'} {path}"
            except (OSError, ValueError) as exc:
                status = str(exc)
            return None

        def save():
            nonlocal status, saved, digest
            if not name:
                return None
            try:
                if digest is not None and not dirty():
                    status = "No changes to save."
                    return None
                data = workspace.write(name, buffer.text.replace("\n", buffer.newline), digest)
                saved, digest = buffer.text, data["sha256"]
                if data["backup"]:
                    self.backups[name] = data["backup"]
                if name not in self.file_index:
                    self.file_index.append(name)
                    self.file_index.sort()
                    filter_files()
                status = "Saved. Rebuild compiled code or reload configuration to apply edits."
            except (OSError, ValueError) as exc:
                status = str(exc)
            return None

        def restore():
            nonlocal status
            backup = self.backups.get(name)
            if not backup:
                status = "There is no backup from this editor session for the selected file."
                return None
            answer = self.dialog("Restore backup", name, ["Replace the current file with its last saved backup?"], "Restore")
            if answer is not True:
                return self.CLOSED if answer is self.CLOSED else None
            try:
                if workspace.read(name)["sha256"] != digest:
                    raise ValueError("File changed. Reopen it before restoring.")
                data = workspace.restore(backup)
                self.backups[name] = data["backup"]
                # This confirmation also covers discarding the in-memory edits.
                buffer.set_text(saved)
                load(name)
                status = "Backup restored."
            except (OSError, ValueError) as exc:
                status = str(exc)
            return None

        def find():
            nonlocal filter_text, first_file
            value = self.input("Filter game files", "Enter part of a filename or folder", filter_text)
            if value is self.CLOSED:
                return value
            if isinstance(value, str):
                filter_text, first_file = value, 0
                filter_files()
            return None

        def create():
            path = self.input("New game file", "Enter a path relative to the game installation")
            if path is self.CLOSED:
                return path
            if isinstance(path, str) and path.strip():
                return load(path.strip(), new=True)
            return None

        def refresh():
            nonlocal first_file, status
            try:
                self.file_index = workspace.files()
                filter_files()
                first_file, status = 0, f"Indexed {len(self.file_index)} files."
            except OSError as exc:
                status = str(exc)

        def paint():
            self.begin("Code editor", "Ctrl+S to save • Ctrl+A / C / V for clipboard • Esc or F3 to close")
            self.navigation("editor")
            for label, x, width, callback in (
                ("Filter files", 35, 117, find), ("Refresh", 161, 80, refresh), ("New file", 250, 79, create),
                ("Save", 345, 88, save), ("Restore backup", 443, 155, restore),
            ):
                self.button(label, x, 215, width, callback, accent=label == "Save")
            self.label((filter_text or "Game installation files")[-29:], 35, 254, color=self.MUTED)
            self.label((("* " if dirty() else "") + (name or "No file selected"))[-64:], 345, 254, color=self.GREEN)
            pygame.draw.rect(self.canvas, (23, 34, 48), file_rect)
            pygame.draw.rect(self.canvas, (19, 28, 40), code_rect)
            self.canvas.set_clip(file_rect)
            for index, path in enumerate(filtered[first_file:first_file + visible_files]):
                area = pygame.Rect(35, 280 + index * 22, 294, 22)
                if name == path:
                    pygame.draw.rect(self.canvas, (48, 72, 49), area)
                self.label(path if len(path) <= 31 else "…" + path[-30:], 43, area.y + 1, font=self.code)
                self.buttons.append((area, lambda path=path: load(path)))
            self.canvas.set_clip(code_rect)
            for position, line in enumerate(buffer.lines[first_line:first_line + visible_lines]):
                row = first_line + position
                y = 281 + position * 20
                self.label(str(row + 1), 352, y, color=self.MUTED, font=self.code)
                visible = line[first_column:first_column + 75].replace("\t", " ")
                if buffer.selected:
                    pygame.draw.rect(self.canvas, (42, 83, 74), (404, y, max(len(visible), 1) * self.cell, 19))
                self.label(visible, 404, y, font=self.code)
                cursor_row, column = buffer.position()
                if name and row == cursor_row and column >= first_column and pygame.time.get_ticks() % 1000 < 600:
                    x = 404 + (column - first_column) * self.cell
                    pygame.draw.line(self.canvas, self.GREEN, (x, y), (x, y + 18), 2)
            self.canvas.set_clip(None)
            self.label(status[:120], 35, 593, color=self.MUTED)

        def reveal():
            nonlocal first_line, first_column
            row, column = buffer.position()
            first_line = min(row, max(first_line, row - visible_lines + 1))
            first_column = min(column, max(first_column, column - 58))

        def insert(text):
            if name:
                if buffer.selected or len(buffer.text) + len(text) < 2_000_000:
                    buffer.insert(text[:2_000_000])
                    reveal()

        def key(event):
            value = self.panel_key(event)
            if value is not None:
                return confirm_leave(value)
            if name and event.mod & pygame.KMOD_CTRL and event.key == pygame.K_s:
                return save()
            if name:
                self.edit_key(buffer, event, insert)
                reveal()
            return None

        def mouse(event, point):
            nonlocal first_file, first_line
            if event.type == pygame.MOUSEWHEEL:
                if file_rect.collidepoint(point):
                    first_file = max(0, min(first_file - event.y * 3, len(filtered) - visible_files))
                elif code_rect.collidepoint(point):
                    first_line = max(0, min(first_line - event.y * 3, len(buffer.lines) - visible_lines))
            elif event.button == 1 and code_rect.collidepoint(point):
                buffer.place(first_line + int((point[1] - 281) // 20), first_column + round((point[0] - 404) / self.cell))

        # Leaving by a navigation button also goes through the dirty-buffer check.
        editor_paint = paint
        def paint_with_guard():
            editor_paint()
            self.buttons[:5] = [(area, lambda action=action: confirm_leave(action())) for area, action in self.buttons[:5]]

        return self.loop(paint_with_guard, key=key, text=insert, mouse=mouse)

    def settings_screen(self, page, title, subtitle, rows, status):
        def paint():
            self.begin(title, subtitle)
            self.navigation(page)
            for index, (label, description, value, callback) in enumerate(rows):
                y = 218 + 72 * index
                self.label(label, 36, y)
                self.label(description, 36, y + 26, color=self.MUTED)
                self.button(value, 696, y + 4, 270, callback)
                pygame.draw.line(self.canvas, (43, 58, 75), (36, y + 55), (965, y + 55))
            self.label(status[:120], 36, 590, color=self.GREEN)

        return self.loop(paint, key=self.panel_key)

    def change(self, page, **values):
        try:
            self.controller.change(**values)
            self.settings_status = "Settings saved."
        except (ValueError, OSError) as exc:
            self.settings_status = str(exc)
        return page

    def cpe_settings(self):
        settings = self.controller.config
        def update(key, title, initial):
            value = self.input(title, "Changes apply when the next Play session starts.", str(initial))
            if not isinstance(value, str):
                return value if value is self.CLOSED else "cpe"
            try:
                value = int(value) if key == "port" else value.strip()
            except ValueError:
                self.settings_status = "Enter a port number between 1 and 65535."
                return "cpe"
            return self.change("cpe", cpe_override=True, **{key: value})

        rows = [
            ("ORTAIN CPE overrides", "Use the host, port and bridge setting below in the next Play session.",
             "Enabled" if settings["cpe_override"] else "Use existing game settings",
             lambda: self.change("cpe", cpe_override=not settings["cpe_override"])),
            ("Aspire host", "Hostname or IP address for the CPE Node bridge.", settings["host"][:26],
             lambda: update("host", "CPE Aspire host", settings["host"])),
            ("Node port", "Port used by the CPE bridge client.", str(settings["port"]),
             lambda: update("port", "CPE Node port", settings["port"])),
            ("CPE bridge", "Connect new play sessions to the configured bridge.", "On" if settings["bridge"] else "Off",
             lambda: self.change("cpe", cpe_override=True, bridge=not settings["bridge"])),
        ]
        return self.settings_screen("cpe", "CPE Settings", "Bridge configuration for new Play sessions", rows, getattr(self, "settings_status", ""))

    def root_settings(self):
        controller = self.controller
        allowed = controller.config["allow_requests"]
        def revoke():
            controller.grants.clear()
            controller.requests.clear()
            self.settings_status = "All ORTAIN file grants and pending requests were cleared."
            return "root"
        rows = [
            ("Add-on and mod requests", "Show permission prompts for add-ons and mods using the ORTAIN API.",
             "Allow prompts" if allowed else "Block requests", lambda: self.change("root", allow_requests=not allowed)),
            ("Session grants", "Revoke existing file access granted through ORTAIN ROOT.", f"Revoke all ({len(controller.grants)})", revoke),
        ]
        return self.settings_screen("root", "ORTAIN ROOT Settings", "File grants expire when you close the game.", rows, getattr(self, "settings_status", ""))

    def optimization(self):
        fps = self.controller.config["menu_fps"]
        def cycle_fps():
            return self.change("optimize", menu_fps={0: 45, 45: 30, 30: 0}[fps])

        def clear_caches():
            self.file_index = None
            workspace = self.controller._workspace
            if workspace is not None:
                with workspace.lock:
                    workspace.cache.clear()
            backgrounds = getattr(self.app, "background_cache", None)
            if isinstance(backgrounds, dict):
                backgrounds.clear()
            self.settings_status = "Cached game backgrounds and the editor file index were cleared."
            return "optimize"

        rows = [
            ("Menu frame rate limit", "Reduce rendering work on the main, settings and add-on screens.", f"{fps} FPS" if fps else "Game default", cycle_fps),
            ("Memory caches", "Release cached backgrounds and refresh the editor’s file index on next open.", "Clear caches", clear_caches),
        ]
        return self.settings_screen("optimize", "Optimization", "Adjust menu rendering and release cached assets.", rows, getattr(self, "settings_status", ""))
