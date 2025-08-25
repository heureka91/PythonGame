import arcade
import random, argparse, os
from typing import Dict, Set, Tuple, List, Optional

from game.tactics.hex import (
    axial_to_pixel, hex_corners, pixel_to_axial, in_bounds, bfs_reachable, neighbors,
    hex_distance, los_clear
)
from game.tactics.stack import Stack, resolve_melee
from game.io.save import load_state, save_state

WIDTH, HEIGHT = 1140, 760
HEX = 28
BOARD_W, BOARD_H = 11, 9

def board_origin():
    # Középre igazítás becsléssel
    x0, y0 = axial_to_pixel(0, 0, HEX)
    x1, y1 = axial_to_pixel(BOARD_W - 1, BOARD_H - 1, HEX)
    minx = min(x0, x1) - HEX * 2
    maxx = max(x0, x1) + HEX * 2
    miny = min(y0, y1) - HEX * 2
    maxy = max(y0, y1) + HEX * 2
    ox = WIDTH / 2 - (minx + maxx) / 2
    oy = HEIGHT / 2 - (miny + maxy) / 2
    return ox, oy

ORIGIN_X, ORIGIN_Y = board_origin()

class FloatText:
    def __init__(self, text, x, y, color, ttl=0.9, vy=40.0):
        self.text = arcade.Text(text, x, y, color, 12, anchor_x="center", anchor_y="center")
        self.ttl = ttl
        self.vy = vy
    def update(self, dt):
        self.ttl -= dt
        self.text.y += self.vy * dt
        return self.ttl > 0
    def draw(self): self.text.draw()

class UnitOnBoard:
    def __init__(self, stack: Stack, pos: Tuple[int, int], side: str):
        self.stack = stack
        self.pos = pos
        self.side = side  # "player"|"enemy"
        self.name_text = arcade.Text(
            f"{stack.unit_id}", 0, 0,
            arcade.color.WHITE if side=="player" else arcade.color.PALE_VIOLET_RED,
            12, anchor_x="center", anchor_y="center"
        )
        self.count_text = arcade.Text(f"{self.stack.count}", 0, 0, arcade.color.YELLOW, 12,
                                      anchor_x="center", anchor_y="center")
        self.defending = False
        self.waited_round = -1
    def is_alive(self) -> bool: return self.stack.count > 0
    def hex_center_px(self):
        x, y = axial_to_pixel(self.pos[0], self.pos[1], HEX)
        return (x + ORIGIN_X, y + ORIGIN_Y)
    def update_labels(self):
        cx, cy = self.hex_center_px()
        self.name_text.x, self.name_text.y = cx, cy + 8
        self.count_text.x, self.count_text.y = cx, cy - 10
        self.count_text.text = str(self.stack.count)

