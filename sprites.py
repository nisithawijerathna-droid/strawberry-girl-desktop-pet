"""Sprite generator & HD PNG loader for the Desktop Pet."""

import math
import os
import tkinter as tk
from typing import Dict, List

try:
    from PIL import Image, ImageDraw, ImageOps, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Color palettes for the two selectable pets
PALETTES: Dict[str, Dict[str, str]] = {
    "cat": {
        ".": "",         # Transparent
        "O": "#2B2129",  # Dark outline
        "B": "#FFB36B",  # Warm orange fur
        "S": "#E88D48",  # Shaded orange fur / stripes
        "W": "#FFF5EB",  # Cream belly / muzzle / paws
        "P": "#FF8FA3",  # Pink inner ear / nose / blush
        "E": "#1E1B24",  # Eye dark
        "H": "#FFFFFF",  # Eye highlight
        "G": "#78C8FF",  # Collar / glasses accent
        "C": "#FFD166",  # Bell / gold accent
        "F": "#FF6B6B",  # Heart / fish accent
        "Z": "#A5B4FC",  # Sleep Zzz
    },
    "shiba": {
        ".": "",         # Transparent
        "O": "#2E231D",  # Dark outline
        "B": "#E9A258",  # Shiba tan fur
        "S": "#C97D38",  # Shaded tan fur
        "W": "#FFF8F0",  # Cream cheeks / belly / paws
        "P": "#FF8FA3",  # Pink tongue / blush / inner ear
        "E": "#1E1B24",  # Eye dark
        "H": "#FFFFFF",  # Eye highlight
        "G": "#5EEAD4",  # Teal collar / glasses accent
        "C": "#FFD166",  # Bell / gold accent
        "F": "#FF6B6B",  # Heart / treat accent
        "Z": "#A5B4FC",  # Sleep Zzz
    },
    "girl": {
        ".": "",         # Transparent
        "O": "#3B2828",  # Soft dark brown outline
        "R": "#FF5C6C",  # Strawberry red
        "L": "#7ED975",  # Strawberry leaf green
        "B": "#8D624E",  # Warm brown bob hair
        "S": "#6E4939",  # Hair shadow
        "K": "#FFF0E5",  # Fair peach skin
        "P": "#FF9EAA",  # Rosy blush / heart / smile
        "E": "#4A2C23",  # Big brown eyes
        "H": "#FFFFFF",  # Eye highlight / white collar & socks
        "V": "#D8C3F8",  # Pastel lavender dress
        "M": "#B8EBD0",  # Mint green apron
        "T": "#D49B6A",  # Woven basket tan
        "G": "#78C8FF",  # Focus glasses
        "Z": "#A5B4FC",  # Sleep Zzz
    },
}


def _pad_grid(rows: List[str], width: int = 32, height: int = 32) -> List[str]:
    """Ensure every sprite grid is exactly width x height."""
    padded = [r.ljust(width, ".")[:width] for r in rows[:height]]
    while len(padded) < height:
        padded.append("." * width)
    return padded


# Base 32x32 sitting/standing head+body template helpers
_HEAD_NORMAL = [
    "....OOO..................OOO....",
    "...OBBBO................OBBBO...",
    "..OBPPBBO..............OBBPPBO..",
    "..OBPPPBOOOOOOOOOOOOOOOOBPPPBO..",
    "..OBPPBBBBBBSSSSSSBBBBBBBBPPBO..",
    "..OBBBBBBBBBSSSSSSBBBBBBBBBBBO..",
    ".OBBBBBBBBBBBBBBBBBBBBBBBBBBBBO.",
    ".OBBBBBBBBBBBBBBBBBBBBBBBBBBBBO.",
    "OBBBBBEEEEBBBBBBBBBBBBEEEEBBBBBO",
    "OBBBBEHHHHBBBBBBBBBBBBEHHHHEBBBO",
    "OBBBBEHEEEBBBBBBBBBBBBEHEEEEBBBO",
    "OBBBBEHEEEBBBBBBBBBBBBEHEEEEBBBO",
    "OBPPBBOEEOBBWWWPWWWWBBBOEEOBPPBO",
    "OBPPBBWWWWWWWWWPWWWWWWWWWWWWPPBO",
    ".OBBBBBWWWWWWWWPWWWWWWWWWWWWWBO.",
    ".OBBBBBWWWWWWOOOOOWWWWWWWWWBBBO.",
    "..OOBBBBWWWWWWWWWWWWWWWWBBBBOO..",
    "...OOOBBBBBBBBBBBBBBBBBBBBOOO...",
]

_HEAD_HAPPY = [
    "....OOO..................OOO....",
    "...OBBBO................OBBBO...",
    "..OBPPBBO..............OBBPPBO..",
    "..OBPPPBOOOOOOOOOOOOOOOOBPPPBO..",
    "..OBPPBBBBBBSSSSSSBBBBBBBBPPBO..",
    "..OBBBBBBBBBSSSSSSBBBBBBBBBBBO..",
    ".OBBBBBBBBBBBBBBBBBBBBBBBBBBBBO.",
    ".OBBBBBBBBBBBBBBBBBBBBBBBBBBBBO.",
    "OBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBO",
    "OBBBBBOOOOBBBBBBBBBBBBOOOOBBBBBO",
    "OBBBBOOOOOOBBBBBBBBBBOOOOOOBBBBO",
    "OBBBBO....OBBBBBBBBBBO....OBBBBO",
    "OBPPBBWWWWWWWWWPWWWWWWWWWWWWPPBO",
    "OBPPBBWWWWWWWWWPWWWWWWWWWWWWPPBO",
    ".OBBBBBWWWWWWWWPWWWWWWWWWWWWWBO.",
    ".OBBBBBWWWWWWOOOOOWWWWWWWWWBBBO.",
    "..OOBBBBWWWWWWWWWWWWWWWWBBBBOO..",
    "...OOOBBBBBBBBBBBBBBBBBBBBOOO...",
]

