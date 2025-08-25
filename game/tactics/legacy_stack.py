from dataclasses import dataclass
import random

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

def atk_def_multiplier(atk: int, df: int) -> float:
    diff = atk - df
    mult = 1.0 + 0.05 * diff
    return max(0.3, min(3.0, mult))

def roll_damage(rng: random.Random, s: Stack) -> int:
    if s.count <= 0:
        return 0
    return rng.randint(s.dmg_min, s.dmg_max) * s.count

def resolve_melee(
    rng: random.Random,
    att: Stack,
    dfn: Stack,
    att_df_bonus: int = 0,
    dfn_df_bonus: int = 0,
    dmg_mult_to_def: float = 1.0,
    dmg_mult_to_att: float = 1.0,
):
    eff_def = dfn.df + dfn_df_bonus
    eff_att_def = att.df + att_df_bonus

    dmg_raw = roll_damage(rng, att)
    dmg = int(dmg_raw * atk_def_multiplier(att.atk, eff_def) * dmg_mult_to_def)
    k_def, _ = divmod(dmg, max(1, dfn.hp_per))
    dfn.count = max(0, dfn.count - k_def)

    ret_dmg = 0
    k_att = 0
    if dfn.count > 0 and dfn.retaliations > 0 and not att.ranged:
        dfn.retaliations -= 1
        ret_raw = roll_damage(rng, dfn)
        ret_dmg = int(ret_raw * atk_def_multiplier(dfn.atk, eff_att_def) * dmg_mult_to_att)
        k_att, _ = divmod(ret_dmg, max(1, att.hp_per))
        att.count = max(0, att.count - k_att)
    return dmg, ret_dmg, k_def, k_att
