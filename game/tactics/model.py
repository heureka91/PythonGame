from dataclasses import dataclass, field
import random
from typing import List, Set, Tuple, Dict, Optional

Ax = Tuple[int, int]

@dataclass
class Stack:
    unit_id: str
    count: int
    hp_per: int
    atk: int
    df: int
    dmg_min: int
    dmg_max: int
    speed: int
    initiative: int
    ranged: bool
    retaliations: int
    range_max: int = 5

@dataclass
class UnitOnBoard:
    stack: Stack
    pos: Ax
    side: str                   # "player" | "enemy"
    defending: bool = False
    waited_round: int = -1      # egyszer / kör Wait

    def is_alive(self) -> bool:
        return self.stack.count > 0

@dataclass
class Floater:
    text: str
    x: float
    y: float
    ttl: float = 0.9
    vy: float = 40.0

@dataclass
class BattleState:
    rng: random.Random
    passable: Set[Ax]
    obstacles: Set[Ax]
    units: List[UnitOnBoard]
    turn_queue: List[UnitOnBoard]
    current: Optional[UnitOnBoard]
    reachable: Set[Ax]
    phase: str                  # "select" | "act" | "ai"

    # Körkezelés
    round_id: int = 1
    round_anchor_id: Optional[int] = None

    # UI/Debug
    hover_ax: Optional[Ax] = None
    last_msg: str = ""
    floaters: List[Floater] = field(default_factory=list)

    def occupied(self) -> Dict[Ax, UnitOnBoard]:
        return {u.pos: u for u in self.units if u.stack.count > 0}
