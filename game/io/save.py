from dataclasses import dataclass, asdict
from typing import Dict
import os, json

@dataclass
class SaveState:
    seed: int
    rooms: Dict[str, str]
    resources: Dict[str, int]

DEFAULT_STATE = SaveState(
    seed=1234,
    rooms={"crypt-0": "enemy"},
    resources={"ore": 0, "food": 0, "parts": 0, "gold": 0},
)

def load_state(path: str) -> SaveState:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Backward compatibility
        for k, v in asdict(DEFAULT_STATE).items():
            data.setdefault(k, v)
        return SaveState(**data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_state(path, DEFAULT_STATE)
    return DEFAULT_STATE

def save_state(path: str, state: SaveState) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(state), f, indent=2)
