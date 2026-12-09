"""Animación y acabado visual del tema «Claret».

* ``AnimatedProgress``: barra de avance que sustituye a ``QProgressBar`` con la misma API.
  El relleno avanza con una transición suave, lleva rayas en movimiento, un brillo que la
  recorre y un punto luminoso que late en el frente; al llegar al 100 % destella en verde.
* ``RingProgress``: anillo grande de avance con estela, partículas en órbita y halo.
* ``TaskHub`` / ``TaskPill``: seguimiento global de las tareas en segundo plano (``Worker``)
  y una píldora animada en la barra superior.
* ``Backdrop``: fondo ambiental difuminado (rosa / vino) detrás del vidrio.
* ``RevealOverlay``: transición circular entre páginas.
"""
from __future__ import annotations

import math
import os
import time
from typing import Callable, Dict, Optional

from PySide6.QtCore import (QEasingCurve, QObject, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal, Slot)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QFont, QFontDatabase, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QProgressBar, QWidget

from . import common

FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")
FPS_MS = 16


def load_fonts() -> None:
    """Registra la tipografía Outfit (SIL OFL 1.1) incluida con la aplicación."""
    if not os.path.isdir(FONTS_DIR):
        return
    for f in sorted(os.listdir(FONTS_DIR)):
        if f.lower().endswith(".ttf"):
            QFontDatabase.addApplicationFont(os.path.join(FONTS_DIR, f))


def _c() -> dict:
    return common.colors() or {}


def _mix(a: QColor, b: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t), int(a.alpha() + (b.alpha() - a.alpha()) * t))


def _alpha(col: str, a: int) -> QColor:
    q = QColor(col)
    q.setAlpha(a)
    return q


def _font(px: int, weight: QFont.Weight = QFont.Medium) -> QFont:
    f = QFont("Outfit")
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


class _Tween:
    """Interpolación suave de un valor numérico."""

    def __init__(self, owner: QWidget, ms: int = 520) -> None:
        self.value = 0.0
        self.anim = QVariantAnimation(owner)
        self.anim.setDuration(ms)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._set)
        self.owner = owner

    def _set(self, v) -> None:
        self.value = float(v)
        self.owner.update()

    def to(self, target: float, instant: bool = False) -> None:
        self.anim.stop()
        if instant:
            self._set(target)
            return
        self.anim.setStartValue(float(self.value))
        self.anim.setEndValue(float(target))
        self.anim.start()


