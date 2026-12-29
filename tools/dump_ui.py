"""Disassemble old UI/entry modules from PRO exe into docs/old_ui/*.txt."""
import dis
import io
import os
import sys
import tempfile
import types
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

TARGETS = [
    "etcraft_poster.app",
    "etcraft_poster.main_window",
    "etcraft_poster.ui.context",
    "etcraft_poster.ui.confirm_dialog",
    "etcraft_poster.ui.engage_review_dialog",
    "etcraft_poster.ui.join_review_dialog",
    "etcraft_poster.ui.image_library",
    "etcraft_poster.ui.pages.dashboard_page",
    "etcraft_poster.ui.pages.groups_page",
    "etcraft_poster.ui.pages.templates_page",
    "etcraft_poster.ui.pages.accounts_page",
    "etcraft_poster.ui.pages.schedule_page",
    "etcraft_poster.ui.pages.engagement_page",
    "etcraft_poster.ui.pages.join_page",
    "etcraft_poster.ui.pages.logs_page",
    "etcraft_poster.ui.pages.settings_page",
    "etcraft_poster.core.ratelimit",
    "etcraft_poster.core.scheduler",
    "etcraft_poster.core.engine",
    "etcraft_poster.config",
    "etcraft_poster.models",
    "etcraft_poster.templating",
]


def dump_code_recursive(co: types.CodeType, out: io.StringIO, prefix: str = ""):
    out.write(f"\n=== CODE {prefix}{co.co_name} args={co.co_varnames[:co.co_argcount]} ===\n")
    out.write(f"  names={co.co_names}\n")
    out.write(f"  varnames={co.co_varnames}\n")
    dis.dis(co, file=out, depth=0)
    for c in co.co_consts:
        if isinstance(c, types.CodeType):
            dump_code_recursive(c, out, prefix=f"{prefix}{co.co_name}.")


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python tools/dump_ui.py <path-to-ETCRAFT-FB-Poster.exe>")
    exe = Path(sys.argv[1])
    if not exe.exists():
        raise FileNotFoundError(f"Executable not found: {exe}")
    out_dir = Path("docs/old_ui")
    out_dir.mkdir(parents=True, exist_ok=True)

    car = CArchiveReader(str(exe))
    pyz_names = [n for n in car.toc if "PYZ" in n or n.endswith(".pyz")]
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pyz") as tf:
        tf.write(car.extract(pyz_names[0]))
        pyz_path = tf.name

    try:
        z = ZlibArchiveReader(pyz_path)
        for mod in TARGETS:
            if mod not in z.toc:
                print(f"Missing: {mod}")
                continue
            co = z.extract(mod)
            buf = io.StringIO()
            dump_code_recursive(co, buf)
            fname = mod.replace("etcraft_poster.", "") + ".txt"
            (out_dir / fname).write_text(buf.getvalue(), encoding="utf-8")
            print(f"Dumped {mod} -> {out_dir / fname} ({len(buf.getvalue())} chars)")
    finally:
        if os.path.exists(pyz_path):
            os.unlink(pyz_path)


if __name__ == "__main__":
    main()
