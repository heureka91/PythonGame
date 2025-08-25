import os, re, shutil, sys
from datetime import datetime

def pick(cands):
    for p in cands:
        if os.path.exists(p):
            return p
    return None

CANDIDATES = {
    "controller": ["controller.py", os.path.join("game","tactics","controller.py")],
    "config": ["config.py", os.path.join("game","config.py")],
    "model": ["model.py", os.path.join("game","tactics","model.py")],
    "battle_demo": ["battle_demo.py", os.path.join("game","battle_demo.py")],
    "stack": ["stack.py", os.path.join("game","tactics","stack.py")],
}

paths = {k: pick(v) for k,v in CANDIDATES.items()}

root = os.getcwd()
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_dir = os.path.join(root, f"backup_{stamp}")
os.makedirs(backup_dir, exist_ok=True)

def backup(path):
    if not path: return
    rel = os.path.relpath(path, root)
    dest = os.path.join(backup_dir, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(path, dest)

def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def write(path, txt):
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)

changes = []

# 1) config.py constants
if paths["config"]:
    backup(paths["config"])
    cfg = read(paths["config"])
    if "DEFENDING_DEFENSE_BONUS" not in cfg:
        cfg = cfg.rstrip() + "\n\n# --- Combat tuning / constants ---\nDEFENDING_DEFENSE_BONUS = 5\nDEFENDING_DAMAGE_MULTIPLIER = 0.5\n"
        write(paths["config"], cfg)
        changes.append(f"{paths['config']}: appended DEFENDING_* constants")
    else:
        changes.append(f"{paths['config']}: constants already present (ok)")
else:
    changes.append("config.py not found (skipped)")

# 2) controller.py modifications
if paths["controller"]:
    backup(paths["controller"])
    ctl = read(paths["controller"])
    original = ctl

    ctl = re.sub(
        r"(from\s+\.\.\s*config\s+import\s+)([^\n]+)",
        lambda m: m.group(1) + (m.group(2) + ", DEFENDING_DEFENSE_BONUS, DEFENDING_DAMAGE_MULTIPLIER"
                                if "DEFENDING_DEFENSE_BONUS" not in m.group(2) else m.group(2)),
        ctl, count=1
    )

    ctl = re.sub(r"dfn_df_bonus\s*=\s*5\s*if\s*dfn\.defending\s*else\s*0",
                 "dfn_df_bonus = DEFENDING_DEFENSE_BONUS if dfn.defending else 0", ctl)
    ctl = re.sub(r"dmg_mult\s*=\s*0\.5\s*if\s*dfn\.defending\s*else\s*1\.0",
                 "dmg_mult = DEFENDING_DAMAGE_MULTIPLIER if dfn.defending else 1.0", ctl)

    ctl = re.sub(
        r'(if\s+kind\s*==\s*"move":\s*\n\s*self\.state\.current\.pos\s*=\s*payload)',
        ('if kind == "move":\n'
         '                    self.state.current.pos = payload\n'
         '                    enemies = [u for u in self.state.units if u.side == "player" and u.stack.count > 0]\n'
         '                    if enemies:\n'
         '                        target = min(enemies, key=lambda e: hex_distance(self.state.current.pos, e.pos))\n'
         '                        if target.pos in set(neighbors(self.state.current.pos)):\n'
         '                            self._resolve_attack(self.state.current, target, melee=True)'),
        ctl, count=1
    )

    ctl = re.sub(
        r'(\bs\.turn_queue\.append\(s\.turn_queue\.pop\(0\)\)\s*\n\s*)s\.current\s*=\s*s\.turn_queue\[0\]',
        r'\1s.current = s.turn_queue[0] if s.turn_queue else None',
        ctl, count=1
    )

    if ctl != original:
        write(paths["controller"], ctl)
        changes.append(f"{paths['controller']}: updated imports, numbers, AI move→melee, Wait safety")
    else:
        changes.append(f"{paths['controller']}: no textual change needed (already patched?)")
else:
    changes.append("controller.py not found (skipped)")

for k in ("battle_demo","stack"):
    p = paths[k]
    if p and os.path.exists(p):
        newp = os.path.join(os.path.dirname(p), "legacy_" + os.path.basename(p))
        backup(p)
        try:
            os.replace(p, newp)
            changes.append(f"{p}: renamed to {newp}")
        except Exception as e:
            changes.append(f"{p}: could not rename ({e}); skipping")

print("=== Tactics autopatch ===")
print("Backup saved to:", backup_dir)
for line in changes:
    print("-", line)
print("OK.")
