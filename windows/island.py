import os
import shutil
import subprocess
import sys
import time
import psutil
import win32gui
import win32process
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QThread, Signal, QTimer
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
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
            self.result.emit(parse(raw.decode("utf-8")), "")
        except subprocess.TimeoutExpired:
            self.result.emit([], "查询超时")
        except Exception:
            self.result.emit([], "查询失败 · 请检查 agy 登录和输出格式")


class Island(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("""
            QWidget {color:#eff5ff; font:14px 'Microsoft YaHei UI'}
            #body {background:#101219; border-radius:19px}
            QPushButton {background:#202431; border:none; border-radius:13px; padding:6px}
            QPushButton:hover {background:#32394c}
            #summary {color:#74e5ca; font-weight:bold}
        """)
        self.setFixedWidth(340)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        body = QWidget()
        body.setObjectName("body")
        outer.addWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(6, 6, 6, 6)
        self.summary = QPushButton("正在查询额度…")
        self.summary.setObjectName("summary")
        self.summary.clicked.connect(self.toggle)
        self.summary.setToolTip("点击展开 · 右键拖动移动")
        self.summary.setContextMenuPolicy(Qt.PreventContextMenu)
        self.summary.installEventFilter(self)
        layout.addWidget(self.summary)
        self.panel = QWidget()
        layout.addWidget(self.panel)
        details = QVBoxLayout(self.panel)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        details.addWidget(self.info)
        for title, action in [("切换模型组", self.cycle), ("刷新", self.refresh), ("退出", self.close)]:
            button = QPushButton(title)
            button.clicked.connect(action)
            details.addWidget(button)
        self.panel.hide()
        self.groups = []
        self.index = 0
        self.query = Query(self)
        self.query.result.connect(self.render)
        self.timer = QTimer(self)
        self.last_query = -100
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.move(self.screen().availableGeometry().center().x() - 170,
                  self.screen().availableGeometry().top() + 8)
        self.tick()

    def tick(self):
        visible = "--always" in sys.argv or antigravity_visible()
        self.setVisible(visible)
        if visible and time.monotonic() - self.last_query >= 45:
            self.refresh()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.RightButton:
            self.windowHandle().startSystemMove()
            return True
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.windowHandle().startSystemMove()

    def toggle(self):
        self.panel.setVisible(self.panel.isHidden())
        QTimer.singleShot(0, self.adjustSize)

    def cycle(self):
        if self.groups:
            self.index += 1
            self.render(self.groups, "")

    def refresh(self):
        if not self.query.isRunning():
            self.summary.setText("正在查询额度…")
            self.last_query = time.monotonic()
            self.query.start()

    def render(self, groups, error):
        self.groups = groups
        if error:
            self.summary.setText(error)
            self.info.setText("请在终端验证 agy usage --json")
        else:
            self.index %= len(groups)
            name, limits = groups[self.index]
            parts = [name]
            lines = ["剩余额度       重置时间（本地）"]
            for period in ("5h", "7d"):
                value, reset = limits.get(period, ("—", "—"))
                parts.append(f"{period}  {value}")
                lines.append(f"{period}    {value}          {reset}")
            self.summary.setText("    ·    ".join(parts))
            self.info.setText("\n\n".join(lines))
        QTimer.singleShot(0, self.adjustSize)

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
    widget = Island()
    app.setQuitOnLastWindowClosed(False)
    sys.exit(app.exec())