_HEAD_FOCUS = [
    "....OOO..................OOO....",
    "...OBBBO................OBBBO...",
    "..OBPPBBO..............OBBPPBO..",
    "..OBPPPBOOOOOOOOOOOOOOOOBPPPBO..",
    "..OBPPBBBBBBSSSSSSBBBBBBBBPPBO..",
    "..OBBBBBBBBBSSSSSSBBBBBBBBBBBO..",
    ".OBBBBBBBBBBBBBBBBBBBBBBBBBBBBO.",
    ".OBBGGGGGGGGGGBBBBGGGGGGGGGGBBO.",
    "OBBGGEEEEGGGGGGGGGGGGGEEEEGGGBBO",
    "OBBGEHHHHGGGGGGGGGGGGGEHHHHEGBBO",
    "OBBGEHEEEGGGGGGGGGGGGGEHEEEEGBBO",
    "OBBGGEEEEGGGGGGGGGGGGGGEEEEGGBBO",
    "OBPPGGGGGGGGWWWPWWWWGGGGGGGGPPBO",
    "OBPPBBWWWWWWWWWPWWWWWWWWWWWWPPBO",
    ".OBBBBBWWWWWWWWPWWWWWWWWWWWWWBO.",
    ".OBBBBBWWWWWWOOOOOWWWWWWWWWBBBO.",
    "..OOBBBBWWWWWWWWWWWWWWWWBBBBOO..",
    "...OOOBBBBBBBBBBBBBBBBBBBBOOO...",
]

_BODY_IDLE_1 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBOO..",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OWWWWO..OWWWWWWO..OWWWWO....",
    "....OWWWWO..OWWWWWWO..OWWWWO....",
    "....OOOOOO..OOOOOOOO..OOOOOO....",
]

_BODY_IDLE_2 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBOS",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBOO",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBOO",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBOO..",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OWWWWO..OWWWWWWO..OWWWWO....",
    "....OWWWWO..OWWWWWWO..OWWWWO....",
    "....OOOOOO..OOOOOOOO..OOOOOO....",
]

_BODY_WALK_1 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    ".OOBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "OOBBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "OO.OBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "....OOBBBBBBWWWWWWWWBBBBBBBBOO..",
    "...OBBBBO....OBBBBO....OBBBBO...",
    "..OBBBBO.....OBBBBO.....OBBBBO..",
    "..OWWWWO.....OWWWWO.....OWWWWO..",
    "..OOOOOO.....OOOOOO.....OOOOOO..",
    "................................",
]

_BODY_WALK_2 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    ".OOBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "OOBBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "OO.OBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "....OOBBBBBBWWWWWWWWBBBBBBBBOO..",
    ".....OBBBBO..OBBBBO..OBBBBO.....",
    ".....OWWWWO..OBBBBO..OWWWWO.....",
    ".....OOOOOO..OWWWWO..OOOOOO.....",
    ".............OOOOOO.............",
    "................................",
]

_BODY_HELD = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "..OOWWOBBBBBWWWCCWWWBBBBBOWWOO..",
    ".OWWWWOOBBBBWWWWWWWWBBBBOOWWWWO.",
    ".OOOOOOOBBBBWWWWWWWWBBBBOOOOOOO.",
    ".......OBBBBWWWWWWWWBBBBO.......",
    ".......OBBBBWWWWWWWWBBBBO.......",
    ".......OBBBBWWWWWWWWBBBBO.......",
    ".......OOBBBWWWWWWWWBBBOO.......",
    "........OBBBBO....OBBBBO........",
    "........OBBBBO....OBBBBO........",
    "........OBBBBO....OBBBBO........",
    "........OWWWWO....OWWWWO........",
    "........OWWWWO....OWWWWO........",
    "........OOOOOO....OOOOOO........",
]

_BODY_EAT_1 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBOO..",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OWWWWO..OWWWWWWO.OFFFFFFO...",
    "....OOOOOO..OOOOOOO.OGGGGGGGGO..",
    "....................OGGGGGGGGO..",
    ".....................OOOOOOOO...",
    "................................",
]

_BODY_EAT_2 = [
    "....OBBGGGGGGGGCCGGGGGGGGGBBO...",
    "...OBBBBBBBBBWWCCWWBBBBBBBBBBO..",
    "...OBBBBBBBBWWWWWWWWBBBBBBBBBO..",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OBBBBBBBBBWWWWWWWWBBBBBBBBBBO.",
    "..OOBBBBBBBBWWWWWWWWBBBBBBBBBOO.",
    "...OOBBBBBBBWWWWWWWWBBBBBBBBOO..",
    "....OBBBBO..OBBBBBBO..OBBBBO....",
    "....OWWWWO..OWWWWWWO...FFFF.....",
    "....OOOOOO..OOOOOOO.OGGGGGGGGO..",
    "....................OGGGGGGGGO..",
    ".....................OOOOOOOO...",
    "................................",
]

