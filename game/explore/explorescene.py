import arcade
from collections import deque
from typing import Dict, Tuple, Set, List
from .mapgen import generate_dungeon, Room
from game.rooms.room_hub_view import RoomHubView
from game.rooms.rest_view import RestView
from game.tactics.view import TacticsView
import os

TILE_SIZE = 16
PLAYER_SPEED = 200

CAMERA_ZOOM = 1.3
CAMERA_LERP = 0.12

class ExploreScene(arcade.View):
    def __init__(self, window):
        super().__init__(window)
        # Generálás (csempe-alapú utak)
        self.rooms, self.road_tiles, self.events = generate_dungeon(100, 60, 15, 6, 12)
        self.rooms = sorted(self.rooms, key=lambda r: r.center[1])

        # Induló "megépített" út: kezdő szoba középcsempe
        self.built_tiles: Set[Tuple[int,int]] = set()
        start_center = self.rooms[0].center
        self.built_tiles.add(start_center)

        # Gyors csemperajz: két SpriteList (unbuilt/built) + tile→sprite map
        self.road_unbuilt = arcade.SpriteList(use_spatial_hash=False)
        self.road_built   = arcade.SpriteList(use_spatial_hash=False)
        self.tile_to_sprite_unbuilt: Dict[Tuple[int,int], arcade.Sprite] = {}
        self.tile_to_sprite_built:   Dict[Tuple[int,int], arcade.Sprite] = {}

        for (tx, ty) in self.road_tiles:
            cx = tx * TILE_SIZE + TILE_SIZE / 2
            cy = ty * TILE_SIZE + TILE_SIZE / 2
            if (tx, ty) in self.built_tiles:
                spr = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.LIGHT_GRAY)
                spr.center_x, spr.center_y = cx, cy
                self.road_built.append(spr)
                self.tile_to_sprite_built[(tx,ty)] = spr
            else:
                spr = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.SLATE_GRAY)
                spr.center_x, spr.center_y = cx, cy
                self.road_unbuilt.append(spr)
                self.tile_to_sprite_unbuilt[(tx,ty)] = spr

        # Játékos
        self.player = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.WHITE)
        self.player.center_x = start_center[0] * TILE_SIZE + TILE_SIZE/2
        self.player.center_y = start_center[1] * TILE_SIZE + TILE_SIZE/2
        self.player_list = arcade.SpriteList(); self.player_list.append(self.player)

        # Kamera
        self.camera = arcade.camera.Camera2D()
        self.camera.zoom = CAMERA_ZOOM
        self.camera.position = (self.player.center_x, self.player.center_y)

        # Világ bbox
        all_tx = [t[0] for t in self.road_tiles] + [x for r in self.rooms for x in (r.x, r.x+r.w)]
        all_ty = [t[1] for t in self.road_tiles] + [y for r in self.rooms for y in (r.y, r.y+r.h)]
        self.world_min_x = min(all_tx) * TILE_SIZE
        self.world_max_x = max(all_tx) * TILE_SIZE
        self.world_min_y = min(all_ty) * TILE_SIZE
        self.world_max_y = max(all_ty) * TILE_SIZE

        # Szoba center → index
        self.center_to_index: Dict[Tuple[int,int], int] = {r.center: i for i, r in enumerate(self.rooms)}
        self.room_outposts: Set[int] = set()
        self.cleared_tiles: Set[Tuple[int,int]] = set()

        self.path: List[Tuple[int,int]] = []

        # Visszatérési referencia a huboknak
        self.window._explore_view_ref = self

    # ——— Belépéskor viewport reset, hogy semmi ne csússzon ———
    def on_show_view(self):
        try:
            arcade.set_viewport(0, self.window.width, 0, self.window.height)
        except Exception:
            pass
        try:
            self.window.ctx.viewport = 0, 0, self.window.width, self.window.height
        except Exception:
            pass

    # ——— Segédek ———
    def _neighbors(self, t: Tuple[int,int]):
        x, y = t
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nt = (x+dx, y+dy)
            if nt in self.road_tiles:
                yield nt

    def _bfs(self, start: Tuple[int,int], goal: Tuple[int,int]) -> List[Tuple[int,int]]:
        if start == goal:
            return [start]
        from collections import deque
        q = deque([start]); prev = {start: None}
        while q:
            u = q.popleft()
            for v in self._neighbors(u):
                if v not in prev:
                    prev[v] = u; q.append(v)
                    if v == goal:
                        path = [v]; cur = u
                        while cur is not None:
                            path.append(cur); cur = prev[cur]
                        path.reverse()
                        return path
        return []

    def _build_tile(self, tx:int, ty:int):
        """Az adott road csempét 'megépíti': sprite átmozgatása unbuilt→built."""
        if (tx,ty) in self.built_tiles:
            return
        spr = self.tile_to_sprite_unbuilt.pop((tx,ty), None)
        if spr is not None:
            try:
                spr.remove_from_sprite_lists()
            except Exception:
                pass
            cx = tx * TILE_SIZE + TILE_SIZE/2
            cy = ty * TILE_SIZE + TILE_SIZE/2
            new_spr = arcade.SpriteSolidColor(TILE_SIZE, TILE_SIZE, arcade.color.LIGHT_GRAY)
            new_spr.center_x, new_spr.center_y = cx, cy
            self.road_built.append(new_spr)
            self.tile_to_sprite_built[(tx,ty)] = new_spr
        self.built_tiles.add((tx,ty))

    def _screen_to_world(self, x: float, y: float):
        """Stabil Camera2D középpont-alapú képlet: (x,y) képernyő → világ."""
        cam_cx, cam_cy = self.camera.position
        wx = (x - self.window.width  / 2) / self.camera.zoom + cam_cx
        wy = (y - self.window.height / 2) / self.camera.zoom + cam_cy
        return wx, wy

    # ——— Rajz ———
    def on_draw(self):
        self.clear()
        self.camera.use()

        # Szobatestek (nem járhatóak)
        for i, r in enumerate(self.rooms):
            left   = r.x * TILE_SIZE
            right  = (r.x + r.w) * TILE_SIZE
            bottom = r.y * TILE_SIZE
            top    = (r.y + r.h) * TILE_SIZE
            col = arcade.color.DARK_SLATE_GRAY
            if i in self.room_outposts:
                col = arcade.color.DARK_OLIVE_GREEN
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, col)

        # Utak SpriteList-ből
        self.road_unbuilt.draw()
        self.road_built.draw()

        # Esemény pöttyök (amíg nincs clearelt)
        for (tx,ty), kind in self.events.items():
            if (tx,ty) in self.cleared_tiles:
                continue
            cx = tx*TILE_SIZE + TILE_SIZE/2
            cy = ty*TILE_SIZE + TILE_SIZE/2
            if kind == 'enemy':
                arcade.draw_circle_filled(cx, cy, 4, arcade.color.RED)
            elif kind == 'loot':
                arcade.draw_circle_filled(cx, cy, 4, arcade.color.GOLD)

        # Szoba-középcsempék kerete (4 vékony LRBT csík)
        for r in self.rooms:
            cx = r.center[0]*TILE_SIZE + TILE_SIZE/2
            cy = r.center[1]*TILE_SIZE + TILE_SIZE/2
            left = cx - TILE_SIZE/2
            right = cx + TILE_SIZE/2
            bottom = cy - TILE_SIZE/2
            top = cy + TILE_SIZE/2
            arcade.draw_lrbt_rectangle_filled(left, right, top-1, top, arcade.color.SKY_BLUE)
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, bottom+1, arcade.color.SKY_BLUE)
            arcade.draw_lrbt_rectangle_filled(left, left+1, bottom, top, arcade.color.SKY_BLUE)
            arcade.draw_lrbt_rectangle_filled(right-1, right, bottom, top, arcade.color.SKY_BLUE)

        self.player_list.draw()

    # ——— Update: step-limit + pontos érkezés, kamera követés ———
    def on_update(self, dt: float):
        if not self.path:
            self._camera_follow(dt)
            return

        tx, ty = self.path[0]
        target_x = tx * TILE_SIZE + TILE_SIZE / 2
        target_y = ty * TILE_SIZE + TILE_SIZE / 2
        dx = target_x - self.player.center_x
        dy = target_y - self.player.center_y
        dist = (dx*dx + dy*dy) ** 0.5
        step = PLAYER_SPEED * dt

        if dist <= step:
            self.player.center_x = target_x
            self.player.center_y = target_y
            self._build_tile(tx, ty)
            self._on_tile_enter(tx, ty)
            if self.path:
                self.path.pop(0)
        else:
            if dist > 0:
                self.player.center_x += (dx / dist) * step
                self.player.center_y += (dy / dist) * step

        self._camera_follow(dt)

    def _camera_follow(self, dt: float):
        tx = self.player.center_x; ty = self.player.center_y
        half_w = (self.window.width/2)/self.camera.zoom
        half_h = (self.window.height/2)/self.camera.zoom
        min_cx = self.world_min_x + half_w; max_cx = self.world_max_x - half_w
        min_cy = self.world_min_y + half_h; max_cy = self.world_max_y - half_h
        cx_target = max(min_cx, min(tx, max_cx))
        cy_target = max(min_cy, min(ty, max_cy))
        cx, cy = self.camera.position
        self.camera.position = (cx + (cx_target-cx)*CAMERA_LERP,
                                cy + (cy_target-cy)*CAMERA_LERP)

    # ——— Tile belépés: encounter + hub ———
    def _on_tile_enter(self, tx:int, ty:int):
        kind = self.events.get((tx,ty))
        if kind and (tx,ty) not in self.cleared_tiles:
            if kind == 'enemy':
                def after_win():
                    self.cleared_tiles.add((tx,ty))
                os.makedirs("data/runtime", exist_ok=True)
                self.window.show_view(TacticsView(self.window, save_path="data/runtime/save.json",
                                                  room_id="dungeon-room-1", on_win=after_win))
                return
            elif kind == 'loot':
                self.cleared_tiles.add((tx,ty))

        # Szoba hub, ha centerre értünk
        if (tx,ty) in self.center_to_index:
            idx = self.center_to_index[(tx,ty)]
            self._open_room_hub(idx)

    def _open_room_hub(self, idx: int):
        r: Room = self.rooms[idx]
        opts = ["Pihenés"]
        if 'fertile' in r.tags or 'ore' in r.tags: opts.append("Termelés")
        if idx not in self.room_outposts: opts.append("Őrhely létrehozása")
        opts.append("Harc")
        title = "Szoba műveletek: " + ", ".join(sorted(r.tags)) if r.tags else "Szoba műveletek"

        def on_pick(choice: str):
            if choice.startswith("Pihen"):
                self.window.show_view(RestView(self.window, on_done=lambda: None))
            elif choice.startswith("Őrhely"):
                self.room_outposts.add(idx)
                print(f"Őrhely létrehozva a(z) {idx}. szobában.")
            elif choice.startswith("Termel"):
                if 'fertile' in r.tags: print("➡ Farm/gyógynövény termelés aktiválva.")
                if 'ore' in r.tags:     print("➡ Bánya aktiválva.")
            elif choice.startswith("Harc"):
                os.makedirs("data/runtime", exist_ok=True)
                self.window.show_view(TacticsView(self.window, save_path="data/runtime/save.json",
                                                  room_id="dungeon-room-1", on_win=lambda: None))
        hub = RoomHubView(self.window, title, opts, on_pick)
        self.window.show_view(hub)

    # ——— Input: stabil screen→world, saját csempe kattintás ignorálása ———
    def on_mouse_press(self, x:int, y:int, button:int, modifiers:int):
        if button != arcade.MOUSE_BUTTON_RIGHT:
            return
        wx, wy = self._screen_to_world(x, y)
        goal = (int(wx // TILE_SIZE), int(wy // TILE_SIZE))
        start = (int(self.player.center_x // TILE_SIZE), int(self.player.center_y // TILE_SIZE))
        if goal == start:
            return
        if goal in self.road_tiles or goal in self.center_to_index:
            path = self._bfs(start, goal)
            if path:
                if path[0] == start:
                    path = path[1:]
                self.path = path
