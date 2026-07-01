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

from PySide6.QtCore import (
    Qt, Signal, Property, QEasingCurve, QPropertyAnimation, QRectF, QPointF, QTimer
)
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QFont, QFontDatabase,
    QLinearGradient, QRadialGradient
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLineEdit, QGraphicsOpacityEffect, QScrollArea, QSizePolicy,
    QDialog, QComboBox, QFileDialog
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


@dataclass
class StackItem:
    name: str
    created: str          # "2026-06-30  14:22"
    status: str           # waiting | paused | running | done | failed
    model: str
    files: list           # list of file names (mutable)


# models the user can choose from in the Add window
AVAILABLE_MODELS = [
    "invoice_columns_v3",
    "customer_master_v2",
    "manifest_delims_v1",
    "tax_lookup_v5",
    "catalog_pattern_v4",
    "regional_master_v7",
    "generic_delimited_v1",
]


SAMPLE_STACKS = [
    StackItem("Invoices Q2 Extract", "2026-06-30  14:22", "running",
              "invoice_columns_v3", ["apr_invoices.xml", "may_invoices.xml", "jun_invoices.xml"]),
    StackItem("Customer Merge Nightly", "2026-06-29  02:00", "done",
              "customer_master_v2", ["crm_dump.csv", "legacy_accounts.csv"]),
    StackItem("Shipping Manifest Parse", "2026-06-28  09:15", "failed",
              "manifest_delims_v1", ["manifest_0628.xml"]),
    StackItem("Tax Codes Reload", "2026-06-27  17:40", "paused",
              "tax_lookup_v5", ["tax_codes_2026.csv", "regions.csv", "overrides.csv"]),
    StackItem("Product Catalog Sync", "2026-06-27  11:05", "waiting",
              "catalog_pattern_v4", ["catalog_full.xml", "prices.csv"]),
    StackItem("Vendor Feed Import", "2026-06-26  08:30", "waiting",
              "generic_delimited_v1", ["vendors.csv"]),
]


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
# CONTENT WIDGETS - shared little glass card
# =========================================================
class MiniCard(QFrame):
    """A small inset white/glass card used to group dashboard widgets."""

    def __init__(self, radius=5, parent=None):
        super().__init__(parent)
        self.radius = radius
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        grad = QLinearGradient(r.topLeft(), r.bottomLeft())
        grad.setColorAt(0.0, QColor(255, 255, 255, 245))
        grad.setColorAt(1.0, QColor(238, 245, 251, 240))
        p.fillPath(path, grad)
        gloss = QRectF(r.left() + 1.5, r.top() + 1.5, r.width() - 3, r.height() * 0.42)
        gp = QPainterPath()
        gp.addRoundedRect(gloss, max(1.0, self.radius - 1.5), max(1.0, self.radius - 1.5))
        p.fillPath(gp, QColor(255, 255, 255, 90))
        p.setPen(QPen(QColor(180, 205, 228, 220), 1))
        p.drawPath(path)


def caption_label(text):
    """Small grey-blue caption used as a mini widget title."""
    return label(text, 8, QFont.Bold, TEXT_DIM)


# =========================================================
# WIN7-STYLE DONUT SPINNER
# =========================================================
class DonutSpinner(QWidget):
    """A chunky glossy glass ring (teal Aero torus) with a bright specular
    highlight and a rotating light arc sweeping around it - reads as a big
    Win7 'working' indicator."""

    def __init__(self, diameter=54, parent=None):
        super().__init__(parent)
        self.setMinimumSize(diameter, diameter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._angle = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(28)

    def _tick(self):
        self._angle = (self._angle + 4.0) % 360.0
        self.update()

    def paintEvent(self, _):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height())
        cx, cy = self.width() / 2, self.height() / 2
        outer_r = side * 0.42
        thickness = outer_r * 0.42          # chunky rim
        inner_r = outer_r - thickness
        mid_r = (outer_r + inner_r) / 2

        # --- soft drop shadow under the ring ---
        shadow = QRadialGradient(QPointF(cx, cy + outer_r * 0.10), outer_r * 1.15)
        shadow.setColorAt(0.72, QColor(0, 0, 0, 0))
        shadow.setColorAt(0.90, QColor(20, 60, 70, 55))
        shadow.setColorAt(1.0, QColor(20, 60, 70, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(shadow)
        p.drawEllipse(QPointF(cx, cy), outer_r * 1.12, outer_r * 1.12)

        # --- the glass rim: draw a thick ring via a radial gradient band ---
        # base body gradient (teal, darker at the outer edge, lighter mid)
        body = QRadialGradient(QPointF(cx, cy), outer_r)
        body.setColorAt(inner_r / outer_r - 0.02, QColor(255, 255, 255, 0))
        body.setColorAt(inner_r / outer_r + 0.02, QColor(214, 240, 242))
        body.setColorAt(mid_r / outer_r, QColor(150, 210, 214))
        body.setColorAt(0.93, QColor(70, 165, 172))
        body.setColorAt(1.0, QColor(38, 120, 130))
        ring = QPainterPath()
        ring.addEllipse(QPointF(cx, cy), outer_r, outer_r)
        hole = QPainterPath()
        hole.addEllipse(QPointF(cx, cy), inner_r, inner_r)
        ring = ring.subtracted(hole)
        p.setBrush(body)
        p.setPen(Qt.NoPen)
        p.drawPath(ring)

        # --- vertical glaze: bright top half, saturated bottom rim ---
        glaze = QLinearGradient(QPointF(cx, cy - outer_r), QPointF(cx, cy + outer_r))
        glaze.setColorAt(0.0, QColor(255, 255, 255, 150))
        glaze.setColorAt(0.34, QColor(255, 255, 255, 30))
        glaze.setColorAt(0.52, QColor(80, 190, 200, 20))
        glaze.setColorAt(0.80, QColor(30, 175, 185, 120))
        glaze.setColorAt(1.0, QColor(20, 150, 165, 170))
        p.setBrush(glaze)
        p.drawPath(ring)

        # --- outer + inner edge lines for a crisp beveled look ---
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(28, 105, 115, 220), max(1.0, thickness * 0.06)))
        p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)
        p.setPen(QPen(QColor(60, 140, 150, 200), max(1.0, thickness * 0.05)))
        p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)
        # bright inner highlight ring just inside the top of the hole
        p.setPen(QPen(QColor(255, 255, 255, 150), max(1.0, thickness * 0.05)))
        p.drawArc(QRectF(cx - inner_r - 1, cy - inner_r - 1,
                         2 * (inner_r + 1), 2 * (inner_r + 1)), 40 * 16, 150 * 16)

        # --- specular hotspot on the upper-left rim ---
        spec = QRadialGradient(QPointF(cx - mid_r * 0.5, cy - mid_r * 0.62), thickness * 1.6)
        spec.setColorAt(0.0, QColor(255, 255, 255, 220))
        spec.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.save()
        p.setClipPath(ring)
        p.setPen(Qt.NoPen)
        p.setBrush(spec)
        p.drawPath(ring)
        p.restore()

        # --- rotating bright arc sweeping around the ring (the "spinner") ---
        p.save()
        p.setClipPath(ring)
        sweep = QRectF(cx - mid_r, cy - mid_r, 2 * mid_r, 2 * mid_r)
        pen = QPen(QColor(255, 255, 255, 200), thickness * 0.55)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        # a short bright segment
        p.drawArc(sweep, int(-self._angle * 16), int(52 * 16))
        # a fainter trailing segment
        pen2 = QPen(QColor(220, 250, 252, 90), thickness * 0.5)
        pen2.setCapStyle(Qt.RoundCap)
        p.setPen(pen2)
        p.drawArc(sweep, int((-self._angle - 46) * 16), int(40 * 16))
        p.restore()


