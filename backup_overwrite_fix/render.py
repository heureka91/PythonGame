import arcade
from typing import List, Tuple
from .hex import axial_to_pixel, hex_corners, pixel_to_axial, axial_round, in_bounds
from ..config import (
    HEX, BOARD_W, BOARD_H, board_origin, grid_bbox,
    INFO_Y, TURN_PANEL_CX, TURN_PANEL_CY, TURN_PANEL_W, TURN_PANEL_H,
    TURN_CARD_W, TURN_CARD_H, TURN_CARD_GAP
)

class TacticsRenderer:
                    def __init__(self):
        self.origin = board_origin()
        self.bbox = grid_bbox(self.origin)  # opcionális debug
        self.info_text = arcade.Text("", 10, INFO_Y, arcade.color.WHITE, 14)
        self.turn_preview: List[Tuple[str,str]] = []
        # Gyorsítótár a dinamikus Text objektumoknak a jobb teljesítményért
        self._unit_label_cache = {}def screen_to_ax(self, x: float, y: float):
        # 1) relatív ablak-originhez
        rx = x - self.origin[0]
        ry = y - self.origin[1]
        # 2) tört axial
        qf, rf = pixel_to_axial(rx, ry, HEX)
        # 3) pontos kerekítés cube-round-dal
        q, r = axial_round(qf, rf)
        # 4) clamp a pályára
        q = max(0, min(BOARD_W - 1, q))
        r = max(0, min(BOARD_H - 1, r))
        return (q, r), True

    def draw_grid(self):
        for q in range(BOARD_W):
            for r in range(BOARD_H):
                cx, cy = axial_to_pixel(q, r, HEX)
                cx += self.origin[0]; cy += self.origin[1]
                pts = hex_corners(cx, cy, HEX-1)
                arcade.draw_polygon_outline(pts, arcade.color.GRAY_BLUE, 1.0)

    def draw_obstacles(self, obstacles):
        for h in obstacles:
            cx, cy = axial_to_pixel(h[0], h[1], HEX)
            cx += self.origin[0]; cy += self.origin[1]
            pts = hex_corners(cx, cy, HEX-2)
            arcade.draw_polygon_filled(pts, (40, 40, 50, 220))
            arcade.draw_polygon_outline(pts, arcade.color.BLACK, 1.0)

    def draw_reach(self, reachable):
        """Draw reachable tiles filled, no outline."""
        if not reachable:
            return
        for q, r in reachable:
            cx, cy = axial_to_pixel(q, r, HEX)
            cx += self.origin[0]; cy += self.origin[1]
            pts = hex_corners(cx, cy, HEX-2)
            arcade.draw_polygon_filled(pts, (255, 215, 0, 64))  # GOLD alpha 64

    def draw_units(self, units):
        # 1. Gyorsítótár takarítása: halott egységek feliratainak eltávolítása
        alive_unit_ids = {id(u) for u in units if u.is_alive()}
        dead_ids_in_cache = set(self._unit_label_cache.keys()) - alive_unit_ids
        for unit_id in dead_ids_in_cache:
            del self._unit_label_cache[unit_id]

        # 2. Egységek és felirataik kirajzolása
        for u in units:
            if not u.is_alive(): continue

            unit_id = id(u)
            cx, cy = axial_to_pixel(u.pos[0], u.pos[1], HEX)
            cx += self.origin[0]; cy += self.origin[1]
            
            # Egység testének kirajzolása
            pts = hex_corners(cx, cy, HEX-6)
            col = arcade.color.SKY_BLUE if u.side=="player" else arcade.color.PALE_VIOLET_RED
            if u.defending: col = (col[0], min(255, col[1]+40), col[2])
            arcade.draw_polygon_filled(pts, col)
            arcade.draw_polygon_outline(pts, arcade.color.BLACK, 1.5)

            # 3. Feliratok kezelése a gyorsítótárral
            if unit_id not in self._unit_label_cache:
                # Létrehozás, ha még nem létezik
                self._unit_label_cache[unit_id] = {
                    "name": arcade.Text(u.stack.unit_id, 0, 0, arcade.color.WHITE, 12),
                    "count": arcade.Text(str(u.stack.count), 0, 0, arcade.color.YELLOW, 12)
                }
            
            labels = self._unit_label_cache[unit_id]
            name_label, count_label = labels["name"], labels["count"]

            # Pozíciók frissítése minden képkockában
            name_label.x = cx - 20
            name_label.y = cy + 2
            count_label.x = cx - 6
            count_label.y = cy - 16

            # Szöveg frissítése CSAK HA SZÜKSÉGES
            if count_label.text != str(u.stack.count):
                count_label.text = str(u.stack.count)

            # Gyors kirajzolás
            name_label.draw()
            count_label.draw()

    def draw_selection(self, current):
        """Draw thicker outline around currently selected unit."""
        if not current or current.stack.count <= 0:
            return
        q, r = current.pos
        cx, cy = axial_to_pixel(q, r, HEX)
        cx += self.origin[0]; cy += self.origin[1]
        pts = hex_corners(cx, cy, HEX-3)
        arcade.draw_polygon_outline(pts, arcade.color.GOLD, 3)

    def draw_hover(self, hover_ax):
        """Draw thin outline on hovered hex (only if in bounds)."""
        if not hover_ax:
            return
        if not in_bounds(hover_ax, BOARD_W, BOARD_H):
            return
        q, r = hover_ax
        cx, cy = axial_to_pixel(q, r, HEX)
        cx += self.origin[0]; cy += self.origin[1]
        pts = hex_corners(cx, cy, HEX-1)
        arcade.draw_polygon_outline(pts, arcade.color.GOLD, 2)

    def draw_turn_panel(self):
        cx, cy = TURN_PANEL_CX, TURN_PANEL_CY
        w, h  = TURN_PANEL_W, TURN_PANEL_H
        left, bottom = cx - w/2, cy - h/2
        arcade.draw_lbwh_rectangle_filled(left, bottom, w, h, (20, 20, 30, 180))
        arcade.draw_lbwh_rectangle_outline(left, bottom, w, h, arcade.color.BLACK, 1)
        arcade.draw_text("Turn order:", left + 5, bottom + h - 22, arcade.color.WHITE, 12)
        x = 110
        for (label, side) in self.turn_preview[:6]:
            lw, lh = TURN_CARD_W, TURN_CARD_H
            left2, bottom2 = x - lw/2, cy - lh/2
            color = arcade.color.SKY_BLUE if side=="player" else arcade.color.PALE_VIOLET_RED
            arcade.draw_lbwh_rectangle_filled(left2, bottom2, lw, lh, (*color[:3], 160))
            arcade.draw_lbwh_rectangle_outline(left2, bottom2, lw, lh, arcade.color.BLACK, 1)
            arcade.Text(label, left2 + 6, bottom2 + 9, arcade.color.WHITE, 10).draw()
            x += TURN_CARD_GAP

    def draw_info(self, text: str):
        self.info_text.text = text
        self.info_text.draw()

    def draw_floaters(self, floaters):
        for f in floaters:
            arcade.Text(f.text, f.x, f.y, arcade.color.ORANGE_RED, 12,
                             anchor_x="center", anchor_y="center")

    def draw_all(self, state, info_text, turn_preview):
        self.turn_preview = turn_preview
        self.draw_grid()
        self.draw_obstacles(state.obstacles)
        self.draw_reach(state.reachable)
        self.draw_units(state.units)
        self.draw_selection(state.current)
        self.draw_hover(state.hover_ax)
        self.draw_turn_panel()
        self.draw_info(info_text)
        self.draw_floaters(state.floaters)