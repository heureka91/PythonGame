from game.tactics.stack import Stack, atk_def_multiplier, resolve_melee
import random

def test_atk_def_clamp():
    assert atk_def_multiplier(100, 0) <= 3.0
    assert atk_def_multiplier(0, 100) >= 0.3

def test_resolve_melee_basic():
    rng = random.Random(1)
    a = Stack("A", 10, 10, 6, 5, 1, 3, 4, 8, False, 1)
    d = Stack("D", 10, 10, 5, 5, 1, 3, 4, 8, False, 1)
    dmg, ret, kdef, katt = resolve_melee(rng, a, d)
    assert kdef >= 0 and katt >= 0
