"""
NEXUS — minimalist frameless layout (PySide6)
=============================================
A single rounded rectangle with a left icon rail and three traffic-light
window controls (red=close, yellow=minimize, green=fullscreen). Solid gray
surfaces, no gradients, no glow. The window is frameless and draggable.

All interactive states (rail buttons, action buttons, traffic lights, page
switches, the rail indicator) transition with cubic easing for a soft feel.

Run:      python nexus.py
Requires: pip install PySide6
"""

import sys
import math

from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QRectF, QPointF, Property, Signal,
)
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QFont, QFontDatabase,
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QStackedWidget, QLineEdit, QGraphicsOpacityEffect,
)

# ---------------------------------------------------------------------------
# Solid gray palette — no gradients
# ---------------------------------------------------------------------------
WINDOW_BG    = QColor("#1e2024")   # the rounded rectangle
RAIL_BG      = QColor("#17191c")   # left rail, slightly darker
CARD_BG      = QColor("#26292e")   # cards / inputs, slightly lighter
BTN_BG       = QColor("#2f333a")   # buttons
BTN_HOVER    = QColor("#3a3f47")
ACTIVE_BG    = QColor("#3a3f47")   # active rail button
TEXT_BRIGHT  = QColor("#eef1f5")
TEXT_MUTED   = QColor("#8b93a1")
TEXT_DIM     = QColor("#565d68")
HAIRLINE     = QColor(255, 255, 255, 20)

TRAFFIC = {"close": "#ff5f57", "min": "#febc2e", "full": "#28c840"}


def font(size, weight=QFont.Normal, spacing=0.0):
    f = QFont()
    for fam in ("Inter", "SF Pro Display", "Segoe UI", "Helvetica Neue", "Arial"):
        if fam in QFontDatabase.families():
            f.setFamily(fam)
            break
    f.setPointSize(size)
    f.setWeight(weight)
    if spacing:
        f.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    return f


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return QColor(
        int(lerp(c1.red(),   c2.red(),   t)),
        int(lerp(c1.green(), c2.green(), t)),
        int(lerp(c1.blue(),  c2.blue(),  t)),
        int(lerp(c1.alpha(), c2.alpha(), t)),
    )