class BattleDemo(arcade.Window):
    def __init__(self, save_path: str, room_id: str):
        super().__init__(WIDTH, HEIGHT, "Tactics Demo — Move/Melee/Ranged/Wait/Defend + LoS + Capture/Save")
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)
        self.rng = random.Random(12345)

        self.save_path = save_path
        self.room_id = room_id
        self.saved_result = False

        self.passable: Set[Tuple[int,int]] = {(q,r) for q in range(BOARD_W) for r in range(BOARD_H)}
        self.obstacles: Set[Tuple[int,int]] = set()
        self.units: List[UnitOnBoard] = []
        self.turn_queue: List[UnitOnBoard] = []
        self.current: Optional[UnitOnBoard] = None
        self.reachable: Set[Tuple[int,int]] = set()
        self.phase = "select"  # select|act|ai
        self.round_id = 1
        self.info_text = arcade.Text("", 10, HEIGHT-24, arcade.color.WHITE, 14)
        self.turn_preview: List[Tuple[str,str]] = []
        self.floaters: List[FloatText] = []

        # Hover + debug
        self.hover_ax: Optional[Tuple[int,int]] = None
        self.last_msg = ""

        # A pálya képernyőn mért BBOX-a (minx, miny, maxx, maxy) — kattintás ellenőrzéshez
        self.grid_bbox: Optional[Tuple[float, float, float, float]] = None

        self.spawn()

    # --- Setup / spawn ---

    def make_default_obstacles(self):
        obs = {(5,3), (5,4), (6,4), (6,5)}
        occ = {u.pos for u in self.units}
        return {h for h in obs if h not in occ and in_bounds(h, BOARD_W, BOARD_H)}

    def randomize_obstacles(self, count=6):
        occ = {u.pos for u in self.units}
        pool = [(q,r) for q in range(BOARD_W) for r in range(BOARD_H) if (q,r) not in occ]
        self.rng.shuffle(pool)
        return set(pool[:count])

    def rebuild_passable(self):
        self.passable = {(q,r) for q in range(BOARD_W) for r in range(BOARD_H)} - set(self.obstacles)

    def compute_grid_bbox(self):
        minx = miny = 10**9
        maxx = maxy = -10**9
        for q in range(BOARD_W):
            for r in range(BOARD_H):
                cx, cy = axial_to_pixel(q, r, HEX)
                cx += ORIGIN_X; cy += ORIGIN_Y
                for px, py in hex_corners(cx, cy, HEX-1):
                    minx = min(minx, px); maxx = max(maxx, px)
                    miny = min(miny, py); maxy = max(maxy, py)
        self.grid_bbox = (minx, miny, maxx, maxy)

    def spawn(self):
        self.units = [
            UnitOnBoard(Stack("Pikeman", 25, 10, 6, 5, 1, 3, 4, 8, False, 1), (1, 4), "player"),
            UnitOnBoard(Stack("Archer", 14,  8, 5, 4, 1, 3, 4, 9, True,  1, range_max=5), (1, 6), "player"),
            UnitOnBoard(Stack("Brute",  22, 12, 7, 4, 2, 5, 4, 6, False, 1), (9, 4), "enemy"),
            UnitOnBoard(Stack("Raider", 16, 10, 5, 5, 1, 4, 5, 5, False, 1), (9, 2), "enemy"),
        ]
        self.obstacles = self.make_default_obstacles()
        self.rebuild_passable()
        self.rebuild_turn_queue()
        self.compute_grid_bbox()

    def rebuild_turn_queue(self):
        for u in self.units:
            u.stack.retaliations = 1
            u.defending = False
        self.turn_queue = sorted([u for u in self.units if u.is_alive()],
                                 key=lambda u: (-u.stack.initiative, u.side))
        self.current = self.turn_queue[0] if self.turn_queue else None
        self.phase = "select" if (self.current and self.current.side=="player") else "ai"
        self.compute_reachable()
        self.update_info()
        self.update_turn_order_ui()

    # --- Helpers ---

    def occupied(self) -> Dict[Tuple[int,int], UnitOnBoard]:
        return {u.pos: u for u in self.units if u.is_alive()}

    def compute_reachable(self):
        alive_occ = set(self.occupied().keys())
        if self.current and self.current.is_alive():
            self.reachable = bfs_reachable(self.current.pos, self.current.stack.speed, self.passable, alive_occ)
        else:
            self.reachable = set()

    def start_of_turn(self):
        if self.current:
            self.current.defending = False

    def end_turn(self):
        self.units = [u for u in self.units if u.is_alive()]
        if not any(u.side=="enemy" for u in self.units):
            self.info_text.text = "GYŐZELEM! (R újraindít)"
            if not self.saved_result:
                self.capture_and_save()
                self.saved_result = True
            return
        if not any(u.side=="player" for u in self.units):
            self.info_text.text = "VERESÉG! (R újraindít)"
            return

        if self.current in self.turn_queue:
            self.turn_queue.append(self.turn_queue.pop(0))
        self.turn_queue = [u for u in self.turn_queue if u.is_alive()]
        self.current = self.turn_queue[0] if self.turn_queue else None
        self.phase = "select" if (self.current and self.current.side=="player") else "ai"
        self.start_of_turn()
        self.compute_reachable()
        self.update_info()
        self.update_turn_order_ui()

    def capture_and_save(self):
        try:
            state = load_state(self.save_path)
            state.rooms[self.room_id] = "player"
            state.resources["gold"] = state.resources.get("gold", 0) + 10
            save_state(self.save_path, state)
            self.last_msg = "[Capture mentve]"
        except Exception as e:
            self.last_msg = f"[Save hiba: {e}]"

    def update_info(self):
        if not self.current:
            self.info_text.text = "Vége?"
        else:
            side = "Játékos" if self.current.side=="player" else "AI"
            hover = f" | Hover: {self.hover_ax}" if self.hover_ax else ""
            bbox = f" | bboxOK" if (self.grid_bbox is not None) else ""
            self.info_text.text = f"{side} köre — {self.current.stack.unit_id} ({self.current.stack.count}) {hover}{bbox}  {self.last_msg}"
            self.last_msg = ""

    def update_turn_order_ui(self):
        self.turn_preview.clear()
        for u in self.turn_queue[:8]:
            label = f"{'P' if u.side=='player' else 'E'}-{u.stack.unit_id}({u.stack.count})"
            self.turn_preview.append((label, u.side))

    # --- Képernyő → axial segédfüggvény (bbox + clamp) ---

    def screen_to_ax(self, x: float, y: float) -> Tuple[Tuple[int,int], bool]:
        """Visszaad ((q,r), inside_bbox). Axial kerekítve és a tábla határaihoz clampelve."""
        ax = pixel_to_axial(x - ORIGIN_X, y - ORIGIN_Y, HEX)
        q, r = int(ax[0]), int(ax[1])
        # clamp a táblára
        q = max(0, min(BOARD_W - 1, q))
        r = max(0, min(BOARD_H - 1, r))
        inside = True
        if self.grid_bbox:
            minx, miny, maxx, maxy = self.grid_bbox
            inside = (minx <= x <= maxx) and (miny <= y <= maxy)
        return (q, r), inside

    # --- Input ---

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        (q, r), inside = self.screen_to_ax(x, y)
        self.hover_ax = (q, r) if inside else None
        self.update_info()

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol in (arcade.key.ESCAPE, arcade.key.Q):
            self.close()
        if symbol == arcade.key.R:
            self.round_id = 1
            self.saved_result = False
            self.spawn()
        if symbol == arcade.key.O:
            self.obstacles = self.randomize_obstacles(count=6)
            self.rebuild_passable()
            self.compute_reachable()
            self.last_msg = "[Obstacles újra]"
            self.update_info()
            return
        # G = lépj a kurzor alatti hexre, ha elérhető
        if symbol == arcade.key.G and self.current and self.current.side=="player" and self.phase in ("select","act") and self.hover_ax:
            occ = self.occupied()
            if self.hover_ax in self.reachable and self.hover_ax not in occ:
                self.current.pos = self.hover_ax
                self.compute_reachable()
                self.phase = "act"
                self.last_msg = f"[Lépés G → {self.hover_ax}]"
            else:
                self.last_msg = "[Nem elérhető mező G-vel]"
            self.update_info()
            return
        if not self.current or self.current.side != "player":
            return
        if symbol == arcade.key.W:
            if self.current.waited_round != self.round_id:
                self.current.waited_round = self.round_id
                if self.current in self.turn_queue:
                    self.turn_queue.append(self.turn_queue.pop(0))
                    self.current = self.turn_queue[0]
                    self.compute_reachable()
                    self.update_info()
                    self.update_turn_order_ui()
            return
        if symbol == arcade.key.D:
            self.current.defending = True
            self.end_turn()
            return
        if symbol == arcade.key.SPACE:
            self.end_turn()

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        (q, r), inside = self.screen_to_ax(x, y)
        if not inside:
            self.last_msg = "[Katt: pályán kívül (bbox)]"
            self.update_info()
            return
        ax = (q, r)
        occ = self.occupied()
        if not self.current or self.current.side != "player" or self.phase not in ("select","act"):
            self.last_msg = "[Most nem a játékos lép]"
            self.update_info()
            return

        if button == arcade.MOUSE_BUTTON_LEFT:
            if ax in occ and occ[ax].side == "player":
                self.current = occ[ax]
                if self.current in self.turn_queue:
                    while self.turn_queue[0] is not self.current:
                        self.turn_queue.append(self.turn_queue.pop(0))
                self.compute_reachable(); self.update_info(); self.update_turn_order_ui()
                self.last_msg = f"[Kijelölve: {self.current.stack.unit_id}]"
                self.update_info()
                return
            if ax in occ and occ[ax].side == "enemy" and ax in set(neighbors(self.current.pos)):
                self.resolve_attack(self.current, occ[ax], melee=True); self.end_turn(); return
            if ax in self.reachable and ax not in occ:
                self.current.pos = ax
                self.compute_reachable()
                self.phase = "act"
                self.last_msg = f"[Léptél ide: {ax}]"
                self.update_info()
                return
            else:
                why = []
                if ax not in self.reachable: why.append("nem reach")
                if ax in occ: why.append("foglalt")
                self.last_msg = "[Nem léphető: " + ", ".join(why) + "]"
                self.update_info()
                return

        if button == arcade.MOUSE_BUTTON_RIGHT:
            if ax in occ and occ[ax].side == "enemy" and self.current.stack.ranged:
                dist = hex_distance(self.current.pos, occ[ax].pos)
                if dist <= self.current.stack.range_max and los_clear(self.current.pos, occ[ax].pos, self.obstacles):
                    self.resolve_attack(self.current, occ[ax], melee=False); self.end_turn(); return
                else:
                    self.last_msg = "[Nincs LoS vagy túl messze]"
                    self.update_info()
                    return

    # --- AI & update ---

    def on_update(self, dt: float):
        self.floaters[:] = [f for f in self.floaters if f.update(dt)]
        if self.phase == "ai" and self.current and self.current.side == "enemy":
            self.ai_take_turn()
        for u in self.units: u.update_labels()

    def ai_take_turn(self):
        me = self.current
        if not me or not me.is_alive(): self.end_turn(); return
        enemies = [u for u in self.units if u.side=="player" and u.is_alive()]
        if not enemies: self.end_turn(); return
        target = min(enemies, key=lambda e: hex_distance(me.pos, e.pos))
        if me.stack.ranged:
            d = hex_distance(me.pos, target.pos)
            if d <= me.stack.range_max and los_clear(me.pos, target.pos, self.obstacles):
                self.resolve_attack(me, target, melee=False); self.end_turn(); return
        if target.pos in set(neighbors(me.pos)):
            self.resolve_attack(me, target, melee=True); self.end_turn(); return
        occ = self.occupied()
        reach = bfs_reachable(me.pos, me.stack.speed, self.passable, set(occ.keys()))
        best, bestd = me.pos, 10**9
        for tile in reach:
            if tile in occ and tile != me.pos: continue
            d = hex_distance(tile, target.pos)
            if d < bestd: best, bestd = tile, d
        me.pos = best
        if target.pos in set(neighbors(me.pos)):
            self.resolve_attack(me, target, melee=True)
        self.end_turn()

    # --- Combat & visuals ---

    def push_floater(self, pos, txt, color):
        x, y = axial_to_pixel(pos[0], pos[1], HEX)
        self.floaters.append(FloatText(txt, x + ORIGIN_X, y + ORIGIN_Y + 6, color))

    def resolve_attack(self, att: UnitOnBoard, dfn: UnitOnBoard, melee: bool):
        dfn_df_bonus = 5 if dfn.defending else 0
        dmg_mult = 0.5 if dfn.defending else 1.0
        if not melee: att.stack.ranged = True
        dmg, ret, kdef, katt = resolve_melee(self.rng, att.stack, dfn.stack, dfn_df_bonus=dfn_df_bonus, dmg_mult_to_def=dmg_mult)
        if dmg > 0: self.push_floater(dfn.pos, f"-{dmg}", arcade.color.ORANGE_RED)
        if ret > 0: self.push_floater(att.pos, f"-{ret}", arcade.color.SKY_BLUE)

    # --- Draw ---

    def draw_turn_panel(self):
        cx, cy = 160, HEIGHT - 40
        w, h = 310, 70
        left, bottom = cx - w/2, cy - h/2
        arcade.draw_lbwh_rectangle_filled(left, bottom, w, h, (20, 20, 30, 180))
        arcade.draw_lbwh_rectangle_outline(left, bottom, w, h, arcade.color.BLACK, 1)
        arcade.draw_text("Turn order:", left + 5, bottom + h - 22, arcade.color.WHITE, 12)

        x = 110
        for i, (label, side) in enumerate(self.turn_preview[:6]):
            w2, h2 = 90, 32
            left2, bottom2 = x - w2/2, cy - h2/2
            color = arcade.color.SKY_BLUE if side=="player" else arcade.color.PALE_VIOLET_RED
            arcade.draw_lbwh_rectangle_filled(left2, bottom2, w2, h2, (*color[:3], 160))
            arcade.draw_lbwh_rectangle_outline(left2, bottom2, w2, h2, arcade.color.BLACK, 1)
            arcade.draw_text(label, left2 + 6, bottom2 + 9, arcade.color.WHITE, 10)
            x += 95

    def on_draw(self):
        self.clear()
        # rács + akadályok
        for q in range(BOARD_W):
            for r in range(BOARD_H):
                cx, cy = axial_to_pixel(q, r, HEX); cx += ORIGIN_X; cy += ORIGIN_Y
                pts = hex_corners(cx, cy, HEX-1)
                arcade.draw_polygon_outline(pts, arcade.color.GRAY_BLUE, 1.0)
        for h in self.obstacles:
            cx, cy = axial_to_pixel(h[0], h[1], HEX); cx += ORIGIN_X; cy += ORIGIN_Y
            pts = hex_corners(cx, cy, HEX-2)
            arcade.draw_polygon_filled(pts, (40, 40, 50, 220))
            arcade.draw_polygon_outline(pts, arcade.color.BLACK, 1.0)

        # grid bbox vizuál (debug): keret
        if self.grid_bbox:
            minx, miny, maxx, maxy = self.grid_bbox
            arcade.draw_lbwh_rectangle_outline(minx, miny, maxx-minx, maxy-miny, arcade.color.GOLD, 1)

        # reach highlight
        if self.current and self.current.is_alive():
            for ax in self.reachable:
                cx, cy = axial_to_pixel(ax[0], ax[1], HEX); cx += ORIGIN_X; cy += ORIGIN_Y
                pts = hex_corners(cx, cy, HEX-2)
                arcade.draw_polygon_filled(pts, (60, 120, 180, 70))

        # hover outline
        if self.hover_ax and in_bounds(self.hover_ax, BOARD_W, BOARD_H):
            cx, cy = axial_to_pixel(self.hover_ax[0], self.hover_ax[1], HEX); cx += ORIGIN_X; cy += ORIGIN_Y
            pts = hex_corners(cx, cy, HEX-1)
            arcade.draw_polygon_outline(pts, arcade.color.GOLD, 2.0)

        # units
        for u in self.units:
            if not u.is_alive(): continue
            cx, cy = u.hex_center_px()
            pts = hex_corners(cx, cy, HEX-6)
            col = arcade.color.SKY_BLUE if u.side=="player" else arcade.color.PALE_VIOLET_RED
            if u.defending: col = (col[0], min(255, col[1]+40), col[2])
            arcade.draw_polygon_filled(pts, col)
            arcade.draw_polygon_outline(pts, arcade.color.BLACK, 1.5)
            u.name_text.draw(); u.count_text.draw()

        # selected frame
        if self.current and self.current.is_alive():
            cx, cy = self.current.hex_center_px()
            pts = hex_corners(cx, cy, HEX-3)
            arcade.draw_polygon_outline(pts, arcade.color.GOLD, 3.0)

        self.draw_turn_panel()
        self.info_text.draw()
        for f in self.floaters: f.draw()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", default=os.environ.get("SAVE_PATH", "data/runtime/save.json"))
    parser.add_argument("--room-id", default=os.environ.get("ROOM_ID", "crypt-0"))
    args = parser.parse_args()
    BattleDemo(save_path=args.save, room_id=args.room_id)
    arcade.run()

if __name__ == "__main__":
    main()
