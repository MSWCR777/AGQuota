import sys
sys.path.insert(0, 'windows')
import island
app=island.QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
class Fixture(island.Island):
    def setToolTip(self, text):
        pass
    def refresh(self):
        now=island.time.time()
        self.last_query=island.time.monotonic()
        self.render([("Gemini",{"5h":("78%",now+17880),"7d":("54%",now+489600)},"Gemini Pro, Gemini Flash"),
                     ("Claude & GPT",{"5h":("72%",now+7980),"7d":("85%",now+266400)},"Claude, GPT")],"")
widget=Fixture()
sys.exit(app.exec())
