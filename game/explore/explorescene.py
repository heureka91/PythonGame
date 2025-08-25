import arcade
from .mapgen import generate_dungeon

TILE_SIZE = 16
PLAYER_SPEED = 200

CAMERA_ZOOM = 1.4
CAMERA_LERP = 0.12

class ExploreScene(arcade.View):
    def __init__(self, window):
        super().__init__(window)
        # BOTTOM->TOP lánc dungeon
        self.rooms, self.corridors = generate_dungeon(100, 60, 15, 6, 12)
        self.rooms = sorted(self.rooms, key=lambda r: r.center[1])

        # Játékos (fehér négyzet) – induljon legalul
        self.player = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.WHITE)
        cx, cy = self.rooms[0].center
        self.player.center_x = cx * TILE_SIZE
        self.player.center_y = cy * TILE_SIZE
        self.player.target_x = self.player.center_x
        self.player.target_y = self.player.center_y

        # Ellenfél – legfelül
        self.enemy = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.RED)
        ex, ey = self.rooms[-1].center
        self.enemy.center_x = ex * TILE_SIZE
        self.enemy.center_y = ey * TILE_SIZE
        self.enemy_list = arcade.SpriteList()
        self.enemy_list.append(self.enemy)

        # Arcade 3.x: sprite rajzolás SpriteListen
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)

        # WALKABLE rács CSAK a folyosókra
        self.walkable = set()
        for c in self.corridors:
            for tx in range(c.x, c.x + c.w):
                for ty in range(c.y, c.y + c.h):
                    self.walkable.add((tx, ty))

        # Világ-határok a kamerához (szobák + folyosók együtt, hogy kilátsszon minden)
        all_tiles = list(self.rooms) + list(self.corridors)
        min_tx = min(r.x for r in all_tiles); min_ty = min(r.y for r in all_tiles)
        max_tx = max(r.x + r.w for r in all_tiles); max_ty = max(r.y + r.h for r in all_tiles)
        self.world_min_x = min_tx * TILE_SIZE; self.world_min_y = min_ty * TILE_SIZE
        self.world_max_x = max_tx * TILE_SIZE; self.world_max_y = max_ty * TILE_SIZE

        # Kamera: középpont + zoom
        self.camera = arcade.camera.Camera2D()
        self.camera.zoom = CAMERA_ZOOM
        self.camera.position = (self.player.center_x, self.player.center_y)

    # --- segéd: járhatóság ellenőrzés ---
    def _cell_of(self, xpix: float, ypix: float):
        return int(xpix // TILE_SIZE), int(ypix // TILE_SIZE)

    def _is_walkable(self, xpix: float, ypix: float) -> bool:
        tx, ty = self._cell_of(xpix, ypix)
        return (tx, ty) in self.walkable

    def on_draw(self):
        self.clear()
        self.camera.use()

        # Szobák: sötétebb (NEM járható)
        for r in self.rooms:
            left = r.x * TILE_SIZE; right = (r.x + r.w) * TILE_SIZE
            bottom = r.y * TILE_SIZE; top = (r.y + r.h) * TILE_SIZE
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, arcade.color.DARK_SLATE_GRAY)

        # Folyosók: világos szürke (CSAK EZ járható)
        for c in self.corridors:
            left = c.x * TILE_SIZE; right = (c.x + c.w) * TILE_SIZE
            bottom = c.y * TILE_SIZE; top = (c.y + c.h) * TILE_SIZE
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, arcade.color.LIGHT_GRAY)

        self.player_list.draw()
        self.enemy_list.draw()

    def on_update(self, dt: float):
        # Mozgási vektor a cél felé
        dx = self.player.target_x - self.player.center_x
        dy = self.player.target_y - self.player.center_y
        dist = (dx*dx + dy*dy) ** 0.5
        if dist > 1.0:
            vx = (dx / dist) * PLAYER_SPEED * dt
            vy = (dy / dist) * PLAYER_SPEED * dt
        else:
            vx = vy = 0.0

        # Axis-szeparált haladás: csak akkor lépünk, ha a célcsempe járható
        new_x = self.player.center_x + vx
        new_y = self.player.center_y + vy

        # Először X tengely
        if self._is_walkable(new_x, self.player.center_y):
            self.player.center_x = new_x
        else:
            # ha X nem oké, próbáljuk Y-t külön
            vx = 0.0

        # Aztán Y tengely
        if self._is_walkable(self.player.center_x, new_y):
            self.player.center_y = new_y
        else:
            vy = 0.0

        # Ütközés → ideiglenesen csak "győzelem" és ellenség törlés (amíg a taktika View nincs kész)
        if arcade.check_for_collision_with_list(self.player, self.enemy_list):
            print("ÜTKÖZÉS! (Ideiglenes) Győzelem, ellenség eltávolítva.")
            self.on_battle_won(self.enemy_list[0])

        # Kamera követés + clamp (zoom figyelembevétele)
        tx = self.player.center_x; ty = self.player.center_y
        half_w = (self.window.width  / 2) / self.camera.zoom
        half_h = (self.window.height / 2) / self.camera.zoom

        min_cx = self.world_min_x + half_w; max_cx = self.world_max_x - half_w
        min_cy = self.world_min_y + half_h; max_cy = self.world_max_y - half_h

        cx_target = tx if min_cx <= max_cx else (self.world_min_x + self.world_max_x) / 2
        cy_target = ty if min_cy <= max_cy else (self.world_min_y + self.world_max_y) / 2
        cx_target = max(min_cx, min(cx_target, max_cx))
        cy_target = max(min_cy, min(cy_target, max_cy))

        cx, cy = self.camera.position
        self.camera.position = (
            cx + (cx_target - cx) * CAMERA_LERP,
            cy + (cy_target - cy) * CAMERA_LERP
        )

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if button == arcade.MOUSE_BUTTON_RIGHT:
            # képernyő -> világ koordináta (Camera2D közép + zoom)
            offset_x = self.camera.position[0] - (self.window.width  / 2) / self.camera.zoom
            offset_y = self.camera.position[1] - (self.window.height / 2) / self.camera.zoom
            tx = offset_x + x / self.camera.zoom
            ty = offset_y + y / self.camera.zoom
            # Csak folyosóra engedjük célba állítani
            if self._is_walkable(tx, ty):
                self.player.target_x = tx
                self.player.target_y = ty
            else:
                # opcionális: ne állítsuk át a targetet, ha nem járható
                pass

    def on_battle_won(self, defeated_enemy: arcade.Sprite):
        defeated_enemy.remove_from_sprite_lists()
        print("GYŐZELEM! Ellenség eltávolítva.")
