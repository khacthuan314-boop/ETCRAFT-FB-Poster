"""Trang 'Nhóm': Danh sách nhóm + Tìm nhóm + Kiểm tra quyền + Xem trước + Tham gia nhóm."""
from __future__ import annotations

import csv

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster import templating
from etcraft_poster.config import AppConfig
from etcraft_poster.models import (
    GROUP_STATUS_LABEL,
    JOIN_STATUS_LABEL,
    JOIN_STEP_LABEL,
    MEMBERSHIP_LABEL,
    PRIVACY_LABEL,
    Group,
    GroupStatus,
)

from .. import icons, theme
from ..context import AppContext
from ..widgets import Chip, StatTile, make_card, make_divider, make_label


class GroupsPage(QWidget):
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
        for i, title in enumerate(("Danh sách nhóm", "Tham gia nhóm")):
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
        self.stack.addWidget(self._build_list_tab())
        self.stack.addWidget(self._build_join_tab())
        root.addWidget(self.stack, 1)

        self._tab_group.button(0).setChecked(True)

    def _set_tab(self, idx: int):
        self.stack.setCurrentIndex(idx)
        self.refresh()

    def refresh(self):
        if self.stack.currentIndex() == 0:
            self._refresh_list()
        else:
            self._refresh_join()

    def on_join_step(self, group_id: int, step: str, detail: str):
        label = JOIN_STEP_LABEL.get(step, step)
        try:
            for k, v in JOIN_STEP_LABEL.items():
                if k.value == step:
                    label = v
                    break
        except Exception:
            pass
        self.lbl_join_live.setText(f"Nhóm #{group_id} · {label}" + (f" — {detail}" if detail else ""))
        self._refresh_join_history()

    # ================================================================
    # TAB 1: DANH SÁCH NHÓM
    # ================================================================
    def _build_list_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.g_search = QLineEdit()
        self.g_search.setPlaceholderText("Lọc theo tên hoặc URL nhóm…")
        self.g_search.textChanged.connect(self._render_table)
        top.addWidget(self.g_search, 1)

        self.g_filter = QComboBox()
        self.g_filter.addItem("Tất cả trạng thái", "all")
        self.g_filter.addItem("Được phép đăng", "allowed")
        self.g_filter.addItem("Chưa cho phép", "disallowed")
        self.g_filter.addItem("Đã là thành viên", "member")
        self.g_filter.addItem("Chưa tham gia", "not_member")
        self.g_filter.addItem("Chờ duyệt", "review")
        self.g_filter.addItem("Lỗi", "error")
        self.g_filter.currentIndexChanged.connect(self._render_table)
        top.addWidget(self.g_filter)

        b_add = QPushButton("Thêm nhóm")
        b_add.setObjectName("Primary")
        b_add.setIcon(icons.make_icon("plus", "#FFFFFF", 15))
        b_add.clicked.connect(self.open_add_dialog)
        b_find = QPushButton("Tự tìm nhóm")
        b_find.setObjectName("Cyan")
        b_find.setIcon(icons.make_icon("search", theme.CYAN, 15))
        b_find.clicked.connect(self._open_discover_dialog)
        b_csv = QPushButton("Xuất CSV")
        b_csv.setIcon(icons.make_icon("download", theme.TEXT, 14))
        b_csv.clicked.connect(self._export_csv)
        top.addWidget(b_add)
        top.addWidget(b_find)
        top.addWidget(b_csv)
        lay.addLayout(top)

        self.lbl_gcount = make_label("", "Muted")
        lay.addWidget(self.lbl_gcount)

        self.g_tbl = QTableWidget(0, 6)
        self.g_tbl.setHorizontalHeaderLabels(["Tên nhóm", "URL", "Cho phép", "Thành viên", "Trạng thái", "Đã đăng"])
        self.g_tbl.verticalHeader().setVisible(False)
        self.g_tbl.setAlternatingRowColors(True)
        self.g_tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.g_tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.g_tbl.setShowGrid(False)
        hh = self.g_tbl.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Interactive)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        self.g_tbl.setColumnWidth(0, 240)
        self.g_tbl.setColumnWidth(2, 92)
        self.g_tbl.setColumnWidth(3, 130)
        self.g_tbl.setColumnWidth(4, 110)
        self.g_tbl.setColumnWidth(5, 76)
        self.g_tbl.cellDoubleClicked.connect(lambda _r, _c: self._preview_selected())
        lay.addWidget(self.g_tbl, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        for text, name, fn in (
            ("Cho phép đăng", "Success", lambda: self._set_flag("open_to_posts", True)),
            ("Tắt cho phép", "", lambda: self._set_flag("open_to_posts", False)),
            ("Bật nhóm", "", lambda: self._set_flag("enabled", True)),
            ("Tắt nhóm", "", lambda: self._set_flag("enabled", False)),
            ("Kiểm tra quyền", "Cyan", self._probe_selected),
            ("Xem trước bài", "", self._preview_selected),
        ):
            b = QPushButton(text)
            if name:
                b.setObjectName(name)
            b.clicked.connect(fn)
            actions.addWidget(b)
        actions.addStretch()
        b_del = QPushButton("Xóa đã chọn")
        b_del.setObjectName("Danger")
        b_del.setIcon(icons.make_icon("trash", "#FDA4AF", 14))
        b_del.clicked.connect(self._delete_selected)
        actions.addWidget(b_del)
        lay.addLayout(actions)

        self._groups: list[Group] = []
        return w

    def _refresh_list(self):
        self._groups = self.ctx.db.list_groups()
        self._render_table()

    def _render_table(self):
        q = self.g_search.text().strip().lower()
        flt = self.g_filter.currentData()
        rows = []
        for g in self._groups:
            if q and q not in g.name.lower() and q not in g.url.lower():
                continue
            if flt == "allowed" and not g.open_to_posts:
                continue
            if flt == "disallowed" and g.open_to_posts:
                continue
            if flt == "member" and g.membership != "member":
                continue
            if flt == "not_member" and g.membership != "not_member":
                continue
            if flt == "review" and g.status != GroupStatus.REVIEW.value:
                continue
            if flt == "error" and g.status != GroupStatus.ERROR.value:
                continue
            rows.append(g)

        allowed = sum(1 for g in self._groups if g.open_to_posts)
        enabled = sum(1 for g in self._groups if g.enabled)
        self.lbl_gcount.setText(
            f"Hiển thị {len(rows)} / {len(self._groups)} nhóm · {allowed} được phép đăng · {enabled} đang bật"
        )

        self.g_tbl.setRowCount(len(rows))
        for i, g in enumerate(rows):
            name = QTableWidgetItem(g.name or g.gid or "(chưa có tên)")
            name.setData(Qt.UserRole, g.id)
            if not g.enabled:
                name.setForeground(QColor(theme.MUTED))
            self.g_tbl.setItem(i, 0, name)
            self.g_tbl.setItem(i, 1, QTableWidgetItem(g.url))

            allow = QTableWidgetItem("Có" if g.open_to_posts else "Chưa")
            allow.setTextAlignment(Qt.AlignCenter)
            allow.setForeground(QColor(theme.OK if g.open_to_posts else theme.MUTED))
            self.g_tbl.setItem(i, 2, allow)

            mem = QTableWidgetItem(MEMBERSHIP_LABEL.get(g.membership, g.membership))
            mem.setTextAlignment(Qt.AlignCenter)
            mcol = theme.OK if g.membership == "member" else (theme.WARN if g.membership == "requested" else theme.MUTED)
            mem.setForeground(QColor(mcol))
            self.g_tbl.setItem(i, 3, mem)

            st_lbl = g.status
            for k, v in GROUP_STATUS_LABEL.items():
                if k.value == g.status:
                    st_lbl = v
                    break
            st = QTableWidgetItem(st_lbl)
            st.setTextAlignment(Qt.AlignCenter)
            scol = {
                "posted": theme.CYAN,
                "review": theme.WARN,
                "error": theme.DANGER,
            }.get(g.status, theme.MUTED)
            st.setForeground(QColor(scol))
            self.g_tbl.setItem(i, 4, st)

            cnt = QTableWidgetItem(str(g.post_count))
            cnt.setTextAlignment(Qt.AlignCenter)
            self.g_tbl.setItem(i, 5, cnt)

    def _selected_ids(self) -> list[int]:
        rows = {idx.row() for idx in self.g_tbl.selectionModel().selectedRows()}
        out = []
        for r in sorted(rows):
            it = self.g_tbl.item(r, 0)
            if it:
                out.append(int(it.data(Qt.UserRole)))
        return out

    def _set_flag(self, field: str, value: bool):
        ids = self._selected_ids()
        if not ids:
            self.ctx.notify("Chưa chọn nhóm nào.", "warn")
            return
        self.ctx.db.set_groups_flag(ids, field, value)
        self._refresh_list()
        self.ctx.notify(f"Đã cập nhật {len(ids)} nhóm.", "success")

    def _probe_selected(self):
        ids = self._selected_ids()
        if not ids:
            self.ctx.notify("Chọn ít nhất một nhóm để kiểm tra.", "warn")
            return
        self.ctx.engine.probe_groups(ids)
        self.ctx.notify(f"Đang kiểm tra {len(ids)} nhóm…", "info")

    def _preview_selected(self):
        ids = self._selected_ids()
        if not ids:
            return
        g = self.ctx.db.get_group(ids[0])
        tpls = self.ctx.db.list_templates(only_active=True)
        if not g or not tpls:
            self.ctx.notify("Cần chọn nhóm và có ít nhất 1 mẫu đang bật.", "warn")
            return
        txt = templating.prepare(self.ctx.cfg, tpls[0], g)
        QMessageBox.information(self, f"Xem trước — {g.name or g.gid}", txt)

    def _delete_selected(self):
        ids = self._selected_ids()
        if not ids:
            return
        if QMessageBox.question(self, "Xóa nhóm", f"Xóa {len(ids)} nhóm khỏi danh sách?") != QMessageBox.Yes:
            return
        for gid in ids:
            self.ctx.db.delete_group(gid)
        self._refresh_list()
        self.ctx.notify(f"Đã xóa {len(ids)} nhóm.", "info")

    def open_add_dialog(self):
        d = QDialog(self)
        d.setWindowTitle("Thêm nhóm Facebook")
        d.setMinimumWidth(520)
        lay = QVBoxLayout(d)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        lay.addWidget(make_label("Dán danh sách URL nhóm (mỗi dòng một link):", "Soft"))
        ed = QPlainTextEdit()
        ed.setPlaceholderText("https://www.facebook.com/groups/...\nhttps://www.facebook.com/groups/...")
        lay.addWidget(ed, 1)
        note = QLineEdit()
        note.setPlaceholderText("Ghi chú chung (tùy chọn)")
        lay.addWidget(note)
        row = QHBoxLayout()
        row.addStretch()
        b_ok = QPushButton("Thêm vào danh sách")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(d.accept)
        row.addWidget(b_ok)
        lay.addLayout(row)
        if not d.exec():
            return
        added = 0
        for line in ed.toPlainText().splitlines():
            u = line.strip()
            if u.startswith("http"):
                _g, created = self.ctx.db.add_group(u, note=note.text().strip())
                if created:
                    added += 1
        self._refresh_list()
        self.ctx.notify(f"Đã thêm {added} nhóm mới (mặc định chưa cho phép đăng).", "success")

    def _open_discover_dialog(self):
        d = QDialog(self)
        d.setWindowTitle("Tự tìm nhóm Facebook")
        d.setMinimumWidth(480)
        lay = QVBoxLayout(d)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        saved = self.ctx.db.get_state("discover_queries", ["Minecraft Việt Nam", "Minecraft Sinh Tồn"])
        lay.addWidget(make_label("Từ khoá tìm kiếm (mỗi dòng một từ khoá):", "Soft"))
        ed = QPlainTextEdit("\n".join(saved if isinstance(saved, list) else []))
        lay.addWidget(ed)
        sp = QSpinBox()
        sp.setRange(5, 60)
        sp.setValue(20)
        sp.setSuffix(" nhóm / từ khoá")
        lay.addWidget(sp)
        row = QHBoxLayout()
        row.addStretch()
        b_ok = QPushButton("Bắt đầu tìm")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(d.accept)
        row.addWidget(b_ok)
        lay.addLayout(row)
        if not d.exec():
            return
        qs = [q.strip() for q in ed.toPlainText().splitlines() if q.strip()]
        if not qs:
            return
        self.ctx.engine.discover_groups(qs, per_query=sp.value())
        self.ctx.notify(f"Đang tìm nhóm cho {len(qs)} từ khoá…", "info")

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Xuất CSV", "nhom-facebook.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["id", "name", "url", "open_to_posts", "enabled", "membership", "privacy", "status", "post_count"])
            for g in self.ctx.db.list_groups():
                w.writerow([g.id, g.name, g.url, g.open_to_posts, g.enabled, g.membership, g.privacy, g.status, g.post_count])
        self.ctx.notify(f"Đã xuất CSV: {path}", "success")

    # ================================================================
    # TAB 2: THAM GIA NHÓM
    # ================================================================
    def _build_join_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(12)

        kpis = QGridLayout()
        kpis.setSpacing(10)
        self.j_req = StatTile("Đã gửi hôm nay", theme.CYAN)
        self.j_mem = StatTile("Đã vào", theme.OK)
        self.j_skip = StatTile("Bỏ qua", theme.WARN)
        self.j_fail = StatTile("Lỗi", theme.DANGER)
        kpis.addWidget(self.j_req, 0, 0)
        kpis.addWidget(self.j_mem, 0, 1)
        kpis.addWidget(self.j_skip, 0, 2)
        kpis.addWidget(self.j_fail, 0, 3)
        lay.addLayout(kpis)

        mid = QHBoxLayout()
        mid.setSpacing(14)

        cfg_card = make_card()
        cfg_card.setFixedWidth(380)
        cf = QFormLayout(cfg_card)
        cf.setContentsMargins(16, 14, 16, 14)
        cf.setSpacing(9)
        self.j_per_sess = QSpinBox(); self.j_per_sess.setRange(1, 30)
        self.j_daily = QSpinBox(); self.j_daily.setRange(1, 50)
        self.j_gap = QSpinBox(); self.j_gap.setRange(10, 600); self.j_gap.setSuffix("s")
        self.j_qmode = QComboBox()
        self.j_qmode.addItem("Dừng để tự trả lời", AppConfig.JOIN_QUESTIONS_MANUAL)
        self.j_qmode.addItem("Bỏ qua nhóm có câu hỏi", AppConfig.JOIN_QUESTIONS_SKIP)
        self.j_qmode.addItem("Dùng câu trả lời đã duyệt", AppConfig.JOIN_QUESTIONS_APPROVED)
        self.j_private = QCheckBox("Chỉ gửi cho nhóm Riêng tư")
        self.j_confirm = QCheckBox("Hỏi xác nhận trước khi gửi")
        self.j_skip_req = QCheckBox("Bỏ qua nhóm đã gửi trước đó")
        self.j_skip_mem = QCheckBox("Bỏ qua nhóm đã là thành viên")
        cf.addRow("Nhóm / phiên", self.j_per_sess)
        cf.addRow("Trần / ngày", self.j_daily)
        cf.addRow("Nghỉ giữa 2 nhóm", self.j_gap)
        cf.addRow("Câu hỏi xét duyệt", self.j_qmode)
        cf.addRow(self.j_private)
        cf.addRow(self.j_confirm)
        cf.addRow(self.j_skip_req)
        cf.addRow(self.j_skip_mem)

        btn_row = QHBoxLayout()
        b_save = QPushButton("Lưu cấu hình")
        b_save.clicked.connect(self._save_join_cfg)
        b_start = QPushButton("Gửi yêu cầu")
        b_start.setObjectName("Primary")
        b_start.clicked.connect(lambda: self._start_join(False))
        b_sim = QPushButton("Xem thử")
        b_sim.clicked.connect(lambda: self._start_join(True))
        btn_row.addWidget(b_save)
        btn_row.addWidget(b_sim)
        btn_row.addWidget(b_start)
        cf.addRow(btn_row)
        mid.addWidget(cfg_card)

        right_card = make_card()
        rl = QVBoxLayout(right_card)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(8)
        rh = QHBoxLayout()
        rh.addWidget(make_label("LỊCH SỬ THAM GIA", "SectionTitle"))
        rh.addStretch()
        self.lbl_join_live = make_label("Chưa chạy", "Muted")
        rh.addWidget(self.lbl_join_live)
        rl.addLayout(rh)

        self.j_tbl = QTableWidget(0, 4)
        self.j_tbl.setHorizontalHeaderLabels(["Thời gian", "Nhóm", "Trạng thái", "Chi tiết"])
        self.j_tbl.verticalHeader().setVisible(False)
        self.j_tbl.setAlternatingRowColors(True)
        self.j_tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.j_tbl.setShowGrid(False)
        self.j_tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.j_tbl.setColumnWidth(0, 120)
        self.j_tbl.setColumnWidth(1, 200)
        self.j_tbl.setColumnWidth(2, 120)
        rl.addWidget(self.j_tbl, 1)
        mid.addWidget(right_card, 1)
        lay.addLayout(mid, 1)
        return w

    def _refresh_join(self):
        c = self.ctx.cfg
        self.j_per_sess.setValue(int(c.join_groups_per_session))
        self.j_daily.setValue(int(c.join_daily_limit))
        self.j_gap.setValue(int(c.join_group_gap_s))
        idx = self.j_qmode.findData(c.join_questions_mode)
        self.j_qmode.setCurrentIndex(max(0, idx))
        self.j_private.setChecked(bool(c.join_private_only))
        self.j_confirm.setChecked(bool(c.join_confirm_required))
        self.j_skip_req.setChecked(bool(c.join_skip_requested))
        self.j_skip_mem.setChecked(bool(c.join_skip_members))
        st = self.ctx.db.join_stats()
        self.j_req.set_value(str(st.get("requested", 0)), f"Tổng {st.get('lifetime_requested', 0)}")
        self.j_mem.set_value(str(st.get("member", 0)), f"Tổng {st.get('lifetime_member', 0)}")
        self.j_skip.set_value(str(st.get("skipped", 0)), "")
        self.j_fail.set_value(str(st.get("failed", 0)), "")
        self._refresh_join_history()

    def _refresh_join_history(self):
        rows = self.ctx.db.list_join_history(limit=80)
        self.j_tbl.setRowCount(len(rows))
        for i, e in enumerate(rows):
            self.j_tbl.setItem(i, 0, QTableWidgetItem(str(e.ts)[:16].replace("T", " ")))
            self.j_tbl.setItem(i, 1, QTableWidgetItem(e.group_name or e.url))
            lbl = e.status
            for k, v in JOIN_STATUS_LABEL.items():
                if k.value == e.status:
                    lbl = v
                    break
            it = QTableWidgetItem(lbl)
            it.setForeground(QColor(theme.OK if e.status in ("requested", "member") else (theme.DANGER if e.status == "failed" else theme.WARN)))
            self.j_tbl.setItem(i, 2, it)
            self.j_tbl.setItem(i, 3, QTableWidgetItem(e.detail))

    def _save_join_cfg(self):
        c = self.ctx.cfg
        c.join_groups_per_session = self.j_per_sess.value()
        c.join_daily_limit = self.j_daily.value()
        c.join_group_gap_s = self.j_gap.value()
        c.join_questions_mode = str(self.j_qmode.currentData())
        c.join_private_only = self.j_private.isChecked()
        c.join_confirm_required = self.j_confirm.isChecked()
        c.join_skip_requested = self.j_skip_req.isChecked()
        c.join_skip_members = self.j_skip_mem.isChecked()
        self.ctx.on_config_changed()

    def _start_join(self, simulate: bool):
        self._save_join_cfg()
        reason = self.ctx.engine.join_block_reason()
        if reason and not simulate:
            self.ctx.notify(f"Chưa chạy được: {reason}", "warn")
            return
        self.ctx.engine.start_join_requests(None, simulate=simulate)
        self.ctx.notify("Đang chạy thử tham gia nhóm…" if simulate else "Đang gửi yêu cầu tham gia nhóm…", "info")