# =========================================================
# HORIZONTAL AERO PROGRESS BAR (glossy green / blue / red)
# =========================================================
class AeroProgressBar(QWidget):
    def __init__(self, value=0.0, color="blue", height=16, parent=None):
        super().__init__(parent)
        self._value = max(0.0, min(1.0, value))
        self.color = color
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def setValue(self, v):
        self._value = max(0.0, min(1.0, v))
        self.update()

    def value(self):
        return self._value

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = r.height() / 2
        track = QPainterPath()
        track.addRoundedRect(r, rad, rad)
        tg = QLinearGradient(r.topLeft(), r.bottomLeft())
        tg.setColorAt(0.0, QColor(214, 224, 234))
        tg.setColorAt(0.5, QColor(232, 240, 248))
        tg.setColorAt(1.0, QColor(244, 249, 253))
        p.fillPath(track, tg)
        p.setPen(QPen(QColor(170, 190, 210), 1))
        p.drawPath(track)

        if self._value > 0.001:
            fw = max(r.height(), r.width() * self._value)
            fr = QRectF(r.left(), r.top(), fw, r.height())
            fill = QPainterPath()
            fill.addRoundedRect(fr, rad, rad)
            if self.color == "green":
                c_top, c_mid, c_bot = QColor("#c7f0a8"), QColor("#7fce4e"), QColor("#4fa023")
                edge = QColor("#3d8a1c")
            elif self.color == "red":
                c_top, c_mid, c_bot = QColor("#f6c6bd"), QColor("#e8806f"), QColor("#c24634")
                edge = QColor("#a63626")
            else:
                c_top, c_mid, c_bot = QColor("#cfeaff"), QColor("#6db4ec"), QColor("#2f7fc4")
                edge = QColor("#2360a0")
            fg = QLinearGradient(fr.topLeft(), fr.bottomLeft())
            fg.setColorAt(0.0, c_top)
            fg.setColorAt(0.49, c_mid)
            fg.setColorAt(0.50, mix(c_mid, c_bot, 0.4))
            fg.setColorAt(1.0, c_bot)
            p.fillPath(fill, fg)
            hi = QRectF(fr.left() + 1.5, fr.top() + 1, fr.width() - 3, fr.height() * 0.42)
            hp = QPainterPath()
            hp.addRoundedRect(hi, rad, rad)
            p.fillPath(hp, QColor(255, 255, 255, 110))
            p.setPen(QPen(edge, 1))
            p.drawPath(fill)


# =========================================================
# SYSTEM USAGE METER ROW (label + small bar + percent)
# =========================================================
class UsageRow(QWidget):
    def __init__(self, name, value, color="blue", parent=None):
        super().__init__(parent)
        self._value = value
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        tag = label(name, 8, QFont.DemiBold, TEXT_BODY)
        tag.setFixedWidth(30)
        self.bar = AeroProgressBar(value, color, height=13)
        self.pct = label(f"{int(value * 100)}%", 8, QFont.Normal, TEXT_SOFT)
        self.pct.setFixedWidth(30)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(tag)
        lay.addWidget(self.bar, 1)
        lay.addWidget(self.pct)

    def setValue(self, v):
        self._value = v
        self.bar.setValue(v)
        self.pct.setText(f"{int(v * 100)}%")


# =========================================================
# WIN7-STYLE LINE USAGE CHART (scrolling history graph)
# =========================================================
class UsageChart(QWidget):
    """A small scrolling line chart with a gridded, glossy glass background and
    a gradient fill under the line - Win7 Resource-Monitor flavor."""

    def __init__(self, color=QColor("#3a8fd6"), points=60, parent=None):
        super().__init__(parent)
        self._color = color
        self._n = points
        self._data = [0.2] * points
        self.setMinimumHeight(46)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(700)

    def push(self, v):
        v = max(0.0, min(1.0, v))
        self._data.append(v)
        if len(self._data) > self._n:
            self._data.pop(0)
        self.update()

    def _tick(self):
        import random
        last = self._data[-1]
        nxt = max(0.05, min(0.97, last + random.uniform(-0.16, 0.16)))
        self.push(nxt)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path_bg = QPainterPath()
        path_bg.addRoundedRect(r, 4, 4)

        # inset dark-ish glass plot background (like Win7 perf graphs)
        bg = QLinearGradient(r.topLeft(), r.bottomLeft())
        bg.setColorAt(0.0, QColor(226, 236, 245))
        bg.setColorAt(1.0, QColor(240, 246, 251))
        p.fillPath(path_bg, bg)

        p.save()
        p.setClipPath(path_bg)

        # grid lines
        grid = QColor(150, 178, 205, 90)
        p.setPen(QPen(grid, 1))
        rows = 4
        for i in range(1, rows):
            y = r.top() + r.height() * i / rows
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
        cols = 6
        for i in range(1, cols):
            x = r.left() + r.width() * i / cols
            p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))

        # build the line polyline across the width
        n = len(self._data)
        if n >= 2:
            def pt(i):
                x = r.left() + r.width() * i / (n - 1)
                y = r.bottom() - (r.height() - 3) * self._data[i] - 1.5
                return QPointF(x, y)

            line = QPainterPath()
            line.moveTo(pt(0))
            for i in range(1, n):
                line.lineTo(pt(i))

            # gradient fill under the curve
            fill = QPainterPath(line)
            fill.lineTo(r.right(), r.bottom())
            fill.lineTo(r.left(), r.bottom())
            fill.closeSubpath()
            fg = QLinearGradient(r.topLeft(), r.bottomLeft())
            c = self._color
            fg.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), 150))
            fg.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 25))
            p.fillPath(fill, fg)

            # the line itself, with a subtle glow
            p.setPen(QPen(QColor(c.red(), c.green(), c.blue(), 90), 3))
            p.drawPath(line)
            p.setPen(QPen(c, 1.4))
            p.drawPath(line)

        p.restore()

        # frame + top gloss
        p.setPen(QPen(QColor(150, 178, 205, 210), 1))
        p.drawPath(path_bg)
        gloss = QRectF(r.left() + 1.5, r.top() + 1.5, r.width() - 3, r.height() * 0.30)
        gp = QPainterPath(); gp.addRoundedRect(gloss, 3, 3)
        p.fillPath(gp, QColor(255, 255, 255, 70))


