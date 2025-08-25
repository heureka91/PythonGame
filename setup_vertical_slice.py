
import sys
import os
import shutil
import re
from pathlib import Path

# --- Konfiguráció ---
ROOT = Path.cwd()
GAME_DIR = ROOT / "game"
EXPLORE_DIR = GAME_DIR / "explore"
TACTICS_DIR = GAME_DIR / "tactics"
BACKUP_DIR = ROOT / "backup_vertical_slice"

# --- Új fájlok tartalma ---

MAPGEN_PY_CONTENT = r"""
import random
from dataclasses import dataclass

@dataclass
class Room:
    x: int
    y: int
    w: int
    h: int

    @property
    def center(self):
        return self.x + self.w // 2, self.y + self.h // 2

    def intersects(self, other: 'Room') -> bool:
        return (self.x < other.x + other.w and self.x + self.w > other.x and
                self.y < other.y + other.h and self.y + self.h > other.y)

def generate_dungeon(map_w, map_h, max_rooms, min_room_size, max_room_size):
    
    rooms = []
    corridors = []

    for _ in range(max_rooms * 5): # Többször próbálkozunk, hogy meglegyen a szobaszám
        if len(rooms) >= max_rooms:
            break
        w = random.randint(min_room_size, max_room_size)
        h = random.randint(min_room_size, max_room_size)
        x = random.randint(1, map_w - w - 1)
        y = random.randint(1, map_h - h - 1)
        
        new_room = Room(x, y, w, h)
        if not any(new_room.intersects(other) for other in rooms):
            rooms.append(new_room)

    # Szobák összekötése
    rooms.sort(key=lambda r: r.x)
    for i in range(1, len(rooms)):
        prev_x, prev_y = rooms[i-1].center
        curr_x, curr_y = rooms[i].center

        # L-alakú folyosó
        if random.random() > 0.5:
            corridors.append(Room(min(prev_x, curr_x), prev_y, abs(prev_x - curr_x) + 1, 1))
            corridors.append(Room(curr_x, min(prev_y, curr_y), 1, abs(prev_y - curr_y) + 1))
        else:
            corridors.append(Room(prev_x, min(prev_y, curr_y), 1, abs(prev_y - curr_y) + 1))
            corridors.append(Room(min(prev_x, curr_x), curr_y, abs(prev_x - curr_x) + 1, 1))
            
    return rooms, corridors
"""

EXPLORESCENE_PY_CONTENT = r"""
import arcade
from .mapgen import generate_dungeon

TILE_SIZE = 16
PLAYER_SPEED = 200

class ExploreScene(arcade.View):
    def __init__(self, window):
        super().__init__(window)
        self.rooms, self.corridors = generate_dungeon(100, 60, 15, 6, 12)

        # Egyszerű játékos és ellenség objektumok
        self.player = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.BLUE)
        self.player.center_x, self.player.center_y = self.rooms[0].center[0] * TILE_SIZE, self.rooms[0].center[1] * TILE_SIZE
        self.player.target_x, self.player.target_y = self.player.center_x, self.player.center_y

        self.enemy = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.RED)
        self.enemy.center_x, self.enemy.center_y = self.rooms[-1].center[0] * TILE_SIZE, self.rooms[-1].center[1] * TILE_SIZE
        self.enemy_list = arcade.SpriteList()
        self.enemy_list.append(self.enemy)

        # Kamera
        self.camera = arcade.Camera(self.window.width, self.window.height)

    def on_draw(self):
        self.clear()
        self.camera.use()
        
        for room in self.rooms + self.corridors:
            arcade.draw_lrtb_rectangle_filled(
                room.x * TILE_SIZE, (room.x + room.w) * TILE_SIZE,
                (room.y + room.h) * TILE_SIZE, room.y * TILE_SIZE,
                arcade.color.DARK_GRAY
            )
        
        self.player.draw()
        self.enemy_list.draw()

    def on_update(self, delta_time: float):
        # Mozgás
        dx = self.player.target_x - self.player.center_x
        dy = self.player.target_y - self.player.center_y
        dist = (dx**2 + dy**2)**0.5
        if dist > 5:
            self.player.change_x = (dx / dist) * PLAYER_SPEED * delta_time
            self.player.change_y = (dy / dist) * PLAYER_SPEED * delta_time
        else:
            self.player.change_x = 0
            self.player.change_y = 0
        self.player.center_x += self.player.change_x
        self.player.center_y += self.player.change_y

        # Ütközés
        if arcade.check_for_collision_with_list(self.player, self.enemy_list):
            print("ÜTKÖZÉS! Váltás taktikai módba...")
            collided_enemy = self.enemy_list[0] # Egyszerűsítés: csak 1 van
            self.window.show_tactics_view(on_win_callback=lambda: self.on_battle_won(collided_enemy))

        # Kamera követi a játékost
        self.camera.move_to((self.player.center_x - self.window.width / 2,
                             self.player.center_y - self.window.height / 2), 0.1)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if button == arcade.MOUSE_BUTTON_RIGHT:
            # A kamera pozíciójával korrigáljuk a kattintást
            self.player.target_x = x + self.camera.position[0]
            self.player.target_y = y + self.camera.position[1]
    
    def on_battle_won(self, defeated_enemy: arcade.Sprite):
        print("GYŐZELEM! Ellenség eltávolítva.")
        defeated_enemy.remove_from_sprite_lists()

"""

