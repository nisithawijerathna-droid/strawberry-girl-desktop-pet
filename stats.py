"""Care stats, mood evaluation, treats, to-dos, and JSON persistence."""

import json
import os
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Tuple


SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pet_save.json")


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


@dataclass
class PetStats:
    pet_name: str = "Ichigo"
    pet_type: str = "girl"
    pet_size: int = 200
    sound_enabled: bool = True
    sit_on_windows: bool = True
    wellness_nudges: bool = False
    christmas_tree: bool = True
    snow_enabled: bool = True
    santa_hat: bool = True
    hunger: float = 80.0
    happiness: float = 85.0
    energy: float = 90.0
    pomodoros_completed: int = 0
    focus_minutes: int = 0
    todos: List[Dict[str, Any]] = field(default_factory=list)

    def feed(self, amount: float = 25.0, treat_name: str = "snack") -> str:
        if self.hunger >= 98:
            self.happiness = clamp(self.happiness + 4)
            return f"{self.pet_name} is already full, but loved the {treat_name}!"
        self.hunger = clamp(self.hunger + amount)
        self.happiness = clamp(self.happiness + 8)
        return f"Yum! {self.pet_name} enjoyed the {treat_name}!"

    def unlocked_treats(self) -> List[Tuple[str, float]]:
        treats: List[Tuple[str, float]] = [("Fresh Strawberry", 20.0)]
        if self.christmas_tree or self.snow_enabled or self.santa_hat:
            treats.extend([
                ("Hot Cocoa ☕", 28.0),
                ("Gingerbread Cookie 🍪", 30.0),
                ("Candy Cane 🍬", 22.0),
            ])
        if self.pomodoros_completed >= 1:
            treats.append(("Strawberry Shortcake", 30.0))
        if self.pomodoros_completed >= 3:
            treats.append(("Matcha Latte", 35.0))
        if self.pomodoros_completed >= 5:
            treats.append(("Berry Parfait", 45.0))
        return treats

    def pet(self, amount: float = 15.0) -> str:
        self.happiness = clamp(self.happiness + amount)
        return f"{self.pet_name} smiles happily! ♥"

    def rest_tick(self, amount: float = 8.0) -> None:
        self.energy = clamp(self.energy + amount)
        self.hunger = clamp(self.hunger - 0.5)

    def active_tick(self) -> None:
        self.hunger = clamp(self.hunger - 1.2)
        self.happiness = clamp(self.happiness - 0.8)
        self.energy = clamp(self.energy - 0.9)

    def mood(self) -> Tuple[str, str]:
        if self.hunger < 25:
            return ("Hungry", "I'm getting hungry... feed me?")
        if self.energy < 20:
            return ("Sleepy", "So sleepy... *yawn*")
        if self.happiness < 30:
            return ("Lonely", "Play with me or pet me!")
        avg = (self.hunger + self.happiness + self.energy) / 3.0
        if avg >= 80:
            return ("Ecstatic", "Best day ever! ★")
        if avg >= 55:
            return ("Happy", "Feeling great!")
        return ("Content", "Just vibing~")

    def save(self, path: str = SAVE_PATH) -> None:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=2)
        except OSError:
            pass

    @classmethod
    def load(cls, path: str = SAVE_PATH) -> "PetStats":
        if not os.path.exists(path):
            return cls()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_todos = data.get("todos", [])
            todos = [
                {"text": str(t.get("text", "")), "done": bool(t.get("done", False))}
                for t in raw_todos
                if isinstance(t, dict) and t.get("text")
            ]
            return cls(
                pet_name=str(data.get("pet_name", "Ichigo")),
                pet_type=str(data.get("pet_type", "girl")),
                pet_size=int(data.get("pet_size", 200)),
                sound_enabled=bool(data.get("sound_enabled", True)),
                sit_on_windows=bool(data.get("sit_on_windows", True)),
                wellness_nudges=bool(data.get("wellness_nudges", False)),
                christmas_tree=bool(data.get("christmas_tree", True)),
                snow_enabled=bool(data.get("snow_enabled", True)),
                santa_hat=bool(data.get("santa_hat", True)),
                hunger=clamp(float(data.get("hunger", 80.0))),
                happiness=clamp(float(data.get("happiness", 85.0))),
                energy=clamp(float(data.get("energy", 90.0))),
                pomodoros_completed=int(data.get("pomodoros_completed", 0)),
                focus_minutes=int(data.get("focus_minutes", 0)),
                todos=todos,
            )
        except (OSError, ValueError, TypeError):
            return cls()
