import sys
from dataclasses import dataclass

from PySide6.QtCore import (
    Qt, Signal, Property, QEasingCurve, QPropertyAnimation, QRectF
)
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QFont, QFontDatabase, QLinearGradient
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget,
    QLineEdit, QGraphicsOpacityEffect
)


# =========================================================
# WIN7 / AERO PALETTE
# =========================================================
WINDOW_BORDER = QColor("#7b9ebd")
WINDOW_BG_TOP = QColor("#eef5fc")
WINDOW_BG_BOT = QColor("#dce8f5")

TITLE_TOP = QColor("#d8ecfb")
TITLE_BOT = QColor("#7eb6e6")
TITLE_EDGE = QColor("#5e88b0")

SIDEBAR_TOP = QColor("#edf6fd")
SIDEBAR_BOT = QColor("#cfe3f6")

CARD_TOP = QColor("#ffffff")
CARD_BOT = QColor("#e8f1fa")
CARD_BORDER = QColor("#b5c9dc")

BTN_TOP = QColor("#ffffff")
BTN_BOT = QColor("#dbeaf8")
BTN_HOVER_TOP = QColor("#fffde8")
BTN_HOVER_BOT = QColor("#f5d98a")
BTN_BORDER = QColor("#8ca9c3")

NAV_SEL_TOP = QColor("#dff0ff")
NAV_SEL_BOT = QColor("#7eb6e6")
NAV_HOV_TOP = QColor("#fdfefe")
NAV_HOV_BOT = QColor("#dbeaf8")
NAV_BORDER = QColor("#88a9c7")

TEXT_DARK = QColor("#18344f")
TEXT_MAIN = QColor("#264763")
TEXT_MUTED = QColor("#5f7a93")
TEXT_SOFT = QColor("#7c8fa1")
WHITE_FADE = QColor(255, 255, 255, 140)


@dataclass(frozen=True)
class PageSpec:
    key: str
    title: str
    subtitle: str
    search_hint: str
    actions: tuple[str, str, str]


PAGES = [
    PageSpec(
        "ui_dash",
        "UI Dash Control",
        "Control the shell behavior, current workspace state, active visual modules, and operator actions.",
        "Search windows, sessions, views...",
        ("Refresh UI", "Open Logs", "Lock")
    ),
    PageSpec(
        "pipeline",
        "Pipeline Stack Control",
        "Organize, validate, and execute local pipeline stacks based on your XML treatment definitions.",
        "Search pipelines, nodes, stages...",
        ("Run Stack", "Validate XML", "Stop")
    ),
    PageSpec(
        "model",
        "Model Creator Workstation",
        "Build model patterns, page definitions, delimiters, column rules, functions, and engine output settings.",
        "Search columns, pages, rules...",
        ("New Model", "Import XML", "Save")
    ),
    PageSpec(
        "api_ctrl",
        "API Controller",
        "Start, stop, route, and inspect your local automation API endpoints and execution layer.",
        "Search endpoints, routes, payloads...",
        ("Start API", "Test Route", "Stop API")
    ),
    PageSpec(
        "api_dash",
        "API Dash Control",
        "Monitor route traffic, latency, failures, and recent task activity from the automation engine.",
        "Search requests, errors, activity...",
        ("Live View", "Export", "Clear")
    ),
    PageSpec(
        "config",
        "Config",
        "Adjust workspace paths, parser behavior, execution defaults, and API environment settings.",
        "Search config keys, folders, flags...",
        ("Save Config", "Reset", "Reload")
    ),
]


# =========================================================
# HELPERS
# =========================================================
def ui_font(size, weight=QFont.Normal):
    f = QFont()
    for fam in ("Segoe UI", "Tahoma", "Arial", "Helvetica Neue"):
        if fam in QFontDatabase.families():
            f.setFamily(fam)
            break
    f.setPointSize(size)
    f.setWeight(weight)
    return f


def lerp(a, b, t):
    return a + (b - a) * t


def mix_color(c1, c2, t):
    return QColor(
        int(lerp(c1.red(), c2.red(), t)),
        int(lerp(c1.green(), c2.green(), t)),
        int(lerp(c1.blue(), c2.blue(), t)),
        int(lerp(c1.alpha(), c2.alpha(), t)),
    )


