"""Trang 'Hôm nay' — Trạm điều khiển chính + ngăn trượt chỉnh lịch tự động."""
from __future__ import annotations

import html
import time

from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster.core.engine import EngineState

from .. import icons, theme
from ..context import AppContext
from ..widgets import (
    ArcRing,
    Chip,
    MiniBarChart,
    StatTile,
    ToggleSwitch,
    make_card,
    make_divider,
    make_label,
)

STATE_META = {
    EngineState.IDLE.value: ("Sẵn sàng", theme.CYAN, False),
    EngineState.RUNNING.value: ("Đang chạy", theme.OK, True),
    EngineState.PAUSED.value: ("Tạm dừng", theme.WARN, False),
    EngineState.BLOCKED.value: ("Bị chặn", theme.DANGER, False),
    EngineState.STOPPING.value: ("Đang dừng", theme.WARN, True),
}

DAY_NAMES = [(1, "T2"), (2, "T3"), (3, "T4"), (4, "T5"), (5, "T6"), (6, "T7"), (7, "CN")]


def _parse_qtime(hhmm: str, fallback: str = "20:00") -> QTime:
    raw = hhmm or fallback
    parts = raw.split(":")
    try:
        return QTime(int(parts[0]), int(parts[1]))
    except Exception:
        return QTime(20, 0)


