"""Build the CubeBeta/1 package accepted by CPE Flasher 1.2.9."""
import hashlib
import io
import json
from pathlib import Path
import tarfile


ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.1"
FILENAME = f"Custom-Cube-Beta-ORTAIN-ROOT-{VERSION}.tar"
STARTUP = "python/ortain_root_hook.py"


def build(output):
    editor = (ROOT / "ortain/editor.html").read_bytes()
    core = (ROOT / "ortain/core.py").read_text(encoding="utf-8")
    server = (ROOT / "ortain/server.py").read_text(encoding="utf-8")
    imports = "from .core import Workspace\n"
    entry = 'if __name__ == "__main__": main()'
    if server.count(imports) != 1 or server.count(entry) != 1:
        raise ValueError("Update the editor bundling for the changed server entry point")
    server = server.replace(imports, "").replace(entry, f'if __name__ == "__main__": main(editor={editor!r})')
    files = {
        STARTUP: (ROOT / "flash/ortain_root_hook.py").read_bytes(),
        "python/ortain_root_editor.py": (core + "\n\n" + server).encode("utf-8"),
    }
    for name, source in files.items():
        compile(source, name, "exec")
    manifest = {
        "schema": 1,
        "api": "CubeBeta/1",
        "name": "ORTAIN ROOT",
        "version": VERSION,
        "startup": STARTUP,
        "files": {name: hashlib.sha256(source).hexdigest() for name, source in files.items()},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "w", format=tarfile.USTAR_FORMAT) as archive:
        for name, source in {"custom-cube.json": json.dumps(manifest, indent=2).encode("utf-8"), **files}.items():
            member = tarfile.TarInfo(name)
            member.size = len(source)
            archive.addfile(member, io.BytesIO(source))
    checksum = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".tar.sha256").write_text(f"{checksum}  {output.name}\n", encoding="ascii")


if __name__ == "__main__":
    build(ROOT / "docs/downloads" / FILENAME)