def text_label(text, size=10, weight=QFont.Normal, color=TEXT_MAIN, wrap=False):
    lbl = QLabel(text)
    lbl.setFont(ui_font(size, weight))
    lbl.setWordWrap(wrap)
    lbl.setStyleSheet(
        f"color: rgba({color.red()}, {color.green()}, {color.blue()}, {color.alpha()});"
    )
    return lbl


def make_input(placeholder):
    inp = QLineEdit()
    inp.setPlaceholderText(placeholder)
    inp.setFont(ui_font(10))
    inp.setFixedHeight(30)
    inp.setStyleSheet("""
        QLineEdit {
            background: white;
            border: 1px solid #9db8d2;
            border-radius: 4px;
            padding-left: 8px;
            color: #1f3f5f;
        }
        QLineEdit:focus {
            border: 1px solid #5d9bd5;
            background: #fffef7;
        }
    """)
    return inp


# =========================================================
# WINDOW BUTTONS
# =========================================================
class TitleBarButton(QWidget):
    clicked = Signal()

    def __init__(self, symbol, parent=None):
        super().__init__(parent)
        self.symbol = symbol
        self._hover = 0.0
        self.setFixedSize(28, 20)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_hover(self):
        return self._hover

    def set_hover(self, value):
        self._hover = value
        self.update()

    hoverProgress = Property(float, get_hover, set_hover)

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
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, mix_color(QColor("#f9fdff"), QColor("#fff4c7"), self._hover))
        grad.setColorAt(1, mix_color(QColor("#bdd8f0"), QColor("#f0d27a"), self._hover))

        path = QPainterPath()
        path.addRoundedRect(rect, 4, 4)

        p.fillPath(path, grad)
        p.setPen(QPen(QColor("#6b8ba9"), 1))
        p.drawPath(path)

        p.setPen(QPen(QColor("#24435e"), 1.4))
        p.setFont(ui_font(9, QFont.Bold))
        p.drawText(self.rect(), Qt.AlignCenter, self.symbol)


# =========================================================
# GLASS PANELS / CARDS
# =========================================================
class GlassCard(QFrame):
    def __init__(self, radius=8, top=CARD_TOP, bottom=CARD_BOT, border=CARD_BORDER, parent=None):
        super().__init__(parent)
        self.radius = radius
        self.top = top
        self.bottom = bottom
        self.border = border
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, self.top)
        grad.setColorAt(1, self.bottom)

        p.fillPath(path, grad)
        p.setPen(QPen(self.border, 1))
        p.drawPath(path)

        gloss = QRectF(rect.left() + 1, rect.top() + 1, rect.width() - 2, rect.height() * 0.42)
        gpath = QPainterPath()
        gpath.addRoundedRect(gloss, self.radius - 1, self.radius - 1)
        p.fillPath(gpath, QColor(255, 255, 255, 70))


class MetricTile(GlassCard):
    def __init__(self, label, value, note, parent=None):
        super().__init__(radius=8, parent=parent)
        self.setMinimumHeight(84)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)
        lay.addWidget(text_label(label.upper(), 8, QFont.Bold, TEXT_SOFT))
        lay.addWidget(text_label(value, 20, QFont.Bold, TEXT_DARK))
        lay.addWidget(text_label(note, 9, QFont.Normal, TEXT_MUTED))


class SectionCard(GlassCard):
    def __init__(self, title, subtitle="", parent=None):
        super().__init__(radius=8, parent=parent)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 14)
        self.body.setSpacing(10)
        self.body.addWidget(text_label(title, 12, QFont.Bold, TEXT_DARK))
        if subtitle:
            self.body.addWidget(text_label(subtitle, 9, QFont.Normal, TEXT_MUTED, True))


class RowPanel(GlassCard):
    def __init__(self, title, subtitle, status, parent=None):
        super().__init__(
            radius=6,
            top=QColor("#ffffff"),
            bottom=QColor("#eef5fb"),
            border=QColor("#c4d6e8"),
            parent=parent
        )
        self.setFixedHeight(52)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)

        left = QVBoxLayout()
        left.setSpacing(1)
        left.addWidget(text_label(title, 10, QFont.Bold, TEXT_MAIN))
        left.addWidget(text_label(subtitle, 9, QFont.Normal, TEXT_MUTED))

        status_lbl = QLabel(status)
        status_lbl.setFont(ui_font(9, QFont.Bold))
        status_lbl.setStyleSheet("""
            QLabel {
                color: #28527a;
                background: rgba(255,255,255,120);
                border: 1px solid #aec4d9;
                border-radius: 6px;
                padding: 4px 8px;
            }
        """)

        lay.addLayout(left, 1)
        lay.addWidget(status_lbl, 0, Qt.AlignRight | Qt.AlignVCenter)


