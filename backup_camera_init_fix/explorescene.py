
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
        self.camera = arcade.camera.Camera2D(self.window.width, self.window.height)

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