# --------------------------------------------------------------------------- #
class AnimatedProgress(QProgressBar):
    """Barra de avance animada (API idéntica a QProgressBar)."""

    def __init__(self, parent=None, on_dark: bool = False, show_text: bool = True) -> None:
        super().__init__(parent)
        self.on_dark = on_dark
        self.show_text = show_text
        self.setMinimumHeight(24)
        self.setMaximumHeight(28)
        self.setMinimumWidth(120)
        self.tw = _Tween(self)
        self.done = _Tween(self, 1400)
        self.done.anim.setEasingCurve(QEasingCurve.OutQuad)
        self.phase = 0.0
        self._t = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(FPS_MS)
        self.timer.timeout.connect(self._tick)

    # -- API ------------------------------------------------------------------
    def frac(self) -> Optional[float]:
        mn, mx = self.minimum(), self.maximum()
        if mx <= mn:
            return None
        return max(0.0, min(1.0, (self.value() - mn) / (mx - mn)))

    def active(self) -> bool:
        f = self.frac()
        return f is None or 0.0 < f < 1.0

    def setValue(self, v: int) -> None:  # noqa: N802 (API de Qt)
        prev = self.frac()
        super().setValue(v)
        f = self.frac()
        if f is None:
            self._wake()
            return
        if f < self.tw.value - 0.02:  # reinicio: sin animación hacia atrás
            self.tw.to(f, instant=True)
        else:
            self.tw.to(f)
        if f >= 1.0 and (prev is None or prev < 1.0):
            self.done.value = 0.0
            self.done.to(1.0)
        elif f < 1.0:
            self.done.to(0.0, instant=True)
        self._wake()

    def setRange(self, mn: int, mx: int) -> None:  # noqa: N802
        super().setRange(mn, mx)
        self._wake()

    def reset(self) -> None:
        super().reset()
        self.tw.to(0.0, instant=True)
        self.done.to(0.0, instant=True)

    # -- animación ------------------------------------------------------------
    def _wake(self) -> None:
        if self.isVisible() and not self.timer.isActive():
            self._t = time.monotonic()
            self.timer.start()
        self.update()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._wake()

    def hideEvent(self, e) -> None:
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self) -> None:
        now = time.monotonic()
        self.phase += now - self._t
        self._t = now
        if not self.active() and self.done.anim.state() != QVariantAnimation.Running \
                and self.tw.anim.state() != QVariantAnimation.Running:
            self.timer.stop()
        self.update()

    # -- dibujo ---------------------------------------------------------------
    def paintEvent(self, e) -> None:
        c = _c()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        text_w = 58 if self.show_text else 0
        th = 12.0
        full = QRectF(self.rect())
        r = QRectF(full.left() + 4, full.center().y() - th / 2, full.width() - 8 - text_w, th)
        rad = th / 2
        track = QPainterPath()
        track.addRoundedRect(r, rad, rad)
        p.fillPath(track, QColor(255, 255, 255, 46) if self.on_dark else QColor(c.get("track", "#EBD0D7")))
        if self.on_dark:
            a1, a2 = QColor("#FFFFFF"), QColor("#FFC2D2")
        else:
            a1, a2 = QColor(c.get("accent", "#9E1F3D")), QColor(c.get("accent2", "#C8456A"))
        good = QColor(c.get("good", "#1E9461")) if not self.on_dark else QColor("#7CF0B6")
        f = self.frac()
        active = self.active()
        pulse = 0.5 + 0.5 * math.sin(self.phase * 5.0)
        if f is None:  # indeterminado: cometa que va y viene
            p.save()
            p.setClipPath(track)
            w = r.width() * 0.32
            t = (math.sin(self.phase * 2.2) + 1) / 2
            x = r.left() - w + (r.width() + w) * t
            g = QLinearGradient(x, 0, x + w, 0)
            g.setColorAt(0, _alpha(a2.name(), 0))
            g.setColorAt(0.5, a1)
            g.setColorAt(1, _alpha(a2.name(), 0))
            p.fillRect(QRectF(x, r.top(), w, th), g)
            p.restore()
        else:
            shown = self.tw.value
            d = self.done.value
            fw = r.width() * shown
            if fw > 0.5:
                fw = max(fw, th)
                fill = QRectF(r.left(), r.top(), fw, th)
                fp = QPainterPath()
                fp.addRoundedRect(fill, rad, rad)
                g = QLinearGradient(fill.topLeft(), fill.topRight())
                g.setColorAt(0, _mix(a2, good, d))
                g.setColorAt(1, _mix(a1, good, d))
                p.fillPath(fp, g)
                if active:
                    p.save()
                    p.setClipPath(fp)
                    # rayas diagonales en movimiento
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, 40))
                    step = 14.0
                    off = (self.phase * 34.0) % (step * 2)
                    x = fill.left() - step * 3 + off
                    while x < fill.right() + step:
                        p.drawPolygon(QPolygonF([QPointF(x, fill.bottom()), QPointF(x + step, fill.bottom()),
                                                 QPointF(x + step + th, fill.top()), QPointF(x + th, fill.top())]))
                        x += step * 2
                    # brillo que recorre el relleno
                    sw = max(50.0, fw * 0.35)
                    sx = fill.left() - sw + (fw + sw) * ((self.phase / 1.5) % 1.0)
                    sg = QLinearGradient(sx, 0, sx + sw, 0)
                    sg.setColorAt(0, QColor(255, 255, 255, 0))
                    sg.setColorAt(0.5, QColor(255, 255, 255, 120))
                    sg.setColorAt(1, QColor(255, 255, 255, 0))
                    p.fillRect(QRectF(sx, fill.top(), sw, th), sg)
                    p.restore()
                    # punto luminoso que late en el frente
                    cx, cy = fill.right() - rad, fill.center().y()
                    glow = QRadialGradient(QPointF(cx, cy), th * (1.0 + 0.5 * pulse))
                    gc = QColor(a2 if not self.on_dark else QColor("#FFFFFF"))
                    gc.setAlpha(int(110 + 80 * pulse))
                    glow.setColorAt(0, gc)
                    glow.setColorAt(1, _alpha(gc.name(), 0))
                    p.setPen(Qt.NoPen)
                    p.setBrush(glow)
                    p.drawEllipse(QPointF(cx, cy), th * 1.5, th * 1.5)
                    p.setBrush(QColor("#FFFFFF"))
                    p.drawEllipse(QPointF(cx, cy), 3.0 + pulse, 3.0 + pulse)
                if d > 0.0:  # destello de finalización
                    ring = QColor(good)
                    ring.setAlpha(int(160 * (1 - d)))
                    p.setPen(QPen(ring, 2 + 6 * d))
                    p.setBrush(Qt.NoBrush)
                    p.drawRoundedRect(fill.adjusted(-3 * d, -3 * d, 3 * d, 3 * d), rad + 3 * d, rad + 3 * d)
        if self.show_text:
            tr = QRectF(r.right() + 6, full.top(), text_w - 6, full.height())
            p.setFont(_font(13, QFont.DemiBold))
            if f is None:
                txt, col = "· · ·", QColor("#FFFFFF") if self.on_dark else QColor(c.get("muted", "#8D6470"))
                dots = int(self.phase * 3) % 4
                txt = "•" * max(1, dots)
            elif f >= 1.0 and self.done.value > 0:
                txt, col = "✓ 100%", good
            else:
                txt = f"{self.tw.value * 100:.0f}%" if f > 0 or self.tw.value > 0 else "0%"
                col = QColor("#FFFFFF") if self.on_dark else QColor(c.get("text", "#2B1219"))
            p.setPen(col)
            p.drawText(tr, Qt.AlignVCenter | Qt.AlignRight, txt)
        p.end()