NEW_APP_PY_CONTENT = r"""
import arcade
import os
from game.config import WIDTH, HEIGHT
from game.tactics.controller import TacticsDemoScene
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
        
        self.tactics_view = TacticsDemoScene(
            save_path=save_path, 
            room_id="dungeon-room-1", 
            on_win=on_win_callback
        )
        self.show_view(self.tactics_view)

def main():
    window = GameApp()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()
"""

def main():
    print(">>> Játék vázának (Vertical Slice) felépítése...")
    BACKUP_DIR.mkdir(exist_ok=True)
    EXPLORE_DIR.mkdir(exist_ok=True)

    # --- Fájlok mentése és létrehozása/felülírása ---
    
    # 1. Új fájlok létrehozása
    (EXPLORE_DIR / "mapgen.py").write_text(MAPGEN_PY_CONTENT, encoding="utf-8")
    print("[OK] Létrehozva: game/explore/mapgen.py")
    (EXPLORE_DIR / "explorescene.py").write_text(EXPLORESCENE_PY_CONTENT, encoding="utf-8")
    print("[OK] Létrehozva: game/explore/explorescene.py")
    (EXPLORE_DIR / "__init__.py").touch()
    
    # 2. app.py cseréje
    app_path = GAME_DIR / "app.py"
    if app_path.exists():
        shutil.copy2(app_path, BACKUP_DIR / "app.py.bak")
    app_path.write_text(NEW_APP_PY_CONTENT, encoding="utf-8")
    print("[OK] Felülírva: game/app.py (mostantól ez a fő belépési pont)")
    
    # 3. controller.py módosítása
    controller_path = TACTICS_DIR / "controller.py"
    if controller_path.exists():
        shutil.copy2(controller_path, BACKUP_DIR / "controller.py.bak")
        text = controller_path.read_text(encoding="utf-8")
        
        # __init__ kiegészítése az on_win callbackkel
        text = re.sub(
            r"def __init__\(self, save_path: str, room_id: str\):",
            r"def __init__(self, save_path: str, room_id: str, on_win=None):",
            text, count=1
        )
        text = re.sub(
            r"(self\.state = None)",
            r"\1\n        self.on_win = on_win",
            text, count=1
        )
        
        # Győzelmi feltétel kiegészítése a callback hívásával
        text = re.sub(
            r'(self\._info_text = "GYŐZELEM! \(R újraindít\)")',
            r'\1\n            if self.on_win:\n                self.on_win()',
            text, count=1
        )
        
        controller_path.write_text(text, encoding="utf-8")
        print("[OK] Módosítva: game/tactics/controller.py (győzelmi callback hozzáadva)")
    else:
        print(f"[HIBA] Nem található: {controller_path}", file=sys.stderr)

    print("\n>>> A játék vázának felépítése kész!")
    print(">>> Indítsd a játékot a `python -m game.app` paranccsal.")
    print(">>> Irányítás: Jobb egérgombbal mozogj a kék négyzettel. Menj a pirosra a harc indításához.")

if __name__ == "__main__":
    main()

