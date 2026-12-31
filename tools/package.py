"""Create a reproducible uncompressed TAR distribution."""
import hashlib
from pathlib import Path
import io
import tarfile

root = Path(__file__).resolve().parents[1]
output = root / "docs/downloads/ORTAIN-ROOT-INFINITE-4.0.0.tar"
output.parent.mkdir(parents=True, exist_ok=True)
with tarfile.open(output, "w", format=tarfile.USTAR_FORMAT) as archive:
    for name in ("ortain", "sdk", "Start ORTAIN.py", "README.md", "LICENSE", "root_manifest.json"):
        target = root / name
        paths = sorted(target.rglob("*")) if target.is_dir() else [target]
        for path in paths:
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                info = tarfile.TarInfo(output.stem + "/" + path.relative_to(root).as_posix())
                data = path.read_bytes().replace(b"\r\n", b"\n")
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
output.with_suffix(".tar.sha256").write_text(
    hashlib.sha256(output.read_bytes()).hexdigest()+"  "+output.name+"\n", encoding="ascii", newline="\n")
print(output)