_SLEEP_1 = [
    "................................",
    "......................ZZZZ......",
    "........................Z.......",
    ".......................Z........",
    "......................ZZZZ......",
    "................ZZZ.............",
    ".................Z..............",
    "................ZZZ.............",
    "................................",
    ".....OOO..........OOO...........",
    "....OBPPO........OPPBO..........",
    "...OBPPBOOOOOOOOOOBPPBO.........",
    "...OBBBBBBBBBBBBBBBBBBO.........",
    "..OBBBBBBBBBBBBBBBBBBBBO........",
    "..OBBBBOOOOBBBBBBOOOOBBO........",
    "..OBPPWWWWWWWPWWWWWWWPPBO.......",
    "...OBBBBBWWWWWWWWWWWBBBBOOO.....",
    "..OOBBBBBBBBBBBBBBBBBBBBBBBOO...",
    ".OOBBBBBBBBBBBBBBBBBBBBBBBBBBO..",
    "OOBBBBBBBBBWWWWWWWWWWBBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OOBBBBBBBBWWWWWWWWWWWWBBBBBBBOO.",
    ".OOBBBBBBBBBBBBBBBBBBBBBBBBBBOO.",
    "..OOOOOOOOOOOOOOOOOOOOOOOOOOOO..",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
]

_SLEEP_2 = [
    ".......................ZZZZ.....",
    ".........................Z......",
    "........................Z.......",
    ".......................ZZZZ.....",
    "................................",
    ".................ZZZ............",
    "..................Z.............",
    ".................ZZZ............",
    "................................",
    ".....OOO..........OOO...........",
    "....OBPPO........OPPBO..........",
    "...OBPPBOOOOOOOOOOBPPBO.........",
    "...OBBBBBBBBBBBBBBBBBBO.........",
    "..OBBBBBBBBBBBBBBBBBBBBO........",
    "..OBBBBOOOOBBBBBBOOOOBBO........",
    "..OBPPWWWWWWWPWWWWWWWPPBO.......",
    "...OBBBBBWWWWWWWWWWWBBBBOOO.....",
    "..OOBBBBBBBBBBBBBBBBBBBBBBBOO...",
    ".OOBBBBBBBBBBBBBBBBBBBBBBBBBBO..",
    "OOBBBBBBBBBWWWWWWWWWWBBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OBBBBBBBBBWWWWWWWWWWWWBBBBBBBBO.",
    "OOBBBBBBBBWWWWWWWWWWWWBBBBBBBOO.",
    ".OOBBBBBBBBBBBBBBBBBBBBBBBBBBOO.",
    "..OOOOOOOOOOOOOOOOOOOOOOOOOOOO..",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
]

# Bounce offset for happy_2 / idle_2 / eat_2
_EMPTY_ROW = "................................"

SPRITE_GRIDS: Dict[str, List[str]] = {
    "idle_1": _pad_grid(_HEAD_NORMAL + _BODY_IDLE_1),
    "idle_2": _pad_grid([_EMPTY_ROW] + _HEAD_NORMAL + _BODY_IDLE_2[:-1]),
    "walk_1": _pad_grid(_HEAD_NORMAL + _BODY_WALK_1),
    "walk_2": _pad_grid([_EMPTY_ROW] + _HEAD_NORMAL + _BODY_WALK_2[:-1]),
    "happy_1": _pad_grid(_HEAD_HAPPY + _BODY_IDLE_1),
    "happy_2": _pad_grid([_EMPTY_ROW] + _HEAD_HAPPY + _BODY_IDLE_1[:-1]),
    "held": _pad_grid(_HEAD_NORMAL + _BODY_HELD),
    "sleep_1": _pad_grid(_SLEEP_1),
    "sleep_2": _pad_grid(_SLEEP_2),
    "eat_1": _pad_grid(_HEAD_HAPPY + _BODY_EAT_1),
    "eat_2": _pad_grid([_EMPTY_ROW] + _HEAD_NORMAL + _BODY_EAT_2[:-1]),
    "focus": _pad_grid(_HEAD_FOCUS + _BODY_IDLE_1),
}

# --- Chibi Strawberry Girl 32x32 sprites ---
_GIRL_HEAD_NORMAL = [
    "...............LLL..............",
    "..............OLLLO.............",
    ".............ORRRRRO............",
    "............ORHHRRRRO...........",
    ".........OOOOORRRRROOOOO........",
    ".......OOBBBBBBBBBBBBBBBBO......",
    "......OBBBBBBBBBBBBBBBBBBBBO....",
    ".....OBBBBBBBBBBBBBBBBBBBBBBO...",
    "....OBBBBBBSSSSBBBBSSSSBBBBBBO..",
    "....OBBBBBBSKKKKKKKKKKSBBBBBBO..",
    "...OBBBBBBSKKKKKKKKKKKKSBBBBBBO.",
    "...OBBBBBSKKEEEKKKKKEEEKKSBBBBO.",
    "...OBBBBBSKKEHHKKKKEHHKKSBBBBBO.",
    "...OBBBBBSKKEEEKKKKKEEEKKSBBBBO.",
    "...OBBBBBKKPPKKKKKKKKPPKKBBBBBO.",
    "...OBBBBBKKKKKKKPPKKKKKKKBBBBBO.",
    "....OOBBBKKKKKKKKKKKKKKKKBBBOO..",
    ".....OOBBBKKKKKKKKKKKKKKBBBOO...",
]

