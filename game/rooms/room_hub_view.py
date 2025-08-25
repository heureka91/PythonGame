import arcade
from typing import Callable, List, Tuple

class RoomHubView(arcade.View):
    """
    Egyszerű szoba-hub menü:
      - háttér elsötétítés LRBT-vel (RGBA)
      - kattintható opciók
      - ASCII 1..9 és NUMPAD 1..9
      - on_pick() azonnal fut; ha nem vált nézetet, vissza Explore-be
    """
    def __init__(self, window: arcade.Window, title: str, options: List[str], on_pick: Callable[[str], None]):
        super().__init__(window)
        self.title = title
        self.options = options
        self.on_pick = on_pick
        self._opt_boxes: List[Tuple[Tuple[int,int], Tuple[int,int], int]] = []
        self._build_ui()

    def _build_ui(self):
        self._texts = []
        cx = self.window.width // 2
        y = self.window.height - 120
        self.title_text = arcade.Text(self.title, cx, y, (255,255,255), 24, anchor_x="center")
        y -= 60
        self._opt_boxes.clear()
        for i, opt in enumerate(self.options, start=1):
            label = f"[{i}] {opt}"
            t = arcade.Text(label, cx, y, (200,200,200), 18, anchor_x="center")
            self._texts.append(t)
            # kattintási doboz (szöveg körül), 360x36
            w, h = 360, 36
            self._opt_boxes.append(((cx - w//2, y-18), (w, h), i-1))
            y -= 40

    def on_draw(self):
        self.clear()
        # teljes képernyős háttér (LRBT + RGBA)
        arcade.draw_lrbt_rectangle_filled(0, self.window.width, 0, self.window.height, (0,0,0,180))
        self.title_text.draw()
        for t in self._texts:
            t.draw()

    def _choose(self, idx: int):
        if 0 <= idx < len(self.options):
            choice = self.options[idx]
            # callback futtatás
            try:
                self.on_pick(choice)
            except Exception as e:
                print("RoomHubView on_pick error:", e)
            # ha még mindig ez a nézet az aktív, vissza Explore-be
            cur = getattr(self.window, "_current_view", None)
            if cur is None or cur is self:
                self.window.show_view(self.window._explore_view_ref)

    def on_key_press(self, symbol, modifiers):
        # felső számsor ASCII 1..9
        idx = None
        try:
            if 49 <= symbol <= 57:  # '1'..'9'
                idx = symbol - 49
        except Exception:
            pass
        # NUMPAD 1..9 (ha vannak konstansok)
        if idx is None:
            try:
                num_map = {}
                for i in range(1, 10):
                    name = f"NUM_{i}"
                    if hasattr(arcade.key, name):
                        num_map[getattr(arcade.key, name)] = i - 1
                if symbol in num_map:
                    idx = num_map[symbol]
            except Exception:
                pass
        if idx is not None:
            self._choose(idx)
            return
        # ESC/Q vissza
        if hasattr(arcade.key, "ESCAPE") and symbol == arcade.key.ESCAPE:
            self.window.show_view(self.window._explore_view_ref)
        elif hasattr(arcade.key, "Q") and symbol == arcade.key.Q:
            self.window.show_view(self.window._explore_view_ref)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        for (bl, size, idx) in self._opt_boxes:
            (bx, by) = bl; (w, h) = size
            if bx <= x <= bx + w and by <= y <= by + h:
                self._choose(idx)
                return
