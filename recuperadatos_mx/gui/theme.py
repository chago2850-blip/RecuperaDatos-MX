"""Tema «Claret»: vidrio esmerilado rosado con acentos color vino.

Dos variantes: claro (rosa empolvado, el predeterminado) y oscuro (vino nocturno).
Las claves «sólidas» (hex) se usan también desde QPainter/QColor; las claves
``g_*`` son colores con transparencia que solo usa la hoja de estilos.
"""

FONT = "Outfit"

LIGHT = {
    "dark": False,
    "bg": "#F1DCE1", "panel": "#FBF2F4", "panel2": "#F5E4E8", "border": "#E9C8D1", "text": "#2B1219",
    "muted": "#8D6470", "accent": "#9E1F3D", "accent2": "#C8456A", "warn": "#C77B12", "bad": "#C8323F",
    "good": "#1E9461", "sel": "#F0D3DB", "input": "#FFFFFF", "icon": "#5A2333", "on_accent": "#FFFFFF",
    "track": "#EBD0D7", "rail_icon": "#F6DCE3",
    # vidrio
    "g_shell": "rgba(255, 255, 255, 0.30)", "g_shell_border": "rgba(255, 255, 255, 0.70)",
    "g_card": "rgba(255, 255, 255, 0.48)", "g_card_border": "rgba(255, 255, 255, 0.80)",
    "g_card2": "rgba(255, 255, 255, 0.30)", "g_input": "rgba(255, 255, 255, 0.72)",
    "g_btn": "rgba(255, 255, 255, 0.70)", "g_btn_hover": "rgba(255, 255, 255, 0.95)",
    "g_btn_border": "rgba(158, 31, 61, 0.10)", "g_sel": "rgba(158, 31, 61, 0.14)",
    "g_alt": "rgba(255, 255, 255, 0.22)", "g_line": "rgba(158, 31, 61, 0.10)",
    "g_scroll": "rgba(90, 35, 51, 0.22)",
}

DARK = {
    "dark": True,
    "bg": "#16070D", "panel": "#241018", "panel2": "#2E1520", "border": "#45202F", "text": "#F7E8EC",
    "muted": "#BA94A0", "accent": "#E2577D", "accent2": "#B8325A", "warn": "#F0A93A", "bad": "#F0525A",
    "good": "#3CCB8A", "sel": "#4A1C2C", "input": "#1D0B12", "icon": "#F0D6DD", "on_accent": "#FFFFFF",
    "track": "#3A1A26", "rail_icon": "#F6DCE3",
    "g_shell": "rgba(48, 14, 26, 0.55)", "g_shell_border": "rgba(255, 255, 255, 0.08)",
    "g_card": "rgba(255, 255, 255, 0.06)", "g_card_border": "rgba(255, 255, 255, 0.10)",
    "g_card2": "rgba(255, 255, 255, 0.04)", "g_input": "rgba(0, 0, 0, 0.28)",
    "g_btn": "rgba(255, 255, 255, 0.08)", "g_btn_hover": "rgba(255, 255, 255, 0.15)",
    "g_btn_border": "rgba(255, 255, 255, 0.10)", "g_sel": "rgba(226, 87, 125, 0.22)",
    "g_alt": "rgba(255, 255, 255, 0.025)", "g_line": "rgba(255, 255, 255, 0.07)",
    "g_scroll": "rgba(255, 255, 255, 0.18)",
}