_GIRL_HEAD_HAPPY = [
    "...............LLL..............",
    "..............OLLLO.............",
    ".............ORRRRRO............",
    "............ORHHRRRRO...........",
    ".........OOOOORRRRROOOOO........",
    ".......OOBBBBBBBBBBBBBBBBO......",
    "......OBBBBBBBBBBBBBBBBBBBBO....",
    ".....OBBBBBBBBBBBBBBBBBBBBBBO...",
    "....OBBBBBBSSSSBBBBSSSSBBBBBBO..",
    "....OBBBBBBSKKKKKKKKKKSBBBBBBO..",
    "...OBBBBBBSKKKKKKKKKKKKSBBBBBBO.",
    "...OBBBBBSKKOOOKKKKOOOKKSBBBBBO.",
    "...OBBBBBSKO...KKKK...OKSBBBBBO.",
    "...OBBBBBSKKKKKKKKKKKKKKSBBBBBO.",
    "...OBBBBBKKPPKKKKKKKKPPKKBBBBBO.",
    "...OBBBBBKKKKKKKPPKKKKKKKBBBBBO.",
    "....OOBBBKKKKKKKKKKKKKKKKBBBOO..",
    ".....OOBBBKKKKKKKKKKKKKKBBBOO...",
]

_GIRL_HEAD_FOCUS = [
    "...............LLL..............",
    "..............OLLLO.............",
    ".............ORRRRRO............",
    "............ORHHRRRRO...........",
    ".........OOOOORRRRROOOOO........",
    ".......OOBBBBBBBBBBBBBBBBO......",
    "......OBBBBBBBBBBBBBBBBBBBBO....",
    ".....OBBBBBBBBBBBBBBBBBBBBBBO...",
    "....OBBBBBBSSSSBBBBSSSSBBBBBBO..",
    "....OBBBBBBSKKKKKKKKKKSBBBBBBO..",
    "...OBBBBBBSGGGGGGGGGGGGSBBBBBBO.",
    "...OBBBBBSGKEEEGGGGKEEEGSBBBBBO.",
    "...OBBBBBSGKEHHGGGGKEHHGSBBBBBO.",
    "...OBBBBBSGGEEEGGGGEEEGGSBBBBBO.",
    "...OBBBBBKKPPKKKKKKKKPPKKBBBBBO.",
    "...OBBBBBKKKKKKKPPKKKKKKKBBBBBO.",
    "....OOBBBKKKKKKKKKKKKKKKKBBBOO..",
    ".....OOBBBKKKKKKKKKKKKKKBBBOO...",
]

_GIRL_BODY_IDLE = [
    ".........OOOHHHHHHHHHOOO........",
    "........OVVVOMMMMMMMMOVVVO......",
    ".......OVVVVOMMMPMMMOVVVVVO.....",
    ".......OVVVVOMMMMMMMMOVVVVO.....",
    "........OOKKOMMMMMMMOKKO........",
    ".........OKKOMRLRLRMOKKO........",
    "........OVVVOTTTTTTTOVVVO.......",
    ".......OVVVVOTTTTTTTOVVVVO......",
    ".......OOOOOOTTTTTTTOOOOOO......",
    "..........OKKO....OKKO..........",
    "..........OHHO....OHHO..........",
    "..........OHHO....OHHO..........",
    "..........OBBO....OBBO..........",
    "..........OOOO....OOOO..........",
]

_GIRL_BODY_WALK_1 = [
    ".........OOOHHHHHHHHHOOO........",
    "........OVVVOMMMMMMMMOVVVO......",
    ".......OVVVVOMMMPMMMOVVVVVO.....",
    ".......OVVVVOMMMMMMMMOVVVVO.....",
    "........OOKKOMMMMMMMOKKO........",
    ".........OKKOMMMMMMMOKKO........",
    "........OVVVOMMMMMMMOVVVO.......",
    ".......OVVVVOMMMMMMMOVVVVO......",
    ".......OOOOOOOOOOOOOOOOOOO......",
    ".........OKKO......OKKO.........",
    "........OHHO........OHHO........",
    "........OBBO........OBBO........",
    "........OOOO........OOOO........",
    "................................",
]

_GIRL_BODY_WALK_2 = [
    ".........OOOHHHHHHHHHOOO........",
    "........OVVVOMMMMMMMMOVVVO......",
    ".......OVVVVOMMMPMMMOVVVVVO.....",
    ".......OVVVVOMMMMMMMMOVVVVO.....",
    "........OOKKOMMMMMMMOKKO........",
    ".........OKKOMMMMMMMOKKO........",
    "........OVVVOMMMMMMMOVVVO.......",
    ".......OVVVVOMMMMMMMOVVVVO......",
    ".......OOOOOOOOOOOOOOOOOOO......",
    "..........OKKO....OKKO..........",
    "..........OHHO....OHHO..........",
    "..........OBBO....OHHO..........",
    "..........OOOO....OBBO..........",
    "..................OOOO..........",
]

