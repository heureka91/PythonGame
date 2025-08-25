import random
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Set

@dataclass
class Room:
    x: int; y: int; w: int; h: int
    tags: Set[str] = field(default_factory=set)
    @property
    def center(self) -> Tuple[int,int]:
        return self.x + self.w // 2, self.y + self.h // 2
    def intersects(self, other: 'Room') -> bool:
        return (self.x < other.x + other.w and self.x + self.w > other.x and
                self.y < other.y + other.h and self.y + self.h > other.y)

def _carve_l_path(a: Tuple[int,int], b: Tuple[int,int]) -> List[Tuple[int,int]]:
    """Manhattan L-út két pont között (előbb V, majd H). Csempelista."""
    (ax, ay), (bx, by) = a, b
    tiles = []
    # függőleges szakasz
    step = 1 if by >= ay else -1
    for y in range(ay, by + step, step):
        tiles.append((ax, y))
    # vízszintes szakasz
    step = 1 if bx >= ax else -1
    for x in range(ax, bx + step, step):
        tiles.append((x, by))
    return tiles

def generate_dungeon(map_w: int, map_h: int, max_rooms: int, min_room_size: int, max_room_size: int, seed=None):
    """
    Szobák + körmentes, csempe-alapú útháló: BOTTOM->TOP lánc.
    Visszaad: rooms (list[Room]), road_tiles (set[(tx,ty)]), events (dict[(tx,ty)]->str)
    """
    if seed is not None:
        random.seed(seed)

    rooms: List[Room] = []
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
        return [], set(), {}

    # Szoba-tagek (hub döntésekhez)
    for r in rooms:
        roll = random.random()
        if roll < 0.25: r.tags.add('fertile')
        elif roll < 0.40: r.tags.add('ore')
        elif roll < 0.48: r.tags.add('ruin')

    rooms.sort(key=lambda r: r.center[1])  # lentről felfelé

    # Útháló csempék (egyedi út – lánc): szobaközpontokat kötjük össze
    road_tiles: Set[Tuple[int,int]] = set()
    # a szobák középcsempéit mindenképp járhatóvá tesszük
    for r in rooms:
        road_tiles.add(r.center)

    for i in range(1, len(rooms)):
        a = rooms[i-1].center
        b = rooms[i].center
        for t in _carve_l_path(a, b):
            road_tiles.add(t)

    # Események a road csempékre (szobaközpontokra nem teszünk)
    events: Dict[Tuple[int,int], str] = {}
    for t in road_tiles:
        if t in (r.center for r in rooms):
            continue
        roll = random.random()
        if roll < 0.08:   events[t] = 'enemy'
        elif roll < 0.11: events[t] = 'loot'

    return rooms, road_tiles, events
