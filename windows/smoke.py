import island
from PySide6.QtWidgets import QApplication

app = QApplication([])
island.antigravity_visible()
island.antigravity_visible = lambda: False
widget = island.Island()
assert not widget.isVisible()
widget.show()
widget.render([("Gemini", {"5h": ("52%", "—")}), ("Claude", {})], "")
assert "52%" in widget.summary.text()
widget.summary.click()
app.processEvents()
assert widget.panel.isVisible()
widget.cycle()
assert "Claude" in widget.summary.text()
widget.tick()
assert not widget.isVisible()
widget.close()
