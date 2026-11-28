from pathlib import Path

root = Path(r"X:/Programs/AI/say-my-name")

p = root / "app/model_manager.py"
t = p.read_text(encoding="utf-8")
t = t.replace(
    '''def folder_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())''',
    '''def folder_size_bytes(path: Path) -> int:
    """Count unique file content — prefer blobs/ to avoid HF double-counting."""
    if not path.exists():
        return 0
    blobs = path / "blobs"
    if blobs.is_dir():
        return sum(f.stat().st_size for f in blobs.rglob("*") if f.is_file())
    # fallback: snapshots only (skip blobs to avoid double count)
    snap = path / "snapshots"
    root_scan = snap if snap.is_dir() else path
    return sum(f.stat().st_size for f in root_scan.rglob("*") if f.is_file())''',
    1,
)
p.write_text(t, encoding="utf-8")

p = root / "app/mt_models.py"
t = p.read_text(encoding="utf-8")
t = t.replace(
    '''def folder_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())''',
    '''def folder_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    blobs = path / "blobs"
    if blobs.is_dir():
        return sum(f.stat().st_size for f in blobs.rglob("*") if f.is_file())
    snap = path / "snapshots"
    root_scan = snap if snap.is_dir() else path
    return sum(f.stat().st_size for f in root_scan.rglob("*") if f.is_file())''',
    1,
)
p.write_text(t, encoding="utf-8")

import sys
sys.path.insert(0, str(root / "app"))
import model_manager as mm
import mt_models
import importlib
importlib.reload(mm)
importlib.reload(mt_models)
print("whisper small:", mm.model_size_label("small"))
print("opus-mt-ru-en:", mt_models.model_size_label("opus-mt-ru-en"))
