"""Midnight-purple + cyan design system for ETCRAFT FB Poster (dark only)."""

BG = "#0B0816"
BG_RAIL = "#0F0B1E"
CARD = "#141026"
CARD_ALT = "#1A1531"
INPUT = "#0E0A1C"
BORDER = "#241C40"
BORDER_BRIGHT = "#362A5E"

TEXT = "#EFEBF9"
TEXT_SOFT = "#B8B0CF"
MUTED = "#7D7499"

PRIMARY_A = "#7C3AED"
PRIMARY_B = "#A855F7"
CYAN = "#22D3EE"
CYAN_SOFT = "#164E63"

OK = "#34D399"
OK_BG = "#112D28"
WARN = "#FBBF24"
WARN_BG = "#33250F"
DANGER = "#FB7185"
DANGER_BG = "#361525"
INFO = "#60A5FA"
INFO_BG = "#142442"


QSS = f"""
* {{
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
    font-size: 13px;
    color: {TEXT};
    outline: none;
}}

QMainWindow, QWidget#Root {{
    background: {BG};
}}

QWidget#Rail {{
    background: {BG_RAIL};
    border-right: 1px solid {BORDER};
}}

QWidget#TopBar {{
    background: {BG};
    border-bottom: 1px solid {BORDER};
}}

QLabel#PageTitle {{
    font-family: "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 22px;
    font-weight: 700;
    color: #FFFFFF;
}}

QLabel#PageSub {{
    font-size: 12px;
    color: {MUTED};
}}

QLabel#SectionTitle {{
    font-size: 11px;
    font-weight: 700;
    color: {MUTED};
    letter-spacing: 0.6px;
}}

QLabel#CardTitle {{
    font-size: 14px;
    font-weight: 700;
    color: {TEXT};
}}

QLabel#StatValue {{
    font-family: "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: #FFFFFF;
}}

QLabel#Muted {{
    color: {MUTED};
    font-size: 12px;
}}

QLabel#Soft {{
    color: {TEXT_SOFT};
}}

QFrame#Card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 16px;
}}

QFrame#CardSoft {{
    background: {CARD_ALT};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}

QFrame#Divider {{
    background: {BORDER};
    max-height: 1px;
    min-height: 1px;
    border: none;
}}

QFrame#BlockedBanner {{
    background: {DANGER_BG};
    border: 1px solid #7F1D3A;
    border-radius: 12px;
}}

QPushButton {{
    background: {CARD_ALT};
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 600;
    color: {TEXT};
}}
QPushButton:hover {{
    background: #231C42;
    border-color: #4A3A80;
}}
QPushButton:pressed {{
    background: #1B1535;
}}
QPushButton:disabled {{
    color: #544C6E;
    background: #120E22;
    border-color: #1D1633;
}}

QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PRIMARY_A}, stop:1 {PRIMARY_B});
    border: none;
    color: #FFFFFF;
    padding: 10px 20px;
    border-radius: 12px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8B4BF5, stop:1 #B66CFA);
}}
QPushButton#Primary:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6D28D9, stop:1 #9333EA);
}}
QPushButton#Primary:disabled {{
    background: #221A3D;
    color: #6B6188;
}}

QPushButton#Cyan {{
    background: rgba(34, 211, 238, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.45);
    color: {CYAN};
}}
QPushButton#Cyan:hover {{
    background: rgba(34, 211, 238, 0.24);
}}

QPushButton#Success {{
    background: {OK_BG};
    border: 1px solid #1E6352;
    color: {OK};
}}
QPushButton#Success:hover {{
    background: #163E36;
}}

QPushButton#Danger {{
    background: {DANGER_BG};
    border: 1px solid #6E233F;
    color: #FDA4AF;
}}
QPushButton#Danger:hover {{
    background: #471B30;
}}

QPushButton#Ghost {{
    background: transparent;
    border: 1px solid transparent;
    color: {TEXT_SOFT};
    padding: 6px 10px;
}}
QPushButton#Ghost:hover {{
    background: rgba(255, 255, 255, 0.06);
    color: #FFFFFF;
}}

QPushButton#ChipBtn {{
    background: #1A1433;
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 12px;
    color: {CYAN};
    font-weight: 600;
}}
QPushButton#ChipBtn:hover {{
    background: #241C47;
    border-color: {CYAN};
}}

QPushButton#SearchPill {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 6px 12px;
    color: {MUTED};
    font-weight: 500;
    text-align: left;
}}
QPushButton#SearchPill:hover {{
    border-color: {BORDER_BRIGHT};
    color: {TEXT_SOFT};
}}

QPushButton#AccountPill {{
    background: {CARD};
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 12px;
    padding: 6px 12px;
    color: {TEXT};
    font-weight: 600;
}}
QPushButton#AccountPill:hover {{
    border-color: {CYAN};
}}

QPushButton#RailBtn {{
    background: transparent;
    border: none;
    border-radius: 12px;
    color: {MUTED};
    font-size: 11px;
    font-weight: 600;
    padding: 8px 2px;
}}
QPushButton#RailBtn:hover {{
    background: rgba(255, 255, 255, 0.05);
    color: {TEXT};
}}
QPushButton#RailBtn:checked {{
    background: rgba(34, 211, 238, 0.12);
    color: {CYAN};
}}

QPushButton#SubTab {{
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    padding: 8px 16px;
    color: {MUTED};
    font-weight: 600;
}}
QPushButton#SubTab:hover {{
    color: {TEXT};
}}
QPushButton#SubTab:checked {{
    color: {CYAN};
    border-bottom: 2px solid {CYAN};
}}

QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QTimeEdit, QComboBox {{
    background: {INPUT};
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 7px 10px;
    color: {TEXT};
    selection-background-color: {PRIMARY_A};
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QTimeEdit:focus, QComboBox:focus {{
    border: 1px solid {CYAN};
}}
QLineEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled, QComboBox:disabled {{
    color: #5C5375;
    background: #0D0917;
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {CARD_ALT};
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 8px;
    selection-background-color: #2B1F57;
    color: {TEXT};
    padding: 4px;
}}

QTableWidget, QTableView, QListWidget {{
    background: {INPUT};
    border: 1px solid {BORDER};
    border-radius: 12px;
    gridline-color: transparent;
    alternate-background-color: #110D21;
    selection-background-color: #2A1E55;
    selection-color: #FFFFFF;
}}
QTableWidget::item, QListWidget::item {{
    padding: 6px 8px;
    border: none;
}}
QListWidget::item:selected {{
    background: #24194A;
    border-left: 3px solid {CYAN};
}}
QListWidget::item:hover {{
    background: #181230;
}}
QHeaderView::section {{
    background: {CARD};
    color: {MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 9px 8px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}}

QCheckBox {{
    spacing: 8px;
    color: {TEXT_SOFT};
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid {BORDER_BRIGHT};
    background: {INPUT};
}}
QCheckBox::indicator:hover {{
    border-color: {CYAN};
}}
QCheckBox::indicator:checked {{
    background: {PRIMARY_A};
    border-color: {PRIMARY_B};
}}

QPlainTextEdit#LogView {{
    font-family: "Cascadia Mono", Consolas, monospace;
    font-size: 12px;
    background: {INPUT};
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 8px;
}}

QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER_BRIGHT};
    border-radius: 4px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: #4C3D82;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER_BRIGHT};
    border-radius: 4px;
    min-width: 28px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QProgressBar {{
    background: {INPUT};
    border: 1px solid {BORDER};
    border-radius: 5px;
    height: 8px;
    color: transparent;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PRIMARY_A}, stop:1 {CYAN});
    border-radius: 4px;
}}

QSplitter::handle {{
    background: {BORDER};
    width: 1px;
    height: 1px;
}}

QDialog, QMessageBox {{
    background: {CARD};
    color: {TEXT};
}}

QMenu {{
    background: {CARD_ALT};
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 14px;
    border-radius: 6px;
    color: {TEXT};
}}
QMenu::item:selected {{
    background: #281E52;
    color: #FFFFFF;
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER};
    margin: 4px 8px;
}}

QToolTip {{
    background: {CARD_ALT};
    color: {TEXT};
    border: 1px solid {BORDER_BRIGHT};
    border-radius: 6px;
    padding: 5px 8px;
}}
"""
