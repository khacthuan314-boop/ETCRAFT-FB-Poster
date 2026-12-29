"""MainWindow — bố cục 'Trạm điều khiển' (slim icon rail, top bar, 5 hubs, drawer, Ctrl+K, toast)."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster.config import AppConfig
from etcraft_poster.core.engine import ConfirmAction, EngineState, PostEngine
from etcraft_poster.core.ratelimit import RateLimiter
from etcraft_poster.core.scheduler import ScheduleService
from etcraft_poster.db import Database

from . import icons, theme
from .context import AppContext
from .dialogs import ConfirmDialog, EngageReviewDialog, JoinReviewDialog
from .pages.content import ContentPage
from .pages.engage import EngagePage
from .pages.groups import GroupsPage
from .pages.system import SystemPage
from .pages.today import ScheduleDrawerContent, TodayPage
from .widgets import (
    BlockedBanner,
    BrandEmblem,
    CommandPalette,
    FadeStack,
    PulseDot,
    SideDrawer,
    ToastHost,
    make_label,
)

NAV = [
    ("home", "Hôm nay", "Tổng quan, lịch tự động & điều khiển nhanh"),
    ("content", "Nội dung", "Mẫu bài đăng, thư viện ảnh & biến nội dung"),
    ("groups", "Nhóm", "Danh sách nhóm Facebook, tìm nhóm & tham gia"),
    ("engage", "Tương tác", "Bình luận & cảm xúc tự động có kiểm soát"),
    ("system", "Hệ thống", "Tài khoản Facebook, cài đặt & nhật ký"),
]


class MainWindow(QMainWindow):
    def __init__(self, cfg: AppConfig, db: Database):
        super().__init__()
        self.cfg = cfg
        self.db = db
        self._closing = False
        self._dialogs: dict[int, object] = {}

        self.setWindowTitle("ETCRAFT FB Poster — Trạm điều khiển")
        self.resize(1280, 800)
        self.setMinimumSize(1020, 660)

        # Core services (exact PRO contract)
        self.engine = PostEngine(cfg, db, self)
        self.limiter = RateLimiter(db, cfg)
        self.scheduler = ScheduleService(cfg, db, self.limiter, self)

        self.ctx = AppContext(
            cfg=cfg,
            db=db,
            engine=self.engine,
            scheduler=self.scheduler,
            notify=self.notify,
            save_config=self._save_config,
            on_config_changed=self._on_config_changed,
            open_schedule_drawer=self.open_schedule_drawer,
            navigate=self.switch_page,
        )

        # Debounce timer for bursts of sig_stats / DB updates
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(250)
        self._refresh_timer.timeout.connect(self._refresh_all)

        # Root shell
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        shell.addWidget(self._build_rail())

        # Right area: topbar + blocked banner + fade stack
        main_col = QWidget()
        mc = QVBoxLayout(main_col)
        mc.setContentsMargins(0, 0, 0, 0)
        mc.setSpacing(0)

        mc.addWidget(self._build_topbar())

        self.banner = BlockedBanner()
        self.banner.open_login.connect(self.engine.open_login_window)
        banner_wrap = QWidget()
        bw = QVBoxLayout(banner_wrap)
        bw.setContentsMargins(24, 10, 24, 0)
        bw.addWidget(self.banner)
        mc.addWidget(banner_wrap)

        self.stack = FadeStack()
        self.page_today = TodayPage(self.ctx)
        self.page_content = ContentPage(self.ctx)
        self.page_groups = GroupsPage(self.ctx)
        self.page_engage = EngagePage(self.ctx)
        self.page_system = SystemPage(self.ctx)
        for p in (self.page_today, self.page_content, self.page_groups, self.page_engage, self.page_system):
            self.stack.addWidget(p)
        mc.addWidget(self.stack, 1)
        shell.addWidget(main_col, 1)

        # Overlays: side drawer for schedule + floating toasts
        self.drawer_content = ScheduleDrawerContent(self.ctx, self.close_schedule_drawer)
        self.drawer = SideDrawer(root, self.drawer_content, width=500)
        self.toasts = ToastHost(root)

        # Ctrl+K command palette shortcut
        self._sc_cmd = QShortcut(QKeySequence("Ctrl+K"), self)
        self._sc_cmd.activated.connect(self.open_command_palette)

        # Connect core signals
        self._connect_signals()

        # Default to page 0
        self.switch_page(0)
        self._refresh_account_pill()

        # Start core services (same order as PRO MainWindow)
        self.scheduler.start()
        self.engine.start()
        self._refresh_all()

    # ---------- UI shell ----------
    def _build_rail(self) -> QWidget:
        rail = QWidget()
        rail.setObjectName("Rail")
        rail.setFixedWidth(82)
        lay = QVBoxLayout(rail)
        lay.setContentsMargins(10, 16, 10, 16)
        lay.setSpacing(6)

        emblem = BrandEmblem(38)
        lay.addWidget(emblem, 0, Qt.AlignHCenter)
        lay.addSpacing(14)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for i, (ico_name, label, _sub) in enumerate(NAV):
            btn = QPushButton(label)
            btn.setObjectName("RailBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIcon(icons.make_dual_icon(ico_name, theme.MUTED, theme.CYAN, 20))
            btn.setIconSize(QSize(20, 20))
            btn.setToolTip(label)
            btn.setMinimumHeight(56)
            # Stack icon above text via stylesheet padding trick not native in QPushButton:
            # use crisp compact icon + small label inside a toolbutton style layout
            btn.setText("")
            inner = QVBoxLayout(btn)
            inner.setContentsMargins(0, 6, 0, 4)
            inner.setSpacing(2)
            inner.setAlignment(Qt.AlignCenter)
            from PySide6.QtWidgets import QLabel
            ic_lbl = QLabel()
            ic_lbl.setAlignment(Qt.AlignCenter)
            ic_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
            tx_lbl = QLabel(label)
            tx_lbl.setAlignment(Qt.AlignCenter)
            tx_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
            tx_lbl.setStyleSheet("font-size: 10px; font-weight: 700; background: transparent;")
            inner.addWidget(ic_lbl)
            inner.addWidget(tx_lbl)
            btn.setProperty("ic_name", ico_name)
            btn.setProperty("ic_lbl", ic_lbl)
            btn.setProperty("tx_lbl", tx_lbl)
            btn.setIcon(icons.make_icon("home", "#00000000", 1))
            btn.clicked.connect(lambda _, idx=i: self.switch_page(idx))
            self._nav_group.addButton(btn, i)
            lay.addWidget(btn)

        lay.addStretch()
        self.rail_dot = PulseDot(theme.MUTED, 10)
        self.rail_dot.setToolTip("Trạng thái engine")
        lay.addWidget(self.rail_dot, 0, Qt.AlignHCenter)
        ver = make_label("PRO", "Muted")
        ver.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {theme.MUTED};")
        lay.addWidget(ver, 0, Qt.AlignHCenter)
        return rail

    def _sync_rail_icons(self, active_idx: int):
        for i in range(len(NAV)):
            btn = self._nav_group.button(i)
            on = i == active_idx
            btn.setChecked(on)
            color = theme.CYAN if on else theme.MUTED
            ic_lbl = btn.property("ic_lbl")
            tx_lbl = btn.property("tx_lbl")
            ic_name = btn.property("ic_name")
            ic_lbl.setPixmap(icons.svg_pixmap(ic_name, color, 20))
            tx_lbl.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {color}; background: transparent;")

    def _build_topbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(64)
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(24, 0, 24, 0)
        hl.setSpacing(12)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        titles.setAlignment(Qt.AlignVCenter)
        self.lbl_title = make_label("", "PageTitle")
        self.lbl_sub = make_label("", "PageSub")
        titles.addWidget(self.lbl_title)
        titles.addWidget(self.lbl_sub)
        hl.addLayout(titles)
        hl.addStretch()

        self.btn_cmd = QPushButton("  Tìm lệnh nhanh…        Ctrl+K")
        self.btn_cmd.setObjectName("SearchPill")
        self.btn_cmd.setIcon(icons.make_icon("search", theme.MUTED, 14))
        self.btn_cmd.setFixedWidth(250)
        self.btn_cmd.setCursor(Qt.PointingHandCursor)
        self.btn_cmd.clicked.connect(self.open_command_palette)
        hl.addWidget(self.btn_cmd)

        self.btn_acc = QPushButton("Tài khoản")
        self.btn_acc.setObjectName("AccountPill")
        self.btn_acc.setIcon(icons.make_icon("user", theme.CYAN, 15))
        self.btn_acc.setCursor(Qt.PointingHandCursor)
        self.btn_acc.clicked.connect(self._show_account_menu)
        hl.addWidget(self.btn_acc)
        return bar

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "drawer") and self.drawer.isVisible():
            self.drawer.resize_to_parent()
        if hasattr(self, "toasts"):
            self.toasts.reposition()

    # ---------- navigation & overlays ----------
    def switch_page(self, idx: int):
        idx = max(0, min(len(NAV) - 1, idx))
        self._sync_rail_icons(idx)
        _ico, title, sub = NAV[idx]
        self.lbl_title.setText(title)
        self.lbl_sub.setText(sub)
        self.stack.setCurrentIndexAnimated(idx)
        self.stack.currentWidget().refresh()

    def open_schedule_drawer(self):
        self.drawer_content.load_from_cfg()
        self.drawer.open_drawer()

    def close_schedule_drawer(self):
        self.drawer.close_drawer()

    def open_command_palette(self):
        cmds = [
            ("Đăng ngay", "Điều khiển", self.page_today.run_now),
            ("Chạy thử (mô phỏng)", "Điều khiển", self.page_today.run_simulate),
            ("Tạm dừng / Tiếp tục", "Điều khiển", self.page_today.toggle_pause),
            ("Dừng phiên đang chạy", "Điều khiển", self.engine.cancel),
            ("Sửa lịch tự động & giới hạn", "Lịch", self.open_schedule_drawer),
            ("Thêm nhóm Facebook", "Nhóm", lambda: (self.switch_page(2), self.page_groups.open_add_dialog())),
            ("Mở trình duyệt đăng nhập", "Tài khoản", self.engine.open_login_window),
            ("Đi tới: Hôm nay", "Điều hướng", lambda: self.switch_page(0)),
            ("Đi tới: Nội dung", "Điều hướng", lambda: self.switch_page(1)),
            ("Đi tới: Nhóm", "Điều hướng", lambda: self.switch_page(2)),
            ("Đi tới: Tương tác", "Điều hướng", lambda: self.switch_page(3)),
            ("Đi tới: Hệ thống · Tài khoản", "Điều hướng", lambda: (self.switch_page(4), self.page_system.goto_tab(0))),
            ("Đi tới: Hệ thống · Cài đặt", "Điều hướng", lambda: (self.switch_page(4), self.page_system.goto_tab(1))),
            ("Đi tới: Hệ thống · Nhật ký", "Điều hướng", lambda: (self.switch_page(4), self.page_system.goto_tab(2))),
        ]
        dlg = CommandPalette(cmds, self)
        dlg.move(self.geometry().center() - dlg.rect().center())
        dlg.exec()

    def _show_account_menu(self):
        menu = QMenu(self)
        accs = self.db.list_accounts()
        for a in accs:
            status = "✓ " if a.active else "   "
            login = " (đã ĐN)" if a.logged_in else " (chưa ĐN)"
            act = QAction(f"{status}{a.label}{login}", menu)
            act.triggered.connect(lambda _, aid=a.id: self._switch_account(aid))
            menu.addAction(act)
        if accs:
            menu.addSeparator()
        act_login = QAction("Mở trình duyệt đăng nhập / kiểm tra", menu)
        act_login.triggered.connect(self.engine.open_login_window)
        menu.addAction(act_login)
        act_manage = QAction("Quản lý tài khoản…", menu)
        act_manage.triggered.connect(lambda: (self.switch_page(4), self.page_system.goto_tab(0)))
        menu.addAction(act_manage)
        menu.exec(self.btn_acc.mapToGlobal(self.btn_acc.rect().bottomLeft()))

    def _switch_account(self, aid: int):
        self.engine.use_account(aid)
        self.notify("Đang chuyển tài khoản…", "info")
        self._refresh_all()

    def _refresh_account_pill(self):
        acc = self.db.active_account()
        if acc:
            self.btn_acc.setText(f"{acc.label}")
            self.btn_acc.setIcon(icons.make_icon("user", theme.OK if acc.logged_in else theme.WARN, 15))
        else:
            self.btn_acc.setText("Chưa có tài khoản")
            self.btn_acc.setIcon(icons.make_icon("user", theme.MUTED, 15))

    # ---------- signals & core wiring ----------
    def _connect_signals(self):
        e = self.engine
        e.sig_state.connect(self._on_state)
        e.sig_confirm.connect(self._on_confirm)
        e.sig_blocked.connect(self._on_blocked)
        e.sig_progress.connect(self.page_today.on_progress)
        e.sig_stats.connect(self._debounce_refresh)
        e.sig_job_done.connect(lambda _jid, _st, _dt: self._debounce_refresh())
        e.sig_group_done.connect(lambda _gid, _st: self._debounce_refresh())
        e.sig_notice.connect(self.notify)
        e.sig_log.connect(self._on_log)
        e.sig_discovery.connect(self._on_discovery)
        e.sig_engage_review.connect(self._on_engage_review)
        e.sig_engage_step.connect(self.page_engage.on_step)
        e.sig_join_review.connect(self._on_join_review)
        e.sig_join_step.connect(self.page_groups.on_join_step)

        self.scheduler.sig_due.connect(self._on_schedule_due)
        self.scheduler.sig_tick.connect(self.page_today.on_tick)

    def _detach_signals(self):
        e = self.engine
        for sig in (
            e.sig_state, e.sig_confirm, e.sig_blocked, e.sig_progress, e.sig_stats,
            e.sig_job_done, e.sig_group_done, e.sig_notice, e.sig_log, e.sig_discovery,
            e.sig_engage_review, e.sig_engage_step, e.sig_join_review, e.sig_join_step,
            self.scheduler.sig_due, self.scheduler.sig_tick,
        ):
            try:
                sig.disconnect()
            except Exception:
                pass

    def _on_state(self, state: str):
        color = {
            EngineState.RUNNING.value: theme.OK,
            EngineState.PAUSED.value: theme.WARN,
            EngineState.BLOCKED.value: theme.DANGER,
            EngineState.STOPPING.value: theme.WARN,
        }.get(state, theme.MUTED)
        self.rail_dot.set_status(color, active=state == EngineState.RUNNING.value)
        if state == EngineState.IDLE.value:
            self.banner.hide() if hasattr(self, "_keep_banner") is False else None
        self.page_today.on_state(state)
        self._debounce_refresh()

    def _on_blocked(self, reason: str):
        self._keep_banner = True
        self.banner.show_reason(reason)
        self.notify(f"Cảnh báo chặn: {reason}", "error")

    def _on_log(self, level: str, message: str, _detail: str):
        self.page_today.append_log(level, message)

    def _on_discovery(self, payload: dict):
        added = payload.get("added", 0)
        q = payload.get("query", "")
        if added:
            self.notify(f"Tìm '{q}': +{added} nhóm mới.", "success")
        self._debounce_refresh()

    def _on_confirm(self, request_id: int, payload: dict):
        if self._closing:
            return
        data = dict(payload)
        gid = int(data.get("group_id", 0) or 0)
        g = self.db.get_group(gid) if gid else None
        data["group_allows_posts"] = bool(getattr(g, "open_to_posts", True)) if g else True
        data["timeout_s"] = int(self.cfg.confirm_timeout_s)
        dlg = ConfirmDialog(data, self)
        dlg.resolved.connect(self._resolve)
        dlg.finished.connect(lambda _r, rid=request_id: self._dialogs.pop(rid, None))
        self._dialogs[request_id] = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        self.notify("Bài đã sẵn sàng — chờ bạn xác nhận.", "info")

    def _on_engage_review(self, request_id: int, payload: dict):
        if self._closing:
            return
        dlg = EngageReviewDialog(dict(payload), self)
        dlg.resolved.connect(self._resolve)
        dlg.finished.connect(lambda _r, rid=request_id: self._dialogs.pop(rid, None))
        self._dialogs[request_id] = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        self.notify("Có bình luận tương tác chờ duyệt.", "info")

    def _on_join_review(self, request_id: int, payload: dict):
        if self._closing:
            return
        data = dict(payload)
        dlg = JoinReviewDialog(data, self)
        dlg.resolved.connect(self._resolve)
        dlg.finished.connect(lambda _r, rid=request_id: self._dialogs.pop(rid, None))
        self._dialogs[request_id] = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        if str(data.get("kind", "")) == "join_questions":
            self.notify("Nhóm có câu hỏi xét duyệt — tự trả lời trên trình duyệt rồi xác nhận.", "info")
        else:
            self.notify("Có yêu cầu tham gia chờ xác nhận.", "info")

    def _resolve(self, request_id: int, action: str, text: str):
        self.engine.resolve_confirm(request_id, action, text)
        if action == ConfirmAction.EDIT.value:
            self.notify("Đã duyệt kèm nội dung sửa.", "success")

    def _on_schedule_due(self, group_ids: list, source: str):
        ids = [int(x) for x in (group_ids or [])]
        if not ids:
            return
        if self.cfg.confirm_required:
            self.notify(f"Đến lịch — {len(ids)} nhóm chờ xác nhận.", "info")
        else:
            self.notify(f"Đến lịch — tự đăng {len(ids)} nhóm.", "warn")
        self.engine.post_now(ids, source=source)

    # ---------- config & refresh ----------
    def notify(self, text: str, tone: str = "info"):
        self.toasts.push(text, tone)

    def _save_config(self):
        self.cfg.sanitize()
        self.cfg.save()

    def _on_config_changed(self):
        self.cfg.sanitize()
        self.cfg.save()
        self.engine.cfg = self.cfg
        # Fixed bug from old PRO main_window: always pass self.cfg
        self.scheduler.refresh(self.cfg)
        self._refresh_all()
        if self.cfg.profile_mode == "system":
            self.notify("Đang dùng hồ sơ Cốc Cốc — nhớ đóng hết cửa sổ Cốc Cốc trước khi chạy.", "warn")
        else:
            self.notify("Đã lưu và áp dụng cài đặt mới.", "success")

    def _debounce_refresh(self):
        if not self._closing:
            self._refresh_timer.start()

    def _refresh_all(self):
        if self._closing:
            return
        self._refresh_account_pill()
        w = self.stack.currentWidget()
        if w is not None and hasattr(w, "refresh"):
            w.refresh()

    # ---------- teardown ----------
    def closeEvent(self, event):
        if self.engine.state != EngineState.IDLE.value:
            ans = QMessageBox.question(
                self,
                "Thoát",
                "Đang có phiên chạy. Dừng và thoát?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if ans != QMessageBox.Yes:
                event.ignore()
                return
        self._closing = True
        self.scheduler.stop()
        self.engine.shutdown()
        self.engine.wait(3000)
        self._detach_signals()
        event.accept()
