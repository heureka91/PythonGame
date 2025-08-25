import math
from collections import deque

NEIGHBORS = [(+1, 0), (+1, -1), (0, -1), (-1, 0), (-1, +1), (0, +1)]

def neighbors(ax):
    q, r = ax
    for dq, dr in NEIGHBORS:
        yield (q + dq, r + dr)

def axial_to_pixel(q, r, size):
    # pointy-top
    x = size * (math.sqrt(3) * (q + r/2.0))
    y = size * (1.5 * r)
    return x, y

def hex_corners(cx, cy, size):
    pts = []
    for k in range(6):
        ang = math.radians(30 + 60 * k)  # pointy-top
        pts.append((cx + size * math.cos(ang), cy + size * math.sin(ang)))
    return pts

# --- Itt a kulcs: float axial + külön kerekítés ---

def pixel_to_axial(x, y, size):
    """Képernyő (x,y) → tört axiális (qf, rf), pointy-top."""
    qf = (math.sqrt(3)/3 * x - 1/3 * y) / size
    rf = (2/3 * y) / size
    return qf, rf

def axial_to_cube(q, r):
    return (q, -q - r, r)

def cube_round(x, y, z):
    rx, ry, rz = round(x), round(y), round(z)
    dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return (rx, ry, rz)

def cube_to_axial(x, y, z):
    return (int(x), int(z))

def axial_round(qf, rf):
    """Tört axiális → egészkordináta, cube-round-dal."""
    cx, cy, cz = axial_to_cube(qf, rf)
    rx, ry, rz = cube_round(cx, cy, cz)
    q, r = cube_to_axial(rx, ry, rz)
    return q, r

# --- Határ/útkeresés/LoS ---

def in_bounds(ax, w, h):
    q, r = ax
    return 0 <= q < w and 0 <= r < h

def bfs_reachable(start, speed, passable, occupied):
    frontier = deque([(start, 0)])
    visited = {start: 0}
    while frontier:
        pos, dist = frontier.popleft()
        for nb in neighbors(pos):
            if nb not in passable:
                continue
            if nb in occupied and nb != start:
                continue
            nd = dist + 1
            if nd <= speed and (nb not in visited or nd < visited[nb]):
                visited[nb] = nd
                frontier.append((nb, nd))
    return {ax for ax, d in visited.items() if d <= speed}

def hex_distance(a, b):
    aq, ar = a; bq, br = b
    x1, z1 = aq, -aq - ar
    x2, z2 = bq, -bq - br
    y1, y2 = ar, br
    return int((abs(x1-x2) + abs(y1-y2) + abs(z1-z2)) / 2)

def cube_lerp(a, b, t):
    ax, ay, az = a; bx, by, bz = b
    return (ax + (bx-ax)*t, ay + (by-ay)*t, az + (bz-az)*t)

def hex_linedraw(a, b):
    N = hex_distance(a, b)
    ac = axial_to_cube(*a); bc = axial_to_cube(*b)
    out = []
    for i in range(0, N+1):
        t = 0 if N == 0 else i / N
        rx, ry, rz = cube_round(*cube_lerp(ac, bc, t))
        out.append((int(rx), int(rz)))
    return out

def los_clear(a, b, obstacles):
    if a == b:
        return True
    line = hex_linedraw(a, b)
    inner = line[1:-1]
    return all(h not in obstacles for h in inner)
