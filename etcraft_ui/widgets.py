"""Reusable custom widgets: ArcProgress Ring, StatTile, Chip, ToggleSwitch,
MiniBarChart, FadeStack, ToastHost, SideDrawer, CommandPalette, BlockedBanner."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme


def make_card(soft: bool = False) -> QFrame:
    f = QFrame()
    f.setObjectName("CardSoft" if soft else "Card")
    return f


def make_label(text: str, obj_name: str = "") -> QLabel:
    lbl = QLabel(text)
    if obj_name:
        lbl.setObjectName(obj_name)
    return lbl


def make_divider() -> QFrame:
    d = QFrame()
    d.setObjectName("Divider")
    d.setFrameShape(QFrame.HLine)
    return d


class Chip(QLabel):
    TONES = {
        "ok": (theme.OK, theme.OK_BG, "#1E6352"),
        "warn": (theme.WARN, theme.WARN_BG, "#6B4F14"),
        "danger": (theme.DANGER, theme.DANGER_BG, "#732341"),
        "info": (theme.INFO, theme.INFO_BG, "#22437A"),
        "cyan": (theme.CYAN, "rgba(34,211,238,0.12)", "rgba(34,211,238,0.45)"),
        "purple": ("#C4B5FD", "rgba(124,58,237,0.18)", "rgba(168,85,247,0.45)"),
        "muted": (theme.MUTED, "#17122A", theme.BORDER),
    }

    def __init__(self, text: str = "", tone: str = "muted", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.set_tone(tone)

    def set_tone(self, tone: str, text: str | None = None):
        if text is not None:
            self.setText(text)
        fg, bg, bd = self.TONES.get(tone, self.TONES["muted"])
        self.setStyleSheet(
            f"background: {bg}; color: {fg}; border: 1px solid {bd}; "
            f"border-radius: 9px; padding: 2px 9px; font-size: 11px; font-weight: 700;"
        )


class BrandEmblem(QWidget):
    """App logo mark: loads assets/logo.png when present, else vector fallback."""

    def __init__(self, size: int = 38, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
        logo_path = base / "assets" / "logo.png"
        self._pixmap = QPixmap(str(logo_path)) if logo_path.exists() else QPixmap()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if not self._pixmap.isNull():
            clip = QPainterPath()
            clip.addRoundedRect(r, 10, 10)
            p.setClipPath(clip)
            scaled = self._pixmap.scaled(
                int(self.width()), int(self.height()),
                Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation,
            )
            p.drawPixmap(
                int((self.width() - scaled.width()) / 2),
                int((self.height() - scaled.height()) / 2),
                scaled,
            )
            return
        r = QRectF(2, 2, self.width() - 4, self.height() - 4)
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        grad.setColorAt(0.0, QColor(theme.PRIMARY_A))
        grad.setColorAt(1.0, QColor(theme.CYAN))
        p.setBrush(grad)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(r, 11, 11)
        p.setBrush(QColor("#FFFFFF"))
        w, h = self.width(), self.height()
        p.drawRoundedRect(QRectF(w * 0.28, h * 0.27, w * 0.44, h * 0.11), 2, 2)
        p.drawRoundedRect(QRectF(w * 0.28, h * 0.45, w * 0.32, h * 0.10), 2, 2)
        p.drawRoundedRect(QRectF(w * 0.28, h * 0.62, w * 0.44, h * 0.11), 2, 2)


class PulseDot(QWidget):
    def __init__(self, color: str = theme.MUTED, size: int = 10, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._active = False
        self._phase = 0.0
        self.setFixedSize(size + 6, size + 6)
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_status(self, color: str, active: bool = False):
        self._color = QColor(color)
        self._active = active
        self.update()

    def _tick(self):
        if self._active:
            self._phase = (self._phase + 0.08) % 1.0
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QRectF(0, 0, self.width(), self.height()).center()
        if self._active:
            halo = QColor(self._color)
            halo.setAlphaF(max(0.0, 0.45 * (1.0 - self._phase)))
            p.setBrush(halo)
            p.setPen(Qt.NoPen)
            rad = 4.0 + self._phase * 4.5
            p.drawEllipse(c, rad, rad)
        p.setBrush(self._color)
        p.setPen(Qt.NoPen)
        p.drawEllipse(c, 4.0, 4.0)


class ToggleSwitch(QPushButton):
    """Compact pill toggle switch."""

    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(44, 24)
        self.setStyleSheet("background: transparent; border: none;")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if self.isChecked():
            grad = QLinearGradient(r.topLeft(), r.bottomRight())
            grad.setColorAt(0, QColor(theme.PRIMARY_A))
            grad.setColorAt(1, QColor(theme.CYAN))
            p.setBrush(grad)
            p.setPen(Qt.NoPen)
        else:
            p.setBrush(QColor("#1E1736"))
            p.setPen(QPen(QColor(theme.BORDER_BRIGHT), 1.2))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        knob_x = self.width() - 20 if self.isChecked() else 4
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(knob_x, 4, 16, 16))


class ArcRing(QWidget):
    """Hero radial progress gauge with live ambient arc when active."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self._total = 0
        self._label = "Sẵn sàng"
        self._sub = ""
        self._active = False
        self._phase = 0.0
        self._accent = QColor(theme.CYAN)
        self.setMinimumSize(216, 216)
        self.setMaximumSize(244, 244)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_data(self, value: int, total: int, label: str, sub: str = "", active: bool = False, accent: str = theme.CYAN):
        self._value = max(0, int(value))
        self._total = max(0, int(total))
        self._label = label
        self._sub = sub
        self._active = active
        self._accent = QColor(accent)
        self.update()

    def _tick(self):
        if self._active:
            self._phase = (self._phase + 2.4) % 360.0
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 28
        r = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)

        # Subtle inner decorative ring
        p.setPen(QPen(QColor(theme.BORDER), 1.5))
        p.drawEllipse(r.adjusted(22, 22, -22, -22))

        # Background track
        p.setPen(QPen(QColor("#1E1638"), 12, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(r, 0, 360 * 16)

        # Progress arc
        frac = (self._value / self._total) if self._total > 0 else (1.0 if self._value > 0 else 0.0)
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            g = QConicalGradient(r.center(), 90)
            g.setColorAt(0.0, self._accent)
            g.setColorAt(0.55, QColor(theme.PRIMARY_B))
            g.setColorAt(1.0, QColor(theme.PRIMARY_A))
            p.setPen(QPen(g, 12, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(r, 90 * 16, int(-frac * 360 * 16))

        # Active orbit dot arc
        if self._active:
            glow = QColor(self._accent)
            glow.setAlpha(155)
            p.setPen(QPen(glow, 3, Qt.SolidLine, Qt.RoundCap))
            ir = r.adjusted(18, 18, -18, -18)
            p.drawArc(ir, int(-self._phase * 16), 55 * 16)

        # Main figure
        main_txt = f"{self._value}/{self._total}" if self._total > 0 else f"{self._value}/∞"
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Segoe UI Variable Display", 32, QFont.Bold))
        p.drawText(r.adjusted(12, -24, -12, -24), Qt.AlignCenter, main_txt)

        # Status caption
        p.setPen(self._accent if self._active else QColor(theme.TEXT_SOFT))
        p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        p.drawText(r.adjusted(18, 22, -18, 22), Qt.AlignCenter, self._label)

        if self._sub:
            p.setPen(QColor(theme.MUTED))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(r.adjusted(26, 46, -26, 46), Qt.AlignCenter, self._sub)


class StatTile(QFrame):
    def __init__(self, title: str, accent: str = theme.CYAN, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(92)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(4)
        top = QHBoxLayout()
        top.setSpacing(8)
        dot = QFrame()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background: {accent}; border-radius: 4px; border: none;")
        top.addWidget(dot)
        top.addWidget(make_label(title.upper(), "SectionTitle"))
        top.addStretch()
        lay.addLayout(top)
        self.value = make_label("0", "StatValue")
        lay.addWidget(self.value)
        self.note = make_label("", "Muted")
        lay.addWidget(self.note)

    def set_value(self, value: str, note: str = ""):
        self.value.setText(value)
        self.note.setText(note)


class MiniBarChart(QWidget):
    """Compact 7-day bar chart (posted + review stacked)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: list[dict] = []
        self.setMinimumHeight(132)

    def set_data(self, rows: list[dict]):
        self._data = rows or []
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._data:
            p.setPen(QColor(theme.MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "Chưa có dữ liệu 7 ngày")
            return

        w, h = self.width(), self.height()
        pad_x, pad_top, pad_bot = 8, 22, 26
        plot_h = max(20, h - pad_top - pad_bot)
        n = len(self._data)
        slot = (w - pad_x * 2) / max(1, n)
        bar_w = min(32, max(12, slot * 0.56))
        max_v = max(1, max(int(r.get("posted", 0)) + int(r.get("review", 0)) for r in self._data))

        # Baseline
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.drawLine(pad_x, pad_top + plot_h, w - pad_x, pad_top + plot_h)

        for i, r in enumerate(self._data):
            posted = int(r.get("posted", 0))
            review = int(r.get("review", 0))
            total = posted + review
            cx = pad_x + slot * i + slot / 2
            bx = cx - bar_w / 2
            base_y = pad_top + plot_h

            # Track bg
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#1B1433"))
            p.drawRoundedRect(QRectF(bx, pad_top, bar_w, plot_h), 5, 5)

            if total > 0:
                tot_h = max(6, (total / max_v) * plot_h)
                rev_h = (review / total) * tot_h if review else 0
                pos_h = tot_h - rev_h
                if pos_h > 0:
                    g = QLinearGradient(bx, base_y - pos_h, bx, base_y)
                    g.setColorAt(0, QColor(theme.CYAN))
                    g.setColorAt(1, QColor(theme.PRIMARY_A))
                    p.setBrush(g)
                    p.drawRoundedRect(QRectF(bx, base_y - pos_h, bar_w, pos_h), 5, 5)
                if rev_h > 0:
                    p.setBrush(QColor(theme.WARN))
                    p.drawRoundedRect(QRectF(bx, base_y - tot_h, bar_w, max(4, rev_h - 1)), 4, 4)
                p.setPen(QColor(theme.TEXT))
                p.setFont(QFont("Segoe UI", 9, QFont.Bold))
                p.drawText(QRectF(cx - 20, pad_top - 18, 40, 16), Qt.AlignCenter, str(total))

            day = str(r.get("day", ""))[-5:]
            if "-" in day:
                mm, dd = day.split("-", 1)
                day = f"{dd}/{mm}"
            p.setPen(QColor(theme.MUTED))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(QRectF(cx - 22, base_y + 6, 44, 18), Qt.AlignCenter, day)


class FadeStack(QStackedWidget):
    """QStackedWidget with crisp opacity fade-in on page switch."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._anim: QPropertyAnimation | None = None

    def setCurrentIndexAnimated(self, index: int):
        if index == self.currentIndex():
            return
        self.setCurrentIndex(index)
        w = self.currentWidget()
        if w is None:
            return
        eff = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(190)
        anim.setStartValue(0.35)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)

        def _cleanup():
            if w.graphicsEffect() is eff:
                w.setGraphicsEffect(None)

        anim.finished.connect(_cleanup)
        self._anim = anim
        anim.start()


class BlockedBanner(QFrame):
    open_login = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BlockedBanner")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(10)
        ico = QLabel()
        ico.setPixmap(icons.svg_pixmap("alert", theme.DANGER, 18))
        lay.addWidget(ico)
        self.msg = QLabel("Facebook yêu cầu kiểm tra — đã tạm dừng.")
        self.msg.setWordWrap(True)
        self.msg.setStyleSheet("color: #FECDD3; font-weight: 600;")
        lay.addWidget(self.msg, 1)
        btn = QPushButton("Mở trình duyệt")
        btn.setObjectName("Danger")
        btn.clicked.connect(self.open_login.emit)
        lay.addWidget(btn)
        x = QPushButton()
        x.setIcon(icons.make_icon("x", "#FDA4AF", 16))
        x.setObjectName("Ghost")
        x.setFixedSize(30, 30)
        x.clicked.connect(self.hide)
        lay.addWidget(x)
        self.hide()

    def show_reason(self, reason: str):
        self.msg.setText(f"Đã tạm dừng để bảo vệ tài khoản: {reason}")
        self.show()


class ToastHost(QWidget):
    """Floating bottom-right toast stack overlay."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(8)
        self._lay.addStretch()
        self.hide()

    def reposition(self):
        pw = self.parentWidget()
        if not pw:
            return
        w = 360
        self.setFixedWidth(w)
        self._lay.activate()
        h = 0
        for i in range(self._lay.count()):
            it = self._lay.itemAt(i)
            wd = it.widget() if it else None
            if wd and not wd.isHidden():
                h += max(wd.minimumHeight(), wd.sizeHint().height()) + self._lay.spacing()
        h = max(48, h + 14)
        self.setGeometry(pw.width() - w - 24, pw.height() - h - 24, w, h)
        self.raise_()

    def push(self, text: str, tone: str = "info"):
        colors = {
            "success": (theme.OK, theme.OK_BG, "#1E6352"),
            "warn": (theme.WARN, theme.WARN_BG, "#6B4F14"),
            "error": (theme.DANGER, theme.DANGER_BG, "#732341"),
            "info": (theme.CYAN, "#131C30", "#1E4B63"),
        }
        fg, bg, bd = colors.get(tone, colors["info"])
        card = QFrame()
        card.setMinimumHeight(42)
        card.setStyleSheet(
            f"background: {bg}; border: 1px solid {bd}; border-radius: 12px;"
        )
        hl = QHBoxLayout(card)
        hl.setContentsMargins(14, 10, 14, 10)
        hl.setSpacing(10)
        dot = QFrame()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background: {fg}; border-radius: 4px; border: none;")
        hl.addWidget(dot, 0, Qt.AlignVCenter)
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        hl.addWidget(lbl, 1)
        card.adjustSize()

        self._lay.addWidget(card)
        self.show()
        self.reposition()

        # Keep at most 4 toasts
        while self._lay.count() > 5:
            it = self._lay.takeAt(1)
            if it and it.widget():
                it.widget().deleteLater()

        def _remove():
            card.setParent(None)
            card.deleteLater()
            if self._lay.count() <= 1:
                self.hide()
            else:
                self.reposition()

        QTimer.singleShot(4200 if tone != "error" else 6500, _remove)


class SideDrawer(QWidget):
    """Animated overlay drawer sliding from the right edge of its parent."""

    closed = Signal()

    def __init__(self, parent: QWidget, content: QWidget, width: int = 440):
        super().__init__(parent)
        self._drawer_w = width
        self.setObjectName("DrawerOverlay")
        self.setStyleSheet("QWidget#DrawerOverlay { background: rgba(7, 5, 16, 0.62); }")
        self._panel = QFrame(self)
        self._panel.setObjectName("Card")
        self._panel.setStyleSheet(
            f"QFrame#Card {{ background: {theme.BG_RAIL}; border: none; "
            f"border-left: 1px solid {theme.BORDER_BRIGHT}; border-radius: 0px; }}"
        )
        pl = QVBoxLayout(self._panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.addWidget(content)
        self._anim: QPropertyAnimation | None = None
        self.hide()

    def mousePressEvent(self, event):
        if not self._panel.geometry().contains(event.pos()):
            self.close_drawer()

    def resize_to_parent(self):
        pw = self.parentWidget()
        if not pw:
            return
        self.setGeometry(0, 0, pw.width(), pw.height())
        w = min(self._drawer_w, pw.width() - 40)
        self._panel.setGeometry(pw.width() - w, 0, w, pw.height())

    def open_drawer(self):
        pw = self.parentWidget()
        if not pw:
            return
        self.setGeometry(0, 0, pw.width(), pw.height())
        w = min(self._drawer_w, pw.width() - 40)
        self.show()
        self.raise_()
        self._panel.setGeometry(pw.width(), 0, w, pw.height())
        anim = QPropertyAnimation(self._panel, b"pos", self)
        anim.setDuration(220)
        anim.setStartValue(QPoint(pw.width(), 0))
        anim.setEndValue(QPoint(pw.width() - w, 0))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim = anim
        anim.start()

    def close_drawer(self):
        pw = self.parentWidget()
        if not pw or not self.isVisible():
            return
        anim = QPropertyAnimation(self._panel, b"pos", self)
        anim.setDuration(180)
        anim.setStartValue(self._panel.pos())
        anim.setEndValue(QPoint(pw.width(), 0))
        anim.setEasingCurve(QEasingCurve.InCubic)

        def _done():
            self.hide()
            self.closed.emit()

        anim.finished.connect(_done)
        self._anim = anim
        anim.start()


class CommandPalette(QDialog):
    """Ctrl+K quick command switcher."""

    def __init__(self, commands: list[tuple[str, str, Callable[[], None]]], parent=None):
        super().__init__(parent)
        self._commands = commands
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setModal(True)
        self.setFixedSize(520, 380)
        self.setStyleSheet(
            f"QDialog {{ background: {theme.CARD}; border: 1px solid {theme.BORDER_BRIGHT}; border-radius: 16px; }}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        head = QHBoxLayout()
        ico = QLabel()
        ico.setPixmap(icons.svg_pixmap("search", theme.CYAN, 18))
        head.addWidget(ico)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Tìm lệnh nhanh hoặc nhảy tới khu vực… (Esc để đóng)")
        self.edit.setStyleSheet("border: none; background: transparent; font-size: 14px; padding: 4px;")
        head.addWidget(self.edit, 1)
        lay.addLayout(head)
        lay.addWidget(make_divider())

        self.list = QListWidget()
        self.list.setStyleSheet("border: none; background: transparent; font-size: 13px;")
        lay.addWidget(self.list, 1)

        self.edit.textChanged.connect(self._filter)
        self.edit.returnPressed.connect(self._run_selected)
        self.list.itemActivated.connect(self._run_selected)
        self._filter("")
        self.edit.setFocus()

    def _filter(self, q: str):
        q = q.strip().lower()
        self.list.clear()
        for label, group, fn in self._commands:
            if not q or q in label.lower() or q in group.lower():
                it = QListWidgetItem(f"{label}    ·  {group}")
                it.setData(Qt.UserRole, fn)
                self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def _run_selected(self):
        it = self.list.currentItem()
        if not it:
            return
        fn = it.data(Qt.UserRole)
        self.accept()
        if callable(fn):
            QTimer.singleShot(0, fn)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Down and self.list.count():
            self.list.setCurrentRow(min(self.list.count() - 1, self.list.currentRow() + 1))
            return
        if event.key() == Qt.Key_Up and self.list.count():
            self.list.setCurrentRow(max(0, self.list.currentRow() - 1))
            return
        super().keyPressEvent(event)
