import os
import shutil
import subprocess
import sys
import time
import psutil
import win32gui
import win32process
from pathlib import Path

from PySide6.QtCore import QRectF, QPoint, QSettings, Qt, QThread, Signal, QTimer
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QLinearGradient, QFont
from quota import parse


def antigravity_visible():
    found = []

    def inspect(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
            return
        if not win32gui.GetWindowText(hwnd):
            return
        try:
            pid = win32process.GetWindowThreadProcessId(hwnd)[1]
            if psutil.Process(pid).name().lower() == "antigravity.exe":
                found.append(hwnd)
        except psutil.Error:
            pass

    win32gui.EnumWindows(inspect, None)
    return bool(found)


class Query(QThread):
    result = Signal(list, str)

    def run(self):
        exe = os.getenv("AGY_PATH") or shutil.which("agy.exe", path=os.getenv("PATH", ""))
        if not exe:
            exe = str(Path.home() / ".local/bin/agy.exe")
        if not Path(exe).is_file():
            self.result.emit([], "未找到 agy.exe · 请设置 AGY_PATH")
            return
        try:
            raw = subprocess.check_output(
                [exe, "usage", "--json"], timeout=45, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.result.emit(parse(raw.decode("utf-8"), detailed=True), "")
        except subprocess.TimeoutExpired:
            self.result.emit([], "查询超时")
        except Exception:
            self.result.emit([], "查询失败 · 请检查 agy 登录和输出格式")


AURORA = ("#4f8cff", "#a16bff", "#ff73b8")
DIM = "#a6a5b6"


def gradient(x, y, width, height, colors):
    g = QLinearGradient(x, y, x + width, y + height)
    for i, color in enumerate(colors):
        g.setColorAt(i / (len(colors) - 1), QColor(color))
    return QBrush(g)


def countdown(reset):
    if not isinstance(reset, (float, int)):
        return "尚未开始计时"
    seconds = max(0, int(reset - time.time()))
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    if hours >= 24:
        return f"{hours // 24}天 {hours % 24}小时后恢复"
    return f"{hours}小时 {minutes}分 {seconds}秒后恢复"


class Island(QWidget):
    def __init__(self, demo=False):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("AGQuota")
        self.demo = demo
        self.settings = QSettings("AGQuota", "Island")
        self.index = 0 if demo else self.settings.value("group", 0, type=int)
        self.groups = []
        self.expanded = False
        self.status = "正在查询额度…"
        self.updated = False
        self.press = None
        self.query = Query(self)
        self.query.result.connect(self.render)
        self.last_query = -100
        self.setFixedSize(264, 42)
        area = self.screen().availableGeometry()
        anchor = QPoint(area.center().x(), area.top() + 8)
        if not demo:
            anchor = self.settings.value("anchor", anchor)
        self.place(anchor)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.tick()

    def place(self, anchor):
        screen = QApplication.screenAt(anchor) or self.screen()
        area = screen.availableGeometry()
        x = max(area.left(), min(anchor.x() - self.width() // 2, area.right() - self.width() + 1))
        y = max(area.top(), min(anchor.y(), area.bottom() - self.height() + 1))
        self.move(x, y)

    def tick(self):
        visible = self.demo or "--always" in sys.argv or antigravity_visible()
        if not visible and self.expanded:
            self.toggle()
        self.setVisible(visible)
        if visible and time.monotonic() - self.last_query >= 45:
            self.refresh()
        if self.expanded:
            self.update()

    def refresh(self):
        if self.demo:
            now = time.time()
            self.render([
                ("Gemini", {"5h": ("78%", now + 17880), "7d": ("54%", now + 489600)}, "Gemini Pro, Gemini Flash"),
                ("Claude & GPT", {"5h": ("72%", now + 7980), "7d": ("85%", now + 266400)}, "Claude, GPT")
            ], "")
        elif not self.query.isRunning():
            self.status = "正在查询额度…"
            self.updated = False
            self.query.start()
        self.last_query = time.monotonic()
        self.update()

    def render(self, groups, error):
        self.groups = groups
        self.index %= max(1, len(groups))
        self.updated = not error and not self.demo
        self.status = error or ("演示数据" if self.demo else time.strftime("已更新 · %H:%M:%S"))
        self.setToolTip(self.status + " · 点击展开或拖动移动")
        self.update()

    def toggle(self):
        anchor = self.pos() + QPoint(self.width() // 2, 0)
        self.expanded = not self.expanded
        self.setFixedSize(360, 404) if self.expanded else self.setFixedSize(264, 42)
        self.place(anchor)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.press = event.globalPosition().toPoint()
            self.origin = self.pos()
            self.dragging = False

    def mouseMoveEvent(self, event):
        if self.press is None or (self.expanded and self.press.y() - self.origin.y() > 54):
            return
        delta = event.globalPosition().toPoint() - self.press
        if self.dragging or delta.manhattanLength() > 3:
            self.dragging = True
            self.move(self.origin + delta)

    def mouseReleaseEvent(self, event):
        if self.press is None or event.button() != Qt.LeftButton:
            return
        self.press = None
        if self.dragging:
            anchor = self.pos() + QPoint(self.width() // 2, 0)
            self.place(anchor)
            if not self.demo:
                self.settings.setValue("anchor", anchor)
            return
        x, y = event.position().x(), event.position().y()
        if not self.expanded or (y < 54 and x >= 315):
            self.toggle()
        elif y < 54 and 278 <= x < 315:
            self.refresh()
        elif 58 <= y <= 91 and 18 <= x < 342 and self.groups:
            self.index = int((x - 18) * len(self.groups) / 324)
            if not self.demo:
                self.settings.setValue("group", self.index)
            self.update()
        elif y >= 365 and x >= 300:
            self.close()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            self.draw(p)
        finally:
            p.end()

    def draw(self, p):
        def brush(value):
            return value if isinstance(value, QBrush) else QBrush(QColor(value))

        def box(x, y, w, h, r, fill, edge=None):
            p.setPen(QPen(brush(edge), 1.) if edge else Qt.NoPen)
            p.setBrush(brush(fill))
            p.drawRoundedRect(QRectF(x, y, w, h), r, r)

        def label(x, y, w, h, text, size, color="white", bold=False, align=Qt.AlignLeft):
            font = QFont("Segoe UI" if text.isascii() else "Microsoft YaHei UI")
            font.setPixelSize(size)
            font.setWeight(QFont.Bold if bold else QFont.Medium)
            p.setFont(font)
            p.setPen(QPen(brush(color), 1.))
            p.drawText(QRectF(x, y, w, h), Qt.AlignVCenter | align,
                       p.fontMetrics().elidedText(text, Qt.ElideRight, int(w)))

        def bar(x, y, width, h, value):
            box(x, y, width, h, h/2, "#16ffffff")
            if value:
                length = max(h, value * width / 100)
                colors = AURORA if value > 30 else (("#ff9e40", "#ffcc59") if value > 10 else ("#f24059", "#ff8073"))
                if h > 4:
                    for pad in (2, 4, 6):
                        box(x-pad, y-pad, length+2*pad, h+2*pad, h/2+pad, "#088075ff")
                box(x, y, length, h, h/2, gradient(x, y, length, 0, colors))

        w, h = self.width(), self.height()
        edge = gradient(0, 0, w, h, ("#437bdd", "#64449d", "#ac507f"))
        bg = gradient(0, 0, 210, h, ("#20365e", "#101023", "#151126", "#342036"))
        box(.5, .5, w-1, h-1, 22 if self.expanded else 14, bg if self.expanded else "#0d0f1f", edge)
        x, y = (18, 13) if self.expanded else (14, 6)
        label(x, y, 21, 30, "A", 22 if self.expanded else 17, gradient(x, y+5, 12, 21, AURORA), True)
        _, limits, models = self.groups[self.index] if self.groups else ("", {}, "")
        if not self.expanded:
            if not self.groups:
                label(37, 0, 213, 42, self.status, 12)
                return
            box(144, 12, 1, 18, 0, "#23ffffff")
        else:
            label(43, 15, 230, 20, "Antigravity Quota", 15, bold=True)
            label(43, 35, 232, 15, "每 45 秒自动刷新 · 拖动标题栏移动", 10, DIM)
            for x in (284, 316):
                box(x, 19, 26, 27, 9, "#15ffffff")
            p.setPen(QPen(QColor("#deddea"), 1.6, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(291, 27, 12, 12), 10*16, -275*16)
            for a, b, c, d in [(295,24,298,27),(298,27,295,30),(324,35,329,30),(329,30,334,35)]:
                p.drawLine(a,b,c,d)
            box(18, 58, 324, 32, 10, "#10ffffff")
            for i, (name, _, _) in enumerate(self.groups):
                width = 324 / len(self.groups)
                x = 18 + width*i
                if i == self.index:
                    box(x+3, 61, width-6, 26, 8, gradient(x, 0, width, 0, AURORA[:2]))
                label(x+4, 58, width-8, 32, name, 11, "white" if i == self.index else DIM, True, Qt.AlignCenter)
            label(18, 338, 19, 22, "▣", 13, AURORA[1])
            label(36, 338, 305, 22, models or "—", 10, DIM)
            box(18, 376, 7, 7, 3.5, "#42dbab" if self.updated else "#ff9e40")
            label(31, 368, 265, 22, self.status, 10, DIM)
            label(305, 368, 37, 22, "退出", 11, DIM, False, Qt.AlignRight)
        for i, period in enumerate(("5h", "7d")):
            pct, reset = limits.get(period, ("—", None))
            value = int(pct[:-1]) if pct.endswith("%") else 0
            if not self.expanded:
                x = 43 + 114*i
                label(x, 5, 24, 19, period.upper(), 10, DIM, True)
                label(x+25, 4, 67, 20, pct, 14, "white", True, Qt.AlignRight)
                bar(x, 27, 92, 4, value)
                continue
            y = 104 + 114*i
            box(18, y, 324, 104, 15, "#0effffff", "#12ffffff")
            label(32, y+10, 130, 21, ("5 小时", "7 天")[i], 13, bold=True)
            label(32, y+31, 170, 17, countdown(reset) if reset else "—", 10, DIM)
            label(197, y+9, 103, 43, pct, 31, "white", True, Qt.AlignRight)
            label(304, y+29, 26, 18, "剩余", 10, DIM)
            bar(32, y+57, 296, 8, value)
            label(32, y+73, 128, 20, f"已用 {100-value}%" if pct != "—" else "—", 10, DIM)
            label(210, y+73, 118, 20, "总量 100%", 10, DIM, False, Qt.AlignRight)

    def closeEvent(self, event):
        self.timer.stop()
        self.hide()
        if self.query.isRunning():
            event.ignore()
            QTimer.singleShot(200, self.close)
        else:
            event.accept()
            QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    widget = Island("--demo" in sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if widget.demo and "--capture-demo" in sys.argv:
        from capture import capture
        QTimer.singleShot(350, lambda: capture(widget, app))
    sys.exit(app.exec())