_GIRL_BODY_HELD = [
    "......OO.OOOHHHHHHHHHOOO.OO.....",
    ".....OKKOOVVOMMMMMMMMOVVOKKO....",
    ".....OOOOOVVOMMMPMMMOVVVOOOO....",
    ".........OVVOMMMMMMMMOVVO.......",
    ".........OVVOMMMMMMMMOVVO.......",
    "........OVVVOMMMMMMMMOVVVO......",
    ".......OVVVVOMMMMMMMMOVVVVO.....",
    ".......OOOOOOOOOOOOOOOOOOOO.....",
    "..........OKKO....OKKO..........",
    "..........OHHO....OHHO..........",
    "..........OHHO....OHHO..........",
    "..........OBBO....OBBO..........",
    "..........OOOO....OOOO..........",
    "................................",
]

_GIRL_BODY_EAT = [
    ".........OOOHHHHHHHHHOOO........",
    "........OVVVOMMMMMMMMOVVVO......",
    ".......OVVVVOMMMPMMMOVVVVVO.....",
    ".......OVVVVOMMMMMMMMOVVVVO.....",
    "........OOKKOMMMMMMMOKKO........",
    ".........OKKOMORRRRMOKKO........",
    "........OVVVOTTTTTTTOVVVO.......",
    ".......OVVVVOTTTTTTTOVVVVO......",
    ".......OOOOOOTTTTTTTOOOOOO......",
    "..........OKKO....OKKO..........",
    "..........OHHO....OHHO..........",
    "..........OBBO....OBBO..........",
    "..........OOOO....OOOO..........",
    "................................",
]

_GIRL_SLEEP_1 = [
    "................................",
    "......................ZZZZ......",
    "........................Z.......",
    ".......................Z........",
    "......................ZZZZ......",
    "...............LLL..............",
    "..............OLLLO.............",
    ".............ORRRRRO............",
    ".........OOOOORRRRROOOOO........",
    ".......OOBBBBBBBBBBBBBBBBO......",
    "......OBBBBBBBBBBBBBBBBBBBBO....",
    ".....OBBBBBBSKKKKKKKKKSBBBBBBO..",
    "....OBBBBBBSKKOOKKKKOOKSBBBBBO..",
    "....OBBBBBBKKPPKKKKKKPPKKBBBBO..",
    "....OBBBBBKKKKKKKKKKKKKKKKBBBO..",
    ".....OOBBBBKKKKKKKKKKKKKKBBBOO..",
    "......OOOHHHHHHHHHHHHHHHHOOO....",
    ".....OVVVVOMMMMMMMMMMMMOVVVVO...",
    "....OVVVVVOMMMPMMMMMMMPMOVVVVO..",
    "....OVVVVVOMMMMMMMMMMMMOVVVVVO..",
    ".....OOOOOOOOOOOOOOOOOOOOOOOO...",
    ".......OHHO............OHHO.....",
    ".......OBBO............OBBO.....",
    ".......OOOO............OOOO.....",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
]

_GIRL_SLEEP_2 = [
    ".......................ZZZZ.....",
    ".........................Z......",
    "........................Z.......",
    ".......................ZZZZ.....",
    "................................",
    "...............LLL..............",
    "..............OLLLO.............",
    ".............ORRRRRO............",
    ".........OOOOORRRRROOOOO........",
    ".......OOBBBBBBBBBBBBBBBBO......",
    "......OBBBBBBBBBBBBBBBBBBBBO....",
    ".....OBBBBBBSKKKKKKKKKSBBBBBBO..",
    "....OBBBBBBSKKOOKKKKOOKSBBBBBO..",
    "....OBBBBBBKKPPKKKKKKPPKKBBBBO..",
    "....OBBBBBKKKKKKKKKKKKKKKKBBBO..",
    ".....OOBBBBKKKKKKKKKKKKKKBBBOO..",
    "......OOOHHHHHHHHHHHHHHHHOOO....",
    ".....OVVVVOMMMMMMMMMMMMOVVVVO...",
    "....OVVVVVOMMMPMMMMMMMPMOVVVVO..",
    "....OVVVVVOMMMMMMMMMMMMOVVVVVO..",
    ".....OOOOOOOOOOOOOOOOOOOOOOOO...",
    ".......OHHO............OHHO.....",
    ".......OBBO............OBBO.....",
    ".......OOOO............OOOO.....",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
]

GIRL_SPRITE_GRIDS: Dict[str, List[str]] = {
    "idle_1": _pad_grid(_GIRL_HEAD_NORMAL + _GIRL_BODY_IDLE),
    "idle_2": _pad_grid([_EMPTY_ROW] + _GIRL_HEAD_NORMAL + _GIRL_BODY_IDLE[:-1]),
    "walk_1": _pad_grid(_GIRL_HEAD_NORMAL + _GIRL_BODY_WALK_1),
    "walk_2": _pad_grid([_EMPTY_ROW] + _GIRL_HEAD_NORMAL + _GIRL_BODY_WALK_2[:-1]),
    "happy_1": _pad_grid(_GIRL_HEAD_HAPPY + _GIRL_BODY_IDLE),
    "happy_2": _pad_grid([_EMPTY_ROW] + _GIRL_HEAD_HAPPY + _GIRL_BODY_IDLE[:-1]),
    "held": _pad_grid(_GIRL_HEAD_NORMAL + _GIRL_BODY_HELD),
    "sleep_1": _pad_grid(_GIRL_SLEEP_1),
    "sleep_2": _pad_grid(_GIRL_SLEEP_2),
    "eat_1": _pad_grid(_GIRL_HEAD_HAPPY + _GIRL_BODY_EAT),
    "eat_2": _pad_grid([_EMPTY_ROW] + _GIRL_HEAD_NORMAL + _GIRL_BODY_EAT[:-1]),
    "focus": _pad_grid(_GIRL_HEAD_FOCUS + _GIRL_BODY_IDLE),
}


