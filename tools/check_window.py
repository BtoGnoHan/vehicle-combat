"""Phase 0 window check: opens a Panda3D window with a spinning orange card."""

import sys

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import CardMaker, PandaSystem, PythonTask, load_prc_file_data

load_prc_file_data("", "window-title Vehicle Combat - Setup Check")
load_prc_file_data("", "win-size 1280 720")
load_prc_file_data("", "show-frame-rate-meter true")


class SetupCheckApp(ShowBase):
    def __init__(self) -> None:
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0.10, 0.10, 0.15, 1.0)

        maker = CardMaker("test_card")
        maker.set_frame(-1.0, 1.0, -1.0, 1.0)
        self.card = self.render.attach_new_node(maker.generate())
        self.card.set_pos(0.0, 6.0, 0.0)
        self.card.set_two_sided(True)
        self.card.set_color(1.0, 0.55, 0.10, 1.0)

        message = f"Panda3D {PandaSystem.get_version_string()} - setup OK. Press Esc to quit."
        OnscreenText(text=message, pos=(0.0, 0.85), scale=0.06, fg=(1.0, 1.0, 1.0, 1.0))

        self.accept("escape", sys.exit)
        self.taskMgr.add(self._spin_card, "spin_card")

    def _spin_card(self, task: PythonTask) -> int:
        self.card.set_h(task.time * 60.0)
        return Task.cont


def main() -> None:
    app = SetupCheckApp()
    app.run()


if __name__ == "__main__":
    main()