# =========================================================
# STATUS INDICATORS
# =========================================================
_STATUS_COLORS = {
    "waiting": (QColor("#9aa7b4"), "Waiting"),
    "paused":  (QColor("#e0a53a"), "Paused"),
    "running": (QColor("#3a8fd6"), "Running"),
    "done":    (QColor("#4fa023"), "Done"),
    "failed":  (QColor("#cf3b2a"), "Failed"),
}


class _StatusDot(QWidget):
    def __init__(self, status, parent=None):
        super().__init__(parent)
        self.status = status
        self.setFixedSize(11, 11)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        base = _STATUS_COLORS.get(self.status, (QColor("#888"), ""))[0]
        r = QRectF(0.5, 0.5, 10, 10)
        g = QRadialGradient(QPointF(4, 3.5), 8)
        g.setColorAt(0.0, mix(base, QColor("#ffffff"), 0.55))
        g.setColorAt(1.0, base)
        p.setBrush(g)
        p.setPen(QPen(mix(base, QColor("#000000"), 0.25), 1))
        p.drawEllipse(r)


class StatusPill(QWidget):
    """A rounded status badge with a glossy dot + label."""

    def __init__(self, status, parent=None):
        super().__init__(parent)
        self.status = status
        col, text = _STATUS_COLORS.get(status, (QColor("#888"), status.title()))
        self._text = text
        self._col = col
        self.setFixedHeight(20)
        fm_w = self.fontMetrics().horizontalAdvance(text)
        self.setFixedWidth(fm_w + 34)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = r.height() / 2
        path = QPainterPath()
        path.addRoundedRect(r, rad, rad)
        tint = mix(self._col, QColor("#ffffff"), 0.80)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, mix(tint, QColor("#ffffff"), 0.4))
        g.setColorAt(1.0, tint)
        p.fillPath(path, g)
        p.setPen(QPen(mix(self._col, QColor("#ffffff"), 0.35), 1))
        p.drawPath(path)
        dot = mix(self._col, QColor("#ffffff"), 0.1)
        dg = QRadialGradient(QPointF(r.left() + 10, r.center().y() - 1), 7)
        dg.setColorAt(0.0, mix(dot, QColor("#ffffff"), 0.5))
        dg.setColorAt(1.0, dot)
        p.setBrush(dg)
        p.setPen(QPen(mix(self._col, QColor("#000000"), 0.2), 1))
        p.drawEllipse(QPointF(r.left() + 10, r.center().y()), 4.2, 4.2)
        p.setPen(mix(self._col, QColor("#000000"), 0.35))
        p.setFont(ui_font(8, QFont.DemiBold))
        p.drawText(r.adjusted(20, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, self._text)


# =========================================================
# DASHBOARD PAGE (Screen 1: UI Dash Control)
# =========================================================
class DashboardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # ============ TOP ROW (35% tall): Stack Process | Current Stack ============
        top = QHBoxLayout()
        top.setSpacing(12)

        # (1) Stack process card - all statuses
        proc_card = MiniCard()
        pc = QVBoxLayout(proc_card)
        pc.setContentsMargins(14, 11, 14, 11)
        pc.setSpacing(5)
        pc.addWidget(caption_label("STACK PROCESS"))
        head_row = QHBoxLayout()
        self.proc_count = label("3 of 12", 17, QFont.Bold, TEXT_TITLE)
        head_row.addWidget(self.proc_count, 0, Qt.AlignVCenter)
        head_row.addStretch(1)
        head_row.addWidget(label("running", 8, QFont.Normal, TEXT_DIM), 0, Qt.AlignBottom)
        pc.addLayout(head_row)

        # a 2-column grid of status counts (dot + count + label)
        grid = QHBoxLayout()
        grid.setSpacing(18)
        col_a = QVBoxLayout(); col_a.setSpacing(4)
        col_b = QVBoxLayout(); col_b.setSpacing(4)
        self._status_counts = {}
        counts = [("done", 8), ("running", 3), ("failed", 1),
                  ("paused", 0), ("waiting", 5)]
        for i, (st, n) in enumerate(counts):
            row = self._status_count_row(st, n)
            (col_a if i % 2 == 0 else col_b).addLayout(row)
        col_a.addStretch(1); col_b.addStretch(1)
        grid.addLayout(col_a, 1)
        grid.addLayout(col_b, 1)
        pc.addLayout(grid, 1)
        top.addWidget(proc_card, 1)

        # (2) Current stack card with load bar
        cur_card = MiniCard()
        cc = QVBoxLayout(cur_card)
        cc.setContentsMargins(14, 11, 14, 12)
        cc.setSpacing(5)
        cc.addWidget(caption_label("CURRENT STACK"))
        cc.addWidget(label("Invoices Q2 Extract", 13, QFont.DemiBold, TEXT_TITLE))
        cc.addWidget(label("Stage 3 of 5 - parsing rows", 9, QFont.Normal, TEXT_SOFT))
        cc.addStretch(1)
        self.cur_bar = AeroProgressBar(0.62, "green", height=18)
        cc.addWidget(self.cur_bar)
        self.cur_caption = label("62%  -  approx. 40s remaining", 8, QFont.Normal, TEXT_SOFT)
        cc.addWidget(self.cur_caption)
        top.addWidget(cur_card, 1)

        root.addLayout(top, 35)   # 35% of the vertical space

        # ============ BOTTOM ROW (65% tall): Donut | System Usage ============
        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        # (3) Big glossy glass donut card
        donut_card = MiniCard()
        dc = QVBoxLayout(donut_card)
        dc.setContentsMargins(14, 11, 14, 12)
        dc.setSpacing(4)
        dc.addWidget(caption_label("WORKING"), 0, Qt.AlignLeft)
        self.donut = DonutSpinner(120)
        dc.addWidget(self.donut, 1)
        dc.addWidget(label("Processing stack 3 of 12...", 9, QFont.Normal, TEXT_SOFT),
                     0, Qt.AlignHCenter)
        bottom.addWidget(donut_card, 1)

        # (4) System usage card WITH line chart
        sys_card = MiniCard()
        sc = QVBoxLayout(sys_card)
        sc.setContentsMargins(14, 11, 14, 12)
        sc.setSpacing(6)
        sc.addWidget(caption_label("SYSTEM USAGE"))
        self.u_cpu = UsageRow("CPU", 0.43, "blue")
        self.u_gpu = UsageRow("GPU", 0.28, "blue")
        self.u_ram = UsageRow("RAM", 0.66, "green")
        self.u_hd = UsageRow("HD", 0.81, "red")
        for w in (self.u_cpu, self.u_gpu, self.u_ram, self.u_hd):
            sc.addWidget(w)
        sc.addSpacing(2)
        chart_head = QHBoxLayout()
        chart_head.addWidget(caption_label("CPU HISTORY"), 1)
        chart_head.addWidget(label("100%", 7, QFont.Normal, TEXT_DIM), 0, Qt.AlignRight)
        sc.addLayout(chart_head)
        self.chart = UsageChart(QColor("#3a8fd6"))
        sc.addWidget(self.chart, 1)
        bottom.addWidget(sys_card, 1)

        root.addLayout(bottom, 65)   # 65% of the vertical space

        self._demo = QTimer(self)
        self._demo.timeout.connect(self._pulse)
        self._demo.start(1200)

    def _status_count_row(self, status, n):
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(_StatusDot(status), 0, Qt.AlignVCenter)
        cnt = label(str(n), 10, QFont.Bold, TEXT_TITLE)
        cnt.setFixedWidth(16)
        row.addWidget(cnt, 0, Qt.AlignVCenter)
        name = _STATUS_COLORS.get(status, (None, status.title()))[1]
        row.addWidget(label(name, 8, QFont.Normal, TEXT_BODY), 1, Qt.AlignVCenter)
        self._status_counts[status] = cnt
        return row

    def _pulse(self):
        import random
        self.u_cpu.setValue(max(0.05, min(0.95, self.u_cpu._value + random.uniform(-0.08, 0.08))))
        self.u_gpu.setValue(max(0.05, min(0.95, self.u_gpu._value + random.uniform(-0.06, 0.06))))
        self.u_ram.setValue(max(0.05, min(0.95, self.u_ram._value + random.uniform(-0.03, 0.03))))
        self.u_hd.setValue(max(0.05, min(0.95, self.u_hd._value + random.uniform(-0.02, 0.02))))
        # keep the CPU history chart in sync with the CPU meter
        self.chart.push(self.u_cpu._value)
        nv = self.cur_bar.value() + 0.03
        if nv > 1.0:
            nv = 0.05
        self.cur_bar.setValue(nv)
        self.cur_caption.setText(f"{int(nv * 100)}%  -  approx. {max(2, int((1-nv)*65))}s remaining")


# =========================================================
# FILE CHIP + MODEL TAG + ADD BUTTON + EXPANDER
# =========================================================
class FileChip(QWidget):
    def __init__(self, filename, parent=None):
        super().__init__(parent)
        self._name = filename
        self.setFixedHeight(20)
        w = self.fontMetrics().horizontalAdvance(filename)
        self.setFixedWidth(w + 26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 4, 4)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor(255, 255, 255, 245))
        g.setColorAt(1.0, QColor(226, 238, 250, 240))
        p.fillPath(path, g)
        p.setPen(QPen(QColor(168, 196, 222, 230), 1))
        p.drawPath(path)
        gx, gy = r.left() + 7, r.center().y()
        p.setPen(QPen(QColor("#5b83a8"), 1))
        p.setBrush(QColor(255, 255, 255))
        p.drawRect(QRectF(gx - 3, gy - 5, 6, 10))
        p.setPen(mix(QColor("#5b83a8"), QColor("#000000"), 0.1))
        p.setFont(ui_font(8, QFont.Normal))
        p.drawText(r.adjusted(16, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, self._name)


class _ModelTag(QWidget):
    """A soft rounded tag showing the model name."""
    def __init__(self, name, parent=None):
        super().__init__(parent)
        self._name = name
        self.setFixedHeight(20)
        w = self.fontMetrics().horizontalAdvance(name)
        self.setFixedWidth(w + 26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 4, 4)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor("#eaf4ff"))
        g.setColorAt(1.0, QColor("#cfe6fb"))
        p.fillPath(path, g)
        p.setPen(QPen(QColor("#8fbde6"), 1))
        p.drawPath(path)
        gx, gy = r.left() + 8, r.center().y()
        p.setPen(QPen(QColor("#2f6ba6"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(gx - 4, gy - 4, 8, 8))
        p.setPen(QColor("#1c527f"))
        p.setFont(ui_font(8, QFont.DemiBold))
        p.drawText(r.adjusted(16, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, self._name)


class AddButton(_GlossMixin, QWidget):
    """Small glossy '+ Add' pill button."""
    clicked = Signal()

    def __init__(self, text="Add", parent=None):
        super().__init__(parent)
        self.text = text
        self.setFixedHeight(26)
        w = self.fontMetrics().horizontalAdvance(text)
        self.setFixedWidth(w + 44)
        self.setCursor(Qt.PointingHandCursor)
        self._init_anim()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        paint_aero_gloss(p, rect, radius=rect.height() / 2, hover=self._hover, press=self._press)
        cx = rect.left() + 16
        cy = rect.center().y()
        p.setPen(QPen(QColor("#14507f"), 1.8))
        p.drawLine(QPointF(cx - 4, cy), QPointF(cx + 4, cy))
        p.drawLine(QPointF(cx, cy - 4), QPointF(cx, cy + 4))
        p.setPen(QColor("#14507f"))
        p.setFont(ui_font(9, QFont.DemiBold))
        p.drawText(rect.adjusted(26, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text)


class _ExpanderArrow(QWidget):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._expanded = False
        self.setFixedSize(22, 22)
        self.setCursor(Qt.PointingHandCursor)

    def setExpanded(self, v):
        self._expanded = v
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 4, 4)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor(255, 255, 255, 240))
        g.setColorAt(1.0, QColor(224, 236, 248, 240))
        p.fillPath(path, g)
        p.setPen(QPen(QColor(160, 190, 218, 230), 1))
        p.drawPath(path)
        p.setPen(QPen(QColor("#2f6ba6"), 1.6))
        cx, cy = r.center().x(), r.center().y()
        if self._expanded:
            p.drawLine(QPointF(cx - 4, cy + 2), QPointF(cx, cy - 2))
            p.drawLine(QPointF(cx, cy - 2), QPointF(cx + 4, cy + 2))
        else:
            p.drawLine(QPointF(cx - 4, cy - 2), QPointF(cx, cy + 2))
            p.drawLine(QPointF(cx, cy + 2), QPointF(cx + 4, cy - 2))


class FlowRow(QWidget):
    """A left-to-right row of chips that WRAPS to new lines when it runs out
    of horizontal room, so long file lists never overflow the card."""
    def __init__(self, hgap=6, vgap=6, parent=None):
        super().__init__(parent)
        self._items = []
        self._hgap = hgap
        self._vgap = vgap
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def add(self, w):
        w.setParent(self)
        self._items.append(w)
        w.show()
        self.updateGeometry()

    def _layout(self, width):
        """Position children; return total height needed for `width`."""
        x, y, row_h = 0, 0, 0
        for w in self._items:
            sz = w.sizeHint()
            cw, ch = sz.width(), sz.height()
            if x > 0 and x + cw > width:
                x = 0
                y += row_h + self._vgap
                row_h = 0
            w.setGeometry(x, y, cw, ch)
            x += cw + self._hgap
            row_h = max(row_h, ch)
        return y + row_h

    def resizeEvent(self, _):
        self._layout(self.width())

    def sizeHint(self):
        from PySide6.QtCore import QSize
        w = self.width() if self.width() > 0 else 400
        h = self._layout(w)
        return QSize(w, h)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._layout(width)


# =========================================================
# DRAG HANDLE + CLOSE (X) BUTTON for stack cards
# =========================================================
class DragHandle(QWidget):
    """Three horizontal bars. Enabled only for 'waiting' cards; when disabled
    it renders greyed and does not initiate a drag."""

    def __init__(self, enabled=True, parent=None):
        super().__init__(parent)
        self._enabled = enabled
        self.setFixedSize(16, CARD_HEADER_H)
        self.setCursor(Qt.OpenHandCursor if enabled else Qt.ForbiddenCursor)
        self.setToolTip("Drag to reorder (waiting only)" if enabled
                        else "Only waiting stacks can be reordered")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2
        cy = self.height() / 2
        col = QColor("#5b83a8") if self._enabled else QColor(180, 195, 210)
        p.setPen(QPen(col, 2))
        for dy in (-5, 0, 5):
            p.drawLine(QPointF(cx - 5, cy + dy), QPointF(cx + 5, cy + dy))


class CloseX(QWidget):
    """A small round red-tinted X button used to delete a row / stack."""
    clicked = Signal()

    def __init__(self, size=18, parent=None):
        super().__init__(parent)
        self._hover = 0.0
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Remove")

    def enterEvent(self, _):
        self._hover = 1.0
        self.update()

    def leaveEvent(self, _):
        self._hover = 0.0
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        base_top = mix(QColor(244, 220, 216), QColor(236, 150, 138), self._hover)
        base_bot = mix(QColor(228, 190, 184), QColor(206, 78, 64), self._hover)
        g = QRadialGradient(QPointF(r.center().x(), r.top() + r.height() * 0.3), r.width())
        g.setColorAt(0.0, mix(base_top, QColor("#ffffff"), 0.3))
        g.setColorAt(1.0, base_bot)
        p.setBrush(g)
        p.setPen(QPen(mix(QColor("#b23b2a"), QColor("#7a2418"), self._hover), 1))
        p.drawEllipse(r)
        # the X glyph
        glyph = QColor("#ffffff") if self._hover > 0.5 else QColor("#9a3020")
        p.setPen(QPen(glyph, 1.6))
        cx, cy = r.center().x(), r.center().y()
        d = 3.2
        p.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
        p.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))


