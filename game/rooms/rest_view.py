import arcade

class RestView(arcade.View):
    """Egyszerű pihenő képernyő."""
    def __init__(self, window: arcade.Window, on_done):
        super().__init__(window)
        self.on_done = on_done
        self.info = arcade.Text("Pihenés... [Enter] folytatás", self.window.width//2, self.window.height//2,
                                arcade.color.WHITE, 22, anchor_x="center")

    def on_draw(self):
        self.clear()
        arcade.draw_lrbt_rectangle_filled(0, self.window.width, 0, self.window.height, (0, 0, 0, 180))
        self.info.draw()

    def on_key_press(self, symbol, modifiers):
        if symbol in (arcade.key.ENTER, arcade.key.SPACE, arcade.key.ESCAPE):
            self.on_done()
            self.window.show_view(self.window._explore_view_ref)
