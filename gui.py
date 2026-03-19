import sys
import math
import random
import time
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QFrame,
    QSizePolicy,
)
from PyQt6.QtCore import QThread, pyqtSignal, QTimer, Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QPainter,
    QPen,
    QColor,
    QBrush,
    QFont,
    QRadialGradient,
    QPainterPath,
    QPolygonF,
)

import main


C_BG = QColor(2, 8, 18)
C_PANEL = QColor(4, 16, 34, 200)
C_CYAN = QColor(0, 212, 255)
C_CYAN_DIM = QColor(0, 140, 180, 80)
C_GOLD = QColor(255, 183, 0)
C_RED = QColor(220, 40, 40)
C_GREEN = QColor(50, 255, 120)
C_WHITE = QColor(220, 240, 255)


# main worker thread
class JarvisThread(QThread):
    status_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    state_signal = pyqtSignal(str)

    def run(self):
        self.state_signal.emit("idle")
        self.log_signal.emit("[JARVIS] System initialised.")
        self.status_signal.emit("ONLINE")
        main.speak("Initializing Jarvis.")

        while True:
            try:
                with main.sr.Microphone() as source:
                    self.state_signal.emit("listening")
                    self.log_signal.emit("[MIC]  Listening for wake word…")
                    audio = main.reconizer.listen(
                        source, timeout=2, phrase_time_limit=3
                    )

                word = main.reconizer.recognize_google(audio)
                self.log_signal.emit(f'[HEAR] "{word}"')

                if word.lower() == "jarvis":
                    self.state_signal.emit("active")
                    self.status_signal.emit("ACTIVATED")
                    self.log_signal.emit("[JARVIS] Wake word confirmed.")
                    main.speak("Yes")

                    with main.sr.Microphone() as source:
                        self.state_signal.emit("processing")
                        self.log_signal.emit("[MIC]  Awaiting command…")
                        audio = main.reconizer.listen(source)

                    command = main.reconizer.recognize_google(audio)
                    self.log_signal.emit(f"[CMD]  → {command}")
                    self.status_signal.emit(f"EXEC: {command[:24]}")
                    main.processcommand(command)
                    self.state_signal.emit("idle")
                    self.status_signal.emit("STANDBY")
                else:
                    self.state_signal.emit("idle")

            except Exception as e:
                err = str(e)
                if "timeout" not in err.lower():
                    self.log_signal.emit(f"[ERR]  {err}")
                self.state_signal.emit("idle")


