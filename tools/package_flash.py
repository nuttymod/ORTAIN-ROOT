"""Build the CubeBeta/1 package accepted by CPE Flasher 1.2.9."""
import hashlib
import io
import json
from pathlib import Path
import tarfile


ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.2.0"
FILENAME = f"Custom-Cube-Beta-ORTAIN-ROOT-{VERSION}.tar"
STARTUP = "python/ortain_root_hook.py"


def build(output):
    # The flasher runs one on_load hook from the installed flash profile. Keep
    # the native runtime in that hook so frozen builds need no Python sidecar
    # imports, browser assets, or extra interpreter to open the editor.
    inputs = ("ortain/core.py", "flash/ortain_root_access.py",
              "flash/ortain_root_panel.py", "flash/ortain_root_hook.py")
    code = "\n\n".join((ROOT / name).read_text(encoding="utf-8") for name in inputs)
    files = {STARTUP: code.encode("utf-8")}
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
