import island
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QPoint

app = QApplication([])
island.antigravity_visible()
island.antigravity_visible = lambda: False
widget = island.Island()
assert not widget.isVisible()
demo = island.Island(True)
QTest.qWait(200)
assert demo.isVisible() and not demo.expanded
QTest.mouseClick(demo, Qt.LeftButton, pos=QPoint(100, 20))
assert demo.expanded
QTest.mouseClick(demo, Qt.LeftButton, pos=QPoint(245, 75))
assert demo.index == 1
QTest.mouseClick(demo, Qt.LeftButton, pos=QPoint(330, 30))
assert not demo.expanded
demo.close()
