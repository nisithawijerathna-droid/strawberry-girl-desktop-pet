"""Cozy mini-games window for playing with the Desktop Pet."""

import random
import tkinter as tk
from typing import Callable, List, Optional


class MiniGamesWindow:
    """Floating hub with Strawberry Catch, Rock-Paper-Scissors, and Number Guess."""

    def __init__(
        self,
        root: tk.Tk,
        pet_name: str,
        on_reward: Callable[[float, str, str], None],
    ) -> None:
        self.root = root
        self.pet_name = pet_name
        self.on_reward = on_reward
        self.window: Optional[tk.Toplevel] = None
        self.content: Optional[tk.Frame] = None

        # Catch game state
        self._catch_canvas: Optional[tk.Canvas] = None
        self._catch_running: bool = False
        self._catch_job: Optional[str] = None
        self._basket_x: float = 150.0
        self._catch_score: int = 0
        self._catch_best: int = 0
        self._catch_time: int = 30
        self._catch_tick_count: int = 0
        self._items: List[dict] = []

        # RPS state
        self._rps_wins: int = 0
        self._rps_losses: int = 0
        self._rps_draws: int = 0

        # Number Guess state
        self._secret: int = random.randint(1, 20)
        self._tries: int = 0

    def open(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.lift()
            self.window.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title(f"Play with {self.pet_name}!")
        win.geometry("340x400")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.configure(bg="#FFF8F0")
        win.protocol("WM_DELETE_WINDOW", self._on_close)
        self.window = win

        # Navigation tabs
        nav = tk.Frame(win, bg="#F3E8DC")
        nav.pack(fill="x")
        tab_style = {
            "font": ("Segoe UI", 9, "bold"),
            "relief": "flat",
            "padx": 8,
            "pady": 6,
            "cursor": "hand2",
            "bg": "#F3E8DC",
            "fg": "#2B2129",
        }
        tk.Button(nav, text="🍓 Catch", command=self._show_catch, **tab_style).pack(side="left", expand=True, fill="x")
        tk.Button(nav, text="✊ RPS", command=self._show_rps, **tab_style).pack(side="left", expand=True, fill="x")
        tk.Button(nav, text="🔢 Guess", command=self._show_guess, **tab_style).pack(side="left", expand=True, fill="x")

        self.content = tk.Frame(win, bg="#FFF8F0")
        self.content.pack(fill="both", expand=True, padx=12, pady=10)

        self._show_catch()

    def _on_close(self) -> None:
        self._stop_catch()
        if self.window is not None and self.window.winfo_exists():
            self.window.destroy()
        self.window = None

    def _clear_content(self) -> None:
        self._stop_catch()
        if self.content is not None:
            for child in self.content.winfo_children():
                child.destroy()

    # --- Game 1: Strawberry Catch ---
    def _show_catch(self) -> None:
        self._clear_content()
        if self.content is None:
            return

        tk.Label(
            self.content,
            text="Strawberry Catch",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack()

        info_var = tk.StringVar(value=f"Score: 0  •  Time: 30s  •  Best: {self._catch_best}")
        tk.Label(
            self.content,
            textvariable=info_var,
            font=("Segoe UI", 9, "bold"),
            bg="#FFF8F0",
            fg="#E87548",
        ).pack(pady=(2, 6))

        canvas = tk.Canvas(
            self.content,
            width=300,
            height=240,
            bg="#FFFDF9",
            highlightthickness=1,
            highlightbackground="#E5DDD5",
        )
        canvas.pack()
        self._catch_canvas = canvas
        self._basket_x = 150.0
        basket = canvas.create_text(self._basket_x, 218, text="🧺", font=("Segoe UI", 22))

        def move_mouse(event: tk.Event) -> None:
            self._basket_x = max(24.0, min(276.0, float(event.x)))
            canvas.coords(basket, self._basket_x, 218)

        def move_key(dx: float) -> None:
            self._basket_x = max(24.0, min(276.0, self._basket_x + dx))
            canvas.coords(basket, self._basket_x, 218)

        canvas.bind("<Motion>", move_mouse)
        if self.window is not None:
            self.window.bind("<Left>", lambda _e: move_key(-18))
            self.window.bind("<Right>", lambda _e: move_key(18))

        def start_catch() -> None:
            self._stop_catch()
            for item in self._items:
                canvas.delete(item["id"])
            self._items.clear()
            self._catch_score = 0
            self._catch_time = 30
            self._catch_tick_count = 0
            self._catch_running = True
            info_var.set(f"Score: 0  •  Time: 30s  •  Best: {self._catch_best}")
            tick_catch()

        def tick_catch() -> None:
            if not self._catch_running or self._catch_canvas is None or not self._catch_canvas.winfo_exists():
                return
            self._catch_tick_count += 1

            # Countdown once per second (~30 ticks at 33ms)
            if self._catch_tick_count % 30 == 0:
                self._catch_time -= 1
                if self._catch_time <= 0:
                    self._catch_running = False
                    if self._catch_score > self._catch_best:
                        self._catch_best = self._catch_score
                    info_var.set(f"Time's up! Score: {self._catch_score}  •  Best: {self._catch_best}")
                    if self._catch_score >= 40:
                        self.on_reward(14.0, f"Awesome catch! Score: {self._catch_score}! 🍓", "pomodoro")
                    else:
                        self.on_reward(6.0, f"Fun game! Score: {self._catch_score} ♥", "pet")
                    return

            # Spawn falling items every ~18 ticks
            if self._catch_tick_count % 18 == 0:
                roll = random.random()
                if roll < 0.65:
                    sym, pts, spd = "🍓", 10, random.uniform(2.8, 4.2)
                elif roll < 0.80:
                    sym, pts, spd = "★", 25, random.uniform(3.6, 5.0)
                else:
                    sym, pts, spd = "🪨", -15, random.uniform(3.0, 4.5)
                ix = float(random.randint(20, 280))
                cid = canvas.create_text(ix, 12, text=sym, font=("Segoe UI", 16))
                self._items.append({"id": cid, "x": ix, "y": 12.0, "pts": pts, "spd": spd})

            # Move & collide
            remaining: List[dict] = []
            for it in self._items:
                it["y"] += it["spd"]
                canvas.coords(it["id"], it["x"], it["y"])
                if 198 <= it["y"] <= 232 and abs(it["x"] - self._basket_x) <= 26:
                    self._catch_score = max(0, self._catch_score + it["pts"])
                    canvas.delete(it["id"])
                elif it["y"] > 245:
                    canvas.delete(it["id"])
                else:
                    remaining.append(it)
            self._items = remaining

            info_var.set(f"Score: {self._catch_score}  •  Time: {self._catch_time}s  •  Best: {self._catch_best}")
            self._catch_job = self.root.after(33, tick_catch)

        tk.Button(
            self.content,
            text="Start / Restart (Move mouse or ← →)",
            bg="#FFB36B",
            fg="#2B2129",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
            command=start_catch,
        ).pack(pady=10)

    def _stop_catch(self) -> None:
        self._catch_running = False
        if self._catch_job is not None:
            try:
                self.root.after_cancel(self._catch_job)
            except Exception:
                pass
            self._catch_job = None

    # --- Game 2: Rock Paper Scissors ---
    def _show_rps(self) -> None:
        self._clear_content()
        if self.content is None:
            return

        tk.Label(
            self.content,
            text="Rock • Paper • Scissors",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(6, 4))

        score_var = tk.StringVar(value=f"Wins: {self._rps_wins}  •  Draws: {self._rps_draws}  •  Losses: {self._rps_losses}")
        tk.Label(self.content, textvariable=score_var, font=("Segoe UI", 9), bg="#FFF8F0", fg="#7A6558").pack(pady=4)

        result_var = tk.StringVar(value=f"Pick a move to challenge {self.pet_name}!")
        tk.Label(
            self.content,
            textvariable=result_var,
            font=("Segoe UI", 10, "bold"),
            bg="#FFFDF9",
            fg="#2B2129",
            wraplength=270,
            height=4,
            relief="solid",
            bd=1,
        ).pack(fill="x", padx=10, pady=16)

        def play_rps(player: str) -> None:
            choices = ["Rock", "Paper", "Scissors"]
            icons = {"Rock": "✊", "Paper": "✋", "Scissors": "✌️"}
            pet_pick = random.choice(choices)
            if player == pet_pick:
                self._rps_draws += 1
                result_var.set(f"You: {icons[player]} vs {self.pet_name}: {icons[pet_pick]}\nIt's a Draw!")
                self.on_reward(3.0, f"Draw! We both picked {pet_pick}!", "pet")
            elif (
                (player == "Rock" and pet_pick == "Scissors")
                or (player == "Paper" and pet_pick == "Rock")
                or (player == "Scissors" and pet_pick == "Paper")
            ):
                self._rps_wins += 1
                result_var.set(f"You: {icons[player]} vs {self.pet_name}: {icons[pet_pick]}\nYou Win! ★")
                self.on_reward(10.0, f"You beat me with {player}! Nice! ★", "todo")
            else:
                self._rps_losses += 1
                result_var.set(f"You: {icons[player]} vs {self.pet_name}: {icons[pet_pick]}\n{self.pet_name} Wins! ♥")
                self.on_reward(6.0, f"Hehe, I won with {pet_pick}! ♥", "dance")
            score_var.set(f"Wins: {self._rps_wins}  •  Draws: {self._rps_draws}  •  Losses: {self._rps_losses}")

        btn_row = tk.Frame(self.content, bg="#FFF8F0")
        btn_row.pack(pady=10)
        for label, move in [("✊ Rock", "Rock"), ("✋ Paper", "Paper"), ("✌️ Scissors", "Scissors")]:
            tk.Button(
                btn_row,
                text=label,
                bg="#FFB36B",
                fg="#2B2129",
                relief="flat",
                font=("Segoe UI", 10, "bold"),
                padx=10,
                pady=8,
                cursor="hand2",
                command=lambda m=move: play_rps(m),
            ).pack(side="left", padx=5)

    # --- Game 3: Number Guess ---
    def _show_guess(self) -> None:
        self._clear_content()
        if self.content is None:
            return

        tk.Label(
            self.content,
            text="Guess My Number (1–20)",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(6, 4))

        hint_var = tk.StringVar(value=f"{self.pet_name} picked a secret number from 1 to 20!")
        tk.Label(
            self.content,
            textvariable=hint_var,
            font=("Segoe UI", 10),
            bg="#FFFDF9",
            fg="#2B2129",
            wraplength=260,
            height=4,
            relief="solid",
            bd=1,
        ).pack(fill="x", padx=10, pady=14)

        entry_var = tk.StringVar()
        row = tk.Frame(self.content, bg="#FFF8F0")
        row.pack(pady=6)
        entry = tk.Entry(row, textvariable=entry_var, width=8, font=("Segoe UI", 12), justify="center")
        entry.pack(side="left", padx=6)

        def submit_guess() -> None:
            try:
                guess = int(entry_var.get().strip())
            except ValueError:
                hint_var.set("Please enter a number between 1 and 20!")
                return
            entry_var.set("")
            self._tries += 1
            if guess < self._secret:
                hint_var.set(f"{guess} is too low! Try higher ↑ (Tries: {self._tries})")
            elif guess > self._secret:
                hint_var.set(f"{guess} is too high! Try lower ↓ (Tries: {self._tries})")
            else:
                tries = self._tries
                self._secret = random.randint(1, 20)
                self._tries = 0
                hint_var.set(f"Correct!! It was {guess} in {tries} tries! ★\nNew number ready!")
                self.on_reward(12.0, f"You guessed it in {tries} tries! ★", "todo")

        entry.bind("<Return>", lambda _e: submit_guess())
        tk.Button(
            row,
            text="Guess!",
            bg="#78C8FF",
            fg="#1E1B24",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=4,
            cursor="hand2",
            command=submit_guess,
        ).pack(side="left", padx=6)