# ===========================================================================
# Traffic-light window control — eased brightness on hover
# ===========================================================================
class TrafficButton(QWidget):
    clicked = Signal()

    def __init__(self, color_hex, parent=None):
        super().__init__(parent)
        self._c = QColor(color_hex)
        self._t = 0.0
        self.setFixedSize(13, 13)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"t", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_t(self):
        return self._t

    def set_t(self, v):
        self._t = v
        self.update()

    t = Property(float, get_t, set_t)

    def _to(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, _):
        self._to(1.0)

    def leaveEvent(self, _):
        self._to(0.0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # dim when idle, full color on hover
        c = lerp_color(self._c.darker(118), self._c, self._t)
        p.setBrush(c)
        p.setPen(Qt.NoPen)
        p.drawEllipse(self.rect().adjusted(1, 1, -1, -1))
        p.end()


# ===========================================================================
# Icon rail button — eased background + glyph color (cubic)
# ===========================================================================
class RailButton(QWidget):
    clicked = Signal(int)

    def __init__(self, glyph, index, parent=None):
        super().__init__(parent)
        self.glyph = glyph
        self.index = index
        self._active = False
        self._hover = False
        self._t = 0.0  # 0..1 animated highlight strength
        self.setFixedSize(48, 48)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"t", self)
        self._anim.setDuration(260)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_t(self):
        return self._t

    def set_t(self, v):
        self._t = v
        self.update()

    t = Property(float, get_t, set_t)

    def _retarget(self):
        target = 1.0 if (self._active or self._hover) else 0.0
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(target)
        self._anim.start()

    def setActive(self, value):
        self._active = value
        self._retarget()

    def enterEvent(self, _):
        self._hover = True
        self._retarget()

    def leaveEvent(self, _):
        self._hover = False
        self._retarget()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.index)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(3, 3, -3, -3)

        if self._t > 0.001:
            base = ACTIVE_BG if self._active else BTN_BG
            fill = QColor(base.red(), base.green(), base.blue(), int(255 * self._t))
            p.setBrush(fill)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(rect, 12, 12)

        col = lerp_color(TEXT_MUTED, TEXT_BRIGHT, self._t)
        self._draw_glyph(p, rect.center(), col)
        p.end()

    def _draw_glyph(self, p, c, col):
        p.setPen(QPen(col, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        cx, cy = c.x(), c.y()
        s = 8
        name = self.glyph
        if name == "dashboard":
            g = 2.2
            for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                rx = cx + (g if ox > 0 else -s)
                ry = cy + (g if oy > 0 else -s)
                p.drawRoundedRect(QRectF(rx, ry, s - g, s - g), 1.8, 1.8)
        elif name == "blueprint":
            p.drawRoundedRect(QRectF(cx - s, cy - s, 2 * s - 3, 2 * s), 2, 2)
            p.drawLine(QPointF(cx - s + 3, cy - 3), QPointF(cx + s - 8, cy - 3))
            p.drawLine(QPointF(cx - s + 3, cy + 3), QPointF(cx + s - 8, cy + 3))
            p.drawLine(QPointF(cx + 1, cy + s - 1), QPointF(cx + s + 1, cy - s + 1))
        elif name == "form":
            p.drawRoundedRect(QRectF(cx - s + 2, cy - s, 2 * s - 4, 2 * s), 2, 2)
            p.drawRoundedRect(QRectF(cx - 4, cy - s - 3, 8, 5), 1.5, 1.5)
            for dy in (-4, 2, 8):
                p.drawLine(QPointF(cx - s + 6, cy + dy), QPointF(cx + s - 6, cy + dy))
        elif name == "connection":
            nodes = [QPointF(cx - s + 2, cy - s + 3),
                     QPointF(cx - s + 2, cy + s - 3),
                     QPointF(cx + s - 2, cy)]
            p.drawLine(nodes[0], nodes[2])
            p.drawLine(nodes[1], nodes[2])
            for n in nodes:
                p.setBrush(RAIL_BG)
                p.drawEllipse(n, 2.8, 2.8)
                p.setBrush(Qt.NoBrush)
        elif name == "gear":
            outer, inner, teeth = s, s - 3.5, 8
            path = QPainterPath()
            for i in range(teeth * 2):
                ang = math.pi * i / teeth
                rad = outer if i % 2 == 0 else inner
                pt = QPointF(cx + rad * math.cos(ang), cy + rad * math.sin(ang))
                path.moveTo(pt) if i == 0 else path.lineTo(pt)
            path.closeSubpath()
            p.drawPath(path)
            p.drawEllipse(QPointF(cx, cy), 2.8, 2.8)


# ===========================================================================
# Sliding indicator — solid, animated with OutCubic
# ===========================================================================
class RailIndicator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._y = 0.0
        self.setFixedSize(3, 24)
        self._anim = QPropertyAnimation(self, b"yPos", self)
        self._anim.setDuration(420)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def get_y(self):
        return self._y

    def set_y(self, v):
        self._y = v
        self.move(self.x(), int(v))

    yPos = Property(float, get_y, set_y)

    def slide_to(self, y):
        self._anim.stop()
        self._anim.setStartValue(float(self.y()))
        self._anim.setEndValue(float(y))
        self._anim.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(TEXT_BRIGHT)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(self.rect(), 1.5, 1.5)
        p.end()


# ===========================================================================
# Buttons — solid gray, no gradient. Eased hover (cubic).
# ===========================================================================
class PillButton(QPushButton):
    def __init__(self, text, kind="secondary", parent=None):
        super().__init__(text, parent)
        self.kind = kind
        self.setCursor(Qt.PointingHandCursor if kind != "disabled" else Qt.ArrowCursor)
        self.setFont(font(11, QFont.DemiBold))
        self.setFixedHeight(38)
        self.setMinimumWidth(110)
        self._t = 0.0  # 0..1 animated hover
        if kind == "disabled":
            self.setEnabled(False)
        self._anim = QPropertyAnimation(self, b"t", self)
        self._anim.setDuration(240)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_t(self):
        return self._t

    def set_t(self, v):
        self._t = v
        self.update()

    t = Property(float, get_t, set_t)

    def _to(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, _):
        if self.isEnabled():
            self._to(1.0)

    def leaveEvent(self, _):
        if self.isEnabled():
            self._to(0.0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 10, 10)

        if self.kind == "primary":
            fill = lerp_color(QColor("#e8eaee"), QColor("#ffffff"), self._t)
            p.fillPath(path, fill)
            txt = QColor("#1e2024")
        elif self.kind == "disabled":
            p.fillPath(path, QColor("#23262b"))
            txt = TEXT_DIM
        else:  # secondary
            p.fillPath(path, lerp_color(BTN_BG, BTN_HOVER, self._t))
            border = QColor(255, 255, 255, int(lerp(20, 60, self._t)))
            p.setPen(QPen(border, 1))
            p.drawPath(path)
            txt = TEXT_BRIGHT

        p.setPen(txt)
        p.setFont(self.font())
        p.drawText(self.rect(), Qt.AlignCenter, self.text())
        p.end()


# ===========================================================================
# Solid card surface
# ===========================================================================
class Card(QFrame):
    def __init__(self, fill=CARD_BG, radius=14, parent=None):
        super().__init__(parent)
        self._fill = fill
        self._radius = radius
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        p.fillPath(path, self._fill)
        p.setPen(QPen(HAIRLINE, 1))
        p.drawPath(path)
        p.end()


# ===========================================================================
# Main frameless window: one rounded rectangle, left rail
# ===========================================================================
class Nexus(QWidget):
    NAV = [
        ("dashboard",  "Overview",     "Live performance across every deployed model."),
        ("blueprint",  "Model Craft",  "Design, version, and refine your model blueprints."),
        ("form",       "Sample Exam",  "Run evaluation batches and inspect sample outputs."),
        ("connection", "Connections",  "Wire data sources and downstream integrations."),
    ]
    CONFIG = ("gear", "Settings", "Workspace preferences and access controls.")
    RADIUS = 18

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEXUS")
        self.resize(980, 620)
        self.setMinimumSize(820, 540)
        # frameless + transparent so our rounded corners show
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self._drag_pos = None
        self.rail_buttons = []
        self._build()
        self.select(3)  # open on Connections to match your screenshot

    # ---- the rounded rectangle background ----
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, self.RADIUS, self.RADIUS)
        p.fillPath(path, WINDOW_BG)
        p.end()

    # ---- layout ----
    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_content(), 1)
        root.addWidget(self._build_rail(), 0)

    def _build_content(self):
        wrap = QWidget()
        outer = QVBoxLayout(wrap)
        outer.setContentsMargins(34, 22, 30, 30)
        outer.setSpacing(0)

        # traffic-light controls, top-left
        traffic = QHBoxLayout()
        traffic.setSpacing(8)
        b_close = TrafficButton(TRAFFIC["close"]); b_close.clicked.connect(self.close)
        b_min = TrafficButton(TRAFFIC["min"]); b_min.clicked.connect(self.showMinimized)
        b_full = TrafficButton(TRAFFIC["full"]); b_full.clicked.connect(self._toggle_full)
        traffic.addWidget(b_close)
        traffic.addWidget(b_min)
        traffic.addWidget(b_full)
        traffic.addStretch(1)
        outer.addLayout(traffic)
        outer.addSpacing(20)

        # heading + subtitle (per page)
        self.heading = QLabel("")
        self.heading.setFont(font(28, QFont.Bold))
        self.heading.setStyleSheet("color:#eef1f5;")
        outer.addWidget(self.heading)

        self.sub = QLabel("")
        self.sub.setFont(font(13))
        self.sub.setStyleSheet("color:#8b93a1;")
        outer.addWidget(self.sub)
        outer.addSpacing(16)

        # search input
        search = QLineEdit()
        search.setPlaceholderText("Search models, runs, connections…")
        search.setFont(font(12))
        search.setFixedHeight(40)
        search.setStyleSheet(
            "QLineEdit{background:#26292e; border:1px solid rgba(255,255,255,20);"
            " border-radius:11px; padding-left:14px; color:#eef1f5;}"
            "QLineEdit:focus{border:1px solid #565d68;}"
        )
        outer.addWidget(search)
        outer.addSpacing(14)

        # actions
        actions = QHBoxLayout(); actions.setSpacing(10)
        actions.addWidget(PillButton("Deploy model", "primary"))
        actions.addWidget(PillButton("Import", "secondary"))
        actions.addWidget(PillButton("Archive", "disabled"))
        actions.addStretch(1)
        outer.addLayout(actions)
        outer.addSpacing(16)

        # swappable page area with crossfade
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        for glyph, _, _ in self.NAV:
            self.stack.addWidget(self._make_page(glyph))
        self.stack.addWidget(self._make_page(self.CONFIG[0]))

        self._fade = QGraphicsOpacityEffect(self.stack)
        self.stack.setGraphicsEffect(self._fade)
        self._fade_anim = QPropertyAnimation(self._fade, b"opacity", self)
        self._fade_anim.setDuration(300)
        self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)

        return wrap

    def _make_page(self, glyph):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(24, 22, 24, 22)
        cl.setSpacing(6)
        title = {"dashboard": "Connected overview",
                 "blueprint": "Blueprint canvas",
                 "form": "Evaluation queue",
                 "connection": "Connected sources",
                 "gear": "Preferences"}.get(glyph, "Panel")
        t = QLabel(title); t.setFont(font(15, QFont.DemiBold))
        t.setStyleSheet("color:#eef1f5;")
        hint = QLabel("This section's controls live here. The layout and "
                      "surfaces are reusable across pages.")
        hint.setWordWrap(True); hint.setFont(font(12))
        hint.setStyleSheet("color:#8b93a1;")
        cl.addWidget(t); cl.addWidget(hint)

        lay.addWidget(card)
        lay.addStretch(1)
        return page

    def _build_rail(self):
        rail = Card(fill=RAIL_BG, radius=0)
        rail.setFixedWidth(68)
        lay = QVBoxLayout(rail)
        lay.setContentsMargins(0, 18, 0, 18)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignHCenter)

        self.indicator = RailIndicator(rail)

        for i, (glyph, _, _) in enumerate(self.NAV):
            b = RailButton(glyph, i)
            b.clicked.connect(self.select)
            self.rail_buttons.append(b)
            lay.addWidget(b, 0, Qt.AlignHCenter)

        lay.addStretch(1)
        sep = QFrame(); sep.setFixedSize(24, 1)
        sep.setStyleSheet("background: rgba(255,255,255,20);")
        lay.addWidget(sep, 0, Qt.AlignHCenter)
        lay.addSpacing(6)

        cfg = RailButton(self.CONFIG[0], len(self.NAV))
        cfg.clicked.connect(self.select)
        self.rail_buttons.append(cfg)
        lay.addWidget(cfg, 0, Qt.AlignHCenter)

        return rail

    # ---- behaviour ----
    def select(self, index):
        items = self.NAV + [self.CONFIG]
        _, heading, subtitle = items[index]
        self.heading.setText(heading)
        self.sub.setText(subtitle)

        for i, b in enumerate(self.rail_buttons):
            b.setActive(i == index)

        btn = self.rail_buttons[index]
        gp = btn.mapTo(self.indicator.parentWidget(), btn.rect().center())
        y = gp.y() - self.indicator.height() // 2
        self.indicator.move(4, y)
        self.indicator.slide_to(y)

        self.stack.setCurrentIndex(index)
        self._fade_anim.stop()
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.start()

    def _toggle_full(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    # ---- drag-to-move (frameless) ----
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag_pos is not None and e.buttons() & Qt.LeftButton and not self.isMaximized():
            self.move(e.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, _):
        self._drag_pos = None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NEXUS")
    w = Nexus()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()