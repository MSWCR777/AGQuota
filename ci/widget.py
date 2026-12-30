import sys
sys.path.insert(0, 'windows')
import island
from PySide6.QtCore import QEvent
class App(island.QApplication):
    def notify(self, obj, e):
        if e.type()==QEvent.ToolTip:
            return True
        return super().notify(obj,e)
app=App(sys.argv)
app.setQuitOnLastWindowClosed(False)
class Fixture(island.Island):
    def refresh(self):
        now=island.time.time()
        self.last_query=island.time.monotonic()
        self.render([("Gemini",{"5h":("78%",now+17880),"7d":("54%",now+489600)},"Gemini Pro, Gemini Flash"),
                     ("Claude & GPT",{"5h":("72%",now+7980),"7d":("85%",now+266400)},"Claude, GPT")],"")
widget=Fixture()
sys.exit(app.exec())