class ArcReactor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._angle = 0.0
        self._angle2 = 0.0
        self._pulse = 0.0
        self._pulse_d = 1
        self._state = "idle"
        self._wave = [0.0] * 32

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    def set_state(self, s):
        self._state = s
        self.update()

    def _tick(self):
        self._angle = (self._angle + 1.2) % 360
        self._angle2 = (self._angle2 - 0.7) % 360

        speed = 3 if self._state in ("listening", "active", "processing") else 1
        self._pulse += 0.05 * speed * self._pulse_d
        if self._pulse >= 1.0:
            self._pulse = 1.0
            self._pulse_d = -1
        elif self._pulse <= 0.0:
            self._pulse = 0.0
            self._pulse_d = 1

        for i in range(len(self._wave)):
            target = (
                random.uniform(0.1, 0.9)
                if self._state == "listening"
                else (
                    random.uniform(0.3, 1.0)
                    if self._state == "processing"
                    else random.uniform(0.05, 0.25)
                )
            )
            self._wave[i] += (target - self._wave[i]) * 0.25

        self.update()

    def _state_color(self):
        return {
            "idle": C_CYAN_DIM,
            "listening": C_CYAN,
            "active": C_GREEN,
            "processing": C_GOLD,
        }.get(self._state, C_CYAN)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        R = min(w, h) / 2 - 4

        col = self._state_color()

        grad = QRadialGradient(cx, cy, R)
        glow = QColor(col)
        glow.setAlpha(int(40 + 30 * self._pulse))
        grad.setColorAt(0.0, glow)
        glow2 = QColor(col)
        glow2.setAlpha(0)
        grad.setColorAt(1.0, glow2)
        p.setBrush(QBrush(grad))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - R, cy - R, R * 2, R * 2))

        self._draw_hex_bg(p, cx, cy, R, col)

        for i, (r, dash, alpha_base) in enumerate(
            [
                (R * 0.95, [4, 6], 180),
                (R * 0.82, [2, 4], 120),
                (R * 0.68, [6, 10], 100),
            ]
        ):
            pen = QPen(
                QColor(
                    col.red(),
                    col.green(),
                    col.blue(),
                    int(alpha_base + 60 * self._pulse),
                )
            )
            pen.setWidth(1 if i > 0 else 2)
            pen.setDashPattern(dash)
            p.setPen(pen)
            p.save()
            p.translate(cx, cy)
            p.rotate(self._angle if i % 2 == 0 else self._angle2)
            p.drawEllipse(QRectF(-r, -r, r * 2, r * 2))
            p.restore()

        self._draw_triangle_frame(p, cx, cy, R * 0.72, col)

        core_r = R * 0.28
        core_grad = QRadialGradient(cx, cy, core_r)
        bright = QColor(col)
        bright.setAlpha(int(200 + 55 * self._pulse))
        dim = QColor(col)
        dim.setAlpha(60)
        core_grad.setColorAt(0.0, bright)
        core_grad.setColorAt(1.0, dim)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(core_grad))
        p.drawEllipse(QRectF(cx - core_r, cy - core_r, core_r * 2, core_r * 2))

        self._draw_waveform(p, cx, cy, R * 0.55, col)

        p.end()

    def _draw_hex_bg(self, p, cx, cy, R, col):
        p.save()
        pen = QPen(QColor(col.red(), col.green(), col.blue(), 25))
        pen.setWidth(1)
        p.setPen(pen)
        size = 14
        for row in range(-10, 10):
            for col_ in range(-10, 10):
                x = cx + col_ * size * 1.732
                y = cy + row * size * 2 * 0.75
                if row % 2:
                    x += size * 0.866
                if math.hypot(x - cx, y - cy) < R * 0.92:
                    self._draw_hex(p, x, y, size * 0.9)
        p.restore()

    def _draw_hex(self, p, x, y, size):
        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30)
            pts.append(QPointF(x + size * math.cos(a), y + size * math.sin(a)))
        poly = QPolygonF(pts)
        p.drawPolygon(poly)

    def _draw_triangle_frame(self, p, cx, cy, r, col):
        p.save()
        p.translate(cx, cy)
        p.rotate(self._angle * 0.4)
        pen = QPen(
            QColor(col.red(), col.green(), col.blue(), int(160 + 90 * self._pulse))
        )
        pen.setWidth(2)
        p.setPen(pen)
        pts = []
        for i in range(3):
            a = math.radians(120 * i - 90)
            pts.append(QPointF(r * math.cos(a), r * math.sin(a)))
        poly = QPolygonF(pts)
        p.drawPolygon(poly)
        p.restore()

    def _draw_waveform(self, p, cx, cy, r, col):
        n = len(self._wave)
        pen = QPen(
            QColor(col.red(), col.green(), col.blue(), int(180 + 75 * self._pulse))
        )
        pen.setWidth(2)
        p.setPen(pen)
        for i in range(n):
            a1 = math.radians(360 * i / n - 90)
            a2 = math.radians(360 * (i + 1) / n - 90)
            dr = self._wave[i] * 14
            p.drawLine(
                QPointF(cx + (r - dr) * math.cos(a1), cy + (r - dr) * math.sin(a1)),
                QPointF(cx + (r + dr) * math.cos(a1), cy + (r + dr) * math.sin(a1)),
            )


class HUDPanel(QFrame):
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self._title = title
        self.setMinimumHeight(60)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        bg = QColor(C_PANEL)
        p.setBrush(QBrush(bg))
        p.setPen(Qt.PenStyle.NoPen)
        path = QPainterPath()
        path.moveTo(16, 0)
        path.lineTo(w, 0)
        path.lineTo(w, h)
        path.lineTo(0, h)
        path.lineTo(0, 16)
        path.closeSubpath()
        p.drawPath(path)

        pen = QPen(C_CYAN_DIM, 1)
        p.setPen(pen)
        p.drawPath(path)

        p.setPen(QPen(C_CYAN, 2))
        p.drawLine(0, 16, 0, 0)
        p.drawLine(0, 0, 16, 0)
        p.drawLine(w, 0, w, 8)
        p.drawLine(w - 8, h, w, h)
        p.drawLine(0, h, 0, h - 8)

        if self._title:
            p.setPen(QPen(C_CYAN))
            f = QFont("Courier New", 7, QFont.Weight.Bold)
            f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3)
            p.setFont(f)
            p.drawText(10, 14, self._title.upper())

        p.end()

        super().paintEvent(_)


BUTTON_STYLE = """
QPushButton {{
    background: transparent;
    color: {fg};
    border: 1px solid {border};
    font-family: 'Courier New';
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 3px;
    padding: 10px 24px;
}}
QPushButton:hover {{
    background: {hover_bg};
    color: {hover_fg};
    border: 1px solid {hover_border};
}}
QPushButton:disabled {{
    color: #334455;
    border: 1px solid #223344;
}}
"""


