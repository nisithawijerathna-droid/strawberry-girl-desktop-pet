"""Non-blocking cozy sound effects using Windows built-in winsound."""

import threading

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


def _play_notes(notes: list[tuple[int, int]]) -> None:
    if not HAS_WINSOUND:
        return
    for freq, dur in notes:
        try:
            winsound.Beep(freq, dur)
        except RuntimeError:
            pass


def play_effect(kind: str, enabled: bool = True) -> None:
    """Play a gentle chime sequence in a background thread."""
    if not enabled or not HAS_WINSOUND:
        return
    sequences = {
        "pet": [(659, 60), (880, 90)],
        "feed": [(523, 60), (659, 60), (784, 90)],
        "jump": [(587, 50), (880, 80)],
        "dance": [(659, 70), (784, 70), (988, 90)],
        "todo": [(523, 70), (659, 70), (784, 70), (1047, 130)],
        "pomodoro": [(784, 90), (988, 90), (1175, 160)],
        "catch": [(698, 60), (932, 100)],
        "jingle": [(659, 90), (659, 90), (659, 170), (659, 90), (659, 90), (659, 170), (659, 90), (784, 90), (523, 110), (587, 90), (659, 220)],
        "gift": [(523, 60), (659, 60), (784, 60), (1047, 140)],
    }
    notes = sequences.get(kind)
    if notes:
        threading.Thread(target=_play_notes, args=(notes,), daemon=True).start()
