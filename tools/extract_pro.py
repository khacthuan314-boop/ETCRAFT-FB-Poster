"""Extract compiled etcraft_poster core modules from PRO exe into vendor/."""
import importlib.util
import marshal
import os
import sys
import tempfile
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

SKIP_EXACT = {"etcraft_poster.app", "etcraft_poster.main_window", "etcraft_poster.ui"}
SKIP_PREFIX = "etcraft_poster.ui."


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python tools/extract_pro.py <path-to-ETCRAFT-FB-Poster.exe> [output-dir]")
    exe = Path(sys.argv[1])
    if not exe.exists():
        raise FileNotFoundError(f"Executable not found: {exe}")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("vendor")
    out.mkdir(parents=True, exist_ok=True)
    print(f"Source exe: {exe}")
    print(f"Output dir: {out.resolve()}")
    print(f"Python magic: {importlib.util.MAGIC_NUMBER.hex()}")

    car = CArchiveReader(str(exe))
    pyz_names = [n for n in car.toc if "PYZ" in n or n.endswith(".pyz")]
    if not pyz_names:
        raise RuntimeError("No PYZ archive found in exe")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pyz") as tf:
        tf.write(car.extract(pyz_names[0]))
        pyz_path = tf.name

    try:
        z = ZlibArchiveReader(pyz_path)
        extracted = []
        skipped = []
        # Detect packages directly from toc entry flag (ispkg == 1) or children
        names = sorted(n for n in z.toc if n == "etcraft_poster" or n.startswith("etcraft_poster."))
        name_set = set(names)
        for name in names:
            if name in SKIP_EXACT or name.startswith(SKIP_PREFIX):
                skipped.append(name)
                continue
            entry = z.toc[name]
            ispkg = bool(entry[0] == 1) if isinstance(entry, tuple) else any(
                k.startswith(name + ".") for k in name_set
            )
            code = z.extract(name)
            parts = name.split(".")
            if ispkg:
                target = out.joinpath(*parts) / "__init__.pyc"
            else:
                target = out.joinpath(*parts[:-1]) / f"{parts[-1]}.pyc"
            target.parent.mkdir(parents=True, exist_ok=True)
            data = importlib.util.MAGIC_NUMBER + b"\x00" * 12 + marshal.dumps(code)
            target.write_bytes(data)
            extracted.append((name, "pkg" if ispkg else "mod", len(data)))
        print(f"Extracted {len(extracted)} modules:")
        for n, kind, sz in extracted:
            print(f"  [{kind}] {n} ({sz} bytes)")
        print(f"Skipped {len(skipped)} UI/entry modules:")
        for n in skipped:
            print(f"  [skip] {n}")
    finally:
        if os.path.exists(pyz_path):
            os.unlink(pyz_path)


if __name__ == "__main__":
    main()
