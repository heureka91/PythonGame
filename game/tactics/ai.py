from typing import Optional, Tuple
from .model import BattleState, UnitOnBoard
from .hex import bfs_reachable, hex_distance, neighbors

def take_turn(state: BattleState):
    me = state.current
    if not me or not me.is_alive(): return "end"
    enemies = [u for u in state.units if u.side=="player" and u.is_alive()]
    if not enemies: return "end"
    target = min(enemies, key=lambda e: hex_distance(me.pos, e.pos))
    # ranged
    if me.stack.ranged:
        d = hex_distance(me.pos, target.pos)
        from .hex import los_clear
        if d <= me.stack.range_max and los_clear(me.pos, target.pos, state.obstacles):
            return ("ranged", target)
    # melee ha szomszéd
    if target.pos in set(neighbors(me.pos)):
        return ("melee", target)
    # lépés közelebb
    occ = set(state.occupied().keys())
    reach = bfs_reachable(me.pos, me.stack.speed, state.passable, occ)
    best, bestd = me.pos, 10**9
    for tile in reach:
        if tile in occ and tile != me.pos: continue
        d = hex_distance(tile, target.pos)
        if d < bestd: best, bestd = tile, d
    if best != me.pos: return ("move", best)
    return "end"
