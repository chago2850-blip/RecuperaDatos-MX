"""Ventana principal de RecuperaDatos-MX."""
from __future__ import annotations

import datetime
import math
import os
import sys

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QConicalGradient, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCompleter, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QMainWindow, QStackedWidget, QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)

from .. import __app_name__, __version__
from . import common
from .icons import icon
from .motion import Backdrop, RevealOverlay, TaskHub, TaskPill, load_fonts
from .theme import DARK, FONT, LIGHT, qss

ASSETS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")

NAV = [
    ("inicio", "Inicio", "home", "Elegir disco, partición o imagen y tipo de escaneo"),
    ("resultados", "Resultados", "results", "Archivos encontrados: filtrar, previsualizar y recuperar"),
    ("particiones", "Particiones", "partition", "Ver tablas de particiones, buscar y restaurar particiones perdidas"),
    ("raid", "RAID virtual", "raid", "Reconstruir arreglos RAID 0/1/1E/4/5/6/10 y JBOD a partir de sus discos"),
    ("imagen", "Imagen y clonado", "image", "Copias byte a byte de discos con sectores dañados"),
    ("editor", "Editor de disco", "hex", "Editor hexadecimal de sectores con plantillas de estructuras"),
    ("salud", "Salud S.M.A.R.T.", "health", "Estado de salud, temperatura y alertas de discos y SSD"),
    ("reparar", "Reparar archivos", "repair", "Reparar fotos JPEG, PDF y documentos de Office/ZIP dañados"),
    ("boveda", "Bóveda", "vault", "Protección preventiva de carpetas importantes"),
    ("red", "Por red", "network", "Recuperar datos de otra computadora de la red"),
    ("moviles", "Teléfonos", "phone", "iPhone/iPad (respaldos, incluso cifrados), Android por USB y mensajes borrados"),
    ("arranque", "Medio de arranque", "usb", "Crear una memoria USB de arranque para equipos que no inician"),
    ("firmas", "Tipos de archivo", "signature", "Firmas del escaneo profundo y firmas personalizadas"),
    ("acerca", "Acerca de", "about", "Versión, licencia GPL y autor"),
]


