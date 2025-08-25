import arcade, random
from ..core.scene import Scene
from ..config import HEX, BOARD_W, BOARD_H, ALLOW_SELECT_ANY_PLAYER, DEFENDING_DEFENSE_BONUS, DEFENDING_DAMAGE_MULTIPLIER
from .hex import neighbors, in_bounds, bfs_reachable, hex_distance, los_clear, axial_to_pixel
from .model import BattleState, UnitOnBoard, Stack, Floater
from .logic import calculate_combat_outcome
from .render import TacticsRenderer
from ..io.save import load_state, save_state
from .ai import take_turn  # import a fájl tetején

class TacticsDemoScene(Scene):
    def __init__(self, save_path: str, room_id: str):
        self.renderer = TacticsRenderer()
        self.save_path = save_path
        self.room_id = room_id
        self.state = None
        self._build_initial_state()

    # --- Init / spawn ---
    def _default_units(self):
        return [
            UnitOnBoard(Stack("Pikeman", 25, 10, 6, 5, 1, 3, 4, 8, False, 1), (1, 4), "player"),
            UnitOnBoard(Stack("Archer", 14,  8, 5, 4, 1, 3, 4, 9, True,  1, range_max=5), (1, 6), "player"),
            UnitOnBoard(Stack("Brute",  22, 12, 7, 4, 2, 5, 4, 6, False, 1), (9, 4), "enemy"),
            UnitOnBoard(Stack("Raider", 16, 10, 5, 5, 1, 4, 5, 5, False, 1), (9, 2), "enemy"),
        ]

    def _default_obstacles(self, units):
        occ = {u.pos for u in units}
        obs = {(5,3), (5,4), (6,4), (6,5)}
        return {h for h in obs if h not in occ and in_bounds(h, BOARD_W, BOARD_H)}

    def _rebuild_turn_queue(self):
        s = self.state
        for u in s.units:
            u.stack.retaliations = 1
            u.defending = False
        s.turn_queue = sorted([u for u in s.units if u.stack.count > 0],
                              key=lambda u: (-u.stack.initiative, u.side))
        s.current = s.turn_queue[0] if s.turn_queue else None
        # új kör ANCHOR (legelső élő)
        s.round_anchor_id = id(s.current) if s.current else None
        s.phase = "select" if (s.current and s.current.side=="player") else "ai"
        self._compute_reachable()
        self._update_ui()

    def _build_initial_state(self):
        rng = random.Random(12345)
        units = self._default_units()
        obstacles = self._default_obstacles(units)
        passable = {(q,r) for q in range(BOARD_W) for r in range(BOARD_H)} - set(obstacles)
        self.state = BattleState(
            rng=rng,
            passable=passable,
            obstacles=obstacles,
            units=units,
            turn_queue=[],
            current=None,
            reachable=set(),
            phase="select",
        )
        self._rebuild_turn_queue()

    # --- Helpers ---
    def _compute_reachable(self):
        s = self.state
        alive_occ = set(s.occupied().keys())
        if s.current and s.current.stack.count > 0:
            s.reachable = bfs_reachable(s.current.pos, s.current.stack.speed, s.passable, alive_occ)
        else:
            s.reachable = set()

    def _update_ui(self):
        s = self.state
        if s.current:
            side = "Játékos" if (s.current.side=="player") else "AI"
            hover = f" | Hover: {s.hover_ax}" if s.hover_ax else ""
            info = f"{side} köre — {s.current.stack.unit_id} ({s.current.stack.count})  Rnd:{s.round_id}{hover}  {s.last_msg}"
        else:
            info = "Vége?"
        s.last_msg = ""
        # turn preview
        turn_preview = []
        for u in s.turn_queue[:8]:
            label = f"{'P' if u.side=='player' else 'E'}-{u.stack.unit_id}({u.stack.count})"
            turn_preview.append((label, u.side))
        self._turn_preview = turn_preview
        self._info_text = info

    def _end_turn(self):
        s = self.state
        # halottak kiszűrése
        s.units = [u for u in s.units if u.stack.count > 0]
        # győzelem/vereség
        if not any(u.side=="enemy" for u in s.units):
            self._capture_and_save()
            self._info_text = "GYŐZELEM! (R újraindít)"
            return
            return
        if not any(u.side=="player" for u in s.units):
            self._info_text = "VERESÉG! (R újraindít)"
            return
            return

        # kör sor léptetése
        if s.current in s.turn_queue:
            s.turn_queue.append(s.turn_queue.pop(0))
        # élők megtartása
        s.turn_queue = [u for u in s.turn_queue if u.stack.count > 0]

        # ha az anchor meghalt / nincs a queue-ban → új anchor kijelölése (nincs round++ most)
        alive_ids = {id(u) for u in s.turn_queue}
        if s.round_anchor_id not in alive_ids:
            s.round_anchor_id = id(s.turn_queue[0]) if s.turn_queue else None

        s.current = s.turn_queue[0] if s.turn_queue else None

        # ÚJ KÖR: visszaértünk az anchorhoz
        if s.current and s.round_anchor_id and id(s.current) == s.round_anchor_id:
            s.round_id += 1  # <-- EZ oldja meg a WAIT-et (egyszer / kör)
            # anchor maradhat ugyanaz (az első élő az adott körben)

        s.phase = "select" if (s.current and s.current.side=="player") else "ai"
        if s.current:
            s.current.defending = False
        self._compute_reachable()
        self._update_ui()

    def _capture_and_save(self):
        try:
            state = load_state(self.save_path)
            state.rooms[self.room_id] = "player"
            state.resources["gold"] = state.resources.get("gold", 0) + 10
            save_state(self.save_path, state)
            self.state.last_msg = "[Capture mentve]"
        except Exception as e:
            self.state.last_msg = f"[Save hiba: {e}]"

    def _push_floater(self, ax_pos, txt, color):
        cx, cy = axial_to_pixel(ax_pos[0], ax_pos[1], HEX)
        cx += self.renderer.origin[0]; cy += self.renderer.origin[1]
        self.state.floaters.append(Floater(txt, cx, cy + 6))

    def _resolve_attack(self, att: UnitOnBoard, dfn: UnitOnBoard, melee: bool):
        dfn_df_bonus = DEFENDING_DEFENSE_BONUS if dfn.defending else 0
        dmg_mult = DEFENDING_DAMAGE_MULTIPLIER if dfn.defending else 1.0
        if not melee: att.stack.ranged = True
        dmg, ret, _, _ = calculate_combat_outcome(self.state.rng, att.stack, dfn.stack,
                                                  dfn_df_bonus=dfn_df_bonus, dmg_mult_to_def=dmg_mult)
        if dmg > 0: self._push_floater(dfn.pos, f"-{dmg}", arcade.color.ORANGE_RED)
        if ret > 0: self._push_floater(att.pos, f"-{ret}", arcade.color.SKY_BLUE)

    # --- Scene API ---
    def on_draw(self):
        arcade.start_render()
        self.renderer.draw_all(self.state, self._info_text, self._turn_preview)

        def on_update(self, dt: float):
        # Floaterek animációja
        for f in list(self.state.floaters):
            f.ttl -= dt
            f.y += f.vy * dt
            if f.ttl <= 0:
                self.state.floaters.remove(f)

        # AI
        if self.state.phase == "ai" and self.state.current and self.state.current.side == "enemy":
            action = take_turn(self.state)
            
            if action == "end":
                self._end_turn()
                return

            kind, payload = action
            
            # --- JAVÍTOTT AI LOGIKA ---
            # A lépés után azonnal megpróbál támadni, ha lehetséges.
            if kind == "move":
                self.state.current.pos = payload
                # Célpont újrakeresése a lépés után
                enemies = [u for u in self.state.units if u.side=="player" and u.is_alive()]
                if enemies:
                    target = min(enemies, key=lambda e: hex_distance(self.state.current.pos, e.pos))
                    # Ha szomszédba került, támad
                    if target.pos in set(neighbors(self.state.current.pos)):
                        self._resolve_attack(self.state.current, target, melee=True)

            elif kind == "melee":
                self._resolve_attack(self.state.current, payload, melee=True)
            elif kind == "ranged":
                self._resolve_attack(self.state.current, payload, melee=False)
            
            self._end_turn()
