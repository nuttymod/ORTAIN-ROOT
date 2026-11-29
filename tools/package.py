from pathlib import Path
import hashlib
import tarfile
root = Path(__file__).resolve().parents[1]
output = root / "docs/downloads/ortain-root-0.1.0.tar"
output.parent.mkdir(parents=True,exist_ok=True)
with tarfile.open(output,"w") as archive:
    for name in ("ortain","sdk","README.md","LICENSE","root_manifest.json"):
        target = root/name
        paths = sorted(target.rglob("*")) if target.is_dir() else [target]
        for path in paths:
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                archive.add(path,arcname="ortain-root-0.1.0/"+path.relative_to(root).as_posix(),recursive=False)
output.with_suffix(".tar.sha256").write_text(hashlib.sha256(output.read_bytes()).hexdigest()+"  "+output.name+"\n")
print(output)
