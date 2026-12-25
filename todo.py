"""Mini To-Do checklist window that makes the pet cheer when tasks finish."""

import tkinter as tk
from typing import Callable, Optional

from stats import PetStats


class TodoWindow:
    """Floating To-Do list backed by PetStats.todos."""

    def __init__(
        self,
        root: tk.Tk,
        stats: PetStats,
        on_task_done: Callable[[str], None],
    ) -> None:
        self.root = root
        self.stats = stats
        self.on_task_done = on_task_done
        self.window: Optional[tk.Toplevel] = None
        self.list_frame: Optional[tk.Frame] = None
        self.entry_var: Optional[tk.StringVar] = None

    def open(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.lift()
            self.window.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title(f"{self.stats.pet_name}'s To-Do List")
        win.geometry("300x340")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.configure(bg="#FFF8F0")
        self.window = win

        tk.Label(
            win,
            text="Daily To-Do List",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(12, 6))

        add_row = tk.Frame(win, bg="#FFF8F0")
        add_row.pack(fill="x", padx=14, pady=4)
        self.entry_var = tk.StringVar()
        entry = tk.Entry(add_row, textvariable=self.entry_var, font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        entry.bind("<Return>", lambda _e: self._add_task())

        tk.Button(
            add_row,
            text="Add",
            bg="#FFB36B",
            fg="#2B2129",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            command=self._add_task,
        ).pack(side="left")

        self.list_frame = tk.Frame(win, bg="#FFF8F0")
        self.list_frame.pack(fill="both", expand=True, padx=14, pady=8)

        tk.Button(
            win,
            text="Clear Completed",
            bg="#E5DDD5",
            fg="#2B2129",
            relief="flat",
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=4,
            command=self._clear_done,
        ).pack(pady=(0, 10))

        self._render()

    def _add_task(self) -> None:
        if self.entry_var is None:
            return
        text = self.entry_var.get().strip()
        if not text:
            return
        self.stats.todos.append({"text": text[:60], "done": False})
        self.stats.save()
        self.entry_var.set("")
        self._render()

    def _toggle_task(self, idx: int) -> None:
        if 0 <= idx < len(self.stats.todos):
            item = self.stats.todos[idx]
            item["done"] = not item["done"]
            self.stats.save()
            if item["done"]:
                self.on_task_done(item["text"])
            self._render()

    def _clear_done(self) -> None:
        self.stats.todos = [t for t in self.stats.todos if not t.get("done")]
        self.stats.save()
        self._render()

    def _render(self) -> None:
        if self.list_frame is None or not self.list_frame.winfo_exists():
            return
        for child in self.list_frame.winfo_children():
            child.destroy()

        if not self.stats.todos:
            tk.Label(
                self.list_frame,
                text="No tasks yet! Add one above~",
                font=("Segoe UI", 9),
                bg="#FFF8F0",
                fg="#7A6558",
            ).pack(pady=24)
            return

        for idx, item in enumerate(self.stats.todos[:10]):
            var = tk.BooleanVar(value=bool(item.get("done", False)))
            fg = "#9E8D82" if var.get() else "#2B2129"
            font = ("Segoe UI", 9, "overstrike") if var.get() else ("Segoe UI", 9)
            cb = tk.Checkbutton(
                self.list_frame,
                text=item["text"],
                variable=var,
                command=lambda i=idx: self._toggle_task(i),
                bg="#FFF8F0",
                fg=fg,
                activebackground="#FFF8F0",
                selectcolor="#FFF8F0",
                font=font,
                anchor="w",
            )
            cb.pack(fill="x", pady=2)
