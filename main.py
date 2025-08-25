
import arcade
import os
import argparse
from game.config import WIDTH, HEIGHT
from game.tactics.controller import TacticsDemoScene

def main():
    """A játék fő belépési pontja."""
    parser = argparse.ArgumentParser(description="Dungeon RTS - Tactics Demo")
    parser.add_argument(
        "--save",
        default=os.environ.get("SAVE_PATH", "data/runtime/save.json"),
        help="A mentési fájl elérési útja."
    )
    parser.add_argument(
        "--room-id",
        default=os.environ.get("ROOM_ID", "crypt-0"),
        help="Az aktuális szoba azonosítója a mentésben."
    )
    args = parser.parse_args()

    window = arcade.Window(WIDTH, HEIGHT, "Dungeon RTS - Tactics Demo")
    start_view = TacticsDemoScene(save_path=args.save, room_id=args.room_id)
    window.show_view(start_view)
    arcade.run()

if __name__ == "__main__":
    main()