def make_btn(text, color="cyan"):
    b = QPushButton(text)
    if color == "cyan":
        b.setStyleSheet(
            BUTTON_STYLE.format(
                fg="#00d4ff",
                border="#006688",
                hover_bg="rgba(0,212,255,30)",
                hover_fg="#ffffff",
                hover_border="#00d4ff",
            )
        )
    elif color == "gold":
        b.setStyleSheet(
            BUTTON_STYLE.format(
                fg="#ffb700",
                border="#886600",
                hover_bg="rgba(255,183,0,30)",
                hover_fg="#ffffff",
                hover_border="#ffb700",
            )
        )
    elif color == "red":
        b.setStyleSheet(
            BUTTON_STYLE.format(
                fg="#dd2244",
                border="#881122",
                hover_bg="rgba(220,40,60,30)",
                hover_fg="#ffffff",
                hover_border="#dd2244",
            )
        )
    return b


class StatusBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(28)
        self._text = "SYSTEM NOMINAL  ◆  JARVIS v2.0  ◆  ALL SYSTEMS ONLINE"
        self._x = 0
        self._state = "idle"
        self._blink = True
        self._blink_t = 0

        t = QTimer(self)
        t.timeout.connect(self._tick)
        t.start(30)

    def set_state(self, s):
        self._state = s

    def set_text(self, t):
        self._text = t

    def _tick(self):
        self._x -= 1
        self._blink_t += 1
        if self._blink_t > 20:
            self._blink = not self._blink
            self._blink_t = 0
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        col = self._state_color()
        p.fillRect(0, 0, w, h, QColor(2, 8, 18))

        # top line
        p.setPen(QPen(col, 1))
        p.drawLine(0, 0, w, 0)

        f = QFont("Courier New", 8)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        p.setFont(f)
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(self._text + "     ")
        if self._x < -tw:
            self._x = w
        text_col = QColor(col)
        text_col.setAlpha(180)
        p.setPen(QPen(text_col))
        p.drawText(int(self._x), h - 7, self._text + "          " + self._text)

        ind_col = QColor(col)
        ind_col.setAlpha(255 if self._blink else 80)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(ind_col))
        p.drawEllipse(QRectF(w - 16, 9, 8, 8))

        p.end()

    def _state_color(self):
        return {
            "idle": C_CYAN_DIM,
            "listening": C_CYAN,
            "active": C_GREEN,
            "processing": C_GOLD,
        }.get(self._state, C_CYAN)


MAIN_STYLE = """
QWidget {
    background-color: rgb(2, 8, 18);
    color: rgb(180, 220, 240);
    font-family: 'Courier New';
}
QTextEdit {
    background-color: rgba(4, 16, 34, 200);
    color: rgb(0, 200, 240);
    border: none;
    font-family: 'Courier New';
    font-size: 11px;
    selection-background-color: rgba(0, 212, 255, 80);
}
QScrollBar:vertical {
    background: rgb(4, 16, 34);
    width: 6px;
}
QScrollBar::handle:vertical {
    background: rgb(0, 100, 140);
    border-radius: 3px;
}
"""


class JarvisGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("J.A.R.V.I.S  //  SYSTEM INTERFACE")
        self.setMinimumSize(820, 600)
        self.resize(960, 680)
        self.setStyleSheet(MAIN_STYLE)
        self._state = "idle"
        self._build_ui()
        self._thread = JarvisThread()
        self._thread.status_signal.connect(self._on_status)
        self._thread.log_signal.connect(self._on_log)
        self._thread.state_signal.connect(self._on_state)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self._make_header()
        root.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(12, 8, 12, 8)
        body.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(10)
        self._arc = ArcReactor()
        left.addWidget(self._arc)
        left.addWidget(self._make_state_panel())
        left.addWidget(self._make_cmd_panel())
        left.setStretch(0, 3)
        left.setStretch(1, 1)
        left.setStretch(2, 1)

        right = QVBoxLayout()
        right.setSpacing(10)
        right.addWidget(self._make_log_panel())
        right.addWidget(self._make_controls())
        right.setStretch(0, 4)
        right.setStretch(1, 1)

        body.addLayout(left, 2)
        body.addLayout(right, 3)
        root.addLayout(body, 1)

        self._status_bar = StatusBar()
        root.addWidget(self._status_bar)

    def _make_header(self):
        w = QWidget()
        w.setFixedHeight(56)
        w.setStyleSheet("background: rgba(4,16,34,220);")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(20, 0, 20, 0)

        mark = QLabel("▸▸")
        mark.setStyleSheet("color: #00d4ff; font-size: 10px; letter-spacing: 4px;")
        lay.addWidget(mark)

        title = QLabel("J·A·R·V·I·S")
        title.setStyleSheet(
            "color: #00d4ff; font-size: 22px; font-weight: bold; letter-spacing: 12px;"
            "font-family: 'Courier New';"
        )
        lay.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)

        sub = QLabel("JUST A RATHER VERY INTELLIGENT SYSTEM   //   v2.0")
        sub.setStyleSheet(
            "color: rgba(0,180,220,140); font-size: 8px; letter-spacing: 3px;"
            "font-family: 'Courier New';"
        )
        lay.addWidget(
            sub, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        w.setObjectName("hdr")
        w.setStyleSheet(
            "#hdr { background: rgba(4,16,34,220);"
            "border-bottom: 1px solid rgba(0,212,255,80); }"
        )
        return w

    def _make_state_panel(self):
        self._state_panel = HUDPanel("SYSTEM STATE")
        lay = QVBoxLayout(self._state_panel)
        lay.setContentsMargins(12, 20, 12, 10)
        self._state_label = QLabel("STANDBY")
        self._state_label.setStyleSheet(
            "color: #00d4ff; font-size: 18px; font-weight: bold; letter-spacing: 6px;"
        )
        self._state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._state_label)
        return self._state_panel

    def _make_cmd_panel(self):
        panel = HUDPanel("LAST COMMAND")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(12, 20, 12, 10)
        self._cmd_label = QLabel("—")
        self._cmd_label.setStyleSheet(
            "color: rgba(0,212,255,160); font-size: 11px; letter-spacing: 2px;"
        )
        self._cmd_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cmd_label.setWordWrap(True)
        lay.addWidget(self._cmd_label)
        return panel

    def _make_log_panel(self):
        panel = HUDPanel("DIAGNOSTIC LOG")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(12, 22, 12, 10)
        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setFont(QFont("Courier New", 10))
        lay.addWidget(self._log)
        return panel

    def _make_controls(self):
        panel = HUDPanel("CONTROL INTERFACE")
        lay = QHBoxLayout(panel)
        lay.setContentsMargins(12, 20, 12, 10)
        lay.setSpacing(12)

        self._start_btn = make_btn("▶  INITIALISE", "cyan")
        self._start_btn.clicked.connect(self._start)

        self._stop_btn = make_btn("■  SHUTDOWN", "red")
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._stop)

        lay.addWidget(self._start_btn)
        lay.addWidget(self._stop_btn)
        return panel

    def _start(self):
        self._thread.start()
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._on_log('[SYS]  Core online. Say "JARVIS" to activate.')

    def _stop(self):
        self._thread.terminate()
        self._on_state("idle")
        self._on_log("[SYS]  Core terminated by user.")
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)

    def _on_state(self, s):
        self._state = s
        self._arc.set_state(s)
        self._status_bar.set_state(s)
        labels = {
            "idle": "STANDBY",
            "listening": "LISTENING",
            "active": "ACTIVATED",
            "processing": "PROCESSING",
        }
        colors = {
            "idle": "#00d4ff",
            "listening": "#00d4ff",
            "active": "#32ff78",
            "processing": "#ffb700",
        }
        self._state_label.setText(labels.get(s, s.upper()))
        self._state_label.setStyleSheet(
            f"color: {colors.get(s,'#00d4ff')}; font-size: 18px;"
            f"font-weight: bold; letter-spacing: 6px;"
        )

    def _on_status(self, text):
        self._status_bar.set_text(
            f"STATUS: {text}  ◆  JARVIS v2.0  ◆  ARC REACTOR STABLE  ◆  {text}"
        )
        if text.startswith("EXEC:"):
            cmd = text[5:].strip()
            self._cmd_label.setText(cmd.upper())

    def _on_log(self, text):
        colors = {
            "[SYS]": "#00d4ff",
            "[MIC]": "#32ff78",
            "[HEAR]": "#ffb700",
            "[CMD]": "#ffffff",
            "[ERR]": "#dd2244",
            "[JARVIS]": "#00d4ff",
        }
        col = "#80b0c0"
        for k, v in colors.items():
            if text.startswith(k):
                col = v
                break
        ts = time.strftime("%H:%M:%S")
        self._log.append(
            f'<span style="color:#334455">{ts}</span> '
            f'<span style="color:{col}">{text}</span>'
        )

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        p.setPen(QPen(QColor(0, 212, 255, 12)))
        spacing = 28
        for x in range(0, w, spacing):
            for y in range(0, h, spacing):
                p.drawPoint(x, y)

        # corner triangle accents
        for ox, oy, flip in [(0, 0, 1), (w, 0, -1)]:
            pen = QPen(QColor(0, 212, 255, 50), 1)
            p.setPen(pen)
            size = 60
            pts = QPolygonF(
                [
                    QPointF(ox, oy),
                    QPointF(ox + flip * size, oy),
                    QPointF(ox, oy + size),
                ]
            )
            p.drawPolygon(pts)

        p.end()
        super().paintEvent(_)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = JarvisGUI()
    win.show()
    sys.exit(app.exec())
