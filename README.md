# Strawberry Girl Desktop Pet

An interactive, high-resolution Python & Tkinter desktop pet (`Ichigo`) with zero heavy framework dependencies (uses standard library `tkinter`, `winsound`, and `Pillow`).

## Features
- **High-Resolution Chibi Character & Pixel Pets**: Smooth cel-shaded Strawberry Girl (`assets/girl/`) plus selectable Pixel Cat and Shiba Inu (`sprites.py`).
- **Articulated 20 FPS Animations & 50 FPS Physics**: Alternating leg/arm walk cycle, dance, jump arcs, held sway, sleeping, eating, and focus mode (`pet.py`).
- **Desktop Interactions**: Click & drag, pet for hearts, perch on top of active windows, resize (`150px` / `200px` / `250px`), and throw strawberries/snowballs.
- **Care, Pomodoro & To-Do List**: Hunger/happiness/energy stats (`stats.py`), Pomodoro focus timer & reminders (`pomodoro.py`), and a daily To-Do checklist (`todo.py`).
- **Mini-Games Hub**: Play *Strawberry Catch*, *Rock Paper Scissors*, and *Number Guess* (`games.py`).
- **Christmas Mode**: Twinkling desktop Christmas tree (`assets/tree.png`), click-through falling snow, Santa hat overlay, clickable gifts, and *Jingle Bells* chimes (`christmas.py`, `sound.py`).

## Run
```powershell
pip install pillow
python pet.py
```
Or double-click `start_pet.bat`.
