"""Trang 'Nội dung': Mẫu bài (master-detail + biến + spin + khảo sát), Thư viện ảnh, Biến nội dung."""
from __future__ import annotations

import os
import shutil
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QImageReader, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from etcraft_poster import captions_vn, templating
from etcraft_poster.config import AppConfig, images_dir, list_images
from etcraft_poster.models import Group, Template
from etcraft_poster.spin_samples import SPIN_SAMPLE_BODY, SPIN_SAMPLE_NAME

from .. import icons, theme
from ..context import AppContext
from ..widgets import Chip, make_card, make_divider, make_label


class _ThumbSignals(QObject):
    ready = Signal(int, str, object, QImage)  # gen, path_str, cache_key, qimage


class ContentPage(QWidget):
    def __init__(self, ctx: AppContext):
        super().__init__()
        self.ctx = ctx
        self._cur_id: int | None = None
        self._thumb_cache: dict[tuple[str, int, int], QIcon] = {}
        self._img_items: dict[str, QListWidgetItem] = {}
        self._img_sig: list[tuple[str, int, int]] = []
        self._thumb_gen = 0
        self._thumb_sig = _ThumbSignals(self)
        self._thumb_sig.ready.connect(self._on_thumb_ready)
        self._placeholder_icon = self._make_placeholder_icon()

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 20)
        root.setSpacing(12)

        # Sub-tab bar
        bar = QHBoxLayout()
        bar.setSpacing(4)
        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)
        for i, title in enumerate(("Mẫu bài đăng", "Thư viện ảnh", "Biến nội dung")):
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
        self.stack.addWidget(self._build_templates_tab())
        self.stack.addWidget(self._build_images_tab())
        self.stack.addWidget(self._build_vars_tab())
        root.addWidget(self.stack, 1)

        self._tab_group.button(0).setChecked(True)

    def _set_tab(self, idx: int):
        self.stack.setCurrentIndex(idx)
        if idx == 0:
            self._refresh_templates()
        elif idx == 1:
            self._refresh_images()
        else:
            self._refresh_vars()

    def refresh(self):
        idx = self.stack.currentIndex()
        if idx == 0:
            self._refresh_templates()
        elif idx == 1:
            self._refresh_images()
        else:
            self._refresh_vars()

    # ================================================================
    # TAB 1: MẪU BÀI ĐĂNG
    # ================================================================
    def _build_templates_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(12)

        # Caption mode toolbar
        top_card = make_card(soft=True)
        tl = QHBoxLayout(top_card)
        tl.setContentsMargins(14, 10, 14, 10)
        tl.setSpacing(10)
        tl.addWidget(make_label("Chế độ chọn mẫu:", "Soft"))
        self.cmb_cap_mode = QComboBox()
        self.cmb_cap_mode.addItem("Xoay vòng (ít dùng trước)", AppConfig.CAPTION_ROTATE)
        self.cmb_cap_mode.addItem("Ngẫu nhiên", AppConfig.CAPTION_RANDOM)
        self.cmb_cap_mode.addItem("Chỉ dùng 1 mẫu ghim", AppConfig.CAPTION_SINGLE)
        self.cmb_cap_mode.currentIndexChanged.connect(self._save_cap_prefs)
        tl.addWidget(self.cmb_cap_mode)

        self.ck_spin = QCheckBox("Bật xoay chữ {a|b}")
        self.ck_spin.toggled.connect(self._save_cap_prefs)
        tl.addWidget(self.ck_spin)

        tl.addStretch()
        b_spin_sample = QPushButton("Nạp mẫu spin")
        b_spin_sample.clicked.connect(self._add_spin_sample)
        b_vn = QPushButton("Nạp 100 caption VN")
        b_vn.setObjectName("Cyan")
        b_vn.clicked.connect(self._load_vn_captions)
        tl.addWidget(b_spin_sample)
        tl.addWidget(b_vn)
        lay.addWidget(top_card)

        split = QSplitter(Qt.Horizontal)
        # Left: list
        left_card = make_card()
        left_card.setMinimumWidth(280)
        left_card.setMaximumWidth(380)
        ll = QVBoxLayout(left_card)
        ll.setContentsMargins(12, 12, 12, 12)
        ll.setSpacing(8)
        self.t_search = QLineEdit()
        self.t_search.setPlaceholderText("Tìm mẫu bài…")
        self.t_search.textChanged.connect(self._render_tpl_list)
        ll.addWidget(self.t_search)

        self.t_list = QListWidget()
        self.t_list.currentItemChanged.connect(self._on_tpl_selected)
        ll.addWidget(self.t_list, 1)

        lb_row = QHBoxLayout()
        b_new = QPushButton("Thêm mới")
        b_new.setObjectName("Primary")
        b_new.setIcon(icons.make_icon("plus", "#FFFFFF", 15))
        b_new.clicked.connect(self._new_template)
        b_del = QPushButton()
        b_del.setObjectName("Danger")
        b_del.setIcon(icons.make_icon("trash", "#FDA4AF", 15))
        b_del.setFixedWidth(40)
        b_del.setToolTip("Xóa mẫu đang chọn")
        b_del.clicked.connect(self._delete_template)
        lb_row.addWidget(b_new, 1)
        lb_row.addWidget(b_del)
        ll.addLayout(lb_row)
        split.addWidget(left_card)

        # Right: editor + preview
        right_card = make_card()
        rl = QVBoxLayout(right_card)
        rl.setContentsMargins(18, 16, 18, 16)
        rl.setSpacing(10)

        name_row = QHBoxLayout()
        self.ed_tname = QLineEdit()
        self.ed_tname.setPlaceholderText("Tên mẫu bài…")
        self.ck_tactive = QCheckBox("Đang bật")
        self.ck_tpinned = QCheckBox("Ghim (chế độ 1 mẫu)")
        name_row.addWidget(self.ed_tname, 1)
        name_row.addWidget(self.ck_tactive)
        name_row.addWidget(self.ck_tpinned)
        rl.addLayout(name_row)

        # Variable chips row
        var_wrap = QWidget()
        self._var_row = QHBoxLayout(var_wrap)
        self._var_row.setContentsMargins(0, 0, 0, 0)
        self._var_row.setSpacing(6)
        rl.addWidget(var_wrap)

        self.ed_tbody = QPlainTextEdit()
        self.ed_tbody.setPlaceholderText("Nội dung bài đăng… Dùng {server_name}, {version}, {discord}, {website} hoặc xoay chữ {từ 1|từ 2}.")
        self.ed_tbody.textChanged.connect(self._update_preview)
        rl.addWidget(self.ed_tbody, 2)

        # Image & poll compact row
        extra = QHBoxLayout()
        extra.setSpacing(8)
        self.ed_timg = QLineEdit()
        self.ed_timg.setPlaceholderText("Ảnh riêng cho mẫu này (để trống = dùng ảnh ngẫu nhiên/mặc định)")
        b_pick = QPushButton("Chọn ảnh…")
        b_pick.clicked.connect(self._pick_tpl_image)
        b_clr = QPushButton("Bỏ")
        b_clr.setObjectName("Ghost")
        b_clr.clicked.connect(lambda: self.ed_timg.clear())
        extra.addWidget(make_label("Ảnh:", "Muted"))
        extra.addWidget(self.ed_timg, 1)
        extra.addWidget(b_pick)
        extra.addWidget(b_clr)
        rl.addLayout(extra)

        poll_row = QHBoxLayout()
        self.ed_poll_q = QLineEdit()
        self.ed_poll_q.setPlaceholderText("Câu hỏi khảo sát (tùy chọn)")
        self.ed_poll_o = QLineEdit()
        self.ed_poll_o.setPlaceholderText("Lựa chọn (cách nhau dấu ;)")
        poll_row.addWidget(self.ed_poll_q, 1)
        poll_row.addWidget(self.ed_poll_o, 1)
        rl.addLayout(poll_row)

        # Live preview card
        pv_card = make_card(soft=True)
        pl = QVBoxLayout(pv_card)
        pl.setContentsMargins(12, 10, 12, 10)
        pl.setSpacing(4)
        ph = QHBoxLayout()
        ph.addWidget(make_label("XEM TRƯỚC TRỰC TIẾP", "SectionTitle"))
        self.chip_spin = Chip("", "cyan")
        ph.addWidget(self.chip_spin)
        ph.addStretch()
        b_roll = QPushButton("Đổi biến thể")
        b_roll.setObjectName("Ghost")
        b_roll.clicked.connect(self._update_preview)
        ph.addWidget(b_roll)
        pl.addLayout(ph)
        self.lbl_preview = QLabel("")
        self.lbl_preview.setWordWrap(True)
        self.lbl_preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_preview.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
        pl.addWidget(self.lbl_preview)
        rl.addWidget(pv_card, 1)

        foot = QHBoxLayout()
        self.lbl_tmeta = make_label("", "Muted")
        foot.addWidget(self.lbl_tmeta)
        foot.addStretch()
        b_save = QPushButton("Lưu mẫu bài")
        b_save.setObjectName("Primary")
        b_save.setIcon(icons.make_icon("check", "#FFFFFF", 15))
        b_save.clicked.connect(self._save_template)
        foot.addWidget(b_save)
        rl.addLayout(foot)

        split.addWidget(right_card)
        split.setStretchFactor(1, 1)
        lay.addWidget(split, 1)

        self._templates: list[Template] = []
        return w

    def _rebuild_var_chips(self):
        while self._var_row.count():
            it = self._var_row.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self._var_row.addWidget(make_label("Chèn:", "Muted"))
        vars_map = self.ctx.cfg.variables()
        keys = list(vars_map.keys())[:8]
        for k in ("server_name", "version", "discord", "website"):
            if k not in keys:
                keys.append(k)
        for k in keys:
            b = QPushButton("{" + k + "}")
            b.setObjectName("ChipBtn")
            b.clicked.connect(lambda _, key=k: self.ed_tbody.insertPlainText("{" + key + "}"))
            self._var_row.addWidget(b)
        bs = QPushButton("{a|b}")
        bs.setObjectName("ChipBtn")
        bs.clicked.connect(lambda: self.ed_tbody.insertPlainText("{từ 1|từ 2}"))
        self._var_row.addWidget(bs)
        self._var_row.addStretch()

    def _refresh_templates(self):
        c = self.ctx.cfg
        self.cmb_cap_mode.blockSignals(True)
        idx = self.cmb_cap_mode.findData(c.caption_mode)
        self.cmb_cap_mode.setCurrentIndex(max(0, idx))
        self.cmb_cap_mode.blockSignals(False)
        self.ck_spin.blockSignals(True)
        self.ck_spin.setChecked(bool(c.caption_spin))
        self.ck_spin.blockSignals(False)
        self._rebuild_var_chips()
        self._templates = self.ctx.db.list_templates()
        self._render_tpl_list()

    def _render_tpl_list(self):
        q = self.t_search.text().strip().lower()
        self.t_list.blockSignals(True)
        self.t_list.clear()
        sel_row = -1
        for t in self._templates:
            if q and q not in t.name.lower() and q not in t.body.lower():
                continue
            prefix = "● " if t.active else "○ "
            pin = " [Ghim]" if t.id == self.ctx.cfg.pinned_template_id else ""
            it = QListWidgetItem(f"{prefix}{t.name}{pin}\n   dùng {t.use_count} lần")
            it.setData(Qt.UserRole, t.id)
            if not t.active:
                it.setForeground(Qt.gray)
            self.t_list.addItem(it)
            if t.id == self._cur_id:
                sel_row = self.t_list.count() - 1
        self.t_list.blockSignals(False)
        if sel_row >= 0:
            self.t_list.setCurrentRow(sel_row)
        elif self.t_list.count() and self._cur_id is None:
            self.t_list.setCurrentRow(0)

    def _on_tpl_selected(self, cur, _prev):
        if not cur:
            return
        tid = cur.data(Qt.UserRole)
        t = self.ctx.db.get_template(tid)
        if not t:
            return
        self._cur_id = t.id
        self.ed_tname.setText(t.name)
        self.ed_tbody.setPlainText(t.body)
        self.ed_timg.setText(t.image_path)
        self.ed_poll_q.setText(t.poll_question)
        self.ed_poll_o.setText(t.poll_options)
        self.ck_tactive.setChecked(bool(t.active))
        self.ck_tpinned.setChecked(t.id == self.ctx.cfg.pinned_template_id)
        self.lbl_tmeta.setText(f"ID #{t.id} · Đã dùng {t.use_count} lần")
        self._update_preview()

    def _update_preview(self):
        body = self.ed_tbody.toPlainText()
        if not body.strip():
            self.lbl_preview.setText("Nhập nội dung để xem trước.")
            self.chip_spin.set_tone("muted", "Trống")
            return
        if templating.has_spin(body):
            groups, combos = templating.spin_stats(body)
            self.chip_spin.set_tone("cyan", f"{groups} cụm xoay · {combos} biến thể")
        else:
            self.chip_spin.set_tone("muted", "Không có spin")
        try:
            vars_map = templating.build_variables(self.ctx.cfg, Group(name="Nhóm mẫu", url="https://facebook.com"))
            rendered = templating.render(body, vars_map, spin=bool(self.ctx.cfg.caption_spin))
            miss = templating.unknown_placeholders(body)
            warn = f"\n\n⚠ Biến chưa rõ: {', '.join(miss)}" if miss else ""
            self.lbl_preview.setText(rendered[:600] + ("…" if len(rendered) > 600 else "") + warn)
        except Exception as e:
            self.lbl_preview.setText(f"Lỗi xem trước: {e}")

    def _new_template(self):
        n = len(self._templates) + 1
        t = self.ctx.db.add_template(f"Mẫu #{n}", "Chào mọi người! {server_name} {version}\nDiscord: {discord}")
        self._cur_id = t.id
        self._refresh_templates()
        self.ctx.notify(f"Đã tạo '{t.name}'.", "success")

    def _save_template(self):
        if self._cur_id is None:
            return self._new_template()
        name = self.ed_tname.text().strip() or f"Mẫu #{self._cur_id}"
        body = self.ed_tbody.toPlainText()
        self.ctx.db.update_template(
            self._cur_id,
            name=name,
            body=body,
            image_path=self.ed_timg.text().strip(),
            active=self.ck_tactive.isChecked(),
            poll_question=self.ed_poll_q.text().strip(),
            poll_options=self.ed_poll_o.text().strip(),
        )
        if self.ck_tpinned.isChecked():
            self.ctx.cfg.pinned_template_id = self._cur_id
            self.ctx.save_config()
        elif self.ctx.cfg.pinned_template_id == self._cur_id:
            self.ctx.cfg.pinned_template_id = 0
            self.ctx.save_config()
        self._refresh_templates()
        self.ctx.notify(f"Đã lưu mẫu '{name}'.", "success")

    def _delete_template(self):
        if self._cur_id is None:
            return
        if QMessageBox.question(self, "Xóa mẫu", "Xóa mẫu bài đang chọn?") != QMessageBox.Yes:
            return
        self.ctx.db.delete_template(self._cur_id)
        self._cur_id = None
        self.ed_tname.clear()
        self.ed_tbody.clear()
        self._refresh_templates()
        self.ctx.notify("Đã xóa mẫu bài.", "info")

    def _pick_tpl_image(self):
        f, _ = QFileDialog.getOpenFileName(self, "Chọn ảnh", str(images_dir()), "Ảnh (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.ed_timg.setText(f)

    def _save_cap_prefs(self):
        self.ctx.cfg.caption_mode = str(self.cmb_cap_mode.currentData())
        self.ctx.cfg.caption_spin = self.ck_spin.isChecked()
        self.ctx.save_config()
        self._update_preview()

    def _add_spin_sample(self):
        t = self.ctx.db.add_template(SPIN_SAMPLE_NAME, SPIN_SAMPLE_BODY)
        self._cur_id = t.id
        self._refresh_templates()
        self.ctx.notify("Đã nạp mẫu xoay chữ gợi ý.", "success")

    def _load_vn_captions(self):
        existing = {t.name for t in self.ctx.db.list_templates()}
        added = 0
        for t in captions_vn.caption_templates():
            if t.name not in existing:
                self.ctx.db.add_template(t.name, t.body, active=True)
                added += 1
        self._refresh_templates()
        self.ctx.notify(f"Đã nạp {added} caption VN mới.", "success")

    # ================================================================
    # TAB 2: THƯ VIỆN ẢNH
    # ================================================================
    @staticmethod
    def _make_placeholder_icon() -> QIcon:
        pm = QPixmap(196, 124)
        pm.fill(QColor(theme.INPUT))
        return QIcon(pm)

    @staticmethod
    def _to_canvas_icon(img: QImage) -> QIcon:
        canvas = QPixmap(196, 124)
        canvas.fill(QColor(theme.INPUT))
        pm = QPixmap.fromImage(img)
        if not pm.isNull():
            painter = QPainter(canvas)
            painter.drawPixmap(
                (196 - pm.width()) // 2,
                (124 - pm.height()) // 2,
                pm,
            )
            painter.end()
        return QIcon(canvas)

    def _build_images_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(10)

        bar_card = make_card(soft=True)
        bl = QHBoxLayout(bar_card)
        bl.setContentsMargins(14, 10, 14, 10)
        bl.setSpacing(10)
        self.ck_shuffle_img = QCheckBox("Xáo trộn ảnh giữa các bài")
        self.ck_shuffle_img.toggled.connect(self._save_img_prefs)
        bl.addWidget(self.ck_shuffle_img)
        bl.addWidget(make_label("Không lặp lại trong:", "Muted"))
        self.sp_img_repeat = QSpinBox()
        self.sp_img_repeat.setRange(0, 50)
        self.sp_img_repeat.setSuffix(" bài")
        self.sp_img_repeat.valueChanged.connect(self._save_img_prefs)
        bl.addWidget(self.sp_img_repeat)
        bl.addStretch()

        self.btn_img_def = QPushButton("Đặt mặc định")
        self.btn_img_def.setEnabled(False)
        self.btn_img_def.clicked.connect(self._toggle_selected_default)
        self.btn_img_del = QPushButton("Xóa đã chọn")
        self.btn_img_del.setObjectName("Danger")
        self.btn_img_del.setIcon(icons.make_icon("trash", "#FDA4AF", 14))
        self.btn_img_del.setEnabled(False)
        self.btn_img_del.clicked.connect(self._delete_selected_images)
        b_open = QPushButton("Mở thư mục")
        b_open.setIcon(icons.make_icon("folder", theme.TEXT, 15))
        b_open.clicked.connect(lambda: os.startfile(str(images_dir())))
        b_add = QPushButton("Thêm ảnh")
        b_add.setObjectName("Primary")
        b_add.setIcon(icons.make_icon("plus", "#FFFFFF", 15))
        b_add.clicked.connect(self._add_images)
        for b in (self.btn_img_def, self.btn_img_del, b_open, b_add):
            bl.addWidget(b)
        lay.addWidget(bar_card)

        self.lbl_img_count = make_label("", "Muted")
        lay.addWidget(self.lbl_img_count)

        self.img_list = QListWidget()
        self.img_list.setViewMode(QListWidget.IconMode)
        self.img_list.setResizeMode(QListWidget.Adjust)
        self.img_list.setMovement(QListWidget.Static)
        self.img_list.setUniformItemSizes(True)
        self.img_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.img_list.setIconSize(QSize(196, 124))
        self.img_list.setGridSize(QSize(218, 166))
        self.img_list.setSpacing(10)
        self.img_list.setWordWrap(False)
        self.img_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.img_list.customContextMenuRequested.connect(self._show_img_menu)
        self.img_list.itemSelectionChanged.connect(self._on_img_selection_changed)
        self.img_list.itemDoubleClicked.connect(lambda it: self._set_default_image(str(it.data(Qt.UserRole))))
        self.img_list.setStyleSheet(
            f"QListWidget {{ background: {theme.INPUT}; border: 1px solid {theme.BORDER}; border-radius: 12px; padding: 10px; }}"
            f"QListWidget::item {{ background: {theme.CARD}; border: 1px solid {theme.BORDER}; border-radius: 12px; padding: 6px; color: {theme.TEXT_SOFT}; font-size: 11px; }}"
            f"QListWidget::item:hover {{ border-color: {theme.BORDER_BRIGHT}; background: {theme.CARD_ALT}; }}"
            f"QListWidget::item:selected {{ border: 1px solid {theme.CYAN}; background: #201742; color: #FFFFFF; }}"
        )
        self._del_shortcut = QShortcut(QKeySequence.Delete, self.img_list)
        self._del_shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        self._del_shortcut.activated.connect(self._delete_selected_images)
        lay.addWidget(self.img_list, 1)
        return w

    def _on_img_selection_changed(self):
        sel = self.img_list.selectedItems()
        n = len(sel)
        self.btn_img_def.setEnabled(n >= 1)
        self.btn_img_del.setEnabled(n >= 1)
        self.btn_img_del.setText(f"Xóa đã chọn ({n})" if n > 1 else "Xóa đã chọn")
        if n >= 1:
            p = str(sel[-1].data(Qt.UserRole))
            is_def = p == self.ctx.cfg.default_image_path
            self.btn_img_def.setText("Bỏ mặc định" if is_def else "Đặt mặc định")
            self.btn_img_def.setObjectName("Cyan" if is_def else "")
        else:
            self.btn_img_def.setText("Đặt mặc định")
            self.btn_img_def.setObjectName("")
        self.btn_img_def.style().unpolish(self.btn_img_def)
        self.btn_img_def.style().polish(self.btn_img_def)

    def _show_img_menu(self, pos):
        it = self.img_list.itemAt(pos)
        if not it:
            return
        if not it.isSelected():
            self.img_list.clearSelection()
            it.setSelected(True)
        path_str = str(it.data(Qt.UserRole))
        is_def = path_str == self.ctx.cfg.default_image_path
        menu = QMenu(self)
        act_def = menu.addAction("Bỏ ảnh mặc định" if is_def else "Đặt làm ảnh mặc định")
        act_def.triggered.connect(lambda: self._set_default_image(path_str))
        n = len(self.img_list.selectedItems())
        act_del = menu.addAction(f"Xóa {n} ảnh đã chọn" if n > 1 else "Xóa ảnh này")
        act_del.triggered.connect(self._delete_selected_images)
        menu.exec(self.img_list.viewport().mapToGlobal(pos))

    def _toggle_selected_default(self):
        sel = self.img_list.selectedItems()
        if not sel:
            return
        self._set_default_image(str(sel[-1].data(Qt.UserRole)))

    def _save_img_prefs(self):
        self.ctx.cfg.shuffle_images = self.ck_shuffle_img.isChecked()
        self.ctx.cfg.image_repeat_within = self.sp_img_repeat.value()
        self.ctx.save_config()

    def _sync_default_items(self):
        cur_def = self.ctx.cfg.default_image_path
        default_color = QColor(theme.CYAN)
        normal_color = QColor(theme.TEXT_SOFT)
        for path_str, it in self._img_items.items():
            name = Path(path_str).name
            if len(name) > 24:
                name = name[:23] + "…"
            is_def = path_str == cur_def
            it.setText(f"★ {name}" if is_def else name)
            it.setForeground(default_color if is_def else normal_color)
        self._on_img_selection_changed()

    def _on_thumb_ready(self, gen: int, path_str: str, key: tuple[str, int, int], img: QImage):
        if gen != self._thumb_gen:
            return
        icon = self._to_canvas_icon(img)
        if len(self._thumb_cache) >= 500:
            self._thumb_cache.pop(next(iter(self._thumb_cache)))
        self._thumb_cache[key] = icon
        it = self._img_items.get(path_str)
        if it is not None:
            it.setIcon(icon)

    def _refresh_images(self):
        self.ck_shuffle_img.blockSignals(True)
        self.ck_shuffle_img.setChecked(bool(self.ctx.cfg.shuffle_images))
        self.ck_shuffle_img.blockSignals(False)
        self.sp_img_repeat.blockSignals(True)
        self.sp_img_repeat.setValue(int(self.ctx.cfg.image_repeat_within))
        self.sp_img_repeat.blockSignals(False)

        imgs = list_images()
        entries: list[tuple[Path, tuple[str, int, int]]] = []
        for p in imgs:
            try:
                st = p.stat()
                entries.append((p, (str(p), st.st_mtime_ns, st.st_size)))
            except OSError:
                continue

        self.lbl_img_count.setText(
            f"{len(entries)} ảnh trong {images_dir()}  ·  Chọn nhiều bằng Ctrl/Shift · Nhấp đúp để đặt mặc định"
        )

        sig = [k for _, k in entries]
        if sig == self._img_sig and self._img_items:
            self._sync_default_items()
            return

        self._thumb_gen += 1
        gen = self._thumb_gen
        self._img_sig = sig
        self._img_items.clear()

        self.img_list.setUpdatesEnabled(False)
        self.img_list.clear()
        to_load: list[tuple[str, int, int]] = []
        cur_def = self.ctx.cfg.default_image_path
        for path, key in entries:
            path_str = key[0]
            name = path.name
            if len(name) > 24:
                name = name[:23] + "…"
            is_def = path_str == cur_def
            icon = self._thumb_cache.get(key)
            if icon is None:
                icon = self._placeholder_icon
                to_load.append(key)
            it = QListWidgetItem(icon, f"★ {name}" if is_def else name)
            it.setData(Qt.UserRole, path_str)
            it.setToolTip(path_str)
            it.setTextAlignment(Qt.AlignHCenter | Qt.AlignBottom)
            it.setForeground(QColor(theme.CYAN if is_def else theme.TEXT_SOFT))
            self.img_list.addItem(it)
            self._img_items[path_str] = it
        self.img_list.setUpdatesEnabled(True)
        self._on_img_selection_changed()

        if to_load:
            def _worker(jobs: list[tuple[str, int, int]], my_gen: int):
                for key in jobs:
                    if my_gen != self._thumb_gen:
                        return
                    p_str = key[0]
                    try:
                        reader = QImageReader(p_str)
                        reader.setAutoTransform(True)
                        sz = reader.size()
                        if sz.isValid():
                            reader.setScaledSize(sz.scaled(196, 124, Qt.KeepAspectRatio))
                        img = reader.read()
                        if not img.isNull() and my_gen == self._thumb_gen:
                            self._thumb_sig.ready.emit(my_gen, p_str, key, img)
                    except Exception:
                        continue

            threading.Thread(target=_worker, args=(to_load, gen), daemon=True).start()

    def _add_images(self):
        fs, _ = QFileDialog.getOpenFileNames(self, "Chọn ảnh", "", "Ảnh (*.png *.jpg *.jpeg *.webp)")
        if not fs:
            return
        dest = images_dir()
        for f in fs:
            p = Path(f)
            target = dest / p.name
            n = 1
            while target.exists():
                target = dest / f"{p.stem}-{n}{p.suffix}"
                n += 1
            shutil.copy2(p, target)
        self._img_sig = []
        self._refresh_images()
        self.ctx.notify(f"Đã thêm {len(fs)} ảnh.", "success")

    def _set_default_image(self, path: str):
        self.ctx.cfg.default_image_path = "" if self.ctx.cfg.default_image_path == path else path
        self.ctx.save_config()
        self._sync_default_items()

    def _delete_selected_images(self):
        sel = self.img_list.selectedItems()
        if not sel:
            return
        n = len(sel)
        msg = f"Xóa vĩnh viễn ảnh '{Path(str(sel[0].data(Qt.UserRole))).name}'?" if n == 1 else f"Xóa vĩnh viễn {n} ảnh đã chọn?"
        if QMessageBox.question(self, "Xóa ảnh", msg) != QMessageBox.Yes:
            return
        removed = 0
        removed_paths: set[str] = set()
        self.img_list.setUpdatesEnabled(False)
        for it in sel:
            p_str = str(it.data(Qt.UserRole))
            try:
                p = Path(p_str)
                if p.exists():
                    p.unlink()
                row = self.img_list.row(it)
                if row >= 0:
                    self.img_list.takeItem(row)
                self._img_items.pop(p_str, None)
                removed_paths.add(p_str)
                if self.ctx.cfg.default_image_path == p_str:
                    self.ctx.cfg.default_image_path = ""
                    self.ctx.save_config()
                removed += 1
            except Exception as e:
                self.ctx.notify(f"Không xóa được: {e}", "error")
        self.img_list.setUpdatesEnabled(True)
        if removed_paths:
            self._thumb_cache = {k: v for k, v in self._thumb_cache.items() if k[0] not in removed_paths}
            self._img_sig = [k for k in self._img_sig if k[0] not in removed_paths]
        self.lbl_img_count.setText(
            f"{self.img_list.count()} ảnh trong {images_dir()}  ·  Chọn nhiều bằng Ctrl/Shift · Nhấp đúp để đặt mặc định"
        )
        self._on_img_selection_changed()
        if removed:
            self.ctx.notify(f"Đã xóa {removed} ảnh.", "info")

    # ================================================================
    # TAB 3: BIẾN NỘI DUNG
    # ================================================================
    def _build_vars_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(12)

        card = make_card()
        form = QFormLayout(card)
        form.setContentsMargins(22, 20, 22, 20)
        form.setSpacing(12)

        self.v_server = QLineEdit()
        self.v_ver = QLineEdit()
        self.v_discord = QLineEdit()
        self.v_web = QLineEdit()
        self.v_extra = QPlainTextEdit()
        self.v_extra.setPlaceholderText("Mỗi dòng: key=value\nVD: event=Đua build cuối tuần")
        self.v_extra.setMaximumHeight(160)

        form.addRow("Tên máy chủ  {server_name}", self.v_server)
        form.addRow("Phiên bản  {version}", self.v_ver)
        form.addRow("Link Discord  {discord}", self.v_discord)
        form.addRow("Website  {website}", self.v_web)
        form.addRow("Biến thêm (key=value)", self.v_extra)

        b_save = QPushButton("Lưu biến nội dung")
        b_save.setObjectName("Primary")
        b_save.setIcon(icons.make_icon("check", "#FFFFFF", 15))
        b_save.clicked.connect(self._save_vars)
        form.addRow("", b_save)
        lay.addWidget(card)
        lay.addWidget(make_label("Mọi thay đổi áp dụng ngay vào mẫu bài và phần xem trước.", "Muted"))
        lay.addStretch()
        return w

    def _refresh_vars(self):
        c = self.ctx.cfg
        self.v_server.setText(c.server_name)
        self.v_ver.setText(c.server_version)
        self.v_discord.setText(c.discord_url)
        self.v_web.setText(c.website_url)
        self.v_extra.setPlainText("\n".join(f"{k}={v}" for k, v in (c.extra_vars or {}).items()))

    def _save_vars(self):
        c = self.ctx.cfg
        c.server_name = self.v_server.text().strip()
        c.server_version = self.v_ver.text().strip()
        c.discord_url = self.v_discord.text().strip()
        c.website_url = self.v_web.text().strip()
        extra = {}
        for line in self.v_extra.toPlainText().splitlines():
            if "=" in line:
                k, _, v = line.partition("=")
                k = k.strip()
                if k:
                    extra[k] = v.strip()
        c.extra_vars = extra
        self.ctx.on_config_changed()
        self._rebuild_var_chips()