class ScheduleDrawerContent(QWidget):
    """Side-drawer form editing all schedule, cooldown, delay, and cap settings."""

    def __init__(self, ctx: AppContext, on_close):
        super().__init__()
        self.ctx = ctx
        self._on_close = on_close

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        head = QWidget()
        hl = QHBoxLayout(head)
        hl.setContentsMargins(20, 18, 16, 14)
        hl.addWidget(make_label("Lịch đăng & giới hạn", "PageTitle"))
        hl.addStretch()
        x = QPushButton()
        x.setIcon(icons.make_icon("x", theme.MUTED, 18))
        x.setObjectName("Ghost")
        x.setFixedSize(34, 34)
        x.clicked.connect(on_close)
        hl.addWidget(x)
        root.addWidget(head)
        root.addWidget(make_divider())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        form = QFormLayout(body)
        form.setContentsMargins(20, 16, 20, 16)
        form.setSpacing(11)
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)

        self.ck_enabled = QCheckBox("Bật lịch tự động")
        form.addRow(self.ck_enabled)

        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem("Theo khoảng cách (phút)", "interval")
        self.cmb_mode.addItem("Hằng ngày (mốc giờ)", "daily")
        self.cmb_mode.addItem("Hằng tuần (thứ + giờ)", "weekly")
        self.cmb_mode.currentIndexChanged.connect(self._sync_mode)
        form.addRow("Chế độ lịch", self.cmb_mode)

        self.sp_interval = QSpinBox()
        self.sp_interval.setRange(5, 1440)
        self.sp_interval.setSuffix(" phút")
        form.addRow("Khoảng cách", self.sp_interval)

        self.ed_daily = QLineEdit()
        self.ed_daily.setPlaceholderText("VD: 09:00, 14:30, 20:00")
        form.addRow("Giờ đăng hằng ngày", self.ed_daily)

        days_w = QWidget()
        dl = QGridLayout(days_w)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setHorizontalSpacing(10)
        dl.setVerticalSpacing(6)
        self.day_checks: dict[int, QCheckBox] = {}
        for idx_d, (d, name) in enumerate(DAY_NAMES):
            cb = QCheckBox(name)
            dl.addWidget(cb, idx_d // 4, idx_d % 4)
            self.day_checks[d] = cb
        form.addRow("Thứ trong tuần", days_w)

        self.tm_weekly = QTimeEdit()
        self.tm_weekly.setDisplayFormat("HH:mm")
        form.addRow("Giờ hằng tuần", self.tm_weekly)

        form.addRow(make_divider())
        form.addRow(make_label("XÁO TRỘN THÔNG MINH", "SectionTitle"))
        self.ck_shuffle = QCheckBox("Xáo trộn khoảng nghỉ giữa các phiên")
        form.addRow(self.ck_shuffle)
        self.ed_gaps = QLineEdit()
        self.ed_gaps.setPlaceholderText("VD: 1, 2, 3, 5, 8 (giờ)")
        form.addRow("Các mốc nghỉ (giờ)", self.ed_gaps)
        self.sp_jitter = QSpinBox()
        self.sp_jitter.setRange(0, 180)
        self.sp_jitter.setSuffix(" phút")
        form.addRow("Độ lệch ngẫu nhiên", self.sp_jitter)

        form.addRow(make_divider())
        form.addRow(make_label("KHUNG GIỜ & TRẦN AN TOÀN", "SectionTitle"))
        win_w = QWidget()
        wl = QHBoxLayout(win_w)
        wl.setContentsMargins(0, 0, 0, 0)
        self.tm_start = QTimeEdit()
        self.tm_start.setDisplayFormat("HH:mm")
        self.tm_end = QTimeEdit()
        self.tm_end.setDisplayFormat("HH:mm")
        wl.addWidget(self.tm_start)
        wl.addWidget(make_label("→", "Muted"))
        wl.addWidget(self.tm_end)
        form.addRow("Khung giờ hoạt động", win_w)

        self.sp_cap = QSpinBox()
        self.sp_cap.setRange(0, 500)
        self.sp_cap.setSpecialValueText("Không giới hạn")
        self.sp_cap.setSuffix(" bài/ngày")
        form.addRow("Trần bài / ngày", self.sp_cap)

        self.sp_cooldown = QSpinBox()
        self.sp_cooldown.setRange(0, 90)
        self.sp_cooldown.setSuffix(" ngày")
        form.addRow("Cooldown nhóm", self.sp_cooldown)

        self.ck_repeat = QCheckBox("Cho phép đăng lại nhóm đã đăng (bỏ cooldown)")
        form.addRow(self.ck_repeat)

        delay_w = QWidget()
        dyl = QHBoxLayout(delay_w)
        dyl.setContentsMargins(0, 0, 0, 0)
        self.sp_dmin = QSpinBox()
        self.sp_dmin.setRange(5, 3600)
        self.sp_dmin.setSuffix("s")
        self.sp_dmax = QSpinBox()
        self.sp_dmax.setRange(5, 7200)
        self.sp_dmax.setSuffix("s")
        dyl.addWidget(self.sp_dmin)
        dyl.addWidget(make_label("→", "Muted"))
        dyl.addWidget(self.sp_dmax)
        form.addRow("Nghỉ giữa 2 bài", delay_w)

        self.ck_confirm = QCheckBox("Hỏi xác nhận trước khi đăng từng bài")
        form.addRow(self.ck_confirm)

        scroll.setWidget(body)
        root.addWidget(scroll, 1)
        root.addWidget(make_divider())

        foot = QWidget()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(20, 14, 20, 18)
        b_cancel = QPushButton("Đóng")
        b_cancel.clicked.connect(on_close)
        b_save = QPushButton("Lưu lịch")
        b_save.setObjectName("Primary")
        b_save.setIcon(icons.make_icon("check", "#FFFFFF", 16))
        b_save.clicked.connect(self._save)
        fl.addStretch()
        fl.addWidget(b_cancel)
        fl.addWidget(b_save)
        root.addWidget(foot)

    def load_from_cfg(self):
        c = self.ctx.cfg
        self.ck_enabled.setChecked(bool(c.schedule_enabled))
        idx = self.cmb_mode.findData(c.schedule_mode)
        self.cmb_mode.setCurrentIndex(max(0, idx))
        self.sp_interval.setValue(int(c.interval_minutes))
        self.ed_daily.setText(", ".join(c.daily_times or []))
        days = set(c.weekly_days or [])
        for d, cb in self.day_checks.items():
            cb.setChecked(d in days)
        self.tm_weekly.setTime(_parse_qtime(c.weekly_time, "20:30"))
        self.ck_shuffle.setChecked(bool(c.shuffle_enabled))
        self.ed_gaps.setText(", ".join(str(x) for x in (c.shuffle_gaps_hours or [])))
        self.sp_jitter.setValue(int(c.shuffle_jitter_min))
        self.tm_start.setTime(_parse_qtime(c.window_start, "19:30"))
        self.tm_end.setTime(_parse_qtime(c.window_end, "22:30"))
        self.sp_cap.setValue(int(c.max_posts_per_day))
        self.sp_cooldown.setValue(int(c.group_cooldown_days))
        self.ck_repeat.setChecked(bool(c.repeat_posted_groups))
        self.sp_dmin.setValue(int(c.min_delay_s))
        self.sp_dmax.setValue(int(c.max_delay_s))
        self.ck_confirm.setChecked(bool(c.confirm_required))
        self._sync_mode()

    def _sync_mode(self):
        mode = self.cmb_mode.currentData()
        self.sp_interval.setEnabled(mode == "interval")
        self.ed_daily.setEnabled(mode == "daily")
        for cb in self.day_checks.values():
            cb.setEnabled(mode == "weekly")
        self.tm_weekly.setEnabled(mode == "weekly")

    def _save(self):
        c = self.ctx.cfg
        c.schedule_enabled = self.ck_enabled.isChecked()
        c.schedule_mode = str(self.cmb_mode.currentData())
        c.interval_minutes = self.sp_interval.value()
        c.daily_times = [t.strip() for t in self.ed_daily.text().split(",") if ":" in t.strip()] or ["20:00"]
        c.weekly_days = [d for d, cb in self.day_checks.items() if cb.isChecked()] or [7]
        c.weekly_time = self.tm_weekly.time().toString("HH:mm")
        c.shuffle_enabled = self.ck_shuffle.isChecked()
        gaps = []
        for tok in self.ed_gaps.text().replace(";", ",").split(","):
            tok = tok.strip()
            if tok:
                try:
                    val = int(float(tok))
                    if val > 0:
                        gaps.append(val)
                except ValueError:
                    pass
        if gaps:
            c.shuffle_gaps_hours = gaps
        c.shuffle_jitter_min = self.sp_jitter.value()
        c.window_start = self.tm_start.time().toString("HH:mm")
        c.window_end = self.tm_end.time().toString("HH:mm")
        c.max_posts_per_day = self.sp_cap.value()
        c.group_cooldown_days = self.sp_cooldown.value()
        c.repeat_posted_groups = self.ck_repeat.isChecked()
        c.min_delay_s = self.sp_dmin.value()
        c.max_delay_s = max(self.sp_dmin.value(), self.sp_dmax.value())
        c.confirm_required = self.ck_confirm.isChecked()
        # Triggers cfg.sanitize(), cfg.save(), engine.cfg = cfg, scheduler.refresh(cfg)
        self.ctx.on_config_changed()
        self._on_close()


class TodayPage(QWidget):
    """Main hub: hero control ring, schedule countdown, stats, 7-day chart, live feed."""

    def __init__(self, ctx: AppContext):
        super().__init__()
        self.ctx = ctx
        self._state = EngineState.IDLE.value
        self._progress = (0, 0)
        self._tick_label = "Đang tính…"
        self._tick_reason = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Top row: Hero card (left) + Stats & Chart & Live feed (right)
        main = QHBoxLayout()
        main.setSpacing(16)

        # ---- Left Column: Hero Control + Schedule Card ----
        left = QVBoxLayout()
        left.setSpacing(14)

        hero = make_card()
        hero.setFixedWidth(340)
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(20, 18, 20, 18)
        hl.setSpacing(12)

        hr = QHBoxLayout()
        hr.addWidget(make_label("TIẾN ĐỘ HÔM NAY", "SectionTitle"))
        hr.addStretch()
        self.chip_mode = Chip("Xác nhận tay", "cyan")
        hr.addWidget(self.chip_mode)
        hl.addLayout(hr)

        self.ring = ArcRing()
        hl.addWidget(self.ring, 0, Qt.AlignHCenter)

        self.btn_run = QPushButton("Đăng ngay")
        self.btn_run.setObjectName("Primary")
        self.btn_run.setIcon(icons.make_icon("play", "#FFFFFF", 16))
        self.btn_run.setMinimumHeight(44)
        self.btn_run.clicked.connect(self.run_now)
        hl.addWidget(self.btn_run)

        row_ctrl = QHBoxLayout()
        row_ctrl.setSpacing(8)
        self.btn_pause = QPushButton("Tạm dừng")
        self.btn_pause.setIcon(icons.make_icon("pause", theme.TEXT, 14))
        self.btn_pause.clicked.connect(self.toggle_pause)
        self.btn_stop = QPushButton("Dừng")
        self.btn_stop.setObjectName("Danger")
        self.btn_stop.setIcon(icons.make_icon("stop", "#FDA4AF", 14))
        self.btn_stop.clicked.connect(self.ctx.engine.cancel)
        row_ctrl.addWidget(self.btn_pause, 1)
        row_ctrl.addWidget(self.btn_stop, 1)
        hl.addLayout(row_ctrl)

        self.btn_sim = QPushButton("Chạy thử (mô phỏng)")
        self.btn_sim.setObjectName("Cyan")
        self.btn_sim.setIcon(icons.make_icon("flask", theme.CYAN, 14))
        self.btn_sim.clicked.connect(self.run_simulate)
        hl.addWidget(self.btn_sim)

        self.lbl_eligible = make_label("", "Muted")
        self.lbl_eligible.setWordWrap(True)
        self.lbl_eligible.setAlignment(Qt.AlignCenter)
        hl.addWidget(self.lbl_eligible)
        left.addWidget(hero)

        # Schedule card
        sc = make_card()
        sc.setFixedWidth(340)
        sl = QVBoxLayout(sc)
        sl.setContentsMargins(18, 16, 18, 16)
        sl.setSpacing(10)

        st_top = QHBoxLayout()
        st_ico = QLabel()
        st_ico.setPixmap(icons.svg_pixmap("calendar", theme.CYAN, 18))
        st_top.addWidget(st_ico)
        st_top.addWidget(make_label("Lịch tự động", "CardTitle"))
        st_top.addStretch()
        self.sw_sched = ToggleSwitch()
        self.sw_sched.clicked.connect(self._toggle_schedule)
        st_top.addWidget(self.sw_sched)
        sl.addLayout(st_top)

        self.lbl_next = make_label("Đang tắt", "Soft")
        self.lbl_next.setStyleSheet("font-size: 16px; font-weight: 700; color: #FFFFFF;")
        self.lbl_next.setWordWrap(True)
        sl.addWidget(self.lbl_next)

        self.lbl_sched_reason = make_label("", "Muted")
        self.lbl_sched_reason.setWordWrap(True)
        sl.addWidget(self.lbl_sched_reason)

        b_edit = QPushButton("Sửa lịch && giới hạn")
        b_edit.clicked.connect(self.ctx.open_schedule_drawer)
        sl.addWidget(b_edit)
        left.addWidget(sc)
        left.addStretch()
        main.addLayout(left)

        # ---- Right Column: KPIs + 7-day chart + Live activity ----
        right = QVBoxLayout()
        right.setSpacing(14)

        kpi = QGridLayout()
        kpi.setSpacing(12)
        self.tile_posted = StatTile("Đã đăng hôm nay", theme.CYAN)
        self.tile_review = StatTile("Chờ duyệt", theme.WARN)
        self.tile_allowed = StatTile("Nhóm cho phép", theme.OK)
        self.tile_error = StatTile("Nhóm lỗi", theme.DANGER)
        kpi.addWidget(self.tile_posted, 0, 0)
        kpi.addWidget(self.tile_review, 0, 1)
        kpi.addWidget(self.tile_allowed, 0, 2)
        kpi.addWidget(self.tile_error, 0, 3)
        right.addLayout(kpi)

        chart_card = make_card()
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(18, 14, 18, 12)
        cl.setSpacing(8)
        ch = QHBoxLayout()
        ch.addWidget(make_label("HOẠT ĐỘNG 7 NGÀY GẦN NHẤT", "SectionTitle"))
        ch.addStretch()
        ch.addWidget(Chip("Đăng", "cyan"))
        ch.addWidget(Chip("Chờ duyệt", "warn"))
        cl.addLayout(ch)
        self.chart = MiniBarChart()
        cl.addWidget(self.chart)
        right.addWidget(chart_card)

        feed_card = make_card()
        fl = QVBoxLayout(feed_card)
        fl.setContentsMargins(18, 14, 18, 14)
        fl.setSpacing(8)
        fh = QHBoxLayout()
        fh.addWidget(make_label("HOẠT ĐỘNG TRỰC TIẾP", "SectionTitle"))
        fh.addStretch()
        b_logs = QPushButton("Xem toàn bộ nhật ký")
        b_logs.setObjectName("Ghost")
        b_logs.clicked.connect(lambda: self.ctx.navigate(4))
        fh.addWidget(b_logs)
        fl.addLayout(fh)
        self.feed = QPlainTextEdit()
        self.feed.setObjectName("LogView")
        self.feed.setReadOnly(True)
        self.feed.setMaximumBlockCount(400)
        fl.addWidget(self.feed, 1)
        right.addWidget(feed_card, 1)

        main.addLayout(right, 1)
        root.addLayout(main, 1)

    def _toggle_schedule(self):
        self.ctx.cfg.schedule_enabled = self.sw_sched.isChecked()
        self.ctx.on_config_changed()

    def _pick_ids(self) -> list[int]:
        try:
            ids = self.ctx.scheduler.eligible_group_ids()
            return [int(x) for x in ids] if ids else []
        except Exception:
            groups = self.ctx.db.list_groups(only_enabled=True)
            return [g.id for g in groups if g.open_to_posts]

    def run_now(self):
        ids = self._pick_ids()
        if not ids:
            self.ctx.notify("Không còn nhóm nào đủ điều kiện đăng (kiểm tra 'Cho phép đăng' hoặc cooldown).", "warn")
            return
        self.ctx.engine.post_now(ids, source="manual", simulate=False)

    def run_simulate(self):
        ids = self._pick_ids()
        if not ids:
            self.ctx.notify("Chưa có nhóm đủ điều kiện để chạy thử.", "warn")
            return
        self.ctx.engine.post_now(ids, source="manual", simulate=True)

    def toggle_pause(self):
        if self._state == EngineState.PAUSED.value:
            self.ctx.engine.resume()
        else:
            self.ctx.engine.pause()

    def on_state(self, state: str):
        self._state = state
        busy = state in (EngineState.RUNNING.value, EngineState.PAUSED.value, EngineState.STOPPING.value)
        self.btn_run.setEnabled(not busy)
        self.btn_sim.setEnabled(not busy)
        self.btn_pause.setEnabled(state in (EngineState.RUNNING.value, EngineState.PAUSED.value))
        self.btn_pause.setText("Tiếp tục" if state == EngineState.PAUSED.value else "Tạm dừng")
        self.btn_stop.setEnabled(busy)
        self.refresh()

    def on_progress(self, done: int, total: int):
        self._progress = (done, total)
        self.refresh()

    def on_tick(self, label: str, reason: str):
        self._tick_label = label or ""
        self._tick_reason = reason or ""
        self._update_schedule_card()

    def append_log(self, level: str, message: str):
        col = {
            "success": theme.OK,
            "ok": theme.OK,
            "warn": theme.WARN,
            "error": theme.DANGER,
        }.get(level.lower(), theme.TEXT_SOFT)
        ts = time.strftime("%H:%M:%S")
        safe = html.escape(message)
        self.feed.appendHtml(
            f'<span style="color:{theme.MUTED}">{ts}</span>  '
            f'<span style="color:{col}">{safe}</span>'
        )

    def _update_schedule_card(self):
        enabled = bool(self.ctx.cfg.schedule_enabled)
        self.sw_sched.blockSignals(True)
        self.sw_sched.setChecked(enabled)
        self.sw_sched.blockSignals(False)
        if not enabled:
            self.lbl_next.setText("Đang tắt")
            self.lbl_next.setStyleSheet(f"font-size:15px; font-weight:700; color:{theme.MUTED};")
            self.lbl_sched_reason.setText("Bật công tắc để tool tự đăng theo lịch đã cấu hình.")
        else:
            self.lbl_next.setText(self._tick_label or "Đang tính lần chạy kế tiếp…")
            self.lbl_next.setStyleSheet("font-size:15px; font-weight:700; color:#FFFFFF;")
            self.lbl_sched_reason.setText(self._tick_reason or f"Khung giờ {self.ctx.cfg.window_start}–{self.ctx.cfg.window_end}")

    def refresh(self):
        c = self.ctx.cfg
        st = self.ctx.db.stats()
        today = st.get("today", {})
        by = st.get("groups_by_status", {})
        sent = int(today.get("sent", 0))
        cap = int(c.max_posts_per_day)

        label, accent, active = STATE_META.get(self._state, ("Sẵn sàng", theme.CYAN, False))
        cap_short = f"Trần {cap}/ngày" if cap > 0 else "Không giới hạn"
        sub = f"Phiên: {self._progress[0]}/{self._progress[1]}" if active and self._progress[1] else cap_short
        self.ring.set_data(sent, cap, label, sub, active, accent)

        if c.confirm_required:
            self.chip_mode.set_tone("cyan", "Xác nhận tay")
        else:
            self.chip_mode.set_tone("warn", "Tự đăng")

        self.tile_posted.set_value(str(today.get("posted", 0)), f"Tổng cộng {st.get('lifetime_posted', 0)}")
        self.tile_review.set_value(str(today.get("review", 0)), f"Đang chờ: {by.get('review', 0)}")
        self.tile_allowed.set_value(str(st.get("allowed_groups", 0)), f"/ {st.get('groups_total', 0)} tổng nhóm")
        self.tile_error.set_value(str(by.get("error", 0)), f"Hôm nay lỗi: {today.get('failed', 0)}")

        try:
            elig = self.ctx.scheduler.eligible_group_ids()
            self.lbl_eligible.setText(f"{len(elig)} nhóm đủ điều kiện đăng ngay bây giờ")
        except Exception:
            self.lbl_eligible.setText("")

        self.chart.set_data(self.ctx.db.usage_last_days(7))
        self._update_schedule_card()

        # Seed feed on first empty paint from recent DB logs
        if not self.feed.toPlainText().strip():
            logs = self.ctx.db.list_logs(limit=30)
            for r in reversed(logs):
                col = {"success": theme.OK, "warn": theme.WARN, "error": theme.DANGER}.get(r.level.lower(), theme.TEXT_SOFT)
                ts = str(r.ts)[11:19] if len(str(r.ts)) >= 19 else str(r.ts)
                self.feed.appendHtml(
                    f'<span style="color:{theme.MUTED}">{html.escape(ts)}</span>  '
                    f'<span style="color:{col}">{html.escape(r.message)}</span>'
                )
