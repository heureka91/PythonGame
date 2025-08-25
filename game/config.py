WIDTH, HEIGHT = 1140, 760
HEX = 28
BOARD_W, BOARD_H = 11, 9

# UI layout
INFO_Y = HEIGHT - 24
TURN_PANEL_CX, TURN_PANEL_CY = 160, HEIGHT - 40
TURN_PANEL_W, TURN_PANEL_H = 310, 70
TURN_CARD_W,  TURN_CARD_H  = 90,  32
TURN_CARD_GAP = 95

# Játékos válthat-e klikkel másik saját egységre a körén kívül?
ALLOW_SELECT_ANY_PLAYER = False

def board_origin():
    from .tactics.hex import axial_to_pixel
    x0, y0 = axial_to_pixel(0, 0, HEX)
    x1, y1 = axial_to_pixel(BOARD_W - 1, BOARD_H - 1, HEX)
    minx = min(x0, x1) - HEX * 2
    maxx = max(x0, x1) + HEX * 2
    miny = min(y0, y1) - HEX * 2
    maxy = max(y0, y1) + HEX * 2
    ox = WIDTH / 2 - (minx + maxx) / 2
    oy = HEIGHT / 2 - (miny + maxy) / 2
    return ox, oy

def grid_bbox(origin):
    from .tactics.hex import axial_to_pixel, hex_corners
    ox, oy = origin
    minx = miny = 10**9
    maxx = maxy = -10**9
    for q in range(BOARD_W):
        for r in range(BOARD_H):
            cx, cy = axial_to_pixel(q, r, HEX)
            cx += ox; cy += oy
            for px, py in hex_corners(cx, cy, HEX-1):
                minx = min(minx, px); maxx = max(maxx, px)
                miny = min(miny, py); maxy = max(maxy, py)
    return (minx, miny, maxx, maxy)

# --- Combat tuning / constants ---
DEFENDING_DEFENSE_BONUS = 5
DEFENDING_DAMAGE_MULTIPLIER = 0.5