# --------------------------------------------------------------------------- #
class RingProgress(QWidget):
    """Anillo grande de avance con estela, halo y partículas en órbita."""

    def __init__(self, size: int = 140, on_dark: bool = True, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.on_dark = on_dark
        self.frac: Optional[float] = 0.0
        self.running = False
        self.caption = "en espera"
        self.tw = _Tween(self, 650)
        self.done = _Tween(self, 1500)
        self.phase = 0.0
        self._t = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(FPS_MS)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

    def set_progress(self, frac: Optional[float]) -> None:
        self.frac = frac
        if frac is not None:
            if frac < self.tw.value - 0.02:
                self.tw.to(frac, instant=True)
            else:
                self.tw.to(frac)
        self.update()

    def set_running(self, running: bool, caption: str = "") -> None:
        if self.running and not running and self.frac is not None and self.frac >= 0.999:
            self.done.value = 0.0
            self.done.to(1.0)
        elif running:
            self.done.to(0.0, instant=True)
        self.running = running
        if caption:
            self.caption = caption
        self.update()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._t = time.monotonic()
        self.timer.start()

    def hideEvent(self, e) -> None:
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self) -> None:
        now = time.monotonic()
        dt = now - self._t
        self._t = now
        self.phase += dt * (1.0 if self.running else 0.35)
        self.update()

    def paintEvent(self, e) -> None:
        c = _c()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = min(self.width(), self.height())
        ctr = QPointF(self.width() / 2, self.height() / 2)
        pen_w = s * 0.075
        rad = s / 2 - pen_w - s * 0.07
        box = QRectF(ctr.x() - rad, ctr.y() - rad, rad * 2, rad * 2)
        hi = QColor("#FFFFFF") if self.on_dark else QColor(c.get("accent", "#9E1F3D"))
        hi2 = QColor("#FFC2D2") if self.on_dark else QColor(c.get("accent2", "#C8456A"))
        good = QColor("#7CF0B6") if self.on_dark else QColor(c.get("good", "#1E9461"))
        d = self.done.value
        pulse = 0.5 + 0.5 * math.sin(self.phase * 4.0)
        # halo exterior que respira
        if self.running or d > 0:
            hg = QRadialGradient(ctr, s / 2)
            hc = QColor(hi2 if not d else good)
            hg.setColorAt(0.62, _alpha(hc.name(), 0))
            hg.setColorAt(0.80, _alpha(hc.name(), int(40 + 50 * pulse) if self.running else int(120 * (1 - d))))
            hg.setColorAt(1.0, _alpha(hc.name(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(hg)
            p.drawEllipse(ctr, s / 2, s / 2)
        # pista
        track = QColor(255, 255, 255, 40) if self.on_dark else QColor(c.get("track", "#EBD0D7"))
        p.setPen(QPen(track, pen_w, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(box)
        f = self.frac
        if f is None:  # indeterminado: arco que gira
            start = -self.phase * 360 * 0.9
            span = 70 + 50 * math.sin(self.phase * 2.0)
            cg = QConicalGradient(ctr, start)
            cg.setColorAt(0, hi)
            cg.setColorAt(span / 360.0, _alpha(hi2.name(), 0))
            cg.setColorAt(1, hi)
            p.setPen(QPen(QBrush(cg), pen_w, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(box, int(start * 16), int(-span * 16))
        else:
            v = self.tw.value
            if v > 0.001:
                span = 360 * v
                cg = QConicalGradient(ctr, 90)
                cg.setColorAt(0.0, _mix(hi, good, d))
                cg.setColorAt(max(0.001, min(0.999, 1 - v)), _mix(hi2, good, d))
                cg.setColorAt(1.0, _mix(hi, good, d))
                p.setPen(QPen(QBrush(cg), pen_w, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(box, 90 * 16, int(-span * 16))
                # cabeza luminosa de la estela
                ang = math.radians(90 - span)
                head = QPointF(ctr.x() + rad * math.cos(ang), ctr.y() - rad * math.sin(ang))
                if self.running:
                    gl = QRadialGradient(head, pen_w * (1.6 + 0.6 * pulse))
                    gl.setColorAt(0, _alpha("#FFFFFF", 220))
                    gl.setColorAt(1, _alpha("#FFFFFF", 0))
                    p.setPen(Qt.NoPen)
                    p.setBrush(gl)
                    p.drawEllipse(head, pen_w * 2.2, pen_w * 2.2)
                if d < 0.05:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor("#FFFFFF"))
                    p.drawEllipse(head, pen_w * 0.28, pen_w * 0.28)
        # partículas en órbita mientras trabaja
        if self.running:
            orb = rad + pen_w * 1.15
            for i, (speed, size, alpha) in enumerate(((1.25, 2.6, 230), (-0.8, 2.0, 170), (0.55, 1.6, 140))):
                a = self.phase * speed * math.tau + i * 2.1
                pt = QPointF(ctr.x() + orb * math.cos(a), ctr.y() + orb * math.sin(a))
                p.setBrush(_alpha(hi.name() if not self.on_dark else "#FFFFFF", alpha))
                p.drawEllipse(pt, size, size)
        # texto central
        txt_col = QColor("#FFFFFF") if self.on_dark else QColor(c.get("text", "#2B1219"))
        cap_col = QColor(255, 255, 255, 185) if self.on_dark else QColor(c.get("muted", "#8D6470"))
        if d > 0.5 and not self.running:
            p.setPen(QPen(_mix(txt_col, good, 1.0), s * 0.04, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            k = s * 0.1
            path = QPainterPath(QPointF(ctr.x() - k, ctr.y() - k * 0.15))
            path.lineTo(ctr.x() - k * 0.25, ctr.y() + k * 0.6)
            path.lineTo(ctr.x() + k * 1.05, ctr.y() - k * 0.75)
            p.setBrush(Qt.NoBrush)
            p.drawPath(QPainterPath(path))
            p.setPen(cap_col)
            p.setFont(_font(int(s * 0.085)))
            p.drawText(QRectF(0, ctr.y() + k * 1.0, self.width(), s * 0.16), Qt.AlignCenter, self.caption)
        else:
            if f is None:
                big = "•" * (1 + int(self.phase * 3) % 3)
                p.setFont(_font(int(s * 0.17), QFont.DemiBold))
                p.setPen(txt_col)
                p.drawText(QRectF(0, ctr.y() - s * 0.16, self.width(), s * 0.24), Qt.AlignCenter, big)
            else:
                num = f"{self.tw.value * 100:.0f}"
                fb = _font(int(s * 0.25), QFont.Medium)
                fs = _font(int(s * 0.11), QFont.Medium)
                p.setFont(fb)
                wb = p.fontMetrics().horizontalAdvance(num)
                p.setFont(fs)
                ws = p.fontMetrics().horizontalAdvance("%")
                x0 = ctr.x() - (wb + ws + 2) / 2
                base = ctr.y() + s * 0.06
                p.setPen(txt_col)
                p.setFont(fb)
                p.drawText(QPointF(x0, base), num)
                p.setFont(fs)
                p.setPen(cap_col)
                p.drawText(QPointF(x0 + wb + 2, base), "%")
            p.setPen(cap_col)
            p.setFont(_font(int(s * 0.082)))
            p.drawText(QRectF(0, ctr.y() + s * 0.1, self.width(), s * 0.14), Qt.AlignCenter, self.caption)
        p.end()


# --------------------------------------------------------------------------- #
class TaskHub(QObject):
    """Registro global de tareas en segundo plano. Emite ``tick`` a ~60 fps mientras haya alguna activa."""
    changed = Signal()
    tick = Signal(float)
    finished_one = Signal(str)

    _inst: Optional["TaskHub"] = None

    def __init__(self) -> None:
        super().__init__()
        self.tasks: Dict[int, dict] = {}
        self.phase = 0.0
        self._t = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(FPS_MS)
        self.timer.timeout.connect(self._tick)
        self.owner_of: Callable[[QObject], str] = lambda w: ""

    @classmethod
    def get(cls) -> "TaskHub":
        if cls._inst is None:
            cls._inst = TaskHub()
        return cls._inst

    def attach(self, worker) -> None:
        worker.started.connect(self._on_start)
        worker.finished.connect(self._on_finish)
        worker.progress.connect(self._on_progress)

    @Slot()
    def _on_start(self) -> None:
        w = self.sender()
        if w is None:
            return
        self.tasks[id(w)] = {"worker": w, "frac": None, "stage": "", "owner": self.owner_of(w),
                             "t0": time.monotonic()}
        if not self.timer.isActive():
            self._t = time.monotonic()
            self.timer.start()
        self.changed.emit()

    @Slot()
    def _on_finish(self) -> None:
        w = self.sender()
        t = self.tasks.pop(id(w), None)
        if t is not None:
            self.finished_one.emit(t.get("owner") or "")
        self.changed.emit()

    @Slot(str, object, object)
    def _on_progress(self, stage, d, t) -> None:
        w = self.sender()
        task = self.tasks.get(id(w))
        if task is None:
            return
        try:
            task["frac"] = max(0.0, min(1.0, float(d) / float(t))) if t else None
        except (TypeError, ValueError, ZeroDivisionError):
            task["frac"] = None
        if stage:
            task["stage"] = str(stage)
        self.changed.emit()

    def owners(self) -> set:
        return {t.get("owner") for t in self.tasks.values()}

    def _tick(self) -> None:
        now = time.monotonic()
        self.phase += now - self._t
        self._t = now
        self.tick.emit(self.phase)
        if not self.tasks:
            self.timer.stop()


class TaskPill(QWidget):
    """Píldora animada de la barra superior: muestra la tarea en curso y su avance."""
    clicked = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(38)
        self.setCursor(Qt.PointingHandCursor)
        self.hub = TaskHub.get()
        self.hub.changed.connect(self._refresh)
        self.hub.tick.connect(lambda _: self.update())
        self.hub.finished_one.connect(self._done)
        self.tw = _Tween(self, 500)
        self.flash = _Tween(self, 2600)
        self.flash.anim.setEasingCurve(QEasingCurve.Linear)
        self.flash.anim.finished.connect(self._refresh)
        self.label = ""
        self.owner = ""
        self.frac: Optional[float] = None
        self.hide()

    def _refresh(self) -> None:
        tasks = list(self.hub.tasks.values())
        if not tasks:
            if self.flash.anim.state() != QVariantAnimation.Running:
                self.hide()
            return
        t = tasks[-1]
        self.owner = t.get("owner") or ""
        stage = t.get("stage") or "Trabajando"
        extra = f"  +{len(tasks) - 1}" if len(tasks) > 1 else ""
        self.label = (self.owner + " · " if self.owner else "") + stage[:38] + extra
        self.frac = t.get("frac")
        if self.frac is not None:
            self.tw.to(self.frac)
        self.setToolTip(f"<b>Tarea en curso</b><br>{self.label}<br>Clic para ver la página de la tarea")
        self._resize()
        self.show()

    def _done(self, owner: str) -> None:
        self.owner = owner
        self.label = (owner + " · " if owner else "") + "Tarea terminada"
        self.frac = 1.0
        self.tw.to(1.0)
        self.flash.value = 0.0
        self.flash.to(1.0)
        self._resize()
        self.show()

    def _resize(self) -> None:
        self.setFont(_font(12, QFont.Medium))
        w = self.fontMetrics().horizontalAdvance(self.label) + 96
        self.setFixedWidth(min(420, max(170, w)))

    def mousePressEvent(self, e) -> None:
        self.clicked.emit(self.owner)

    def paintEvent(self, e) -> None:
        c = _c()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        ph = self.hub.phase
        done = self.flash.anim.state() == QVariantAnimation.Running and not self.hub.tasks
        good = QColor(c.get("good", "#1E9461"))
        bg = QLinearGradient(r.topLeft(), r.topRight())
        if done:
            bg.setColorAt(0, _mix(QColor("#2A0E17"), good, 0.85))
            bg.setColorAt(1, _mix(QColor("#2A0E17"), good, 0.65))
        else:
            bg.setColorAt(0, QColor("#2A0E17"))
            bg.setColorAt(1, QColor("#5E1226"))
        path = QPainterPath()
        path.addRoundedRect(r, r.height() / 2, r.height() / 2)
        p.fillPath(path, bg)
        # barra de avance en la base de la píldora
        p.save()
        p.setClipPath(path)
        if self.frac is None and not done:
            w = r.width() * 0.3
            x = r.left() - w + (r.width() + w) * ((ph * 0.7) % 1.0)
            g = QLinearGradient(x, 0, x + w, 0)
            g.setColorAt(0, QColor(255, 120, 155, 0))
            g.setColorAt(0.5, QColor(255, 120, 155, 200))
            g.setColorAt(1, QColor(255, 120, 155, 0))
            p.fillRect(QRectF(x, r.bottom() - 3, w, 3), g)
        else:
            fw = r.width() * self.tw.value
            g = QLinearGradient(r.left(), 0, r.left() + max(1.0, fw), 0)
            g.setColorAt(0, QColor("#C8456A") if not done else good.lighter(130))
            g.setColorAt(1, QColor("#FF9BB5") if not done else good.lighter(160))
            p.fillRect(QRectF(r.left(), r.bottom() - 3, fw, 3), g)
            # brillo que recorre la píldora
            sw = 60.0
            sx = r.left() - sw + (r.width() + sw) * ((ph / 1.4) % 1.0)
            sg = QLinearGradient(sx, 0, sx + sw, 0)
            sg.setColorAt(0, QColor(255, 255, 255, 0))
            sg.setColorAt(0.5, QColor(255, 255, 255, 34))
            sg.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(sx, r.top(), sw, r.height()), sg)
        p.restore()
        # minianillo
        cx, cy, rr = r.left() + 19, r.center().y(), 9.0
        box = QRectF(cx - rr, cy - rr, rr * 2, rr * 2)
        p.setPen(QPen(QColor(255, 255, 255, 50), 3))
        p.drawEllipse(box)
        p.setPen(QPen(QColor("#FFFFFF"), 3, Qt.SolidLine, Qt.RoundCap))
        if done:
            p.drawArc(box, 90 * 16, -360 * 16)
        elif self.frac is None:
            p.drawArc(box, int(-ph * 400 * 16), 100 * 16)
        else:
            p.drawArc(box, 90 * 16, int(-360 * 16 * max(0.03, self.tw.value)))
            ang = math.radians(90 - 360 * self.tw.value)
            p.setPen(Qt.NoPen)
            pulse = 0.5 + 0.5 * math.sin(ph * 6)
            p.setBrush(QColor(255, 255, 255, int(90 + 120 * pulse)))
            p.drawEllipse(QPointF(cx + rr * math.cos(ang), cy - rr * math.sin(ang)), 2.5 + pulse, 2.5 + pulse)
        # textos
        p.setPen(QColor("#FFFFFF"))
        p.setFont(_font(12, QFont.Medium))
        pct = "✓" if done else ("" if self.frac is None else f"{self.tw.value * 100:.0f}%")
        pr = QRectF(r.right() - 52, r.top(), 42, r.height())
        p.setFont(_font(12, QFont.DemiBold))
        p.drawText(pr, Qt.AlignVCenter | Qt.AlignRight, pct)
        p.setFont(_font(12, QFont.Medium))
        lr = QRectF(r.left() + 36, r.top(), r.width() - 36 - 58, r.height())
        p.drawText(lr, Qt.AlignVCenter | Qt.AlignLeft,
                   p.fontMetrics().elidedText(self.label, Qt.ElideRight, int(lr.width())))
        p.end()


# --------------------------------------------------------------------------- #
class Backdrop(QWidget):
    """Fondo ambiental difuminado (emula la escena desenfocada tras el vidrio)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)

    def paintEvent(self, e) -> None:
        c = _c()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        dark = c.get("dark", False)
        base = QLinearGradient(0, 0, w, h)
        if dark:
            base.setColorAt(0, QColor("#1E0911"))
            base.setColorAt(1, QColor("#0E0408"))
            blobs = [(0.12, 0.18, 0.55, "#5A1328", 170), (0.86, 0.12, 0.45, "#3B0D1C", 150),
                     (0.75, 0.9, 0.6, "#7A1F3B", 110), (0.05, 0.95, 0.5, "#2A0A15", 160),
                     (0.45, 0.45, 0.35, "#4A1424", 70)]
        else:
            base.setColorAt(0, QColor("#F6E5E8"))
            base.setColorAt(1, QColor("#E4BFC9"))
            blobs = [(0.10, 0.15, 0.55, "#FFF6F1", 230), (0.85, 0.10, 0.45, "#F2C4CF", 200),
                     (0.78, 0.88, 0.62, "#B95A75", 120), (0.04, 0.92, 0.5, "#9A4560", 110),
                     (0.50, 0.50, 0.40, "#F7DDE3", 150), (0.35, 0.05, 0.30, "#FFFFFF", 120)]
        p.fillRect(self.rect(), base)
        p.setPen(Qt.NoPen)
        m = max(w, h)
        for x, y, r, col, a in blobs:
            g = QRadialGradient(QPointF(w * x, h * y), m * r)
            g.setColorAt(0, _alpha(col, a))
            g.setColorAt(1, _alpha(col, 0))
            p.setBrush(g)
            p.drawRect(self.rect())
        # «ventana» luminosa difusa a la derecha, como en la escena de referencia
        for x0, ww, a in ((0.70, 0.10, 60 if not dark else 18), (0.83, 0.07, 45 if not dark else 12)):
            g = QLinearGradient(w * x0, 0, w * (x0 + ww), 0)
            g.setColorAt(0, QColor(255, 255, 255, 0))
            g.setColorAt(0.5, QColor(255, 255, 255, a))
            g.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(w * x0, 0, w * ww, h), g)
        p.end()


# --------------------------------------------------------------------------- #
class RevealOverlay(QWidget):
    """Transición circular: la página nueva se revela en un círculo que crece."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.old: Optional[QPixmap] = None
        self.new: Optional[QPixmap] = None
        self.center = QPointF(0, 0)
        self.t = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(560)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.InOutCubic)
        self.anim.valueChanged.connect(self._step)
        self.anim.finished.connect(self._end)
        self.hide()

    def play(self, old: QPixmap, new: QPixmap, center: QPointF) -> None:
        self.anim.stop()
        self.old, self.new, self.center = old, new, center
        self.setGeometry(self.parentWidget().rect())
        self.t = 0.0
        self.raise_()
        self.show()
        self.anim.start()

    def _step(self, v) -> None:
        self.t = float(v)
        self.update()

    def _end(self) -> None:
        self.hide()
        self.old = self.new = None

    def paintEvent(self, e) -> None:
        if self.old is None or self.new is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(0, 0, self.old)
        w, h = self.width(), self.height()
        far = max(math.hypot(self.center.x() - x, self.center.y() - y) for x in (0, w) for y in (0, h))
        rad = far * self.t
        clip = QPainterPath()
        clip.addEllipse(self.center, rad, rad)
        p.save()
        p.setClipPath(clip)
        p.drawPixmap(0, 0, self.new)
        p.restore()
        # borde vino suave en el frente de la onda
        if 0 < self.t < 1:
            ring = QRadialGradient(self.center, rad + 26)
            edge = max(0.0, min(1.0, rad / (rad + 26)))
            ring.setColorAt(max(0.0, edge - 0.02), QColor(94, 18, 38, 0))
            ring.setColorAt(edge, QColor(94, 18, 38, int(150 * (1 - self.t))))
            ring.setColorAt(1, QColor(94, 18, 38, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(ring)
            p.drawEllipse(self.center, rad + 26, rad + 26)
        p.end()
