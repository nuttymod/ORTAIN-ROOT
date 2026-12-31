"""Create a reproducible Windows-friendly distribution."""
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
output = root / "docs/downloads/ORTAIN-ROOT-INFINITE-4.0.0.zip"
output.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(output, "w") as archive:
    for name in ("ortain", "sdk", "Start ORTAIN.py", "README.md", "LICENSE", "root_manifest.json"):
        target = root / name
        paths = sorted(target.rglob("*")) if target.is_dir() else [target]
        for path in paths:
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                info = ZipInfo(output.stem + "/" + path.relative_to(root).as_posix())
                archive.writestr(info, path.read_bytes().replace(b"\r\n", b"\n"), ZIP_DEFLATED)
output.with_suffix(".zip.sha256").write_text(
    hashlib.sha256(output.read_bytes()).hexdigest()+"  "+output.name+"\n", encoding="ascii", newline="\n")
print(output)