def build_sprite(
    grid: List[str],
    palette: Dict[str, str],
    scale: int = 4,
    flip_x: bool = False,
) -> tk.PhotoImage:
    """Render a 32x32 character-grid sprite into a crisp scaled tk.PhotoImage."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    img = tk.PhotoImage(width=width * scale, height=height * scale)

    for y, row in enumerate(grid):
        src_row = row[::-1] if flip_x else row
        for x, ch in enumerate(src_row):
            color = palette.get(ch, "")
            if not color:
                continue
            x0 = x * scale
            y0 = y * scale
            img.put(color, to=(x0, y0, x0 + scale, y0 + scale))
    return img


def _make_santa_hat(target_w: int) -> Image.Image:
    """Render a smooth supersampled mini Santa hat in RGBA."""
    s = 2
    w, h = target_w * s, int(target_w * 0.72) * s
    hat = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(hat)
    # Red velvet cone tilted slightly left
    d.polygon(
        [(int(w * 0.18), int(h * 0.72)), (int(w * 0.56), int(h * 0.08)), (int(w * 0.86), int(h * 0.72))],
        fill=(235, 58, 72, 255),
        outline=(59, 40, 40, 255),
    )
    # Drooping tip to the left
    d.polygon(
        [(int(w * 0.56), int(h * 0.08)), (int(w * 0.22), int(h * 0.26)), (int(w * 0.42), int(h * 0.36))],
        fill=(215, 45, 58, 255),
        outline=(59, 40, 40, 255),
    )
    # White fluffy brim
    d.rounded_rectangle(
        [int(w * 0.10), int(h * 0.64), int(w * 0.90), int(h * 0.90)],
        radius=int(h * 0.13),
        fill=(255, 250, 246, 255),
        outline=(59, 40, 40, 255),
        width=2,
    )
    # White pom-pom
    pr = int(w * 0.10)
    px, py = int(w * 0.20), int(h * 0.28)
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(255, 250, 246, 255), outline=(59, 40, 40, 255), width=2)
    return hat.resize((target_w, int(target_w * 0.72)), Image.Resampling.LANCZOS)


def _load_hd_girl_frames(scale_height: int = 200, santa_hat: bool = False) -> Dict[str, Dict[str, tk.PhotoImage]]:
    """Load high-resolution PNG sprites and synthesize smooth 12-frame sinusoidal animations."""
    assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "girl")
    base_files = {
        "idle": "idle.png",
        "walk": "walk.png",
        "sleep": "sleep.png",
        "focus": "focus.png",
    }

    loaded: Dict[str, Image.Image] = {}
    hat_img = _make_santa_hat(max(34, int(scale_height * 0.24))) if santa_hat else None
    for key, fname in base_files.items():
        path = os.path.join(assets_dir, fname)
        im = Image.open(path).convert("RGBA")
        if im.height != scale_height:
            tw = max(1, int(round(im.width * (scale_height / im.height))))
            im = im.resize((tw, scale_height), Image.Resampling.LANCZOS)
        if hat_img is not None:
            hx = int(im.width * 0.18) if key != "sleep" else int(im.width * 0.24)
            hy = int(im.height * 0.02) if key != "sleep" else int(im.height * 0.08)
            im.alpha_composite(hat_img, (hx, hy))
        loaded[key] = im

    def _clean_alpha(im: Image.Image) -> Image.Image:
        r, g, b, a = im.split()
        a = a.point(lambda p: 255 if p >= 128 else 0)
        return Image.merge("RGBA", (r, g, b, a))

    def _pose(
        im: Image.Image,
        dy: int = 0,
        angle: float = 0.0,
        sx: float = 1.0,
        sy: float = 1.0,
    ) -> Image.Image:
        pad_x = 26
        pad_top = 28
        pad_bot = 6
        work = Image.new("RGBA", (im.width + pad_x * 2, im.height + pad_top + pad_bot), (0, 0, 0, 0))
        if sx != 1.0 or sy != 1.0:
            nw = max(1, int(round(im.width * sx)))
            nh = max(1, int(round(im.height * sy)))
            scaled = im.resize((nw, nh), Image.Resampling.LANCZOS)
        else:
            scaled = im
        px = (work.width - scaled.width) // 2
        py = work.height - pad_bot - scaled.height + dy
        work.paste(scaled, (px, max(0, py)))
        if angle != 0.0:
            work = work.rotate(
                angle,
                resample=Image.Resampling.BICUBIC,
                expand=False,
                center=(work.width // 2, work.height - pad_bot),
            )
        return _clean_alpha(work)

    def _rig_walk(
        im: Image.Image,
        left_dx: int,
        left_dy: int,
        left_ang: float,
        right_dx: int,
        right_dy: int,
        right_ang: float,
        left_arm_ang: float = 0.0,
        right_arm_ang: float = 0.0,
        body_dy: int = 0,
        body_ang: float = 0.0,
        torso_shear: float = 0.0,
    ) -> Image.Image:
        """Articulate legs and arms behind the dress/sleeves for realistic walk, dance, and happy."""
        w, h = im.size
        pad_x = 26
        pad_top = 28
        pad_bot = 6
        split_y = int(h * 0.85)
        split_x = int(w * 0.53)
        overlap = 6

        arm_y0 = int(h * 0.595)   # ~131
        arm_y1 = int(h * 0.722)   # ~159
        l_arm_x1 = int(w * 0.275) # ~32
        r_arm_x0 = int(w * 0.76)  # ~89

        upper = im.crop((0, 0, w, split_y)).copy()
        left_arm = im.crop((0, arm_y0, l_arm_x1, arm_y1))
        right_arm = im.crop((r_arm_x0, arm_y0, w, arm_y1))

        # Clear outer arm pixels from upper body so articulated arms move freely behind sleeves
        upx = upper.load()
        l_cut = int(w * 0.248)    # ~29
        r_cut = int(w * 0.785)    # ~92
        for ay in range(arm_y0, min(arm_y1, upper.height)):
            for ax in range(0, l_cut):
                upx[ax, ay] = (0, 0, 0, 0)
            for ax in range(r_cut, w):
                upx[ax, ay] = (0, 0, 0, 0)

        left_leg = im.crop((0, split_y - overlap, split_x, h))
        right_leg = im.crop((split_x, split_y - overlap, w, h))

        canvas = Image.new("RGBA", (w + pad_x * 2, h + pad_top + pad_bot), (0, 0, 0, 0))

        def _place_leg(leg: Image.Image, base_x: int, dx: int, dy: int, ang: float) -> None:
            lw, lh = leg.size
            lpad = 16
            lbox = Image.new("RGBA", (lw + lpad * 2, lh + lpad * 2), (0, 0, 0, 0))
            lbox.paste(leg, (lpad, lpad))
            if abs(ang) > 0.1:
                lbox = lbox.rotate(
                    ang,
                    resample=Image.Resampling.BICUBIC,
                    expand=False,
                    center=(lpad + lw // 2, lpad + overlap),
                )
            px = pad_x + base_x - lpad + dx
            py = pad_top + (split_y - overlap) - lpad + dy + body_dy // 2
            canvas.alpha_composite(lbox, (px, max(0, py)))

        _place_leg(left_leg, 0, left_dx, left_dy, left_ang)
        _place_leg(right_leg, split_x, right_dx, right_dy, right_ang)

        # Place upper body + arms together on a layer so body_ang/shear moves them together
        ubox = Image.new("RGBA", (w + pad_x * 2, h + pad_top + pad_bot), (0, 0, 0, 0))
        arm_layer = Image.new("RGBA", (w + pad_x * 2, h + pad_top + pad_bot), (0, 0, 0, 0))

        def _paste_arm_on(layer: Image.Image, arm: Image.Image, base_x: int, pivot_x: int, ang: float) -> None:
            aw, ah = arm.size
            apad = 18
            abox = Image.new("RGBA", (aw + apad * 2, ah + apad * 2), (0, 0, 0, 0))
            abox.paste(arm, (apad, apad))
            if abs(ang) > 0.1:
                abox = abox.rotate(
                    ang,
                    resample=Image.Resampling.BICUBIC,
                    expand=False,
                    center=(apad + pivot_x, apad + 6),
                )
            px = pad_x + base_x - apad
            py = pad_top + arm_y0 - apad + body_dy
            layer.alpha_composite(abox, (max(0, px), max(0, py)))

        _paste_arm_on(arm_layer, left_arm, 0, l_arm_x1 - 4, left_arm_ang)
        _paste_arm_on(arm_layer, right_arm, r_arm_x0, 4, right_arm_ang)

        ubox.alpha_composite(arm_layer, (0, 0))
        torso_layer = Image.new("RGBA", (w + pad_x * 2, h + pad_top + pad_bot), (0, 0, 0, 0))
        torso_layer.paste(upper, (pad_x, pad_top + body_dy))
        ubox.alpha_composite(torso_layer, (0, 0))

        if abs(torso_shear) > 0.001:
            ubox = ubox.transform(
                ubox.size,
                Image.Transform.AFFINE,
                (1.0, torso_shear, -torso_shear * (pad_top + split_y), 0.0, 1.0, 0.0),
                resample=Image.Resampling.BICUBIC,
            )
        if abs(body_ang) > 0.1:
            ubox = ubox.rotate(
                body_ang,
                resample=Image.Resampling.BICUBIC,
                expand=False,
                center=(pad_x + w // 2, pad_top + split_y),
            )
        canvas.alpha_composite(ubox, (0, 0))
        return _clean_alpha(canvas)

    idle, walk, sleep, focus = loaded["idle"], loaded["walk"], loaded["sleep"], loaded["focus"]
    n_frames = 12
    pose_map: Dict[str, Image.Image] = {}

    for i in range(n_frames):
        t = 2.0 * math.pi * (i / n_frames)
        s = math.sin(t)
        c = math.cos(t)
        beat = abs(math.sin(t))

        # Smooth breathing idle
        pose_map[f"idle_{i}"] = _pose(idle, sx=1.0 + 0.014 * s, sy=1.0 - 0.014 * s)

        # Accurate articulated 2-leg + opposite-arm-swing walk cycle
        l_swing = s
        r_swing = -s
        pose_map[f"walk_{i}"] = _rig_walk(
            walk,
            left_dx=int(round(l_swing * 5)),
            left_dy=-max(0, int(round(l_swing * 5))),
            left_ang=l_swing * 10.0,
            right_dx=int(round(r_swing * 5)),
            right_dy=-max(0, int(round(r_swing * 5))),
            right_ang=r_swing * 10.0,
            left_arm_ang=-s * 16.0,   # opposite to left leg
            right_arm_ang=-s * 16.0,  # opposite to right leg (symmetric rotation direction)
            body_dy=-int(round(abs(c) * 4)),
            body_ang=1.8 * s,
            torso_shear=0.02 * s,
        )

        # Joyful happy bounce with cheering raised/waving arms
        pose_map[f"happy_{i}"] = _rig_walk(
            walk,
            left_dx=0,
            left_dy=0,
            left_ang=0.0,
            right_dx=0,
            right_dy=0,
            right_ang=0.0,
            left_arm_ang=-18.0 - 12.0 * s,
            right_arm_ang=18.0 + 12.0 * s,
            body_dy=-int(round(beat * 11)),
            body_ang=4.0 * s,
        )

        # Rhythmic 2-step articulated dance with expressive arm wave + hip/torso groove
        pose_map[f"dance_{i}"] = _rig_walk(
            walk,
            left_dx=int(round(s * 3)),
            left_dy=-max(0, int(round(s * 6))),
            left_ang=s * 8.0,
            right_dx=int(round(-s * 3)),
            right_dy=-max(0, int(round(-s * 6))),
            right_ang=-s * 8.0,
            left_arm_ang=-12.0 + 22.0 * s,
            right_arm_ang=12.0 + 22.0 * s,
            body_dy=-int(round(abs(math.sin(t * 2.0)) * 7)),
            body_ang=5.0 * s,
            torso_shear=0.04 * s,
        )
        # Jump squash-and-stretch (arc handled by real vy physics)
        pose_map[f"jump_{i}"] = _pose(
            walk,
            sx=1.0 - 0.03 * s,
            sy=1.0 + 0.03 * s,
        )
        # Held pendulum sway
        pose_map[f"held_{i}"] = _pose(walk, angle=6.5 * s)
        # Cozy slow sleep breathing
        pose_map[f"sleep_{i}"] = _pose(sleep, sx=1.0 + 0.022 * s, sy=1.0 - 0.022 * s)
        # Nom-nom eat bounce
        pose_map[f"eat_{i}"] = _pose(
            idle,
            dy=-int(round(abs(s) * 4)),
            sx=1.0 + 0.02 * s,
            sy=1.0 - 0.02 * s,
        )
        # Studious focus breathing
        pose_map[f"focus_{i}"] = _pose(focus, sx=1.0 + 0.01 * s, sy=1.0 - 0.01 * s)

    frames: Dict[str, Dict[str, tk.PhotoImage]] = {"right": {}, "left": {}}
    for name, im in pose_map.items():
        frames["right"][name] = ImageTk.PhotoImage(im)
        frames["left"][name] = ImageTk.PhotoImage(ImageOps.mirror(im))
    return frames


class SpriteBank:
    """Pre-builds and caches all directional sprite frames for the active pet."""

    def __init__(
        self,
        pet_type: str = "girl",
        scale: int = 4,
        girl_height: int = 200,
        santa_hat: bool = False,
    ) -> None:
        self.scale = scale
        self.girl_height = girl_height
        self.santa_hat = santa_hat
        self.frames: Dict[str, Dict[str, tk.PhotoImage]] = {}
        self.load_pet(pet_type)

    def set_girl_height(self, girl_height: int) -> None:
        self.girl_height = max(120, min(280, girl_height))
        if self.pet_type == "girl":
            self.load_pet("girl")

    def set_santa_hat(self, enabled: bool) -> None:
        self.santa_hat = enabled
        if self.pet_type == "girl":
            self.load_pet("girl")

    def load_pet(self, pet_type: str) -> None:
        self.pet_type = pet_type if pet_type in PALETTES else "girl"
        if self.pet_type == "girl" and HAS_PIL:
            assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "girl")
            if os.path.exists(os.path.join(assets_dir, "idle.png")):
                self.frames = _load_hd_girl_frames(
                    scale_height=self.girl_height,
                    santa_hat=self.santa_hat,
                )
                return

        palette = PALETTES[self.pet_type]
        grids = GIRL_SPRITE_GRIDS if self.pet_type == "girl" else SPRITE_GRIDS
        self.frames = {"right": {}, "left": {}}
        for name, grid in grids.items():
            self.frames["right"][name] = build_sprite(
                grid, palette, scale=self.scale, flip_x=False
            )
            self.frames["left"][name] = build_sprite(
                grid, palette, scale=self.scale, flip_x=True
            )

    def get(self, name: str, direction: str = "right") -> tk.PhotoImage:
        dir_key = "left" if direction == "left" else "right"
        bank = self.frames[dir_key]
        if name in bank:
            return bank[name]
        # Map 4-frame names (e.g. idle_0..3) back to 2-frame pixel sprites if needed
        if "_" in name:
            base, idx_str = name.rsplit("_", 1)
            if idx_str.isdigit():
                idx2 = (int(idx_str) % 2) + 1
                alt = f"{base}_{idx2}"
                if alt in bank:
                    return bank[alt]
            if base in bank:
                return bank[base]
        return bank.get("idle_0") or bank.get("idle_1")
