"""
Pipeline API Studio - Windows 7 Aero shell (PySide6)
====================================================
The title bar is integrated into ONE continuous glass frame that wraps all
four sides (top caption + left/right/bottom borders are the same glass
material and width). Palette shifted to a light, clear blue fading to
near-white.

Run:      python win7_pipeline_studio_aero.py
Requires: pip install PySide6
"""

import sys
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal, Property, QEasingCurve, QPropertyAnimation, QRectF, QPointF
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QFont, QFontDatabase,
    QLinearGradient, QRadialGradient
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLineEdit, QGraphicsOpacityEffect
)


# =========================================================
# WINDOWS 7 AERO PALETTE - LIGHT / CLEAR BLUE
# =========================================================
# Continuous glass frame (top caption + all borders share these).
FRAME_TOP = QColor("#d3e4f4")
FRAME_MID = QColor("#b2cee8")
FRAME_LOW = QColor("#e0eef9")
FRAME_REFLECT = QColor("#a0c1e1")
FRAME_OUTER_LINE = QColor(120, 152, 186, 235)
FRAME_INNER_DARK = QColor(96, 128, 164, 210)
FRAME_INNER_HI = QColor(255, 255, 255, 200)

# Caption keys (inset separated glass buttons).
KEY_TOP = QColor(250, 253, 255, 240)
KEY_BOT = QColor(212, 230, 246, 240)
KEY_HV_TOP = QColor(232, 245, 255, 250)
KEY_HV_BOT = QColor(182, 216, 246, 250)
KEY_BORDER = QColor(120, 156, 192, 200)
KEY_GLYPH = QColor("#2a4a6e")

CLOSE_TOP = QColor(220, 96, 82)
CLOSE_BOT = QColor(176, 40, 32)
CLOSE_HV_TOP = QColor(238, 120, 104)
CLOSE_HV_BOT = QColor(196, 48, 38)
CLOSE_BORDER = QColor(150, 44, 36)

TITLE_TEXT = QColor("#2b557f")

# Light clear-blue button gloss stops.
BTN_EDGE_DARK = QColor("#2f6196")
BTN_TOP_A = QColor("#eaf5ff")
BTN_TOP_B = QColor("#bfe0fb")
BTN_BOT_A = QColor("#8ec4ef")
BTN_BOT_B = QColor("#5ba0db")
BTN_HV_TOP_A = QColor("#f6fbff")
BTN_HV_TOP_B = QColor("#d6edff")
BTN_HV_BOT_A = QColor("#a9d6f5")
BTN_HV_BOT_B = QColor("#74b3e6")

# Glass info panels (header / sidebar).
GLASS_TOP = QColor(255, 255, 255, 150)
GLASS_MID = QColor(190, 220, 245, 95)
GLASS_BOT = QColor(150, 190, 226, 120)
GLASS_BORDER = QColor(210, 232, 250, 180)

# Off-white content panel.
WHITE_TOP = QColor(248, 250, 252, 255)
WHITE_BOT = QColor(240, 244, 248, 255)
WHITE_BORDER = QColor(150, 178, 206, 200)

# Inputs
INPUT_BORDER = QColor("#8aa2b8")
INPUT_BORDER_TOP = QColor("#a6b8ca")
INPUT_FOCUS = QColor("#56a5ec")
INPUT_TEXT = QColor("#1a1a1a")

# Text
TEXT_TITLE = QColor("#1d4e7e")
TEXT_BODY = QColor("#2c5680")
TEXT_SOFT = QColor("#3f6a96")
TEXT_DIM = QColor("#6f93b6")


@dataclass(frozen=True)
class PageSpec:
    key: str
    title: str
    subtitle: str
    search_hint: str


