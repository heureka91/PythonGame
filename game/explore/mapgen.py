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

def _h_corr(a_x, b_x, y):
    left = min(a_x, b_x)
    right = max(a_x, b_x)
    return Room(left, y, (right - left) + 1, 1)

def _v_corr(x, a_y, b_y):
    bottom = min(a_y, b_y)
    top = max(a_y, b_y)
    return Room(x, bottom, 1, (top - bottom) + 1)

def generate_dungeon(map_w, map_h, max_rooms, min_room_size, max_room_size, seed=None):
    """
    Lentről felfelé rendezett, körmentes "lánc" dungeon.
    Két szoba között EGYETLEN út van (fa, valójában lineáris lánc).
    """
    if seed is not None:
        random.seed(seed)

    rooms = []
    for _ in range(max_rooms * 5):
        if len(rooms) >= max_rooms:
            break
        w = random.randint(min_room_size, max_room_size)
        h = random.randint(min_room_size, max_room_size)
        x = random.randint(1, max(1, map_w - w - 1))
        y = random.randint(1, max(1, map_h - h - 1))
        r = Room(x, y, w, h)
        if not any(r.intersects(o) for o in rooms):
            rooms.append(r)

    if not rooms:
        return [], []

    # Lentről felfelé: a szoba közepének y-ja szerint.
    rooms.sort(key=lambda r: r.center[1])

    # Lánc-folyosók: minden i-1 -> i szoba közt EGY L-alakú út (előbb V, aztán H)
    corridors = []
    for i in range(1, len(rooms)):
        (px, py) = rooms[i-1].center
        (cx, cy) = rooms[i].center
        corridors.append(_v_corr(px, py, cy))
        corridors.append(_h_corr(px, cx, cy))

    return rooms, corridors
