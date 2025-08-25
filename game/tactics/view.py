import arcade
from .controller import TacticsDemoScene

class TacticsView(arcade.View):
    """Vékony adapter, hogy a TacticsDemoScene arcade.View-ként jelenjen meg."""
    def __init__(self, window: arcade.Window, save_path: str, room_id: str, on_win=None):
        super().__init__(window)
        # A meglévő kontrollert változatlanul használjuk:
        self.scene = TacticsDemoScene(save_path=save_path, room_id=room_id, on_win=on_win)

    # Delegáljuk az Arcade callbackeket, ha a controllerben megvannak:
    def on_draw(self):
        # View oldalról törlünk, a controller rajzol
        self.clear()
        draw = getattr(self.scene, "on_draw", None)
        if callable(draw):
            draw()

    def on_update(self, delta_time: float):
        upd = getattr(self.scene, "on_update", None)
        if callable(upd):
            upd(delta_time)

    def on_key_press(self, symbol: int, modifiers: int):
        f = getattr(self.scene, "on_key_press", None)
        if callable(f):
            f(symbol, modifiers)

    def on_key_release(self, symbol: int, modifiers: int):
        f = getattr(self.scene, "on_key_release", None)
        if callable(f):
            f(symbol, modifiers)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        f = getattr(self.scene, "on_mouse_press", None)
        if callable(f):
            f(x, y, button, modifiers)

    def on_mouse_release(self, x: int, y: int, button: int, modifiers: int):
        f = getattr(self.scene, "on_mouse_release", None)
        if callable(f):
            f(x, y, button, modifiers)

    def on_mouse_motion(self, x: int, y: int, dx: int, dy: int):
        f = getattr(self.scene, "on_mouse_motion", None)
        if callable(f):
            f(x, y, dx, dy)