PAGES = [
    PageSpec("ui_dash", "UI Dash Control", "Control shell behavior, active visual modules, and operator actions.", "Search windows, sessions, views..."),
    PageSpec("pipeline", "Pipeline Stack Control", "Organize, validate, and execute XML-driven automation stacks.", "Search pipelines, nodes, stages..."),
    PageSpec("model", "Model Creator Workstation", "Build model patterns, delimiters, column rules, functions, and engine settings.", "Search columns, pages, rules..."),
    PageSpec("api_ctrl", "API Controller", "Start, stop, route, and inspect local automation API endpoints.", "Search endpoints, routes, payloads..."),
    PageSpec("api_dash", "API Dash Control", "Monitor traffic, latency, failures, and recent task activity.", "Search requests, errors, activity..."),
    PageSpec("config", "Config", "Adjust paths, parser behavior, execution defaults, and API environment settings.", "Search config keys, folders, flags..."),
]


# =========================================================
# HELPERS
# =========================================================
def ui_font(size, weight=QFont.Normal):
    f = QFont()
    fams = QFontDatabase.families()
    for fam in ("Segoe UI", "Tahoma", "Arial", "DejaVu Sans"):
        if fam in fams:
            f.setFamily(fam)
            break
    f.setPointSize(size)
    f.setWeight(weight)
    return f


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return QColor(
        int(lerp(c1.red(), c2.red(), t)),
        int(lerp(c1.green(), c2.green(), t)),
        int(lerp(c1.blue(), c2.blue(), t)),
        int(lerp(c1.alpha(), c2.alpha(), t)),
    )


def label(text, size=9, weight=QFont.Normal, color=TEXT_BODY, wrap=False):
    w = QLabel(text)
    w.setFont(ui_font(size, weight))
    w.setWordWrap(wrap)
    w.setStyleSheet(
        f"color: rgba({color.red()}, {color.green()}, {color.blue()}, {color.alpha()});"
        f"background: transparent;"
    )
    return w


def login_input(placeholder, height=28):
    box = QLineEdit()
    box.setPlaceholderText(placeholder)
    box.setFont(ui_font(9))
    box.setFixedHeight(height)
    box.setStyleSheet(f"""
        QLineEdit {{
            background: rgba(255,255,255,250);
            border: 1px solid {INPUT_BORDER.name()};
            border-top-color: {INPUT_BORDER_TOP.name()};
            border-radius: 3px;
            padding-left: 8px;
            padding-right: 8px;
            color: {INPUT_TEXT.name()};
            selection-background-color: #2a75b8;
        }}
        QLineEdit:focus {{
            border: 1px solid {INPUT_FOCUS.name()};
            background: white;
        }}
    """)
    return box


# =========================================================
# AERO GLASS PANELS
# =========================================================
class AeroPanel(QFrame):
    def __init__(self, radius=5, white=False, parent=None):
        super().__init__(parent)
        self.radius = radius
        self.white = white
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        outer = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(outer, self.radius, self.radius)

        grad = QLinearGradient(outer.topLeft(), outer.bottomLeft())
        if self.white:
            grad.setColorAt(0.0, WHITE_TOP)
            grad.setColorAt(1.0, WHITE_BOT)
            border = WHITE_BORDER
        else:
            grad.setColorAt(0.0, GLASS_TOP)
            grad.setColorAt(0.5, GLASS_MID)
            grad.setColorAt(1.0, GLASS_BOT)
            border = GLASS_BORDER

        p.fillPath(path, grad)

        gloss = QRectF(outer.left() + 1.5, outer.top() + 1.5,
                       outer.width() - 3, outer.height() * 0.45)
        gpath = QPainterPath()
        r2 = max(1.0, self.radius - 1.5)
        gpath.addRoundedRect(gloss, r2, r2)
        p.fillPath(gpath, QColor(255, 255, 255, 80 if self.white else 60))

        inner = QPainterPath()
        inner.addRoundedRect(outer.adjusted(1, 1, -1, -1),
                             max(1.0, self.radius - 1), max(1.0, self.radius - 1))
        p.setPen(QPen(QColor(255, 255, 255, 110 if self.white else 80), 1))
        p.drawPath(inner)

        p.setPen(QPen(border, 1))
        p.drawPath(path)


