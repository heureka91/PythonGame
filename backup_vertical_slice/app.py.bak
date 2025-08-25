import arcade, argparse, os
from .config import WIDTH, HEIGHT
from .tactics.controller import TacticsDemoScene

class App(arcade.Window):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, "Dungeon RTS–RPG — Tactics Demo")
        self.scene = None
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)

    # Delegáljuk az eseményeket, de csak ha már van scene
    def on_draw(self):
        self.clear()
        if self.scene:
            self.scene.on_draw()

    def on_update(self, dt):
        if self.scene:
            self.scene.on_update(dt)

    def on_mouse_motion(self, x, y, dx, dy):
        if self.scene:
            self.scene.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.scene:
            self.scene.on_mouse_press(x, y, button, modifiers)

    def on_key_press(self, symbol, modifiers):
        if self.scene:
            self.scene.on_key_press(symbol, modifiers)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", default=os.environ.get("SAVE_PATH", "data/runtime/save.json"))
    parser.add_argument("--room-id", default=os.environ.get("ROOM_ID", "crypt-0"))
    args = parser.parse_args()

    # 1) Ablak létrehozása
    app = App()
    # 2) Scene csak ezután, így az Arcade Text már biztonságosan létrejön
    app.scene = TacticsDemoScene(save_path=args.save, room_id=args.room_id)

    arcade.run()

if __name__ == "__main__":
    main()
