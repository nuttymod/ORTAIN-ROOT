import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
import time
import uuid


def is_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


class Workspace:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir(): raise ValueError("Choose a game directory")
        self.state = self.root / ".ortain"
        if is_link(self.state): raise ValueError("State directory must be a regular directory")
        self.state.mkdir(exist_ok=True)
        self.lock = threading.RLock()
        self.cache = {}

    def path(self, name):
        relative = Path(name)
        if relative.anchor or not relative.parts: raise ValueError("Use a relative game path")
        candidate = self.root / relative
        for part in relative.parts:
            if part.casefold() in ("..", ".git", ".ortain"): raise ValueError("Reserved path")
            if os.name == "nt" and (":" in part or part.endswith((" ", ".")) or _windows_device(part)):
                raise ValueError("Use a normal Windows file path")
        cursor = candidate
        while cursor != self.root:
            if is_link(cursor): raise ValueError("Links and junctions are not editable")
            cursor = cursor.parent
        result = candidate.resolve()
        if not result.is_relative_to(self.root): raise ValueError("Outside game directory")
        return result

    def files(self):
        result = []
        for folder, dirs, names in os.walk(self.root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d.casefold() not in (".git", ".ortain", "__pycache__") and not is_link(Path(folder)/d))
            for name in sorted(names):
                file = Path(folder)/name
                if not is_link(file) and file.is_file(): result.append(file.relative_to(self.root).as_posix())
        return result

    def read(self, name):
        with self.lock:
            path = self.path(name)
            if not path.is_file(): raise ValueError("Choose a regular file")
            if path.stat().st_size > 2_000_000: raise ValueError("Text editor limit is 2 MB")
            raw = path.read_bytes()
            if b"\0" in raw: raise ValueError("Choose a UTF-8 text file")
            result = {"path":name, "text":raw.decode("utf-8"), "sha256":hashlib.sha256(raw).hexdigest()}
            if len(self.cache) >= 8 and name not in self.cache:
                self.cache.pop(next(iter(self.cache)))
            self.cache[name] = result
            return result

    def write(self, name, text, expected):
        with self.lock:
            path = self.path(name)
            if path.exists() and (not path.is_file() or path.stat().st_size > 2_000_000):
                raise ValueError("Choose a regular text file under 2 MB")
            current = path.read_bytes() if path.exists() else None
            if current is not None:
                if b"\0" in current: raise ValueError("Choose a UTF-8 text file")
                current.decode("utf-8")
            digest = hashlib.sha256(current).hexdigest() if current is not None else None
            if expected != digest: raise ValueError("File changed; reopen before saving")
            raw = text.encode("utf-8")
            if b"\0" in raw: raise ValueError("Choose UTF-8 text without null characters")
            if len(raw) > 2_000_000: raise ValueError("Text editor limit is 2 MB")
            backup = None
            if current is not None:
                backup = str(uuid.uuid4())
                (self.state/(backup+".bak")).write_bytes(current)
                (self.state/(backup+".json")).write_text(json.dumps({"path":name,"time":time.time()}))
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp = tempfile.mkstemp(dir=path.parent)
            try:
                with os.fdopen(fd,"wb") as stream: stream.write(raw)
                if path.exists(): os.chmod(temp, path.stat().st_mode)
                os.replace(temp,path)
            finally:
                if os.path.exists(temp): os.unlink(temp)
            self.cache.pop(name,None)
            with (self.state/"debug.jsonl").open("a") as log:
                log.write(json.dumps({"time":time.time(),"operation":"write","path":name,"backup":backup})+"\n")
            return {**self.read(name), "backup":backup}

    def restore(self, identifier):
        identifier = str(uuid.UUID(identifier))
        meta = json.loads((self.state/(identifier+".json")).read_text())
        name = meta["path"]
        path = self.path(name)
        expected = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        return self.write(name, (self.state/(identifier+".bak")).read_bytes().decode("utf-8"), expected)


def _windows_device(part):
    stem = part.partition(".")[0].rstrip().upper()
    return stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} or (
        len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "123456789¹²³"
    )
