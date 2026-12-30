"""Exercise the installed demo in CI. Capture only this widget, never the desktop."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest


def capture(widget, app):
    for name, point, expanded, index in [
        ("compact", None, False, 0),
        ("expanded", (120, 20), True, 0),
        ("claude", (245, 75), True, 1),
    ]:
        if point:
            QTest.mouseClick(widget, Qt.LeftButton, pos=QPoint(*point))
        QTest.qWait(350)
        if not widget.isVisible() or widget.expanded != expanded or widget.index != index:
            app.exit(2)
            return
        if not widget.grab().save(f"windows-{name}.png"):
            app.exit(3)
            return
    app.quit()
