"""Pomodoro focus timer and custom reminder manager for the Desktop Pet."""

import tkinter as tk
from typing import Callable, Optional


class PomodoroManager:
    """Manages Pomodoro countdowns, reminders, and the companion control window."""

    def __init__(
        self,
        root: tk.Tk,
        on_focus_start: Callable[[], None],
        on_focus_end: Callable[[bool], None],
        on_reminder: Callable[[str], None],
    ) -> None:
        self.root = root
        self.on_focus_start = on_focus_start
        self.on_focus_end = on_focus_end
        self.on_reminder = on_reminder

        self.window: Optional[tk.Toplevel] = None
        self.mode: str = "work"  # "work" or "break"
        self.running: bool = False
        self.remaining_seconds: int = 25 * 60
        self._timer_job: Optional[str] = None

        # Reminder state
        self.reminder_running: bool = False
        self.reminder_seconds: int = 0
        self.reminder_text: str = ""
        self._reminder_job: Optional[str] = None

        # UI variables (created when window opens)
        self.time_var: Optional[tk.StringVar] = None
        self.status_var: Optional[tk.StringVar] = None
        self.work_mins_var: Optional[tk.StringVar] = None
        self.break_mins_var: Optional[tk.StringVar] = None
        self.rem_mins_var: Optional[tk.StringVar] = None
        self.rem_msg_var: Optional[tk.StringVar] = None
        self.rem_status_var: Optional[tk.StringVar] = None

    def open_window(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.lift()
            self.window.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title("Pet Focus & Reminders")
        win.geometry("310x330")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.configure(bg="#FFF8F0")
        self.window = win

        self.time_var = tk.StringVar(value=self._format_time(self.remaining_seconds))
        self.status_var = tk.StringVar(value=self._status_text())
        self.work_mins_var = tk.StringVar(value="25")
        self.break_mins_var = tk.StringVar(value="5")
        self.rem_mins_var = tk.StringVar(value="15")
        self.rem_msg_var = tk.StringVar(value="Drink some water!")
        self.rem_status_var = tk.StringVar(
            value=self._reminder_status_text()
        )

        # Header
        tk.Label(
            win,
            text="Pomodoro Focus Timer",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(12, 2))

        tk.Label(
            win,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            bg="#FFF8F0",
            fg="#7A6558",
        ).pack()

        tk.Label(
            win,
            textvariable=self.time_var,
            font=("Consolas", 28, "bold"),
            bg="#FFF8F0",
            fg="#E87548",
        ).pack(pady=6)

        # Duration inputs
        dur_frame = tk.Frame(win, bg="#FFF8F0")
        dur_frame.pack(pady=2)
        tk.Label(dur_frame, text="Work (m):", bg="#FFF8F0", fg="#2B2129", font=("Segoe UI", 9)).grid(row=0, column=0, padx=4)
        tk.Entry(dur_frame, textvariable=self.work_mins_var, width=4, justify="center").grid(row=0, column=1, padx=4)
        tk.Label(dur_frame, text="Break (m):", bg="#FFF8F0", fg="#2B2129", font=("Segoe UI", 9)).grid(row=0, column=2, padx=4)
        tk.Entry(dur_frame, textvariable=self.break_mins_var, width=4, justify="center").grid(row=0, column=3, padx=4)

        # Controls
        btn_frame = tk.Frame(win, bg="#FFF8F0")
        btn_frame.pack(pady=10)
        btn_style = {"font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 10, "pady": 4, "cursor": "hand2"}
        tk.Button(btn_frame, text="Start", bg="#FFB36B", fg="#2B2129", command=self.start, **btn_style).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Pause", bg="#E5DDD5", fg="#2B2129", command=self.pause, **btn_style).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Reset", bg="#E5DDD5", fg="#2B2129", command=self.reset, **btn_style).pack(side="left", padx=4)

        # Divider
        tk.Frame(win, height=1, bg="#E5DDD5").pack(fill="x", padx=16, pady=8)

        # Quick Reminder Section
        tk.Label(
            win,
            text="Quick Reminder",
            font=("Segoe UI", 11, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(2, 6))

        rem_row = tk.Frame(win, bg="#FFF8F0")
        rem_row.pack(padx=14, fill="x")
        tk.Label(rem_row, text="In (m):", bg="#FFF8F0", fg="#2B2129", font=("Segoe UI", 9)).pack(side="left")
        tk.Entry(rem_row, textvariable=self.rem_mins_var, width=4, justify="center").pack(side="left", padx=4)
        tk.Entry(rem_row, textvariable=self.rem_msg_var).pack(side="left", fill="x", expand=True, padx=4)

        rem_btns = tk.Frame(win, bg="#FFF8F0")
        rem_btns.pack(pady=8)
        tk.Button(rem_btns, text="Set Reminder", bg="#78C8FF", fg="#1E1B24", command=self.set_reminder, **btn_style).pack(side="left", padx=4)
        tk.Button(rem_btns, text="Cancel", bg="#E5DDD5", fg="#2B2129", command=self.cancel_reminder, **btn_style).pack(side="left", padx=4)

        tk.Label(
            win,
            textvariable=self.rem_status_var,
            font=("Segoe UI", 8),
            bg="#FFF8F0",
            fg="#7A6558",
        ).pack()

    def _format_time(self, seconds: int) -> str:
        mins, secs = divmod(max(0, seconds), 60)
        return f"{mins:02d}:{secs:02d}"

    def _status_text(self) -> str:
        label = "Focus Session" if self.mode == "work" else "Break Time"
        state = "Running" if self.running else "Paused"
        return f"{label} • {state}"

    def _reminder_status_text(self) -> str:
        if not self.reminder_running:
            return "No active reminder"
        return f"Reminder in {self._format_time(self.reminder_seconds)}: {self.reminder_text}"

    def _sync_ui(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            if self.time_var:
                self.time_var.set(self._format_time(self.remaining_seconds))
            if self.status_var:
                self.status_var.set(self._status_text())
            if self.rem_status_var:
                self.rem_status_var.set(self._reminder_status_text())

    def _parse_minutes(self, var: Optional[tk.StringVar], default: int) -> int:
        if var is None:
            return default
        try:
            val = int(var.get().strip())
            return max(1, min(180, val))
        except ValueError:
            return default

    def start(self) -> None:
        if self.running:
            return
        if self.remaining_seconds <= 0:
            mins = self._parse_minutes(
                self.work_mins_var if self.mode == "work" else self.break_mins_var,
                25 if self.mode == "work" else 5,
            )
            self.remaining_seconds = mins * 60
        self.running = True
        if self.mode == "work":
            self.on_focus_start()
        self._sync_ui()
        self._tick()

    def pause(self) -> None:
        self.running = False
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None
        self.on_focus_end(False)
        self._sync_ui()

    def reset(self) -> None:
        self.pause()
        self.mode = "work"
        mins = self._parse_minutes(self.work_mins_var, 25)
        self.remaining_seconds = mins * 60
        self._sync_ui()

    def _tick(self) -> None:
        if not self.running:
            return
        if self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            self._sync_ui()
            self._timer_job = self.root.after(1000, self._tick)
            return

        # Timer finished!
        self.running = False
        self._timer_job = None
        self.root.bell()
        if self.mode == "work":
            self.on_focus_end(True)
            self.mode = "break"
            self.remaining_seconds = self._parse_minutes(self.break_mins_var, 5) * 60
            self.on_reminder("Focus complete! Time for a short break! ★")
        else:
            self.on_focus_end(False)
            self.mode = "work"
            self.remaining_seconds = self._parse_minutes(self.work_mins_var, 25) * 60
            self.on_reminder("Break over! Ready to focus again?")
        self._sync_ui()

    def set_reminder(self) -> None:
        self.cancel_reminder()
        mins = self._parse_minutes(self.rem_mins_var, 15)
        msg = (self.rem_msg_var.get().strip() if self.rem_msg_var else "") or "Reminder!"
        self.reminder_seconds = mins * 60
        self.reminder_text = msg
        self.reminder_running = True
        self._sync_ui()
        self._tick_reminder()

    def cancel_reminder(self) -> None:
        self.reminder_running = False
        if self._reminder_job is not None:
            self.root.after_cancel(self._reminder_job)
            self._reminder_job = None
        self._sync_ui()

    def _tick_reminder(self) -> None:
        if not self.reminder_running:
            return
        if self.reminder_seconds > 0:
            self.reminder_seconds -= 1
            self._sync_ui()
            self._reminder_job = self.root.after(1000, self._tick_reminder)
            return

        self.reminder_running = False
        self._reminder_job = None
        self.root.bell()
        self.on_reminder(f"Reminder: {self.reminder_text}")
        self._sync_ui()
