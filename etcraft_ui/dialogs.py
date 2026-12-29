"""Confirmation & review dialogs wired identically to PostEngine.resolve_confirm."""
from __future__ import annotations

import os
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from etcraft_poster.core.engine import ConfirmAction
from etcraft_poster.models import PRIVACY_LABEL

from . import icons, theme
from .widgets import Chip, make_divider, make_label


class ConfirmDialog(QDialog):
    """Post confirmation dialog: approve / edit / skip / abort."""

    resolved = Signal(int, str, str)  # request_id, action, text

    def __init__(self, payload: dict, parent=None):
        super().__init__(parent)
        self.payload = payload
        self.request_id = int(payload.get("request_id", 0))
        self._done = False
        self._edited = False
        self._orig_body = str(payload.get("body", ""))
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Xác nhận đăng bài")
        self.setModal(False)
        self.setMinimumSize(640, 520)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        head = QHBoxLayout()
        head.addWidget(make_label("Xác nhận trước khi đăng", "PageTitle"))
        head.addStretch()
        acc = str(payload.get("account", "") or "mặc định")
        head.addWidget(Chip(f"Tài khoản: {acc}", "purple"))
        lay.addLayout(head)

        gname = str(payload.get("group_name", "") or "")
        gurl = str(payload.get("group_url", "") or "")
        tpl = str(payload.get("template_name", "") or "")
        meta = QLabel(
            f'Nhóm: <a style="color:{theme.CYAN}" href="{gurl}"><b>{gname or gurl}</b></a>'
            + (f"  ·  Mẫu: <b>{tpl}</b>" if tpl else "")
        )
        meta.setTextInteractionFlags(Qt.TextBrowserInteraction)
        meta.setOpenExternalLinks(True)
        meta.setWordWrap(True)
        lay.addWidget(meta)

        if not payload.get("group_allows_posts", True):
            warn = QFrame()
            warn.setStyleSheet(
                f"background:{theme.WARN_BG}; border:1px solid #6B4F14; border-radius:10px;"
            )
            wl = QHBoxLayout(warn)
            wl.setContentsMargins(10, 8, 10, 8)
            ic = QLabel()
            ic.setPixmap(icons.svg_pixmap("alert", theme.WARN, 16))
            wl.addWidget(ic)
            t = QLabel("Nhóm này chưa đánh dấu 'Cho phép đăng'. Kiểm tra nội quy trước khi bấm Đăng.")
            t.setWordWrap(True)
            t.setStyleSheet(f"color:{theme.WARN}; font-weight:600; font-size:12px;")
            wl.addWidget(t, 1)
            lay.addWidget(warn)

        body_row = QHBoxLayout()
        body_row.setSpacing(12)
        self.editor = QPlainTextEdit(self._orig_body)
        self.editor.setPlaceholderText("Nội dung bài đăng…")
        self.editor.textChanged.connect(self._on_edited)
        body_row.addWidget(self.editor, 1)

        img_path = str(payload.get("image_path", "") or "")
        if img_path and os.path.isfile(img_path):
            pm = QPixmap(img_path)
            if not pm.isNull():
                box = QFrame()
                box.setObjectName("CardSoft")
                box.setFixedWidth(200)
                bl = QVBoxLayout(box)
                bl.setContentsMargins(8, 8, 8, 8)
                bl.addWidget(make_label("Ảnh đính kèm", "SectionTitle"))
                il = QLabel()
                il.setAlignment(Qt.AlignCenter)
                il.setPixmap(pm.scaled(180, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                il.setToolTip(img_path)
                bl.addWidget(il, 1)
                body_row.addWidget(box)
        lay.addLayout(body_row, 1)

        poll = str(payload.get("poll", "") or "").strip()
        if poll:
            pl = make_label(f"Khảo sát: {poll}", "Muted")
            pl.setWordWrap(True)
            lay.addWidget(pl)

        lay.addWidget(make_divider())

        foot = QHBoxLayout()
        self.countdown = make_label("", "Muted")
        foot.addWidget(self.countdown)
        foot.addStretch()

        self.btn_reset = QPushButton("Hoàn tác sửa")
        self.btn_reset.setObjectName("Ghost")
        self.btn_reset.clicked.connect(lambda: self.editor.setPlainText(self._orig_body))
        foot.addWidget(self.btn_reset)

        self.btn_abort = QPushButton("Hủy cả lượt")
        self.btn_abort.setObjectName("Danger")
        self.btn_abort.clicked.connect(lambda: self._finish(ConfirmAction.ABORT))
        foot.addWidget(self.btn_abort)

        self.btn_skip = QPushButton("Bỏ qua nhóm")
        self.btn_skip.clicked.connect(lambda: self._finish(ConfirmAction.SKIP))
        foot.addWidget(self.btn_skip)

        self.btn_post = QPushButton("Đăng bài")
        self.btn_post.setObjectName("Primary")
        self.btn_post.setIcon(icons.make_icon("check", "#FFFFFF", 16))
        self.btn_post.setMinimumWidth(132)
        self.btn_post.clicked.connect(self._on_approve)
        foot.addWidget(self.btn_post)
        lay.addLayout(foot)

        self._left = int(payload.get("timeout_s", 0) or 0)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        if self._left > 0:
            self.countdown.setText(f"Tự bỏ qua sau {self._left}s")
            self._timer.start()

    def _on_edited(self):
        self._edited = self.editor.toPlainText() != self._orig_body
        self.btn_post.setText("Đăng (đã sửa)" if self._edited else "Đăng bài")

    def _on_approve(self):
        action = ConfirmAction.EDIT if self._edited else ConfirmAction.APPROVE
        self._finish(action)

    def _tick(self):
        self._left -= 1
        self.countdown.setText(f"Tự bỏ qua sau {max(0, self._left)}s")
        if self._left <= 0:
            self._finish(ConfirmAction.SKIP)

    def _finish(self, action: ConfirmAction):
        if self._done:
            return
        self._done = True
        self._timer.stop()
        text = self.editor.toPlainText() if action == ConfirmAction.EDIT else ""
        self.resolved.emit(self.request_id, action.value, text)
        self.accept()

    def closeEvent(self, event):
        if not self._done:
            self._done = True
            self._timer.stop()
            self.resolved.emit(self.request_id, ConfirmAction.SKIP.value, "")
        super().closeEvent(event)


class EngageReviewDialog(QDialog):
    """Review dialog for drafted engagement comment."""

    resolved = Signal(int, str, str)

    def __init__(self, payload: dict, parent=None):
        super().__init__(parent)
        self.request_id = int(payload.get("request_id", 0))
        self._done = False
        self._orig = str(payload.get("draft", "") or "")
        self._edited = False
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Duyệt bình luận tương tác")
        self.setMinimumSize(600, 460)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)

        head = QHBoxLayout()
        head.addWidget(make_label("Duyệt bình luận", "PageTitle"))
        head.addStretch()
        used = payload.get("used_today", 0)
        cap = payload.get("daily_cap", 0)
        head.addWidget(Chip(f"Hôm nay {used}/{cap}", "cyan"))
        lay.addLayout(head)

        gname = str(payload.get("group_name", ""))
        author = str(payload.get("author", ""))
        purl = str(payload.get("post_url", ""))
        meta = QLabel(
            f'Nhóm: <b>{gname}</b>' + (f"  ·  Tác giả: <b>{author}</b>" if author else "")
            + (f'  ·  <a style="color:{theme.CYAN}" href="{purl}">Mở bài viết</a>' if purl else "")
        )
        meta.setTextInteractionFlags(Qt.TextBrowserInteraction)
        meta.setOpenExternalLinks(True)
        meta.setWordWrap(True)
        lay.addWidget(meta)

        post_text = str(payload.get("post_text", "") or "").strip()
        if post_text:
            pf = QFrame()
            pf.setObjectName("CardSoft")
            pl = QVBoxLayout(pf)
            pl.setContentsMargins(12, 10, 12, 10)
            pl.addWidget(make_label("NỘI DUNG BÀI GỐC", "SectionTitle"))
            pt = QLabel(post_text[:500] + ("…" if len(post_text) > 500 else ""))
            pt.setWordWrap(True)
            pt.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
            pl.addWidget(pt)
            lay.addWidget(pf)

        lay.addWidget(make_label("BÌNH LUẬN DỰ KIẾN", "SectionTitle"))
        self.editor = QPlainTextEdit(self._orig)
        self.editor.textChanged.connect(lambda: setattr(self, "_edited", self.editor.toPlainText() != self._orig))
        lay.addWidget(self.editor, 1)

        foot = QHBoxLayout()
        foot.addStretch()
        b_abort = QPushButton("Dừng phiên")
        b_abort.setObjectName("Danger")
        b_abort.clicked.connect(lambda: self._finish(ConfirmAction.ABORT))
        b_skip = QPushButton("Bỏ qua bài")
        b_skip.clicked.connect(lambda: self._finish(ConfirmAction.SKIP))
        b_ok = QPushButton("Gửi bình luận")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(lambda: self._finish(ConfirmAction.EDIT if self._edited else ConfirmAction.APPROVE))
        for b in (b_abort, b_skip, b_ok):
            foot.addWidget(b)
        lay.addLayout(foot)

    def _finish(self, action: ConfirmAction):
        if self._done:
            return
        self._done = True
        text = self.editor.toPlainText() if action == ConfirmAction.EDIT else ""
        self.resolved.emit(self.request_id, action.value, text)
        self.accept()

    def closeEvent(self, event):
        if not self._done:
            self._done = True
            self.resolved.emit(self.request_id, ConfirmAction.SKIP.value, "")
        super().closeEvent(event)


class JoinReviewDialog(QDialog):
    """Confirmation dialog for group join requests or screening questions."""

    resolved = Signal(int, str, str)

    def __init__(self, payload: dict, parent=None):
        super().__init__(parent)
        self.request_id = int(payload.get("request_id", 0))
        self._done = False
        kind = str(payload.get("kind", "") or "")
        is_q = kind == "join_questions"
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Câu hỏi xét duyệt nhóm" if is_q else "Xác nhận xin vào nhóm")
        self.setMinimumSize(540, 340)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        head = QHBoxLayout()
        head.addWidget(make_label("Câu hỏi xét duyệt" if is_q else "Xác nhận tham gia", "PageTitle"))
        head.addStretch()
        priv = PRIVACY_LABEL.get(str(payload.get("privacy", "unknown")), "Chưa rõ")
        head.addWidget(Chip(priv, "warn" if is_q else "cyan"))
        lay.addLayout(head)

        gname = str(payload.get("group_name", ""))
        acc = str(payload.get("account", "") or "mặc định")
        lay.addWidget(make_label(f"Nhóm: {gname}  ·  Tài khoản: {acc}", "Soft"))

        detail = str(payload.get("detail", "") or "")
        qs = payload.get("questions") or []
        if qs:
            box = QFrame()
            box.setObjectName("CardSoft")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(12, 10, 12, 10)
            bl.addWidget(make_label("CÂU HỎI TỪ NHÓM", "SectionTitle"))
            for q in qs:
                ql = QLabel(f"• {q}")
                ql.setWordWrap(True)
                bl.addWidget(ql)
            lay.addWidget(box)
        if detail:
            dl = make_label(detail, "Muted")
            dl.setWordWrap(True)
            lay.addWidget(dl)

        if is_q:
            note = make_label(
                "Hãy tự trả lời câu hỏi trên cửa sổ trình duyệt, sau đó bấm 'Tiếp tục'.",
                "Soft",
            )
            note.setWordWrap(True)
            lay.addWidget(note)

        lay.addStretch()
        foot = QHBoxLayout()
        self.countdown = make_label("", "Muted")
        foot.addWidget(self.countdown)
        foot.addStretch()
        b_abort = QPushButton("Dừng phiên")
        b_abort.setObjectName("Danger")
        b_abort.clicked.connect(lambda: self._finish(ConfirmAction.ABORT))
        b_skip = QPushButton("Bỏ qua nhóm")
        b_skip.clicked.connect(lambda: self._finish(ConfirmAction.SKIP))
        b_ok = QPushButton("Tiếp tục" if is_q else "Gửi yêu cầu")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(lambda: self._finish(ConfirmAction.APPROVE))
        for b in (b_abort, b_skip, b_ok):
            foot.addWidget(b)
        lay.addLayout(foot)

        self._left = int(payload.get("timeout_s", 0) or 0)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        if self._left > 0:
            self.countdown.setText(f"Tự bỏ qua sau {self._left}s")
            self._timer.start()

    def _tick(self):
        self._left -= 1
        self.countdown.setText(f"Tự bỏ qua sau {max(0, self._left)}s")
        if self._left <= 0:
            self._finish(ConfirmAction.SKIP)

    def _finish(self, action: ConfirmAction):
        if self._done:
            return
        self._done = True
        self._timer.stop()
        self.resolved.emit(self.request_id, action.value, "")
        self.accept()

    def closeEvent(self, event):
        if not self._done:
            self._done = True
            self._timer.stop()
            self.resolved.emit(self.request_id, ConfirmAction.SKIP.value, "")
        super().closeEvent(event)
