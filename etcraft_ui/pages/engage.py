"""Trang 'Tương tác': cấu hình, xem trước, chạy phiên, và lịch sử bình luận/cảm xúc."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster.models import EMOTION_LABEL, ENGAGE_STATUS_LABEL, ENGAGE_STEP_LABEL

from .. import icons, theme
from ..context import AppContext
from ..widgets import Chip, StatTile, make_card, make_label


class EngagePage(QWidget):
    def __init__(self, ctx: AppContext):
        super().__init__()
        self.ctx = ctx

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        kpis = QGridLayout()
        kpis.setSpacing(12)
        self.k_cmt = StatTile("Bình luận hôm nay", theme.CYAN)
        self.k_react = StatTile("Cảm xúc", theme.OK)
        self.k_unv = StatTile("Chưa xác nhận", theme.WARN)
        self.k_err = StatTile("Lỗi", theme.DANGER)
        kpis.addWidget(self.k_cmt, 0, 0)
        kpis.addWidget(self.k_react, 0, 1)
        kpis.addWidget(self.k_unv, 0, 2)
        kpis.addWidget(self.k_err, 0, 3)
        root.addLayout(kpis)

        mid = QHBoxLayout()
        mid.setSpacing(14)

        # Left config card
        cfg_card = make_card()
        cfg_card.setFixedWidth(360)
        cf = QFormLayout(cfg_card)
        cf.setContentsMargins(18, 16, 18, 16)
        cf.setSpacing(10)

        self.sp_posts = QSpinBox(); self.sp_posts.setRange(1, 20)
        self.sp_groups = QSpinBox(); self.sp_groups.setRange(1, 30)
        self.sp_daily = QSpinBox(); self.sp_daily.setRange(1, 100)
        self.sp_cgap = QSpinBox(); self.sp_cgap.setRange(15, 600); self.sp_cgap.setSuffix("s")
        self.sp_ggap = QSpinBox(); self.sp_ggap.setRange(10, 600); self.sp_ggap.setSuffix("s")
        self.sp_maxerr = QSpinBox(); self.sp_maxerr.setRange(1, 10)
        self.cmb_emo = QComboBox()
        for k, v in EMOTION_LABEL.items():
            self.cmb_emo.addItem(v, k)
        self.ck_react = QCheckBox("Thả cảm xúc sau khi bình luận")
        self.ck_rpost = QCheckBox("Chọn ngẫu nhiên bài viết")
        self.ck_rtpl = QCheckBox("Chọn ngẫu nhiên mẫu bình luận")

        cf.addRow("Bài / nhóm", self.sp_posts)
        cf.addRow("Nhóm / phiên", self.sp_groups)
        cf.addRow("Trần / ngày", self.sp_daily)
        cf.addRow("Nghỉ giữa 2 bình luận", self.sp_cgap)
        cf.addRow("Nghỉ giữa 2 nhóm", self.sp_ggap)
        cf.addRow("Dừng sau N lỗi", self.sp_maxerr)
        cf.addRow("Cảm xúc", self.cmb_emo)
        cf.addRow(self.ck_react)
        cf.addRow(self.ck_rpost)
        cf.addRow(self.ck_rtpl)

        b_save = QPushButton("Lưu cấu hình")
        b_save.clicked.connect(self._save)
        b_prev = QPushButton("Xem trước mẫu")
        b_prev.clicked.connect(self._preview)
        r1 = QHBoxLayout()
        r1.addWidget(b_save)
        r1.addWidget(b_prev)
        cf.addRow(r1)

        r2 = QHBoxLayout()
        b_sim = QPushButton("Chạy thử")
        b_sim.setObjectName("Cyan")
        b_sim.clicked.connect(lambda: self._start(True))
        b_run = QPushButton("Bắt đầu tương tác")
        b_run.setObjectName("Primary")
        b_run.setIcon(icons.make_icon("play", "#FFFFFF", 14))
        b_run.clicked.connect(lambda: self._start(False))
        r2.addWidget(b_sim)
        r2.addWidget(b_run, 1)
        cf.addRow(r2)
        mid.addWidget(cfg_card)

        # Right preview + history
        right = QVBoxLayout()
        right.setSpacing(12)

        live_card = make_card(soft=True)
        ll = QHBoxLayout(live_card)
        ll.setContentsMargins(14, 10, 14, 10)
        ll.addWidget(Chip("Trực tiếp", "cyan"))
        self.lbl_live = make_label("Chưa có phiên tương tác nào đang chạy.", "Soft")
        ll.addWidget(self.lbl_live, 1)
        b_stop = QPushButton("Dừng")
        b_stop.setObjectName("Danger")
        b_stop.clicked.connect(self.ctx.engine.cancel)
        ll.addWidget(b_stop)
        right.addWidget(live_card)

        hist_card = make_card()
        hl = QVBoxLayout(hist_card)
        hl.setContentsMargins(16, 14, 16, 14)
        hl.setSpacing(8)
        hh = QHBoxLayout()
        hh.addWidget(make_label("LỊCH SỬ TƯƠNG TÁC", "SectionTitle"))
        hh.addStretch()
        b_ref = QPushButton("Làm mới")
        b_ref.setObjectName("Ghost")
        b_ref.clicked.connect(self.refresh)
        hh.addWidget(b_ref)
        hl.addLayout(hh)

        self.tbl = QTableWidget(0, 5)
        self.tbl.setHorizontalHeaderLabels(["Thời gian", "Nhóm", "Cảm xúc", "Trạng thái", "Nội dung / chi tiết"])
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setAlternatingRowColors(True)
        self.tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl.setShowGrid(False)
        self.tbl.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.tbl.setColumnWidth(0, 120)
        self.tbl.setColumnWidth(1, 180)
        self.tbl.setColumnWidth(2, 95)
        self.tbl.setColumnWidth(3, 110)
        hl.addWidget(self.tbl, 1)
        right.addWidget(hist_card, 1)

        mid.addLayout(right, 1)
        root.addLayout(mid, 1)

    def on_step(self, group_id: int, post_url: str, step: str, detail: str):
        label = step
        for k, v in ENGAGE_STEP_LABEL.items():
            if k.value == step:
                label = v
                break
        self.lbl_live.setText(f"Nhóm #{group_id} · {label}" + (f" — {detail}" if detail else ""))
        self._refresh_history()

    def refresh(self):
        c = self.ctx.cfg
        self.sp_posts.setValue(int(c.engage_posts_per_group))
        self.sp_groups.setValue(int(c.engage_groups_per_session))
        self.sp_daily.setValue(int(c.engage_daily_limit))
        self.sp_cgap.setValue(int(c.engage_comment_gap_s))
        self.sp_ggap.setValue(int(c.engage_group_gap_s))
        self.sp_maxerr.setValue(int(c.engage_max_errors))
        idx = self.cmb_emo.findData(c.engage_emotion)
        self.cmb_emo.setCurrentIndex(max(0, idx))
        self.ck_react.setChecked(bool(c.engage_react_enabled))
        self.ck_rpost.setChecked(bool(c.engage_random_post))
        self.ck_rtpl.setChecked(bool(c.engage_random_template))

        st = self.ctx.db.engage_stats()
        self.k_cmt.set_value(str(st.get("comments", 0)), f"Tổng {st.get('lifetime_comments', 0)}")
        self.k_react.set_value(str(st.get("reacts", 0)), "")
        self.k_unv.set_value(str(st.get("unverified", 0)), "")
        self.k_err.set_value(str(st.get("errors", 0)), "")
        self._refresh_history()

    def _refresh_history(self):
        rows = self.ctx.db.list_engage_history(limit=80)
        self.tbl.setRowCount(len(rows))
        for i, e in enumerate(rows):
            self.tbl.setItem(i, 0, QTableWidgetItem(str(e.ts)[:16].replace("T", " ")))
            self.tbl.setItem(i, 1, QTableWidgetItem(e.group_name or f"#{e.group_id}"))
            self.tbl.setItem(i, 2, QTableWidgetItem(EMOTION_LABEL.get(e.emotion, e.emotion)))
            lbl = e.status
            for k, v in ENGAGE_STATUS_LABEL.items():
                if k.value == e.status:
                    lbl = v
                    break
            it = QTableWidgetItem(lbl)
            it.setForeground(QColor(theme.OK if e.status == "ok" else (theme.DANGER if e.status == "failed" else theme.WARN)))
            self.tbl.setItem(i, 3, it)
            self.tbl.setItem(i, 4, QTableWidgetItem(e.comment_text or e.detail))

    def _save(self):
        c = self.ctx.cfg
        c.engage_posts_per_group = self.sp_posts.value()
        c.engage_groups_per_session = self.sp_groups.value()
        c.engage_daily_limit = self.sp_daily.value()
        c.engage_comment_gap_s = self.sp_cgap.value()
        c.engage_group_gap_s = self.sp_ggap.value()
        c.engage_max_errors = self.sp_maxerr.value()
        c.engage_emotion = str(self.cmb_emo.currentData())
        c.engage_react_enabled = self.ck_react.isChecked()
        c.engage_random_post = self.ck_rpost.isChecked()
        c.engage_random_template = self.ck_rtpl.isChecked()
        self.ctx.on_config_changed()

    def _preview(self):
        self._save()
        items = self.ctx.engine.preview_engagement(limit=4)
        if not items:
            self.ctx.notify("Không có mẫu bình luận để xem trước.", "warn")
            return
        lines = "\n\n".join(f"• {x.get('group', '')}: {x.get('text', '')}" for x in items)
        self.lbl_live.setText(items[0].get("text", "")[:120])
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Xem trước bình luận", lines)

    def _start(self, simulate: bool):
        self._save()
        reason = self.ctx.engine.engage_block_reason()
        if reason and not simulate:
            self.ctx.notify(f"Chưa chạy được: {reason}", "warn")
            return
        self.ctx.engine.start_engagement(None, simulate=simulate)
        self.ctx.notify("Đang chạy thử tương tác…" if simulate else "Đang chạy phiên tương tác…", "info")