# =========================================================
# BUTTONS
# =========================================================
class Win7Button(QPushButton):
    def __init__(self, text, primary=False, parent=None):
        super().__init__(text, parent)
        self.primary = primary
        self._hover = 0.0
        self.setFixedHeight(30)
        self.setMinimumWidth(105)
        self.setFont(ui_font(9, QFont.Bold))
        self.setCursor(Qt.PointingHandCursor)
        self.setFlat(True)

        self._anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_hover(self):
        return self._hover

    def set_hover(self, value):
        self._hover = value
        self.update()

    hoverProgress = Property(float, get_hover, set_hover)

    def _go(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, _):
        self._go(1.0)

    def leaveEvent(self, _):
        self._go(0.0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 5, 5)

        top_a = BTN_TOP if not self.primary else QColor("#fef7dc")
        bot_a = BTN_BOT if not self.primary else QColor("#eab94f")
        top_b = BTN_HOVER_TOP if not self.primary else QColor("#fff7d2")
        bot_b = BTN_HOVER_BOT if not self.primary else QColor("#df9e2a")

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, mix_color(top_a, top_b, self._hover))
        grad.setColorAt(1, mix_color(bot_a, bot_b, self._hover))

        p.fillPath(path, grad)
        p.setPen(QPen(BTN_BORDER, 1))
        p.drawPath(path)

        gloss = QRectF(rect.left() + 1, rect.top() + 1, rect.width() - 2, rect.height() * 0.46)
        p.fillRect(gloss, QColor(255, 255, 255, 70))

        p.setPen(QColor("#193650"))
        p.setFont(self.font())
        p.drawText(self.rect(), Qt.AlignCenter, self.text())


