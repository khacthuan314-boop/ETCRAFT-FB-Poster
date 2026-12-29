"""Entrypoint for ETCRAFT FB Poster (new Trạm điều khiển UI + PRO core)."""
from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path


def _bootstrap_paths() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    vendor = base / "vendor"
    if vendor.exists() and str(vendor) not in sys.path:
        sys.path.insert(0, str(vendor))
    return base


def _install_excepthook(data_dir: Path):
    from PySide6.QtWidgets import QMessageBox

    def hook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        report = "".join(traceback.format_exception(exc_type, exc, tb))
        log_dir = data_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "crash.log"
        try:
            log_file.write_text(report, encoding="utf-8")
        except Exception:
            pass
        QMessageBox.critical(None, "Lỗi không mong muốn", f"{exc}\n\nChi tiết: {log_file}")

    sys.excepthook = hook


def main() -> int:
    base = _bootstrap_paths()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from etcraft_poster.config import AppConfig, data_root
    from etcraft_poster.db import Database
    from etcraft_ui.main_window import MainWindow
    from etcraft_ui.theme import QSS

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("ETCRAFT FB Poster")

    ico = base / "assets" / "etcraft.ico"
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))

    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(QSS)

    # Support safe isolated testing via ETCRAFT_TEST_DATA_DIR
    test_dir = os.environ.get("ETCRAFT_TEST_DATA_DIR", "").strip()
    if test_dir:
        import etcraft_poster.config as cfg_mod
        import etcraft_poster.core.engine as eng_mod
        td = Path(test_dir)
        td.mkdir(parents=True, exist_ok=True)
        (td / "logs").mkdir(exist_ok=True)
        (td / "images").mkdir(exist_ok=True)
        cfg_mod.data_root = lambda: td
        if hasattr(eng_mod, "data_root"):
            eng_mod.data_root = lambda: td
        active_root = td
        # Redirect APPDATA too so nested helpers pick up isolated dir
        os.environ["APPDATA"] = str(td.parent)
    else:
        active_root = data_root()

    _install_excepthook(active_root)

    cfg = AppConfig.load()
    if test_dir:
        cfg.schedule_enabled = False
    db = Database(active_root / "etcraft.db")

    window = MainWindow(cfg, db)
    window.show()

    if not test_dir and not cfg.resolved_browser_executable():
        QMessageBox.warning(
            window,
            "Chưa tìm thấy trình duyệt",
            "Máy này không có Cốc Cốc, Chrome hay Edge mà tool có thể điều khiển. "
            "Mở Hệ thống → Cài đặt và trỏ tới file chạy trình duyệt (browser.exe / chrome.exe / msedge.exe).",
        )

    exit_code = app.exec()
    db.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