# =========================================================
# CAPTION KEYS (inset, separated glass buttons)
# =========================================================
class CaptionButton(QWidget):
    clicked = Signal()

    def __init__(self, kind="min", parent=None):
        super().__init__(parent)
        self.kind = kind
        self._hover = 0.0
        self._press = 0.0
        self.setFixedSize(34 if kind != "close" else 46, 22)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"hover", self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_hover(self):
        return self._hover

    def set_hover(self, v):
        self._hover = v
        self.update()

    hover = Property(float, get_hover, set_hover)

    def _go(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, _):
        self._go(1.0)

    def leaveEvent(self, _):
        self._go(0.0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = 1.0
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = 0.0
            self.update()
            if self.rect().contains(e.position().toPoint()):
                self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 4, 4)

        if self.kind == "close":
            top = mix(CLOSE_TOP, CLOSE_HV_TOP, self._hover)
            bot = mix(CLOSE_BOT, CLOSE_HV_BOT, self._hover)
            border = CLOSE_BORDER
            glyph = QColor(255, 255, 255)
        else:
            top = mix(KEY_TOP, KEY_HV_TOP, self._hover)
            bot = mix(KEY_BOT, KEY_HV_BOT, self._hover)
            border = KEY_BORDER
            glyph = KEY_GLYPH

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0.0, top)
        grad.setColorAt(0.49, mix(top, bot, 0.35))
        grad.setColorAt(0.50, mix(top, bot, 0.62))
        grad.setColorAt(1.0, bot)
        p.fillPath(path, grad)

        if self._press > 0.5:
            p.fillPath(path, QColor(0, 0, 30, 40))

        gloss = QRectF(rect.left() + 1.5, rect.top() + 1.5, rect.width() - 3, rect.height() * 0.44)
        gpath = QPainterPath()
        gpath.addRoundedRect(gloss, 3, 3)
        p.fillPath(gpath, QColor(255, 255, 255, 90))

        p.setPen(QPen(QColor(255, 255, 255, 150), 1))
        inn = QPainterPath()
        inn.addRoundedRect(rect.adjusted(1, 1, -1, -1), 3, 3)
        p.drawPath(inn)
        p.setPen(QPen(border, 1))
        p.drawPath(path)

        p.setPen(QPen(glyph, 1.4))
        cx = self.width() / 2
        cy = self.height() / 2 + 1
        if self.kind == "min":
            p.drawLine(int(cx - 5), int(cy + 4), int(cx + 5), int(cy + 4))
        elif self.kind == "max":
            p.setBrush(Qt.NoBrush)
            p.drawRect(int(cx - 6), int(cy - 5), 12, 10)
            p.drawLine(int(cx - 6), int(cy - 4), int(cx + 6), int(cy - 4))
        else:
            p.drawLine(int(cx - 5), int(cy - 5), int(cx + 5), int(cy + 5))
            p.drawLine(int(cx + 5), int(cy - 5), int(cx - 5), int(cy + 5))