def qss(c: dict) -> str:
    hero = "qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #B3304F, stop:0.55 #8E1F3A, stop:1 #5E1226)"
    return f"""
* {{ font-family: "{FONT}"; font-size: 13px; color: {c['text']}; }}
QMainWindow, QWidget#Root {{ background: {c['bg']}; }}
QDialog, QMessageBox, QInputDialog, QFileDialog {{ background: {c['panel']}; }}
QFrame#Shell {{ background: {c['g_shell']}; border: 1px solid {c['g_shell_border']}; border-radius: 30px; }}
QStackedWidget, QStackedWidget > QWidget {{ background: transparent; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}

/* Riel lateral (siempre vino oscuro, como en el diseño de referencia) */
QWidget#Rail {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #4A1626, stop:1 #2A0B16);
    border-radius: 31px; }}
QToolButton#RailBtn {{ background: transparent; border: none; border-radius: 21px; padding: 0; }}
QToolButton#RailBtn:hover {{ background: rgba(255, 255, 255, 0.10); }}
QToolButton#RailBtn:checked {{ background: qradialgradient(cx:0.35, cy:0.3, radius:0.9, fx:0.35, fy:0.3,
    stop:0 #E0607F, stop:1 #9E1F3D); }}

/* Barra superior */
QLabel#Crumb {{ font-size: 15px; font-weight: 500; }}
QLabel#Date {{ color: {c['muted']}; font-size: 11px; }}
QLineEdit#Search {{ background: {c['g_input']}; border: 1px solid {c['g_card_border']}; border-radius: 18px;
    padding: 7px 14px 7px 6px; min-height: 22px; }}
QToolButton#Round {{ background: {c['g_btn']}; border: 1px solid {c['g_card_border']}; border-radius: 18px;
    min-width: 36px; min-height: 36px; max-width: 36px; max-height: 36px; }}
QToolButton#Round:hover {{ background: {c['g_btn_hover']}; }}

QLabel#AppName {{ font-size: 15px; font-weight: 700; }}
QLabel#AppSub {{ color: {c['muted']}; font-size: 11px; }}
QLabel#H1 {{ font-size: 32px; font-weight: 500; }}
QLabel#H2 {{ font-size: 16px; font-weight: 500; }}
QLabel#Muted, QLabel[muted="true"] {{ color: {c['muted']}; }}
QLabel#Banner {{ background: rgba(199, 123, 18, 0.12); border: 1px solid rgba(199, 123, 18, 0.45);
    border-radius: 16px; padding: 10px 14px; }}
QStatusBar {{ background: transparent; color: {c['muted']}; }}
QStatusBar QLabel {{ color: {c['muted']}; }}

/* Tarjetas de vidrio */
QFrame#Card {{ background: {c['g_card']}; border: 1px solid {c['g_card_border']}; border-radius: 22px; }}
QFrame#Hero {{ background: {hero}; border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 24px; }}
QFrame#Hero QLabel {{ color: #FFFFFF; background: transparent; }}
QFrame#Hero QLabel#HeroSub, QFrame#Hero QLabel#TileCap {{ color: rgba(255, 255, 255, 0.72); }}
QLabel#HeroTitle {{ font-size: 24px; font-weight: 600; }}
QLabel#HeroStage {{ font-size: 19px; font-weight: 500; }}
QLabel#Chip {{ background: rgba(255, 255, 255, 0.16); border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 11px; padding: 3px 10px; font-size: 11px; font-weight: 600; }}
QFrame#Tile {{ background: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 14px; }}
QLabel#TileVal {{ font-size: 17px; font-weight: 600; }}
QLabel#TileCap {{ font-size: 11px; }}
QFrame#Hero QPushButton {{ background: rgba(255, 255, 255, 0.16); border: 1px solid rgba(255, 255, 255, 0.28);
    color: #FFFFFF; border-radius: 16px; padding: 8px 16px; }}
QFrame#Hero QPushButton:hover {{ background: rgba(255, 255, 255, 0.26); }}
QFrame#Hero QPushButton#Light {{ background: #FFFFFF; color: #2B1219; border: none; font-weight: 600;
    border-radius: 16px; padding: 8px 18px; }}
QFrame#Hero QPushButton#Light:hover {{ background: #FFF1F4; }}
QFrame#Hero QPushButton#Light:disabled {{ background: rgba(255, 255, 255, 0.10); color: rgba(255, 255, 255, 0.5); }}
QFrame#Hero QPushButton:disabled {{ color: rgba(255, 255, 255, 0.45); background: rgba(255, 255, 255, 0.06); }}

/* Botones en píldora */
QPushButton {{ background: {c['g_btn']}; border: 1px solid {c['g_btn_border']}; border-radius: 15px;
    padding: 7px 16px; font-weight: 500; }}
QPushButton:hover {{ background: {c['g_btn_hover']}; border-color: {c['accent2']}; }}
QPushButton:pressed {{ background: {c['g_sel']}; }}
QPushButton:disabled {{ color: {c['muted']}; background: {c['g_card2']}; }}
QPushButton#Primary {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #C8456A, stop:1 #7E1A33);
    border: none; color: #FFFFFF; font-weight: 600; border-radius: 15px; }}
QPushButton#Primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #D6567A, stop:1 #8E1F3A); }}
QPushButton#Primary:disabled {{ background: {c['g_card2']}; color: {c['muted']}; }}
QPushButton#Dark {{ background: #2A0E17; border: none; color: #FFFFFF; font-weight: 600; border-radius: 15px; }}
QPushButton#Dark:hover {{ background: #45182A; }}
QPushButton#Danger {{ background: {c['bad']}; border: none; color: white; font-weight: 600; border-radius: 15px; }}
QPushButton#Big {{ text-align: left; padding: 9px 14px; font-size: 13px; font-weight: 500; border-radius: 16px;
    background: {c['g_card']}; border: 1px solid {c['g_card_border']}; }}
QPushButton#Big:hover {{ background: {c['g_btn_hover']}; border-color: {c['accent2']}; }}
QToolButton {{ border-radius: 10px; padding: 4px; }}
QToolButton:hover {{ background: {c['g_sel']}; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit, QPlainTextEdit, QTextEdit {{
    background: {c['g_input']}; border: 1px solid {c['g_card_border']}; border-radius: 12px; padding: 6px 10px;
    selection-background-color: {c['accent2']}; selection-color: #FFFFFF; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus {{ border: 1px solid {c['accent2']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QSpinBox::up-button, QSpinBox::down-button {{ width: 16px; border: none; background: transparent; }}
QComboBox QAbstractItemView {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 10px;
    selection-background-color: {c['sel']}; outline: none; }}
QMenu {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 12px; padding: 6px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 8px; }}
QMenu::item:selected {{ background: {c['sel']}; }}

QTreeView, QTableView, QListWidget, QTreeWidget, QTableWidget, QListView {{ background: {c['g_card2']};
    border: 1px solid {c['g_card_border']}; border-radius: 16px; alternate-background-color: {c['g_alt']};
    gridline-color: {c['g_line']}; selection-background-color: {c['g_sel']}; selection-color: {c['text']};
    outline: none; }}
QTreeView::item, QTableView::item, QListWidget::item {{ padding: 4px 2px; }}
QTreeView::item:selected, QTableView::item:selected, QListWidget::item:selected {{ background: {c['g_sel']};
    color: {c['text']}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: transparent; color: {c['muted']}; border: none;
    border-bottom: 1px solid {c['g_line']}; padding: 8px 8px; font-size: 11px; font-weight: 500; }}
QTableCornerButton::section {{ background: transparent; border: none; }}

QProgressBar {{ background: {c['track']}; border: none; border-radius: 6px; height: 12px; text-align: center;
    color: transparent; }}
QProgressBar::chunk {{ border-radius: 6px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
    stop:0 {c['accent2']}, stop:1 {c['accent']}); }}
QTabWidget::pane {{ background: {c['g_card2']}; border: 1px solid {c['g_card_border']}; border-radius: 16px; top: -1px; }}
QTabBar::tab {{ background: transparent; padding: 8px 16px; color: {c['muted']}; border-radius: 14px; margin: 2px; }}
QTabBar::tab:hover {{ color: {c['text']}; }}
QTabBar::tab:selected {{ color: {c['text']}; background: {c['g_btn']}; border: 1px solid {c['g_card_border']}; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; }}
QToolTip {{ background: #2A0E17; color: #FBEFF2; border: 1px solid #5A1F33; border-radius: 8px; padding: 6px 9px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
QScrollBar::handle:vertical {{ background: {c['g_scroll']}; border-radius: 3px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px 4px; }}
QScrollBar::handle:horizontal {{ background: {c['g_scroll']}; border-radius: 3px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ width: 0; height: 0;
    background: transparent; }}
QSplitter::handle {{ background: transparent; }}
QGroupBox {{ background: {c['g_card2']}; border: 1px solid {c['g_card_border']}; border-radius: 16px;
    margin-top: 16px; padding-top: 10px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 14px; padding: 0 6px; color: {c['muted']}; }}
"""
