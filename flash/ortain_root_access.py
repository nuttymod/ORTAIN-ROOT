"""Permission requests and configuration for the native flash overlay."""
from collections import deque
import ipaddress
import re
import sys
from types import ModuleType


class GrantedFiles:
    """Game-directory access valid while its session grant exists."""

    def __init__(self, controller, grant):
        self._controller = controller
        self._grant = grant

    def _files(self):
        if self._grant not in self._controller.grants:
            raise PermissionError("ORTAIN ROOT access was revoked")
        return self._controller.workspace()

    def files(self):
        return self._files().files()

    def read(self, path):
        return self._files().read(path)

    def write(self, path, text, sha256=None):
        return self._files().write(path, text, sha256)

    def restore(self, backup):
        return self._files().restore(backup)


class RootController:
    DEFAULTS = {"host": "127.0.0.1", "port": 4310, "bridge": True,
                "cpe_override": False, "allow_requests": True, "menu_fps": 0}

    def __init__(self, app, root):
        self.app, self.root = app, Path(root)
        self.requests = deque()
        self.grants = {}
        self.seen = {}
        self._workspace = None
        self.active = False
        self.ready = False
        self.stopped = False
        self.config = dict(self.DEFAULTS)
        self.cpe_environment = {key: os.environ.get(key) for key in (
            "CPE_BRIDGE_URL", "CPE_ASPIRE_IP", "CPE_NODE_PORT", "CPE_DISABLE_BRIDGE"
        )}
        self.config_error = ""
        try:
            config_path = self.root / ".ortain" / "native-settings.json"
            if not is_link(config_path.parent) and not is_link(config_path) and config_path.is_file():
                saved = json.loads(config_path.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    for key, default in self.DEFAULTS.items():
                        value = saved.get(key)
                        if type(value) is type(default):
                            self.config[key] = value
            self.validate_cpe(self.config["host"], self.config["port"])
            if self.config["menu_fps"] not in (0, 30, 45):
                self.config["menu_fps"] = 0
            if self.config["cpe_override"]:
                self.apply_cpe()
        except (OSError, ValueError) as exc:
            self.config = dict(self.DEFAULTS)
            self.config_error = f"ORTAIN settings reset: {exc}"

    def workspace(self):
        if self._workspace is None:
            self._workspace = Workspace(self.root)
        return self._workspace

    @staticmethod
    def validate_cpe(host, port):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?", host):
                raise ValueError("Enter a hostname or IP address") from None
        if not 1 <= port <= 65535:
            raise ValueError("Port must be between 1 and 65535")

    def change(self, **settings):
        updated = self.config | settings
        self.validate_cpe(updated["host"], updated["port"])
        state = self.workspace().state
        path = state / "native-settings.json"
        if is_link(state) or is_link(path):
            raise OSError("ORTAIN settings path must be a regular file")
        fd, temp = tempfile.mkstemp(dir=state)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(updated, stream, indent=2)
            os.replace(temp, path)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
        self.config = updated
        if "cpe_override" in settings:
            self.apply_cpe()
        if not updated["allow_requests"]:
            self.requests.clear()
            self.grants.clear()

    def apply_cpe(self):
        if self.config["cpe_override"]:
            os.environ.pop("CPE_BRIDGE_URL", None)
            os.environ["CPE_ASPIRE_IP"] = self.config["host"]
            os.environ["CPE_NODE_PORT"] = str(self.config["port"])
            os.environ["CPE_DISABLE_BRIDGE"] = "0" if self.config["bridge"] else "1"
        else:
            for key, value in self.cpe_environment.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def request_game_access(self, name, reason, on_grant):
        if not callable(on_grant):
            raise TypeError("Pass a callback to receive the game file grant")
        if self.stopped or not self.config["allow_requests"] or len(self.requests) >= 16:
            return False
        name = " ".join(str(name).split())[:80]
        reason = " ".join(str(reason).split())[:300]
        if not name or not reason:
            raise ValueError("A name and reason are required")
        self.requests.append((name, reason, on_grant))
        return True

    def scan_addon_requests(self):
        """Read declarations without importing the permissioned entry file."""
        if not self.config["allow_requests"]:
            return
        directory = getattr(getattr(self.app, "addons", None), "directory", None)
        if directory is None:
            return
        for declaration in sorted(Path(directory).glob("*.ortain.json")):
            try:
                if is_link(declaration) or declaration.stat().st_size > 8192:
                    continue
                manifest = declaration.read_bytes()
                data = json.loads(manifest.decode("utf-8"))
                if data.get("permission") != "game-installation":
                    continue
                name = data["entry"]
                if not re.fullmatch(r"_[A-Za-z0-9_-]+\.py", name):
                    raise ValueError("ORTAIN add-on entries need a local _name.py file")
                entry = declaration.with_name(name)
                if is_link(entry) or not entry.is_file() or entry.stat().st_size > 2_000_000:
                    raise ValueError("The ORTAIN add-on entry must be a regular Python file")
                source = entry.read_bytes()
                fingerprint = hashlib.sha256(manifest + b"\0" + source).digest()
                if self.seen.get(declaration) == fingerprint:
                    continue
                code = compile(source, str(entry), "exec")
                def load(access, code=code, entry=entry):
                    namespace = {"__file__": str(entry), "__name__": "ortain_permissioned_addon"}
                    exec(code, namespace)
                    namespace["on_grant"](access)
                label = str(data.get("name", "Add-on"))[:40] + f" ({declaration.name})"
                if self.request_game_access(label, data["reason"], load):
                    self.seen[declaration] = fingerprint
            except (OSError, ValueError, AttributeError, TypeError, KeyError, SyntaxError):
                self.app.notify(f"Invalid ORTAIN access declaration: {declaration.name}")

    def grant(self, request):
        name, _reason, callback = request
        key = object()
        self.grants[key] = name
        try:
            callback(GrantedFiles(self, key))
        except Exception as exc:
            self.grants.pop(key, None)
            self.app.notify(f"ORTAIN request failed: {exc}", 8)
        else:
            self.app.notify(f"ORTAIN access granted to {name}")

    def export(self):
        api = ModuleType("ortain_root_api")
        api.request_game_access = self.request_game_access
        sys.modules[api.__name__] = api
        self.app.ortain_root = api

    def close(self):
        self.stopped = True
        self.requests.clear()
        self.grants.clear()
        if self.config["cpe_override"]:
            self.config["cpe_override"] = False
            self.apply_cpe()
        if sys.modules.get("ortain_root_api") is self.app.ortain_root:
            del sys.modules["ortain_root_api"]