def on_mouse_motion(self, x, y, dx, dy):
        ax, _ = self.renderer.screen_to_ax(x, y)
        self.state.hover_ax = ax
        self._update_ui()

    def on_mouse_press(self, x, y, button, modifiers):
        ax, _ = self.renderer.screen_to_ax(x, y)
        s = self.state
        if not s.current or s.current.side != "player" or s.phase not in ("select","act"):
            s.last_msg = "[Most nem a játékos lép]"; self._update_ui(); return
        occ = s.occupied()

        if button == arcade.MOUSE_BUTTON_LEFT:
            if ax in occ and occ[ax].side == "player":
                if not ALLOW_SELECT_ANY_PLAYER and occ[ax] is not s.current:
                    s.last_msg = "[Most ennek az egységnek nincs köre]"
                    self._update_ui(); return
                s.current = occ[ax]
                if s.current in s.turn_queue:
                    while s.turn_queue[0] is not s.current:
                        s.turn_queue.append(s.turn_queue.pop(0))
                self._compute_reachable(); self._update_ui(); return
            if ax in occ and occ[ax].side == "enemy" and ax in set(neighbors(s.current.pos)):
                self._resolve_attack(s.current, occ[ax], melee=True); self._end_turn(); return
            if ax in s.reachable and ax not in occ:
                s.current.pos = ax; self._compute_reachable(); s.phase = "act"; self._update_ui(); return
            why = []
            if ax not in s.reachable: why.append("nem reach")
            if ax in occ: why.append("foglalt")
            s.last_msg = "[Nem léphető: " + ", ".join(why) + "]"; self._update_ui(); return

        if button == arcade.MOUSE_BUTTON_RIGHT:
            if ax in occ and occ[ax].side == "enemy" and s.current.stack.ranged:
                dist = hex_distance(s.current.pos, occ[ax].pos)
                if dist <= s.current.stack.range_max and los_clear(s.current.pos, occ[ax].pos, s.obstacles):
                    self._resolve_attack(s.current, occ[ax], melee=False); self._end_turn(); return
                else:
                    s.last_msg = "[Nincs LoS vagy túl messze]"; self._update_ui(); return

    def on_key_press(self, symbol, modifiers):
        s = self.state
        if symbol in (arcade.key.ESCAPE, arcade.key.Q): arcade.close_window(); return
        if symbol == arcade.key.R: self._build_initial_state(); return
        if symbol == arcade.key.O:
            # random akadályok (debug)
            import random
            occ = {u.pos for u in s.units}
            pool = [(q,r) for q in range(BOARD_W) for r in range(BOARD_H) if (q,r) not in occ]
            random.shuffle(pool)
            s.obstacles = set(pool[:6]); s.passable = {(q,r) for q in range(BOARD_W) for r in range(BOARD_H)} - s.obstacles
            self._compute_reachable(); s.last_msg = "[Obstacles újra]"; self._update_ui(); return
        if not s.current or s.current.side != "player": return
        if symbol == arcade.key.W:
            # egyszer / KÖR
            if s.current.waited_round != s.round_id:
                s.current.waited_round = s.round_id
                # sor végére toljuk
                if s.current in s.turn_queue:
                    s.turn_queue.append(s.turn_queue.pop(0))
                    s.current = s.turn_queue[0] if s.turn_queue else None
                    self._compute_reachable(); self._update_ui()
            else:
                s.last_msg = "[Már várt ebben a körben]"; self._update_ui()
            return
        if symbol == arcade.key.D:
            s.current.defending = True; self._end_turn(); return
        if symbol == arcade.key.SPACE:
            self._end_turn(); return
        if symbol == arcade.key.G and s.hover_ax:
            occ = s.occupied()
            if s.hover_ax in s.reachable and s.hover_ax not in occ:
                s.current.pos = s.hover_ax; self._compute_reachable(); s.phase = "act"; self._update_ui()
            else:
                s.last_msg = "[Nem elérhető mező G-vel]"; self._update_ui()