class RailButton(QToolButton):
    """Botón del riel lateral; cuando su página ejecuta una tarea, un arco gira a su alrededor."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("RailBtn")
        self.setFixedSize(42, 42)
        self.setIconSize(QSize(20, 20))
        self.busy = False
        self.phase = 0.0
        TaskHub.get().tick.connect(self._tick)

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.update()

    def _tick(self, ph: float) -> None:
        if self.busy:
            self.phase = ph
            self.update()

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        if not self.busy:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2.5, 2.5, -2.5, -2.5)
        p.setPen(QPen(QColor(255, 255, 255, 40), 2.4))
        p.drawEllipse(r)
        g = QConicalGradient(r.center(), -self.phase * 330)
        g.setColorAt(0, QColor("#FFFFFF"))
        g.setColorAt(0.35, QColor(255, 160, 185, 0))
        g.setColorAt(1, QColor("#FFFFFF"))
        p.setPen(QPen(QBrush(g), 2.6, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(r, int(-self.phase * 330 * 16), 120 * 16)
        pulse = 0.5 + 0.5 * math.sin(self.phase * 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 120, 155, int(150 + 100 * pulse)))
        p.drawEllipse(QRectF(r.right() - 7, r.top() + 1, 7 + pulse, 7 + pulse))
        p.end()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("RecuperaDatos-MX", "RecuperaDatos-MX")
        self.dark = self.settings.value("tema_claret_oscuro", False, type=bool)
        self.apply_theme()
        self.setWindowTitle(f"{__app_name__} {__version__}")
        self.setWindowIcon(QIcon(os.path.join(ASSETS, "logo.png")))
        self.resize(1400, 880)
        self.setMinimumSize(1020, 660)
        hub = TaskHub.get()
        hub.owner_of = self._owner_of
        hub.changed.connect(self._update_busy)
        hub.finished_one.connect(lambda owner: self.notify_done(owner))

        root = Backdrop()
        root.setObjectName("Root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(18, 18, 18, 18)
        shell = QFrame()
        shell.setObjectName("Shell")
        h = QHBoxLayout(shell)
        h.setContentsMargins(12, 12, 16, 12)
        h.setSpacing(14)
        outer.addWidget(shell)

        # ---- riel lateral (iconos con tooltip) ----
        rail = QWidget()
        rail.setObjectName("Rail")
        rail.setAttribute(Qt.WA_StyledBackground, True)
        rail.setFixedWidth(62)
        sl = QVBoxLayout(rail)
        sl.setContentsMargins(10, 14, 10, 14)
        sl.setSpacing(6)
        lg = QLabel()
        lg.setPixmap(QPixmap(os.path.join(ASSETS, "logo.png")).scaled(36, 36, Qt.KeepAspectRatio,
                                                                      Qt.SmoothTransformation))
        lg.setAlignment(Qt.AlignCenter)
        lg.setToolTip(f"<b>{__app_name__} {__version__}</b><br>Recuperación de datos libre · GPL-3")
        sl.addWidget(lg)
        sl.addSpacing(10)

        self.stack = QStackedWidget()
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.nav_buttons = {}
        from .pages import (AboutPage, HexPage, HomePage, ImagingPage, NetworkPage, PartitionsPage, RaidPage,
                            RepairPage, SignaturesPage, SmartPage, VaultPage)
        from .results import ResultsPage
        from .pages2 import BootMediaPage, MobilePage
        self.signatures_page = SignaturesPage(self)
        self.results = ResultsPage(self)
        self.partitions_page = PartitionsPage(self)
        self.hex_page = HexPage(self)
        self.home = HomePage(self)
        self.pages = {"inicio": self.home, "resultados": self.results, "particiones": self.partitions_page,
                      "raid": RaidPage(self), "imagen": ImagingPage(self), "editor": self.hex_page,
                      "salud": SmartPage(self), "reparar": RepairPage(self), "boveda": VaultPage(self),
                      "red": NetworkPage(self), "moviles": MobilePage(self), "arranque": BootMediaPage(self),
                      "firmas": self.signatures_page, "acerca": AboutPage(self)}
        self.titles = {}
        rail_icon = common.colors()["rail_icon"]
        for key, text, ic, tip in NAV:
            b = RailButton()
            b.setIcon(icon(ic, rail_icon))
            b.setCheckable(True)
            b.setToolTip(f"<b>{text}</b><br>{tip}")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            self.group.addButton(b)
            sl.addWidget(b, 0, Qt.AlignHCenter)
            self.nav_buttons[key] = b
            self.titles[key] = (text, ic)
            self.stack.addWidget(self.pages[key])
        sl.addStretch(1)
        tb = RailButton()
        tb.setIcon(icon("theme", rail_icon))
        tb.setToolTip("<b>Tema claro / oscuro</b><br>Cambiar entre el vidrio rosado y el vino nocturno")
        tb.setCursor(Qt.PointingHandCursor)
        tb.clicked.connect(self.toggle_theme)
        sl.addWidget(tb, 0, Qt.AlignHCenter)
        h.addWidget(rail)

        # ---- columna de contenido ----
        col = QVBoxLayout()
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(4)
        top = QHBoxLayout()
        top.setContentsMargins(12, 0, 0, 0)
        crumbs = QVBoxLayout()
        crumbs.setSpacing(0)
        self.date_lbl = QLabel(fecha_hoy())
        self.date_lbl.setObjectName("Date")
        crow = QHBoxLayout()
        crow.setSpacing(6)
        self.crumb_icon = QLabel()
        self.crumb = QLabel("Inicio")
        self.crumb.setObjectName("Crumb")
        crow.addWidget(self.crumb_icon)
        crow.addWidget(self.crumb)
        crow.addStretch(1)
        crumbs.addWidget(self.date_lbl)
        crumbs.addLayout(crow)
        top.addLayout(crumbs, 1)
        self.task_pill = TaskPill()
        self.task_pill.clicked.connect(self._go_owner)
        top.addWidget(self.task_pill)
        top.addSpacing(8)
        self.search = QLineEdit()
        self.search.setObjectName("Search")
        self.search.setPlaceholderText("Buscar herramienta…")
        self.search.setFixedWidth(260)
        self.search.addAction(icon("find", common.colors()["muted"]), QLineEdit.LeadingPosition)
        self.search.setToolTip("Escriba el nombre de una herramienta (p. ej. «RAID», «Bóveda») y pulse Intro")
        comp = QCompleter([t for _, t, _, _ in NAV], self)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        comp.setFilterMode(Qt.MatchContains)
        comp.activated.connect(self._search_go)
        self.search.setCompleter(comp)
        self.search.returnPressed.connect(lambda: self._search_go(self.search.text()))
        top.addWidget(self.search)
        for ic, tip, slot in (("theme", "Cambiar entre tema claro y oscuro", self.toggle_theme),
                              ("about", "Acerca de RecuperaDatos-MX", lambda: self.go("acerca"))):
            rb = QToolButton()
            rb.setObjectName("Round")
            rb.setIcon(icon(ic, common.colors()["icon"]))
            rb.setToolTip(tip)
            rb.setCursor(Qt.PointingHandCursor)
            rb.clicked.connect(slot)
            top.addWidget(rb)
        col.addLayout(top)
        col.addWidget(self.stack, 1)
        self.status_lbl = QLabel("Listo. Consejo: no instale ni guarde nada en la unidad que desea recuperar.")
        self.status_lbl.setObjectName("Muted")
        self.status_lbl.setContentsMargins(14, 0, 0, 0)
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(lambda: self.status_lbl.setText(""))
        col.addWidget(self.status_lbl)
        h.addLayout(col, 1)
        self.setCentralWidget(root)
        self.reveal = RevealOverlay(self.stack)
        self.tray = QSystemTrayIcon(QIcon(os.path.join(ASSETS, "logo.png")), self)
        self.tray.setToolTip(__app_name__)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.go("inicio", animate=False)

    def apply_theme(self) -> None:
        common.STATE["colors"] = DARK if self.dark else LIGHT
        QApplication.instance().setStyleSheet(qss(common.colors()))

    def toggle_theme(self) -> None:
        self.dark = not self.dark
        self.settings.setValue("tema_claret_oscuro", self.dark)
        self.apply_theme()
        self.status("El tema se aplicará por completo (iconos incluidos) al reiniciar la aplicación")
        for w in self.findChildren(QWidget):
            w.update()
        self.centralWidget().update()

    def go(self, key: str, animate: bool = True) -> None:
        page = self.pages[key]
        old = self.stack.currentWidget()
        text, ic = self.titles[key]
        self.crumb.setText(text)
        self.crumb_icon.setPixmap(icon(ic, common.colors()["icon"]).pixmap(18, 18))
        self.nav_buttons[key].setChecked(True)
        if not animate or old is page or not self.isVisible():
            self.stack.setCurrentWidget(page)
            return
        root = self.centralWidget()
        area = QRect(self.stack.mapTo(root, QPoint(0, 0)), self.stack.size())
        before = root.grab(area)
        self.stack.setCurrentWidget(page)
        after = root.grab(area)
        btn = self.nav_buttons[key]
        c = self.stack.mapFrom(root, btn.mapTo(root, btn.rect().center()))
        self.reveal.play(before, after, QPointF(max(0, c.x()), c.y()))

    def status(self, msg: str) -> None:
        self.status_lbl.setText(msg)
        self._status_timer.start(15000)

    def notify(self, title: str, msg: str) -> None:
        if self.tray.isVisible():
            self.tray.showMessage(title, msg, QSystemTrayIcon.Warning)

    def notify_done(self, owner: str) -> None:
        if owner:
            self.status(f"✓ Tarea terminada en «{owner}»")

    # ---- tareas ----
    def _owner_of(self, worker) -> str:
        o = worker.parent()
        while o is not None:
            for key, page in self.pages.items():
                if o is page:
                    return self.titles[key][0]
            o = o.parent()
        return ""

    def _update_busy(self) -> None:
        owners = TaskHub.get().owners()
        for key, b in self.nav_buttons.items():
            b.set_busy(self.titles[key][0] in owners)

    def _go_owner(self, owner: str) -> None:
        for key, (text, _) in self.titles.items():
            if text == owner:
                self.go(key)
                return

    def _search_go(self, text: str) -> None:
        t = (text or "").strip().lower()
        if not t:
            return
        for key, name, _, tip in NAV:
            if t in name.lower() or t in tip.lower():
                self.go(key)
                self.search.clear()
                return
        self.status(f"No hay ninguna herramienta llamada «{text}»")

    def signatures(self):
        return self.signatures_page.enabled()

    def register_image(self, path: str) -> None:
        for page in self.pages.values():
            for picker in page.findChildren(common.SourcePicker):
                if all(p != path for p, _ in picker.extra):
                    picker.extra.append((path, f"🗂 {os.path.basename(path)}  ({path})"))
                    picker.refresh()


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def fecha_hoy() -> str:
    d = datetime.date.today()
    return f"{DIAS[d.weekday()].capitalize()}, {d.day} de {MESES[d.month - 1]}"


def main(argv=None) -> None:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv or sys.argv)
    app.setApplicationName(__app_name__)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("RecuperaDatos-MX")
    app.setWindowIcon(QIcon(os.path.join(ASSETS, "logo.png")))
    load_fonts()
    f = QFont(FONT)
    f.setPixelSize(13)
    app.setFont(f)
    if sys.platform.startswith("linux"):
        app.setDesktopFileName("recuperadatos-mx")
    w = MainWindow()
    geo = app.primaryScreen().availableGeometry() if app.primaryScreen() else None
    if geo is not None and (geo.width() < 1440 or geo.height() < 900):
        w.showMaximized()  # pantallas pequeñas (laptops, modo live): usar todo el espacio
    else:
        w.show()
    for a in (argv or sys.argv)[1:]:
        if os.path.isfile(a):
            w.home.add_image(a)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
