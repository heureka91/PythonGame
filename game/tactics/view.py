import arcade
from .controller import TacticsDemoScene

class TacticsView(arcade.View):
    """Vékony adapter: a meglévő TacticsDemoScene-et arcade.View-ként futtatjuk.
    Fontos: viewport reset on_show_view-ben, hogy az Explore kamera/zoom ne csússzon át.
    """
    def __init__(self, window: arcade.Window, save_path: str, room_id: str, on_win=None):
        super().__init__(window)
        self.scene = TacticsDemoScene(save_path=save_path, room_id=room_id, on_win=on_win)

    def on_show_view(self):
        # Viewport alaphelyzet (0..W, 0..H)
        try:
            arcade.set_viewport(0, self.window.width, 0, self.window.height)
        except Exception:
            pass
        try:
            # Pyglet moderngl context viewport (ha elérhető)
            self.window.ctx.viewport = 0, 0, self.window.width, self.window.height
        except Exception:
            pass

    def on_draw(self):
        self.clear()
        d = getattr(self.scene, "on_draw", None)
        if callable(d):
            d()

    def on_update(self, dt: float):
        u = getattr(self.scene, "on_update", None)
        if callable(u):
            u(dt)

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