# =========================================================
# STACK CARD (expandable) - used in Screen 2
# =========================================================
CARD_HEADER_H = 46   # uniform header height so every collapsed card matches


class StackCard(QFrame):
    deleteRequested = Signal(object)     # emits self
    moveRequested = Signal(object, int)  # emits (self, direction) direction -1 up / +1 down

    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.item = item
        self._expanded = False
        self._can_move = (item.status == "waiting")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(8, 0, 10, 0)
        self.root.setSpacing(0)

        # header lives in a fixed-height strip so every collapsed card is
        # exactly the same height regardless of its content
        header_strip = QWidget()
        header_strip.setStyleSheet("background: transparent;")
        header_strip.setFixedHeight(CARD_HEADER_H)
        head = QHBoxLayout(header_strip)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)

        # (left) drag handle - enabled only for waiting stacks
        self.handle = DragHandle(enabled=self._can_move)
        self.handle.installEventFilter(self)
        head.addWidget(self.handle, 0, Qt.AlignVCenter)

        left = QVBoxLayout()
        left.setSpacing(1)
        left.addWidget(label(item.name, 11, QFont.DemiBold, TEXT_TITLE))
        left.addWidget(label(item.created, 8, QFont.Normal, TEXT_DIM))
        head.addLayout(left, 1)

        head.addWidget(StatusPill(item.status), 0, Qt.AlignVCenter)
        self.expander = _ExpanderArrow()
        self.expander.clicked.connect(self.toggle)
        head.addWidget(self.expander, 0, Qt.AlignVCenter)

        # (right) close X - deletes this stack
        self.closex = CloseX(18)
        self.closex.clicked.connect(lambda: self.deleteRequested.emit(self))
        head.addWidget(self.closex, 0, Qt.AlignVCenter)

        self.root.addWidget(header_strip)

        self.detail = QWidget()
        self.detail.setStyleSheet("background: transparent;")
        dl = QVBoxLayout(self.detail)
        dl.setContentsMargins(8, 2, 2, 10)
        dl.setSpacing(6)
        model_row = QHBoxLayout()
        model_row.setSpacing(8)
        model_row.addWidget(label("MODEL", 8, QFont.Bold, TEXT_DIM), 0)
        model_row.addWidget(_ModelTag(item.model), 0)
        model_row.addStretch(1)
        dl.addLayout(model_row)
        dl.addWidget(label("FILES USED", 8, QFont.Bold, TEXT_DIM))
        chips = FlowRow()
        for f in item.files:
            chips.add(FileChip(f))
        dl.addWidget(chips)
        self.detail.setVisible(False)
        self.root.addWidget(self.detail)

    # --- drag handling: use the handle as the grab point ---
    def eventFilter(self, obj, ev):
        if obj is self.handle and self._can_move:
            from PySide6.QtCore import QEvent
            if ev.type() == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._drag_start_y = ev.globalPosition().y()
                self.handle.setCursor(Qt.ClosedHandCursor)
                return True
            if ev.type() == QEvent.MouseMove and hasattr(self, "_drag_start_y"):
                dy = ev.globalPosition().y() - self._drag_start_y
                # once dragged more than half a card height, ask to move
                if abs(dy) > CARD_HEADER_H * 0.7:
                    self.moveRequested.emit(self, 1 if dy > 0 else -1)
                    self._drag_start_y = ev.globalPosition().y()
                return True
            if ev.type() == QEvent.MouseButtonRelease:
                self.handle.setCursor(Qt.OpenHandCursor)
                if hasattr(self, "_drag_start_y"):
                    del self._drag_start_y
                return True
        return super().eventFilter(obj, ev)

    def toggle(self):
        self._expanded = not self._expanded
        self.detail.setVisible(self._expanded)
        self.expander.setExpanded(self._expanded)
        self.updateGeometry()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 5, 5)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor(255, 255, 255, 248))
        g.setColorAt(1.0, QColor(234, 242, 250, 244))
        p.fillPath(path, g)
        gloss = QRectF(r.left() + 1.5, r.top() + 1.5, r.width() - 3, min(22, r.height() * 0.5))
        gp = QPainterPath(); gp.addRoundedRect(gloss, 4, 4)
        p.fillPath(gp, QColor(255, 255, 255, 80))
        p.setPen(QPen(QColor(176, 202, 226, 230), 1))
        p.drawPath(path)


