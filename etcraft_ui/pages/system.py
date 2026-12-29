"""Trang 'Hệ thống': Tài khoản (card style), Cài đặt trình duyệt & selector, Nhật ký."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster.config import data_root, find_ready_browser

from .. import icons, theme
from ..context import AppContext
from ..widgets import Chip, make_card, make_divider, make_label


class SystemPage(QWidget):
    def __init__(self, ctx: AppContext):
        super().__init__()
        self.ctx = ctx

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 20)
        root.setSpacing(12)

        bar = QHBoxLayout()
        bar.setSpacing(4)
        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)
        for i, title in enumerate(("Tài khoản", "Cài đặt", "Nhật ký")):
            b = QPushButton(title)
            b.setObjectName("SubTab")
            b.setCheckable(True)
            b.clicked.connect(lambda _, idx=i: self._set_tab(idx))
            self._tab_group.addButton(b, i)
            bar.addWidget(b)
        bar.addStretch()
        root.addLayout(bar)
        root.addWidget(make_divider())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_accounts_tab())
        self.stack.addWidget(self._build_settings_tab())
        self.stack.addWidget(self._build_logs_tab())
        root.addWidget(self.stack, 1)

        self._tab_group.button(0).setChecked(True)

    def _set_tab(self, idx: int):
        self.stack.setCurrentIndex(idx)
        self.refresh()

    def goto_tab(self, idx: int):
        self._tab_group.button(idx).setChecked(True)
        self._set_tab(idx)

    def refresh(self):
        i = self.stack.currentIndex()
        if i == 0:
            self._refresh_accounts()
        elif i == 1:
            self._refresh_settings()
        else:
            self._refresh_logs()

    # ================================================================
    # TAB 1: TÀI KHOẢN (CARD STYLE)
    # ================================================================
    def _build_accounts_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(12)

        top = QHBoxLayout()
        self.ed_acc = QLineEdit()
        self.ed_acc.setPlaceholderText("Tên gợi nhớ cho tài khoản mới (VD: Nick chính, Nick phụ)…")
        b_add = QPushButton("Thêm tài khoản")
        b_add.setObjectName("Primary")
        b_add.setIcon(icons.make_icon("plus", "#FFFFFF", 15))
        b_add.clicked.connect(self._add_account)
        top.addWidget(self.ed_acc, 1)
        top.addWidget(b_add)
        lay.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._acc_host = QWidget()
        self._acc_lay = QVBoxLayout(self._acc_host)
        self._acc_lay.setContentsMargins(0, 0, 4, 0)
        self._acc_lay.setSpacing(10)
        self._acc_lay.addStretch()
        scroll.setWidget(self._acc_host)
        lay.addWidget(scroll, 1)

        note = make_label(
            "Mỗi tài khoản dùng một hồ sơ trình duyệt riêng biệt. Đăng nhập một lần, các lần sau tự nhớ.",
            "Muted",
        )
        lay.addWidget(note)
        return w

    def _refresh_accounts(self):
        while self._acc_lay.count() > 1:
            it = self._acc_lay.takeAt(0)
            if it and it.widget():
                it.widget().deleteLater()

        accs = self.ctx.db.list_accounts()
        cap_txt = self.ctx.cfg.daily_cap_text()
        if not accs:
            empty = make_card(soft=True)
            el = QVBoxLayout(empty)
            el.setContentsMargins(24, 28, 24, 28)
            el.addWidget(make_label("Chưa có tài khoản nào. Thêm một tài khoản ở trên để bắt đầu.", "Soft"), 0, Qt.AlignCenter)
            self._acc_lay.insertWidget(0, empty)
            return

        for a in accs:
            usage = self.ctx.db.usage_for_day(account_id=a.id)
            card = make_card()
            card.setStyleSheet(
                f"QFrame#Card {{ background:{theme.CARD}; "
                f"border:1px solid {'rgba(34,211,238,0.55)' if a.active else theme.BORDER}; "
                f"border-radius:14px; }}"
            )
            hl = QHBoxLayout(card)
            hl.setContentsMargins(18, 14, 18, 14)
            hl.setSpacing(10)

            info = QVBoxLayout()
            info.setSpacing(3)
            info.addWidget(make_label(a.label, "CardTitle"))
            seen = str(a.last_seen_at)[:16].replace("T", " ") if a.last_seen_at else "chưa kiểm tra"
            info.addWidget(
                make_label(f"Hôm nay {usage.get('sent', 0)} bài  ·  {cap_txt}  ·  Kiểm tra: {seen}", "Muted")
            )
            hl.addLayout(info, 1)

            hl.addWidget(Chip("Đang dùng" if a.active else "Chưa dùng", "ok" if a.active else "muted"))
            if a.logged_in:
                login_txt = f"Đã đăng nhập: {a.fb_name}" if a.fb_name else "Đã đăng nhập"
                hl.addWidget(Chip(login_txt, "ok"))
            else:
                hl.addWidget(Chip("Chưa đăng nhập", "danger"))

            if not a.active:
                bs = QPushButton("Chuyển sang")
                bs.setObjectName("Success")
                bs.clicked.connect(lambda _, aid=a.id: self._use_account(aid))
                hl.addWidget(bs)
            else:
                bl = QPushButton("Kiểm tra / Đăng nhập")
                bl.setObjectName("Cyan")
                bl.clicked.connect(self._open_login)
                hl.addWidget(bl)

            br = QPushButton("Đổi tên")
            br.clicked.connect(lambda _, aid=a.id, cur=a.label: self._rename_account(aid, cur))
            bf = QPushButton("Thư mục")
            bf.clicked.connect(lambda _, p=a.profile_dir: self._open_profile_dir(p))
            bd = QPushButton("Xóa")
            bd.setObjectName("Danger")
            bd.clicked.connect(lambda _, aid=a.id, lbl=a.label: self._delete_account(aid, lbl))
            for b in (br, bf, bd):
                hl.addWidget(b)

            self._acc_lay.insertWidget(self._acc_lay.count() - 1, card)

    def _add_account(self):
        label = self.ed_acc.text().strip()
        if not label:
            label = f"Nick {len(self.ctx.db.list_accounts()) + 1}"
        acc, created = self.ctx.db.add_account(label)
        if not created:
            self.ctx.notify("Tên tài khoản đã tồn tại.", "warn")
            return
        self.ed_acc.clear()
        self.ctx.notify(f"Đã thêm tài khoản '{acc.label}'.", "success")
        self._refresh_accounts()

    def _use_account(self, aid: int):
        self.ctx.engine.use_account(aid)
        self.ctx.notify("Đang chuyển tài khoản…", "info")
        self._refresh_accounts()

    def _open_login(self):
        self.ctx.engine.open_login_window()
        self.ctx.notify("Đang mở cửa sổ trình duyệt để đăng nhập / kiểm tra…", "info")

    def _rename_account(self, aid: int, cur: str):
        new, ok = QInputDialog.getText(self, "Đổi tên tài khoản", "Tên mới:", text=cur)
        if not ok or not new.strip():
            return
        try:
            self.ctx.db.rename_account(aid, new.strip())
            self._refresh_accounts()
            self.ctx.notify("Đã đổi tên.", "success")
        except Exception as e:
            self.ctx.notify(str(e), "error")

    def _open_profile_dir(self, path: str):
        if path and Path(path).exists():
            os.startfile(path)
        else:
            self.ctx.notify("Thư mục hồ sơ chưa được tạo.", "warn")

    def _delete_account(self, aid: int, lbl: str):
        if QMessageBox.question(self, "Xóa tài khoản", f"Xóa tài khoản '{lbl}' khỏi danh sách?") != QMessageBox.Yes:
            return
        self.ctx.db.delete_account(aid)
        self._refresh_accounts()
        self.ctx.notify(f"Đã xóa '{lbl}'.", "info")

    # ================================================================
    # TAB 2: CÀI ĐẶT
    # ================================================================
    def _build_settings_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 4, 0)
        lay.setSpacing(14)

        c1 = make_card()
        f1 = QFormLayout(c1)
        f1.setContentsMargins(20, 18, 20, 18)
        f1.setSpacing(11)
        f1.addRow(make_label("TRÌNH DUYỆT & PHIÊN ĐĂNG NHẬP", "SectionTitle"))

        br_row = QHBoxLayout()
        self.ed_browser = QLineEdit()
        b_auto = QPushButton("Tự tìm")
        b_auto.clicked.connect(lambda: self.ed_browser.setText(find_ready_browser() or ""))
        b_pick = QPushButton("Duyệt…")
        b_pick.clicked.connect(self._browse_browser)
        br_row.addWidget(self.ed_browser, 1)
        br_row.addWidget(b_auto)
        br_row.addWidget(b_pick)
        f1.addRow("File chạy trình duyệt", br_row)

        self.cmb_pmode = QComboBox()
        self.cmb_pmode.addItem("Hồ sơ riêng của tool (khuyến nghị)", "app")
        self.cmb_pmode.addItem("Hồ sơ Cốc Cốc cá nhân (phải đóng hết Cốc Cốc)", "system")
        f1.addRow("Nguồn phiên đăng nhập", self.cmb_pmode)

        self.ed_sysprof = QLineEdit()
        f1.addRow("Thư mục profile Cốc Cốc", self.ed_sysprof)
        lay.addWidget(c1)

        c2 = make_card()
        f2 = QFormLayout(c2)
        f2.setContentsMargins(20, 18, 20, 18)
        f2.setSpacing(11)
        f2.addRow(make_label("ĐĂNG BÀI & XÁC NHẬN", "SectionTitle"))
        self.ck_confirm = QCheckBox("Yêu cầu xác nhận tay trước mỗi bài đăng")
        f2.addRow(self.ck_confirm)
        self.sp_timeout = QSpinBox()
        self.sp_timeout.setRange(0, 600)
        self.sp_timeout.setSpecialValueText("Chờ vô hạn")
        self.sp_timeout.setSuffix(" giây")
        f2.addRow("Thời gian chờ xác nhận", self.sp_timeout)
        self.ck_img = QCheckBox("Đính kèm ảnh khi đăng")
        f2.addRow(self.ck_img)
        self.cmb_nl = QComboBox()
        self.cmb_nl.addItems(["Shift+Enter", "Enter"])
        f2.addRow("Phím xuống dòng", self.cmb_nl)
        lay.addWidget(c2)

        c3 = make_card()
        f3 = QFormLayout(c3)
        f3.setContentsMargins(20, 18, 20, 18)
        f3.setSpacing(10)
        f3.addRow(make_label("SELECTOR GHI ĐÈ (NÂNG CAO · JSON)", "SectionTitle"))
        self.ed_sel = QPlainTextEdit()
        self.ed_sel.setPlaceholderText("{}")
        self.ed_sel.setMaximumHeight(110)
        f3.addRow(self.ed_sel)
        lay.addWidget(c3)

        b_save = QPushButton("Lưu cài đặt")
        b_save.setObjectName("Primary")
        b_save.setIcon(icons.make_icon("check", "#FFFFFF", 16))
        b_save.clicked.connect(self._save_settings)
        lay.addWidget(b_save, 0, Qt.AlignLeft)
        lay.addStretch()

        scroll.setWidget(w)
        return scroll

    def _browse_browser(self):
        f, _ = QFileDialog.getOpenFileName(self, "Chọn trình duyệt", "", "Chương trình (*.exe)")
        if f:
            self.ed_browser.setText(f)

    def _refresh_settings(self):
        c = self.ctx.cfg
        self.ed_browser.setText(c.browser_executable)
        idx = self.cmb_pmode.findData(c.profile_mode)
        self.cmb_pmode.setCurrentIndex(max(0, idx))
        self.ed_sysprof.setText(c.system_profile_dir)
        self.ck_confirm.setChecked(bool(c.confirm_required))
        self.sp_timeout.setValue(int(c.confirm_timeout_s))
        self.ck_img.setChecked(bool(c.upload_image))
        ni = self.cmb_nl.findText(c.newline_key)
        self.cmb_nl.setCurrentIndex(max(0, ni))
        self.ed_sel.setPlainText(json.dumps(c.selector_overrides or {}, ensure_ascii=False, indent=2))

    def _save_settings(self):
        c = self.ctx.cfg
        raw = self.ed_sel.toPlainText().strip()
        if raw:
            try:
                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    raise ValueError("Phải là JSON object {}")
                c.selector_overrides = parsed
            except Exception as e:
                self.ctx.notify(f"Selector JSON không hợp lệ: {e}", "error")
                return
        else:
            c.selector_overrides = {}
        c.browser_executable = self.ed_browser.text().strip()
        c.profile_mode = str(self.cmb_pmode.currentData())
        c.system_profile_dir = self.ed_sysprof.text().strip()
        c.confirm_required = self.ck_confirm.isChecked()
        c.confirm_timeout_s = self.sp_timeout.value()
        c.upload_image = self.ck_img.isChecked()
        c.newline_key = self.cmb_nl.currentText()
        self.ctx.on_config_changed()

    # ================================================================
    # TAB 3: NHẬT KÝ
    # ================================================================
    def _build_logs_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(10)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.l_search = QLineEdit()
        self.l_search.setPlaceholderText("Tìm trong nhật ký…")
        self.l_search.textChanged.connect(self._refresh_logs)
        self.l_level = QComboBox()
        for label, val in (("Mọi mức", ""), ("Thông tin", "info"), ("Thành công", "success"), ("Cảnh báo", "warn"), ("Lỗi", "error")):
            self.l_level.addItem(label, val)
        self.l_level.currentIndexChanged.connect(self._refresh_logs)
        b_ref = QPushButton("Làm mới")
        b_ref.clicked.connect(self._refresh_logs)
        b_exp = QPushButton("Xuất CSV")
        b_exp.clicked.connect(self._export_logs)
        b_dir = QPushButton("Mở thư mục log")
        b_dir.clicked.connect(lambda: os.startfile(str(data_root() / "logs")))
        b_clr = QPushButton("Xóa nhật ký")
        b_clr.setObjectName("Danger")
        b_clr.clicked.connect(self._clear_logs)
        bar.addWidget(self.l_search, 1)
        for x in (self.l_level, b_ref, b_exp, b_dir, b_clr):
            bar.addWidget(x)
        lay.addLayout(bar)

        self.l_tbl = QTableWidget(0, 4)
        self.l_tbl.setHorizontalHeaderLabels(["Thời gian", "Mức", "Nguồn", "Nội dung"])
        self.l_tbl.verticalHeader().setVisible(False)
        self.l_tbl.setAlternatingRowColors(True)
        self.l_tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.l_tbl.setShowGrid(False)
        self.l_tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.l_tbl.setColumnWidth(0, 145)
        self.l_tbl.setColumnWidth(1, 80)
        self.l_tbl.setColumnWidth(2, 100)
        lay.addWidget(self.l_tbl, 1)
        return w

    def _refresh_logs(self):
        lvl = str(self.l_level.currentData()) or None
        rows = self.ctx.db.list_logs(limit=400, level=lvl, text=self.l_search.text().strip())
        self.l_tbl.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.l_tbl.setItem(i, 0, QTableWidgetItem(str(r.ts)[:19].replace("T", " ")))
            it_lvl = QTableWidgetItem(r.level)
            col = {"success": theme.OK, "warn": theme.WARN, "error": theme.DANGER}.get(r.level.lower(), theme.TEXT_SOFT)
            it_lvl.setForeground(QColor(col))
            self.l_tbl.setItem(i, 1, it_lvl)
            self.l_tbl.setItem(i, 2, QTableWidgetItem(r.source))
            self.l_tbl.setItem(i, 3, QTableWidgetItem(r.message))

    def _export_logs(self):
        path, _ = QFileDialog.getSaveFileName(self, "Xuất nhật ký", "nhat-ky.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["ts", "level", "source", "message", "detail"])
            for r in self.ctx.db.list_logs(limit=5000):
                w.writerow([r.ts, r.level, r.source, r.message, r.detail])
        self.ctx.notify(f"Đã xuất nhật ký: {path}", "success")

    def _clear_logs(self):
        if QMessageBox.question(self, "Xóa nhật ký", "Toàn bộ nhật ký trong SQLite sẽ bị xóa. Tiếp tục?") != QMessageBox.Yes:
            return
        self.ctx.db.clear_logs()
        self._refresh_logs()
        self.ctx.notify("Đã xóa nhật ký.", "info")