# =========================================================
# NAVIGATION BUTTON
# =========================================================
class NavButton(QWidget):
    clicked = Signal(int)

    def __init__(self, index, text, parent=None):
        super().__init__(parent)
        self.index = index
        self.text = text
        self._t = 0.0
        self._active = False
        self._hover = False

        self.setFixedHeight(36)
        self.setCursor(Qt.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"animProgress", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_t(self):
        return self._t

    def set_t(self, value):
        self._t = value
        self.update()

    animProgress = Property(float, get_t, set_t)

    def setActive(self, active):
        self._active = active
        self._retarget()

    def _retarget(self):
        target = 1.0 if (self._active or self._hover) else 0.0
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

        rect = QRectF(self.rect()).adjusted(3, 2, -3, -2)
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)

        if self._t > 0.0:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            if self._active:
                grad.setColorAt(0, mix_color(NAV_HOV_TOP, NAV_SEL_TOP, self._t))
                grad.setColorAt(1, mix_color(NAV_HOV_BOT, NAV_SEL_BOT, self._t))
            else:
                grad.setColorAt(0, NAV_HOV_TOP)
                grad.setColorAt(1, NAV_HOV_BOT)

            p.fillPath(path, grad)
            p.setPen(QPen(NAV_BORDER, 1))
            p.drawPath(path)

        bullet_color = mix_color(TEXT_MUTED, QColor("#1d5688"), self._t)
        p.setPen(Qt.NoPen)
        p.setBrush(bullet_color)
        p.drawEllipse(12, self.height() // 2 - 3, 6, 6)

        p.setPen(mix_color(TEXT_MUTED, TEXT_DARK, self._t))
        p.setFont(ui_font(9, QFont.Bold if self._active else QFont.Normal))
        p.drawText(self.rect().adjusted(24, 0, -10, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text)


# =========================================================
# MAIN WINDOW
# =========================================================
class Win7PipelineStudio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pipeline API Studio")
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.drag_pos = None
        self.nav_buttons = []
        self.action_buttons = []

        self._build_ui()
        self.select_page(0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 9, 9)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, WINDOW_BG_TOP)
        grad.setColorAt(1, WINDOW_BG_BOT)

        p.fillPath(path, grad)
        p.setPen(QPen(WINDOW_BORDER, 1.2))
        p.drawPath(path)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(0)

        root.addWidget(self._build_titlebar())
        root.addWidget(self._build_body(), 1)
        root.addWidget(self._build_statusbar())

    def _build_titlebar(self):
        bar = GlassCard(
            radius=8,
            top=TITLE_TOP,
            bottom=TITLE_BOT,
            border=TITLE_EDGE
        )
        bar.setFixedHeight(38)

        lay = QHBoxLayout(bar)
        lay.setContentsMargins(12, 4, 8, 4)
        lay.setSpacing(8)

        icon = QLabel("◈")
        icon.setFont(ui_font(12, QFont.Bold))
        icon.setStyleSheet("color:#1c476d;")

        self.title_text = QLabel("Pipeline API Studio")
        self.title_text.setFont(ui_font(10, QFont.Bold))
        self.title_text.setStyleSheet("color:#173653;")

        lay.addWidget(icon)
        lay.addWidget(self.title_text)
        lay.addStretch(1)

        btn_min = TitleBarButton("—")
        btn_max = TitleBarButton("□")
        btn_close = TitleBarButton("✕")

        btn_min.clicked.connect(self.showMinimized)
        btn_max.clicked.connect(self._toggle_max)
        btn_close.clicked.connect(self.close)

        lay.addWidget(btn_min)
        lay.addWidget(btn_max)
        lay.addWidget(btn_close)

        return bar

    def _build_body(self):
        body = QWidget()
        lay = QHBoxLayout(body)
        lay.setContentsMargins(0, 6, 0, 6)
        lay.setSpacing(8)

        lay.addWidget(self._build_sidebar(), 0)
        lay.addWidget(self._build_content(), 1)

        return body

    def _build_sidebar(self):
        side = GlassCard(
            radius=8,
            top=SIDEBAR_TOP,
            bottom=SIDEBAR_BOT,
            border=CARD_BORDER
        )
        side.setFixedWidth(235)

        lay = QVBoxLayout(side)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        user_box = GlassCard(radius=8)
        ub = QVBoxLayout(user_box)
        ub.setContentsMargins(10, 10, 10, 10)
        ub.setSpacing(2)
        ub.addWidget(text_label("Automation Workspace", 11, QFont.Bold, TEXT_DARK))
        ub.addWidget(text_label("Local machine API environment", 9, QFont.Normal, TEXT_MUTED))
        ub.addWidget(text_label("User: Admin", 9, QFont.Normal, TEXT_MAIN))
        lay.addWidget(user_box)

        lay.addSpacing(6)

        nav_title = QLabel("TASKS")
        nav_title.setFont(ui_font(8, QFont.Bold))
        nav_title.setStyleSheet("color:#6d8195; padding-left:4px;")
        lay.addWidget(nav_title)

        for i, page in enumerate(PAGES):
            btn = NavButton(i, page.title)
            btn.clicked.connect(self.select_page)
            self.nav_buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch(1)
        lay.addWidget(text_label("Local Automation Shell", 8, QFont.Normal, TEXT_SOFT))

        return side

    def _build_content(self):
        wrap = QWidget()
        outer = QVBoxLayout(wrap)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        header = GlassCard(radius=8)
        h = QVBoxLayout(header)
        h.setContentsMargins(16, 14, 16, 12)
        h.setSpacing(8)

        self.heading = QLabel("")
        self.heading.setFont(ui_font(18, QFont.Bold))
        self.heading.setStyleSheet("color:#173653;")

        self.subtitle = QLabel("")
        self.subtitle.setFont(ui_font(9))
        self.subtitle.setWordWrap(True)
        self.subtitle.setStyleSheet("color:#5f7a93;")

        h.addWidget(self.heading)
        h.addWidget(self.subtitle)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.search = QLineEdit()
        self.search.setFont(ui_font(9))
        self.search.setFixedHeight(30)
        self.search.setStyleSheet("""
            QLineEdit {
                background: white;
                border: 1px solid #9db8d2;
                border-radius: 4px;
                padding-left: 8px;
                color: #1f3f5f;
            }
            QLineEdit:focus {
                border: 1px solid #5d9bd5;
                background: #fffef7;
            }
        """)

        self.action_buttons = [
            Win7Button("", primary=True),
            Win7Button(""),
            Win7Button("")
        ]

        top_row.addWidget(self.search, 1)
        top_row.addWidget(self.action_buttons[0])
        top_row.addWidget(self.action_buttons[1])
        top_row.addWidget(self.action_buttons[2])

        h.addLayout(top_row)
        outer.addWidget(header)

        self.stack = QStackedWidget()
        for i, spec in enumerate(PAGES):
            self.stack.addWidget(self._build_page(i, spec))
        outer.addWidget(self.stack, 1)

        self.fade = QGraphicsOpacityEffect()
        self.stack.setGraphicsEffect(self.fade)
        self.fade_anim = QPropertyAnimation(self.fade, b"opacity", self)
        self.fade_anim.setDuration(220)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)

        return wrap

    def _build_statusbar(self):
        status = GlassCard(
            radius=8,
            top=QColor("#edf6fd"),
            bottom=QColor("#d7e7f5"),
            border=CARD_BORDER
        )
        status.setFixedHeight(28)

        lay = QHBoxLayout(status)
        lay.setContentsMargins(12, 0, 12, 0)
        lay.setSpacing(10)
        lay.addWidget(text_label("Ready", 8, QFont.Bold, QColor("#295279")))
        lay.addStretch(1)
        lay.addWidget(text_label("Parser: standby", 8, QFont.Normal, TEXT_MUTED))
        lay.addWidget(text_label("API: disconnected", 8, QFont.Normal, TEXT_MUTED))
        return status

    # -----------------------------------------------------
    # PAGES
    # -----------------------------------------------------
    def _page_base(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        return page, lay

    def _metrics(self, items):
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        for i, item in enumerate(items):
            grid.addWidget(MetricTile(*item), 0, i)
        return grid

    def _build_page(self, idx, spec):
        if idx == 0:
            return self.page_ui_dash()
        if idx == 1:
            return self.page_pipeline()
        if idx == 2:
            return self.page_model()
        if idx == 3:
            return self.page_api_controller()
        if idx == 4:
            return self.page_api_dash()
        return self.page_config()

    def page_ui_dash(self):
        page, lay = self._page_base()
        lay.addLayout(self._metrics([
            ("Session", "Running", "Main window loaded"),
            ("Modules", "6", "Navigation tabs online"),
            ("Theme", "Aero", "Windows 7 style active")
        ]))

        box = SectionCard("Operator workspace", "General session overview and live shell modules.")
        box.body.addWidget(RowPanel("Desktop shell", "Frameless Aero-like shell with animated tabs", "Active"))
        box.body.addWidget(RowPanel("Window actions", "Minimize, maximize, drag, page transitions", "Ready"))
        box.body.addWidget(RowPanel("UI state", "Visual shell loaded and responsive", "Healthy"))
        lay.addWidget(box)
        lay.addStretch(1)
        return page

    def page_pipeline(self):
        page, lay = self._page_base()
        lay.addLayout(self._metrics([
            ("Stacks", "04", "Registered workflows"),
            ("Queue", "00", "No pending jobs"),
            ("Last check", "OK", "No XML errors")
        ]))

        box = SectionCard("Pipeline stages", "Execution flow prepared for local automation routines.")
        box.body.addWidget(RowPanel("01 · Source read", "Load excel, csv, db, or local data source", "Ready"))
        box.body.addWidget(RowPanel("02 · XML convert", "Convert model pattern into runtime object", "Ready"))
        box.body.addWidget(RowPanel("03 · Data treatment", "Apply rules, functions, and field mappings", "Ready"))
        box.body.addWidget(RowPanel("04 · Output persist", "Send treated output to target engine", "Waiting"))
        lay.addWidget(box)
        lay.addStretch(1)
        return page

    def page_model(self):
        page, lay = self._page_base()

        row = QHBoxLayout()
        row.setSpacing(8)

        left = SectionCard("Model metadata")
        left.body.addWidget(make_input("model_name"))
        left.body.addWidget(make_input("version"))
        left.body.addWidget(make_input("date_creation"))
        left.body.addWidget(make_input("page_name"))

        right = SectionCard("Structure rules")
        right.body.addWidget(make_input("header_index"))
        right.body.addWidget(make_input("row_s, col_s, row_e, col_e"))
        right.body.addWidget(make_input("function"))
        right.body.addWidget(make_input("engine.table_name"))

        row.addWidget(left, 1)
        row.addWidget(right, 1)

        lay.addLayout(row)

        cols = SectionCard("Column definitions", "Build or inspect the XML column mapping rules.")
        cols.body.addWidget(RowPanel("col_1", "final_name=column_name · type=int · nullable=false", "Mapped"))
        cols.body.addWidget(RowPanel("col_2", "final_name=created_at · type=date · nullable=true", "Draft"))
        cols.body.addWidget(RowPanel("col_3", "final_name=source_file · type=str · nullable=true", "Draft"))
        lay.addWidget(cols)

        lay.addStretch(1)
        return page

    def page_api_controller(self):
        page, lay = self._page_base()
        lay.addLayout(self._metrics([
            ("Server", "Offline", "Local API stopped"),
            ("Port", "8000", "Default port"),
            ("Routes", "05", "Prepared endpoints")
        ]))

        routes = SectionCard("API routes", "Control the local API and inspect the available endpoints.")
        routes.body.addWidget(RowPanel("GET /health", "Basic health verification endpoint", "Idle"))
        routes.body.addWidget(RowPanel("POST /model/convert", "Convert XML model to object", "Idle"))
        routes.body.addWidget(RowPanel("POST /pipeline/run", "Execute complete stack", "Idle"))
        routes.body.addWidget(RowPanel("GET /pipeline/logs", "Fetch recent execution logs", "Idle"))
        lay.addWidget(routes)

        lay.addStretch(1)
        return page

    def page_api_dash(self):
        page, lay = self._page_base()
        lay.addLayout(self._metrics([
            ("Requests", "0/min", "No traffic"),
            ("Latency", "-- ms", "No measurements"),
            ("Failures", "0", "No errors")
        ]))

        feed = SectionCard("Execution feed", "Live monitor for traffic, warnings, stack activity, and recent logs.")
        feed.body.addWidget(RowPanel("No live route", "Start the API controller to see real-time events", "Waiting"))
        feed.body.addWidget(RowPanel("No parser warning", "Converter has not emitted warnings", "Clean"))
        feed.body.addWidget(RowPanel("No pipeline execution", "Run a pipeline to populate activity", "Idle"))
        lay.addWidget(feed)

        lay.addStretch(1)
        return page

    def page_config(self):
        page, lay = self._page_base()

        row = QHBoxLayout()
        row.setSpacing(8)

        left = SectionCard("Workspace paths")
        left.body.addWidget(make_input("models/"))
        left.body.addWidget(make_input("pipelines/"))
        left.body.addWidget(make_input("logs/"))

        right = SectionCard("API defaults")
        right.body.addWidget(make_input("host = localhost"))
        right.body.addWidget(make_input("port = 8000"))
        right.body.addWidget(make_input("log_level = INFO"))

        row.addWidget(left, 1)
        row.addWidget(right, 1)
        lay.addLayout(row)

        parser = SectionCard("Parser behavior", "Settings related to the XML converter and local execution rules.")
        parser.body.addWidget(RowPanel("Attribute parsing", "Accept quoted and unquoted attributes", "Enabled"))
        parser.body.addWidget(RowPanel("Repeated nodes", "Convert repeated same-level tags into lists", "Enabled"))
        parser.body.addWidget(RowPanel("Malformed leaf tolerance", "Handle draft XML nodes during editing", "Enabled"))
        lay.addWidget(parser)

        lay.addStretch(1)
        return page

    # -----------------------------------------------------
    # BEHAVIOR
    # -----------------------------------------------------
    def select_page(self, index):
        page = PAGES[index]

        self.heading.setText(page.title)
        self.subtitle.setText(page.subtitle)
        self.search.setPlaceholderText(page.search_hint)

        for btn, label in zip(self.action_buttons, page.actions):
            btn.setText(label)

        for i, nav in enumerate(self.nav_buttons):
            nav.setActive(i == index)

        self.stack.setCurrentIndex(index)
        self.fade_anim.stop()
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.start()

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    # drag window
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag_pos is not None and e.buttons() & Qt.LeftButton and not self.isMaximized():
            self.move(e.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, _):
        self.drag_pos = None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Pipeline API Studio")

    w = Win7PipelineStudio()
    w.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()