# =========================================================
# PIPELINE STACK PAGE (Screen 2: Pipeline Stack Control)
# =========================================================
class StackListPage(QWidget):
    def __init__(self, stacks, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._stacks = list(stacks)      # the data model (order matters)
        self._filter = ""
        self._auto_seq = len(stacks)     # for auto-naming new stacks

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 16)
        root.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(label("Stacks", 12, QFont.Bold, TEXT_TITLE), 1)
        self.count_lbl = label("", 8, QFont.Normal, TEXT_DIM)
        top.addWidget(self.count_lbl, 0, Qt.AlignVCenter)
        top.addSpacing(10)
        self.add_btn = AddButton("Add")
        self.add_btn.clicked.connect(self.open_add_dialog)
        top.addWidget(self.add_btn, 0, Qt.AlignRight)
        root.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(210,225,240,120); width: 12px; margin: 0; border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #bcd8f0, stop:1 #8fbde6);
                border-radius: 5px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
        """)
        holder = QWidget()
        holder.setStyleSheet("background: transparent;")
        self.list_lay = QVBoxLayout(holder)
        self.list_lay.setContentsMargins(2, 2, 2, 2)
        self.list_lay.setSpacing(8)
        scroll.setWidget(holder)
        root.addWidget(scroll, 1)

        # empty-state label (shown when a filter matches nothing)
        self.empty_lbl = label("No stacks match your search.", 9, QFont.Normal, TEXT_DIM)
        self.empty_lbl.setAlignment(Qt.AlignHCenter)
        self.empty_lbl.setVisible(False)
        root.addWidget(self.empty_lbl, 0, Qt.AlignHCenter)

        self._rebuild()

    # ---------- filtering ----------
    def set_filter(self, text):
        self._filter = (text or "").strip().lower()
        self._rebuild()

    def _matches(self, item):
        if not self._filter:
            return True
        f = self._filter
        if f in item.name.lower():
            return True
        if f in item.model.lower():
            return True
        if any(f in fn.lower() for fn in item.files):
            return True
        if f in item.status.lower():
            return True
        return False

    # ---------- rebuild the visible list from the model ----------
    def _rebuild(self):
        # clear existing card widgets (keep the trailing stretch)
        while self.list_lay.count():
            it = self.list_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

        visible = [s for s in self._stacks if self._matches(s)]
        for s in visible:
            card = StackCard(s)
            card.deleteRequested.connect(self._on_delete)
            card.moveRequested.connect(self._on_move)
            self.list_lay.addWidget(card)
        self.list_lay.addStretch(1)

        self.empty_lbl.setVisible(len(visible) == 0 and bool(self._filter))
        total = len(self._stacks)
        shown = len(visible)
        if self._filter:
            self.count_lbl.setText(f"{shown} of {total} shown")
        else:
            self.count_lbl.setText(f"{total} stacks")

    # ---------- delete ----------
    def _on_delete(self, card):
        if card.item in self._stacks:
            self._stacks.remove(card.item)
        self._rebuild()

    # ---------- reorder (waiting-only) ----------
    def _on_move(self, card, direction):
        item = card.item
        if item.status != "waiting":
            return
        idx = self._stacks.index(item)
        target = idx + direction
        # find the nearest swap target that is ALSO a waiting stack, so waiting
        # items reorder among themselves without disturbing locked ones
        while 0 <= target < len(self._stacks):
            if self._stacks[target].status == "waiting":
                self._stacks[idx], self._stacks[target] = self._stacks[target], self._stacks[idx]
                self._rebuild()
                return
            target += direction

    # ---------- add ----------
    def _next_auto_name(self):
        self._auto_seq += 1
        return f"stack_order_n{self._auto_seq:03d}"

    def open_add_dialog(self):
        dlg = AddStackDialog(self._next_auto_name(), AVAILABLE_MODELS, self)
        if dlg.exec():
            item = dlg.result_item()
            if item is not None:
                self._stacks.append(item)
                self._rebuild()
        else:
            # rolled back: reclaim the auto name we consumed
            self._auto_seq -= 1


# =========================================================
# ADD STACK DIALOG - the "new window" opened by + Add
# =========================================================
class FileRow(QWidget):
    """A locked (read-only) text box showing one file path, with an X to
    remove it. Used in the Add dialog's file list."""
    removeRequested = Signal(object)

    def __init__(self, filename, parent=None):
        super().__init__(parent)
        self._name = filename
        self.setFixedHeight(28)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        box = QLineEdit(filename)
        box.setReadOnly(True)                       # locked text box
        box.setCursorPosition(0)
        box.setFont(ui_font(9))
        box.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(245,249,252,255);
                border: 1px solid {INPUT_BORDER.name()};
                border-top-color: {INPUT_BORDER_TOP.name()};
                border-radius: 3px;
                padding-left: 8px; color: {INPUT_TEXT.name()};
            }}
        """)
        lay.addWidget(box, 1)

        x = CloseX(18)
        x.clicked.connect(lambda: self.removeRequested.emit(self))
        lay.addWidget(x, 0, Qt.AlignVCenter)

    def filename(self):
        return self._name


class _DropZone(QFrame):
    """A dashed drop area that accepts OS file drag-and-drop and also has a
    Browse button. The dashed border marches (animates) and a download arrow
    gently bounces, so it clearly reads as a drop target. Emits filesDropped."""
    filesDropped = Signal(list)
    browseRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._hover = False
        self._dash_offset = 0.0
        self._bounce = 0.0          # 0..1 phase for the arrow bounce
        self._flash = 0.0           # brief flash after a successful drop
        self.setFixedHeight(96)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 30, 10, 8)   # top room for the arrow icon
        lay.setSpacing(3)
        self._hint = label("Drag & drop files here", 9, QFont.DemiBold, TEXT_BODY)
        lay.addWidget(self._hint, 0, Qt.AlignHCenter)
        lay.addWidget(label("or", 8, QFont.Normal, TEXT_DIM), 0, Qt.AlignHCenter)
        self.browse = LoginButton("Browse files")
        self.browse.setFixedHeight(26)
        self.browse.setMinimumWidth(120)
        self.browse.clicked.connect(lambda: self.browseRequested.emit())
        row = QHBoxLayout()
        row.addStretch(1); row.addWidget(self.browse, 0); row.addStretch(1)
        lay.addLayout(row)

        # continuous animation timer (marching ants + gentle bounce)
        self._t = QTimer(self)
        self._t.timeout.connect(self._tick)
        self._t.start(33)

    def _tick(self):
        import math
        self._dash_offset = (self._dash_offset + (1.6 if self._hover else 0.7)) % 1000
        self._bounce = (self._bounce + (0.06 if self._hover else 0.03)) % 1.0
        if self._flash > 0:
            self._flash = max(0.0, self._flash - 0.04)
        self.update()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            self._hover = True
            self._hint.setText("Release to add files")
            self.update()
            e.acceptProposedAction()

    def dragLeaveEvent(self, _):
        self._hover = False
        self._hint.setText("Drag & drop files here")
        self.update()

    def dropEvent(self, e):
        self._hover = False
        self._flash = 1.0           # trigger the success flash
        self._hint.setText("Drag & drop files here")
        self.update()
        paths = []
        for url in e.mimeData().urls():
            if url.isLocalFile():
                paths.append(url.toLocalFile())
        if paths:
            self.filesDropped.emit(paths)
        e.acceptProposedAction()

    def paintEvent(self, _):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        path = QPainterPath()
        path.addRoundedRect(r, 6, 6)

        # background: brighter on hover, brief green-tinted flash after drop
        if self._hover:
            bg = QColor(224, 240, 253, 255)
        elif self._flash > 0:
            bg = mix(QColor(240, 246, 251), QColor(220, 244, 224), self._flash)
        else:
            bg = QColor(240, 246, 251, 255)
        p.fillPath(path, bg)

        # marching-ants dashed border
        base = QColor("#3a8fd6") if self._hover else QColor(120, 165, 205)
        if self._flash > 0 and not self._hover:
            base = mix(base, QColor("#4fa023"), self._flash)
        pen = QPen(base, 1.8 if self._hover else 1.4)
        pen.setStyle(Qt.CustomDashLine)
        pen.setDashPattern([5, 4])
        pen.setDashOffset(self._dash_offset)
        p.setPen(pen)
        p.drawPath(path)

        # bouncing download arrow near the top-center
        cx = r.center().x()
        top_y = r.top() + 20
        bounce_px = -3.0 * math.sin(self._bounce * 2 * math.pi)
        if self._hover:
            bounce_px = -5.0 * abs(math.sin(self._bounce * 2 * math.pi))
        ay = top_y + bounce_px
        arrow_col = QColor("#2f7fc4") if self._hover else QColor("#5f8fbf")
        if self._flash > 0 and not self._hover:
            arrow_col = mix(arrow_col, QColor("#3f8f27"), self._flash)
        p.setPen(QPen(arrow_col, 2.2))
        # vertical shaft
        p.drawLine(QPointF(cx, ay - 7), QPointF(cx, ay + 5))
        # arrow head
        p.drawLine(QPointF(cx, ay + 6), QPointF(cx - 5, ay + 1))
        p.drawLine(QPointF(cx, ay + 6), QPointF(cx + 5, ay + 1))
        # small tray under the arrow
        p.setPen(QPen(arrow_col, 2.0))
        p.drawLine(QPointF(cx - 7, ay + 10), QPointF(cx + 7, ay + 10))


class AddStackDialog(QDialog):
    """A framed Aero glass dialog for creating a new stack."""

    def __init__(self, auto_name, models, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.resize(460, 560)
        self._files = []           # list of filenames (basename) in order
        self._file_rows_lay = None
        self._drag_pos = None

        # ---- outer transparent margin for the glow, inner glass card ----
        outer = QVBoxLayout(self)
        outer.setContentsMargins(GLOW, GLOW, GLOW, GLOW)

        self._card = QWidget()
        self._card.setObjectName("dlgcard")
        outer.addWidget(self._card)

        body = QVBoxLayout(self._card)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # title strip (draggable)
        self._title = QWidget()
        self._title.setFixedHeight(30)
        self._title.setStyleSheet("background: transparent;")
        tl = QHBoxLayout(self._title)
        tl.setContentsMargins(12, 0, 8, 0)
        tl.addWidget(label("New Stack", 9, QFont.DemiBold, TITLE_TEXT), 1)
        close_btn = CaptionButton("close")
        close_btn.clicked.connect(self.reject)
        tl.addWidget(close_btn, 0, Qt.AlignVCenter)
        body.addWidget(self._title)

        # content area
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        c = QVBoxLayout(content)
        c.setContentsMargins(18, 6, 18, 14)
        c.setSpacing(10)

        # (1) auto name field
        c.addWidget(label("STACK NAME", 8, QFont.Bold, TEXT_DIM))
        self.name_edit = QLineEdit(auto_name)
        self.name_edit.setFont(ui_font(10))
        self.name_edit.setFixedHeight(28)
        self.name_edit.setStyleSheet(f"""
            QLineEdit {{
                background: white; border: 1px solid {INPUT_BORDER.name()};
                border-top-color: {INPUT_BORDER_TOP.name()};
                border-radius: 3px; padding-left: 8px; color: {INPUT_TEXT.name()};
            }}
            QLineEdit:focus {{ border: 1px solid {INPUT_FOCUS.name()}; }}
        """)
        c.addWidget(self.name_edit)

        # (2) model dropdown
        c.addWidget(label("MODEL", 8, QFont.Bold, TEXT_DIM))
        self.model_combo = QComboBox()
        self.model_combo.addItems(models)
        self.model_combo.setFont(ui_font(10))
        self.model_combo.setFixedHeight(28)
        self.model_combo.setCursor(Qt.PointingHandCursor)
        # Force a non-native popup view. On frameless + translucent dialogs the
        # native popup can misbehave/crash; an explicit QListView is safe.
        from PySide6.QtWidgets import QListView
        self.model_combo.setView(QListView())
        self.model_combo.setMaxVisibleItems(8)
        self.model_combo.setStyleSheet(f"""
            QComboBox {{
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 #ffffff, stop:1 #eaf2fa);
                border: 1px solid {INPUT_BORDER.name()};
                border-radius: 3px; padding-left: 8px; color: {INPUT_TEXT.name()};
            }}
            QComboBox:hover {{ border: 1px solid {INPUT_FOCUS.name()}; }}
            QComboBox::drop-down {{
                width: 20px; border-left: 1px solid {INPUT_BORDER.name()};
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 #eaf5ff, stop:1 #bfe0fb);
                border-top-right-radius: 3px; border-bottom-right-radius: 3px;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0; height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #2f6ba6;
                margin-right: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: white; border: 1px solid {INPUT_BORDER.name()};
                selection-background-color: #cfe6fb; selection-color: #14507f;
                outline: none; padding: 2px;
            }}
            QComboBox QAbstractItemView::item {{ min-height: 22px; padding-left: 4px; }}
        """)
        c.addWidget(self.model_combo)

        # (3) drop zone + browse
        c.addWidget(label("FILES", 8, QFont.Bold, TEXT_DIM))
        self.dropzone = _DropZone()
        self.dropzone.browseRequested.connect(self._browse)
        self.dropzone.filesDropped.connect(self._add_paths)
        c.addWidget(self.dropzone)

        # (4) file list (scrollable) of locked rows with X
        list_scroll = QScrollArea()
        list_scroll.setWidgetResizable(True)
        list_scroll.setFrameShape(QFrame.NoFrame)
        list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        list_scroll.setMinimumHeight(120)
        list_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { background: rgba(210,225,240,120); width: 10px; border-radius: 5px; }
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #bcd8f0, stop:1 #8fbde6);
                border-radius: 4px; min-height: 24px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        rows_holder = QWidget()
        rows_holder.setStyleSheet("background: transparent;")
        self._file_rows_lay = QVBoxLayout(rows_holder)
        self._file_rows_lay.setContentsMargins(0, 0, 6, 0)
        self._file_rows_lay.setSpacing(5)
        self._empty_files = label("No files added yet.", 8, QFont.Normal, TEXT_DIM)
        self._file_rows_lay.addWidget(self._empty_files)
        self._file_rows_lay.addStretch(1)
        list_scroll.setWidget(rows_holder)
        c.addWidget(list_scroll, 1)

        body.addWidget(content, 1)

        # footer buttons
        footer = QWidget()
        footer.setStyleSheet("background: transparent;")
        f = QHBoxLayout(footer)
        f.setContentsMargins(18, 0, 18, 14)
        f.addStretch(1)
        self.create_btn = LoginButton("Create")
        self.create_btn.setMinimumWidth(110)
        self.create_btn.clicked.connect(self._on_create)
        cancel_btn = LoginButton("Cancel")
        cancel_btn.setMinimumWidth(90)
        cancel_btn.clicked.connect(self.reject)
        f.addWidget(cancel_btn, 0)
        f.addSpacing(8)
        f.addWidget(self.create_btn, 0)
        body.addWidget(footer)

        self._result = None

    # ---- file handling ----
    def _browse(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Select files",
            "", "Data files (*.xml *.csv *.tsv *.json *.txt);;All files (*.*)")
        if paths:
            self._add_paths(paths)

    def _add_paths(self, paths):
        import os
        for pth in paths:
            base = os.path.basename(pth) or pth
            if base not in self._files:
                self._files.append(base)
        self._refresh_rows()

    def _remove_row(self, row):
        name = row.filename()
        if name in self._files:
            self._files.remove(name)
        self._refresh_rows()

    def _refresh_rows(self):
        # clear rows
        while self._file_rows_lay.count():
            it = self._file_rows_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        if not self._files:
            self._empty_files = label("No files added yet.", 8, QFont.Normal, TEXT_DIM)
            self._file_rows_lay.addWidget(self._empty_files)
        else:
            for name in self._files:
                row = FileRow(name)
                row.removeRequested.connect(self._remove_row)
                self._file_rows_lay.addWidget(row)
        self._file_rows_lay.addStretch(1)

    # ---- create / result ----
    def _on_create(self):
        try:
            import datetime
            name = self.name_edit.text().strip() or "stack_order"
            model = self.model_combo.currentText() if self.model_combo.count() else ""
            created = datetime.datetime.now().strftime("%Y-%m-%d  %H:%M")
            self._result = StackItem(name, created, "waiting", model, list(self._files))
        except Exception as exc:
            # never let a field error crash the app; fall back to a safe item
            print("AddStackDialog create error:", exc)
            self._result = StackItem("stack_order", "", "waiting", "", list(self._files))
        self.accept()

    def result_item(self):
        return self._result

    # ---- draggable title + glass frame paint ----
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and e.position().y() <= GLOW + 30:
            self._drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
        else:
            self._drag_pos = None

    def mouseMoveEvent(self, e):
        if self._drag_pos is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, _):
        self._drag_pos = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        full = QRectF(self.rect())
        # soft glow
        for i in range(GLOW):
            a = int(34 * (1 - i / GLOW))
            gr = full.adjusted(i + 0.5, i + 0.5, -(i + 0.5), -(i + 0.5))
            gp = QPainterPath(); gp.addRoundedRect(gr, RADIUS + 1, RADIUS + 1)
            p.setPen(QPen(QColor(70, 100, 134, a), 1))
            p.drawPath(gp)
        rect = full.adjusted(GLOW + 0.5, GLOW + 0.5, -(GLOW + 0.5), -(GLOW + 0.5))
        outer = QPainterPath(); outer.addRoundedRect(rect, RADIUS, RADIUS)
        # glass frame
        glass = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        glass.setColorAt(0.0, FRAME_TOP)
        glass.setColorAt(0.10, FRAME_MID)
        glass.setColorAt(1.0, FRAME_LOW)
        p.fillPath(outer, glass)
        # title sweep
        p.save(); p.setClipPath(outer)
        cap = QRectF(rect.left(), rect.top(), rect.width(), 32)
        cg = QLinearGradient(cap.topLeft(), cap.bottomLeft())
        cg.setColorAt(0.0, QColor(255, 255, 255, 150))
        cg.setColorAt(1.0, QColor(255, 255, 255, 10))
        p.fillRect(cap, cg)
        p.setPen(QPen(QColor(255, 255, 255, 210), 1))
        p.drawLine(QPointF(rect.left() + RADIUS, rect.top() + 1),
                   QPointF(rect.right() - RADIUS, rect.top() + 1))
        p.restore()
        # inner white content area
        inner_rect = QRectF(rect.left() + BORDER, rect.top() + 30,
                            rect.width() - 2 * BORDER, rect.height() - 30 - BORDER)
        inner = QPainterPath(); inner.addRoundedRect(inner_rect, 4, 4)
        p.fillPath(inner, QColor(247, 250, 252, 255))
        p.setPen(QPen(FRAME_INNER_DARK, 1)); p.drawPath(inner)
        p.setPen(QPen(FRAME_INNER_HI, 1))
        hp = QPainterPath(); hp.addRoundedRect(inner_rect.adjusted(1, 1, -1, -1), 4, 4)
        p.drawPath(hp)
        # outer edge
        p.setPen(QPen(FRAME_OUTER_LINE, 1.4)); p.drawPath(outer)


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
            gr = full.adjusted(i + 0.5, i + 0.5, -(i + 0.5), -(i + 0.5))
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
        self.search.textChanged.connect(self._on_search)
        search_btn = RoundArrowButton("\u2192", 29)
        search_btn.clicked.connect(lambda: self._on_search(self.search.text()))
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
        self.pipeline_page = None
        for spec in PAGES:
            if spec.key == "ui_dash":
                self.stack.addWidget(self._wrap_page(DashboardPage()))
            elif spec.key == "pipeline":
                self.pipeline_page = StackListPage(SAMPLE_STACKS)
                self.stack.addWidget(self._wrap_page(self.pipeline_page))
            else:
                self.stack.addWidget(self._blank_page())
        outer.addWidget(self.stack, 1)

        self.fade = QGraphicsOpacityEffect()
        self.stack.setGraphicsEffect(self.fade)
        self.fade_anim = QPropertyAnimation(self.fade, b"opacity", self)
        self.fade_anim.setDuration(220)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        return main

    def _wrap_page(self, content):
        """Put page content inside the white Aero panel (the content area)."""
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        panel = AeroPanel(radius=5, white=True)
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.addWidget(content)
        lay.addWidget(panel, 1)
        return page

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

    def _on_search(self, text):
        """Sidebar search filters the Pipeline stack list. Typing jumps to the
        Pipeline page so results are visible."""
        if self.pipeline_page is not None:
            self.pipeline_page.set_filter(text)
        if text.strip():
            pipeline_index = next((i for i, s in enumerate(PAGES) if s.key == "pipeline"), None)
            if pipeline_index is not None and self.stack.currentIndex() != pipeline_index:
                self.select_page(pipeline_index)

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