
import arcade
import os
from game.config import WIDTH, HEIGHT
from game.tactics.view import TacticsView
from game.explore.explorescene import ExploreScene

class GameApp(arcade.Window):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, "RTS-RPG Dungeon Hybrid")
        self.explore_view = None
        self.tactics_view = None

    def setup(self):
        # A jeleneteket itt hozzuk létre, miután az ablak kontextus már létezik
        self.explore_view = ExploreScene(self)
        # A taktikai nézetet majd csak akkor hozzuk létre, amikor kell
        self.show_view(self.explore_view)

    def show_tactics_view(self, on_win_callback):
        
        # A `room_id` és `save_path` most csak placeholder
        save_path = "data/runtime/save.json"
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        self.tactics_view = TacticsView(self, save_path=save_path, room_id="dungeon-room-1", on_win=on_win_callback)
        self.show_view(self.tactics_view)

def main():
    window = GameApp()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()