# =========================================================
# AERO BLUE BUTTONS
# =========================================================
class _GlossMixin:
    def _init_anim(self):
        self._hover = 0.0
        self._press = 0.0
        self._anim = QPropertyAnimation(self, b"hover", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_hover(self):
        return self._hover

    def set_hover(self, v):
        self._hover = v
        self.update()

    hover = Property(float, get_hover, set_hover)

    def _go(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, _):
        self._go(1.0)

    def leaveEvent(self, _):
        self._go(0.0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = 1.0
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = 0.0
            self.update()
            if self.rect().contains(e.position().toPoint()):
                self.clicked.emit()


def paint_aero_gloss(p, rect, radius, hover, press):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    top_a = mix(BTN_TOP_A, BTN_HV_TOP_A, hover)
    top_b = mix(BTN_TOP_B, BTN_HV_TOP_B, hover)
    bot_a = mix(BTN_BOT_A, BTN_HV_BOT_A, hover)
    bot_b = mix(BTN_BOT_B, BTN_HV_BOT_B, hover)

    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    grad.setColorAt(0.0, top_a)
    grad.setColorAt(0.49, top_b)
    grad.setColorAt(0.50, bot_a)
    grad.setColorAt(1.0, bot_b)
    p.fillPath(path, grad)

    if press > 0.5:
        p.fillPath(path, QColor(0, 0, 30, 40))

    hi = QRectF(rect.left() + 2, rect.top() + 1.5, rect.width() - 4, rect.height() * 0.30)
    hipath = QPainterPath()
    rr = max(1.0, radius - 1.5)
    hipath.addRoundedRect(hi, rr, rr)
    hg = QLinearGradient(hi.topLeft(), hi.bottomLeft())
    hg.setColorAt(0.0, QColor(255, 255, 255, 200))
    hg.setColorAt(1.0, QColor(255, 255, 255, 40))
    p.fillPath(hipath, hg)

    refl = QRectF(rect.left() + 2, rect.center().y(), rect.width() - 4, rect.height() * 0.42)
    rpath = QPainterPath()
    rpath.addRoundedRect(refl, rr, rr)
    rg = QLinearGradient(refl.topLeft(), refl.bottomLeft())
    rg.setColorAt(0.0, QColor(255, 255, 255, 70))
    rg.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillPath(rpath, rg)

    p.setPen(QPen(QColor(255, 255, 255, 190), 1))
    inner = QPainterPath()
    inner.addRoundedRect(rect.adjusted(1, 1, -1, -1), max(1.0, radius - 1), max(1.0, radius - 1))
    p.drawPath(inner)
    p.setPen(QPen(BTN_EDGE_DARK, 1))
    p.drawPath(path)


class RoundArrowButton(_GlossMixin, QWidget):
    clicked = Signal()

    def __init__(self, text="\u2192", diameter=34, parent=None):
        super().__init__(parent)
        self.text = text
        self.setFixedSize(diameter, diameter)
        self.setCursor(Qt.PointingHandCursor)
        self._init_anim()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)

        cg = QRadialGradient(QPointF(rect.center().x(), rect.top() + rect.height() * 0.32),
                             rect.width() * 0.85)
        cg.setColorAt(0.0, mix(QColor("#f4fbff"), QColor("#ffffff"), self._hover))
        cg.setColorAt(0.4, mix(BTN_TOP_B, BTN_HV_TOP_B, self._hover))
        cg.setColorAt(0.72, mix(BTN_BOT_A, BTN_HV_BOT_A, self._hover))
        cg.setColorAt(1.0, mix(BTN_BOT_B, BTN_HV_BOT_B, self._hover))
        p.setBrush(cg)
        p.setPen(QPen(BTN_EDGE_DARK, 1.3))
        p.drawEllipse(rect)

        if self._press > 0.5:
            p.setBrush(QColor(0, 0, 30, 40))
            p.setPen(Qt.NoPen)
            p.drawEllipse(rect)

        cap = QRectF(rect.left() + 2, rect.top() + 1.5, rect.width() - 4, rect.height() * 0.42)
        capPath = QPainterPath()
        capPath.addEllipse(cap)
        cg2 = QLinearGradient(cap.topLeft(), cap.bottomLeft())
        cg2.setColorAt(0.0, QColor(255, 255, 255, 210))
        cg2.setColorAt(1.0, QColor(255, 255, 255, 30))
        p.fillPath(capPath, cg2)

        p.setPen(QPen(QColor(255, 255, 255, 170), 1))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(rect.adjusted(1.5, 1.5, -1.5, -1.5))

        p.setPen(QColor("#1c4f80"))
        p.setFont(ui_font(15, QFont.Bold))
        p.drawText(self.rect(), Qt.AlignCenter, self.text)


class LoginButton(_GlossMixin, QWidget):
    clicked = Signal()

    def __init__(self, text="Button", parent=None):
        super().__init__(parent)
        self.text = text
        self.setFixedHeight(32)
        self.setMinimumWidth(120)
        self.setCursor(Qt.PointingHandCursor)
        self._init_anim()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        paint_aero_gloss(p, rect, radius=4, hover=self._hover, press=self._press)
        p.setPen(QColor("#1c4f80"))
        p.setFont(ui_font(11, QFont.DemiBold))
        p.drawText(self.rect(), Qt.AlignCenter, self.text)


# =========================================================
# SIDEBAR NAV BUTTONS
# =========================================================
class NavButton(QWidget):
    clicked = Signal(int)

    def __init__(self, index, text, parent=None):
        super().__init__(parent)
        self.index = index
        self.text = text
        self._active = False
        self._hover = False
        self._t = 0.0
        self.setFixedHeight(33)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"progress", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_progress(self):
        return self._t

    def set_progress(self, v):
        self._t = v
        self.update()

    progress = Property(float, get_progress, set_progress)

    def setActive(self, value):
        self._active = value
        self._retarget()

    def _retarget(self):
        target = 1.0 if self._active or self._hover else 0.0
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(target)
        self._anim.start()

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
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 4, 4)

        if self._t > 0.01:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            if self._active:
                grad.setColorAt(0.0, mix(QColor("#e4f2ff"), QColor("#ffffff"), min(0.5, self._t)))
                grad.setColorAt(0.49, QColor("#bfe0fb"))
                grad.setColorAt(0.50, QColor("#8ec4ef"))
                grad.setColorAt(1.0, QColor("#5ba0db"))
            else:
                grad.setColorAt(0.0, QColor(255, 255, 255, int(120 * self._t)))
                grad.setColorAt(1.0, QColor(180, 212, 240, int(90 * self._t)))
            p.fillPath(path, grad)
            p.setPen(QPen(QColor(170, 205, 238, int(180 * self._t)), 1))
            p.drawPath(path)
            if self._active:
                hi = QRectF(rect.left() + 2, rect.top() + 1.5, rect.width() - 4, rect.height() * 0.40)
                p.fillRect(hi, QColor(255, 255, 255, 90))

        p.setPen(Qt.NoPen)
        dot = QColor("#1d4e7e") if self._active else QColor(120, 152, 186)
        p.setBrush(dot)
        p.drawEllipse(QPointF(13, self.height() / 2), 2.7, 2.7)

        p.setPen(QColor("#13456f") if self._active else TEXT_SOFT)
        p.setFont(ui_font(9, QFont.DemiBold if self._active else QFont.Normal))
        p.drawText(self.rect().adjusted(26, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text)


# =========================================================
# TITLE ROW (transparent - sits ON the continuous frame)
# =========================================================
class TitleRow(QWidget):
    def __init__(self, parent_window):
        super().__init__(parent_window)
        self.parent_window = parent_window
        self.setFixedHeight(30)
        self.setAttribute(Qt.WA_TranslucentBackground)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 0, 8, 0)
        lay.setSpacing(0)

        self.icon = QLabel()
        self.icon.setFixedSize(18, 18)
        self.icon.setStyleSheet("background: transparent;")
        self.icon.paintEvent = self._paint_icon

        self.title = QLabel("Pipeline API Studio")
        self.title.setFont(ui_font(9, QFont.Normal))
        self.title.setStyleSheet(f"color: {TITLE_TEXT.name()}; background: transparent; padding-left:6px;")

        lay.addWidget(self.icon, 0, Qt.AlignVCenter)
        lay.addWidget(self.title, 1, Qt.AlignVCenter)

        keys = QHBoxLayout()
        keys.setContentsMargins(0, 0, 0, 0)
        keys.setSpacing(4)
        b_min = CaptionButton("min")
        b_max = CaptionButton("max")
        b_close = CaptionButton("close")
        b_min.clicked.connect(self.parent_window.showMinimized)
        b_max.clicked.connect(self.parent_window.toggle_max)
        b_close.clicked.connect(self.parent_window.close)
        for b in (b_min, b_max, b_close):
            keys.addWidget(b)
        wrap = QWidget()
        wrap.setAttribute(Qt.WA_TranslucentBackground)
        wrap.setLayout(keys)
        lay.addWidget(wrap, 0, Qt.AlignVCenter)

    def _paint_icon(self, _):
        p = QPainter(self.icon)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, 16, 16)
        g = QRadialGradient(QPointF(7, 6), 11)
        g.setColorAt(0.0, QColor("#eaf6ff"))
        g.setColorAt(0.5, QColor("#7cb8ec"))
        g.setColorAt(1.0, QColor("#3a78b8"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#2b5a8c"), 1))
        p.drawEllipse(r)
        p.setBrush(QColor(255, 255, 255, 160))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(3.5, 2.5, 8, 5))

    def setTitle(self, text):
        self.title.setText(text)


# =========================================================
# MAIN WINDOW - draws ONE continuous glass frame
# =========================================================
GLOW = 6
BORDER = 7
TITLE_H = 30
RADIUS = 8


class PipelineAero(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pipeline API Studio")
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.drag_pos = None
        self.nav_buttons = []
        self._build_ui()
        self.select_page(0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        full = QRectF(self.rect())

        # soft outer glow halo
        for i in range(GLOW):
            a = int(34 * (1 - i / GLOW))
            gr = full.adjusted(i + 0.5, i + 0.5, -(i + 0.5), - (i + 0.5))
            gp = QPainterPath()
            gp.addRoundedRect(gr, RADIUS + 1, RADIUS + 1)
            p.setPen(QPen(QColor(70, 100, 134, a), 1))
            p.drawPath(gp)

        rect = full.adjusted(GLOW + 0.5, GLOW + 0.5, -(GLOW + 0.5), -(GLOW + 0.5))
        outer = QPainterPath()
        outer.addRoundedRect(rect, RADIUS, RADIUS)

        # ONE continuous glass fill across the whole frame
        glass = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        glass.setColorAt(0.0, FRAME_TOP)
        glass.setColorAt(0.10, FRAME_MID)
        glass.setColorAt(0.42, FRAME_REFLECT)
        glass.setColorAt(0.44, FRAME_MID)
        glass.setColorAt(1.0, FRAME_LOW)
        p.fillPath(outer, glass)

        # brighter sweep over the top caption band (same piece, no seam)
        p.save()
        p.setClipPath(outer)
        cap = QRectF(rect.left(), rect.top(), rect.width(), TITLE_H + 2)
        capg = QLinearGradient(cap.topLeft(), cap.bottomLeft())
        capg.setColorAt(0.0, QColor(255, 255, 255, 150))
        capg.setColorAt(0.5, QColor(255, 255, 255, 70))
        capg.setColorAt(1.0, QColor(255, 255, 255, 10))
        p.fillRect(cap, capg)
        # bright highlight along the very top edge
        p.setPen(QPen(QColor(255, 255, 255, 210), 1))
        p.drawLine(QPointF(rect.left() + RADIUS, rect.top() + 1),
                   QPointF(rect.right() - RADIUS, rect.top() + 1))
        p.restore()

        # inner content cutout (off-white sits inside the border)
        inner_rect = QRectF(
            rect.left() + BORDER,
            rect.top() + TITLE_H,
            rect.width() - 2 * BORDER,
            rect.height() - TITLE_H - BORDER,
        )
        inner_path = QPainterPath()
        inner_path.addRoundedRect(inner_rect, 3, 3)
        p.setPen(QPen(FRAME_INNER_DARK, 1))
        p.drawPath(inner_path)
        p.setPen(QPen(FRAME_INNER_HI, 1))
        hp = QPainterPath()
        hp.addRoundedRect(inner_rect.adjusted(1, 1, -1, -1), 3, 3)
        p.drawPath(hp)

        # outer frame edge
        p.setPen(QPen(FRAME_OUTER_LINE, 1.4))
        p.drawPath(outer)

    def _build_ui(self):
        self.titlerow = TitleRow(self)
        self.body = self._build_body()
        self.body.setParent(self)
        self._reflow()

    def resizeEvent(self, _):
        self._reflow()

    def _reflow(self):
        w = self.width()
        h = self.height()
        self.titlerow.setGeometry(GLOW + BORDER - 2, GLOW + 2,
                                  w - 2 * (GLOW + BORDER) + 4, TITLE_H)
        ix = GLOW + BORDER
        iy = GLOW + TITLE_H
        iw = w - 2 * (GLOW + BORDER)
        ih = h - 2 * GLOW - TITLE_H - BORDER
        self.body.setGeometry(ix, iy, iw, ih)

    def _build_body(self):
        body = QWidget(self)
        body.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(body)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.setSpacing(0)

        panel = AeroPanel(radius=3, white=True)
        outer.addWidget(panel)

        lay = QHBoxLayout(panel)
        lay.setContentsMargins(12, 12, 12, 10)
        lay.setSpacing(12)
        lay.addWidget(self._build_sidebar(), 0)
        lay.addWidget(self._build_main(), 1)
        return body

    def _build_sidebar(self):
        side = AeroPanel(radius=5)
        side.setFixedWidth(244)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(13, 13, 13, 12)
        lay.setSpacing(9)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.search = login_input("Search", 27)
        search_btn = RoundArrowButton("\u2192", 29)
        search_row.addWidget(self.search, 1)
        search_row.addWidget(search_btn, 0, Qt.AlignVCenter)
        lay.addLayout(search_row)

        lay.addSpacing(2)
        lay.addWidget(label("TASKS", 8, QFont.Bold, TEXT_DIM))

        for i, page in enumerate(PAGES):
            b = NavButton(i, page.title)
            b.clicked.connect(self.select_page)
            self.nav_buttons.append(b)
            lay.addWidget(b)

        lay.addStretch(1)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(8)
        bottom.addWidget(label("User: Admin", 9, QFont.Normal, TEXT_BODY), 1)
        cfg = RoundArrowButton("\u2699", 29)
        cfg.clicked.connect(lambda: self.select_page(len(PAGES) - 1))
        bottom.addWidget(cfg, 0, Qt.AlignRight)
        lay.addLayout(bottom)
        return side

    def _build_main(self):
        main = QWidget()
        main.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(main)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(11)

        header = AeroPanel(radius=5)
        header.setFixedHeight(88)
        h = QVBoxLayout(header)
        h.setContentsMargins(18, 12, 18, 12)
        h.setSpacing(3)
        self.heading = label("", 17, QFont.Bold, TEXT_TITLE)
        self.subtitle = label("", 9, QFont.Normal, TEXT_BODY, True)
        h.addWidget(self.heading)
        h.addWidget(self.subtitle)
        h.addStretch(1)
        outer.addWidget(header)

        self.stack = QStackedWidget()
        for _ in PAGES:
            self.stack.addWidget(self._blank_page())
        outer.addWidget(self.stack, 1)

        self.fade = QGraphicsOpacityEffect()
        self.stack.setGraphicsEffect(self.fade)
        self.fade_anim = QPropertyAnimation(self.fade, b"opacity", self)
        self.fade_anim.setDuration(220)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        return main

    def _blank_page(self):
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(AeroPanel(radius=5, white=True), 1)
        return page

    def select_page(self, index):
        page = PAGES[index]
        self.heading.setText(page.title)
        self.subtitle.setText(page.subtitle)
        self.search.setPlaceholderText(page.search_hint)
        self.titlerow.setTitle(f"Pipeline API Studio - {page.title}")
        for i, nav in enumerate(self.nav_buttons):
            nav.setActive(i == index)
        self.stack.setCurrentIndex(index)
        self.fade_anim.stop()
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.start()

    def toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and e.position().y() <= GLOW + TITLE_H:
            self.drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
        else:
            self.drag_pos = None

    def mouseMoveEvent(self, e):
        if self.drag_pos is not None and e.buttons() & Qt.LeftButton and not self.isMaximized():
            self.move(e.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, _):
        self.drag_pos = None

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Pipeline API Studio")
    w = PipelineAero()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()