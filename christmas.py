"""Festive Christmas Tree prop and click-through Snowfall overlay."""

import ctypes
import math
import os
import random
import tkinter as tk
from typing import Callable, List, Optional

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

TRANSPARENT_COLOR = "#010203"


def _make_click_through(win: tk.Toplevel) -> None:
    """Make a Tkinter Toplevel window click-through on Windows."""
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(int(win.winfo_id()))
        if not hwnd:
            hwnd = int(win.winfo_id())
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT)
    except Exception:
        pass


class ChristmasTreeProp:
    """Draggable transparent desktop Christmas tree using HD tree.png with twinkling sparkles."""

    W = 165
    H = 222

    def __init__(
        self,
        root: tk.Tk,
        x: int,
        y: int,
        on_open_gift: Callable[[], None],
        on_call_pet: Callable[[float], None],
    ) -> None:
        self.root = root
        self.on_open_gift = on_open_gift
        self.on_call_pet = on_call_pet
        self.x = x
        self.y = y
        self.win: Optional[tk.Toplevel] = None
        self.canvas: Optional[tk.Canvas] = None
        self._twinkle_job: Optional[str] = None
        self._twinkle_phase: int = 0
        self._lights: List[tuple[int, str, str]] = []
        self._tree_photo: Optional[tk.PhotoImage] = None
        self._drag_x = 0
        self._drag_y = 0
        self._dragging = False

    def show(self) -> None:
        if self.win is not None and self.win.winfo_exists():
            self.win.lift()
            return

        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", TRANSPARENT_COLOR)
        win.configure(bg=TRANSPARENT_COLOR)
        win.geometry(f"{self.W}x{self.H}+{self.x}+{self.y}")
        self.win = win

        c = tk.Canvas(win, width=self.W, height=self.H, bg=TRANSPARENT_COLOR, highlightthickness=0)
        c.pack()
        self.canvas = c

        tree_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tree.png")
        if HAS_PIL and os.path.exists(tree_path):
            im = Image.open(tree_path).convert("RGBA")
            self._tree_photo = ImageTk.PhotoImage(im)
            c.create_image(self.W // 2, self.H - im.height // 2, image=self._tree_photo)
        else:
            c.create_text(self.W // 2, self.H // 2, text="🎄", font=("Segoe UI", 96))

        # Subtle twinkling sparkles over the star & ornaments
        sparkle_specs = [
            (82, 22, "#FFF8D6", "#FFD166"),
            (54, 88, "#FFFFFF", "#FFD166"),
            (108, 102, "#FFFFFF", "#78C8FF"),
            (72, 134, "#FFFFFF", "#FF8FA3"),
            (118, 158, "#FFFFFF", "#FFD166"),
        ]
        self._lights.clear()
        for lx, ly, col_a, col_b in sparkle_specs:
            oid = c.create_text(lx, ly, text="✦", fill=col_a, font=("Segoe UI", 9, "bold"))
            self._lights.append((oid, col_a, col_b))

        # Clickable gift box next to the red pot
        gift_id = c.create_text(22, self.H - 18, text="🎁", font=("Segoe UI", 18))

        # Bindings
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Button-3>", self._on_right_click)
        c.tag_bind(gift_id, "<ButtonRelease-1>", lambda _e: self._gift_clicked())

        self._menu = tk.Menu(win, tearoff=0)
        self._menu.add_command(label="Open Gift! 🎁", command=self.on_open_gift)
        self._menu.add_command(label="Call Pet to Tree 🎄", command=lambda: self.on_call_pet(float(self.x)))
        self._menu.add_separator()
        self._menu.add_command(label="Hide Tree", command=self.hide)

        self._twinkle_loop()

    def hide(self) -> None:
        if self._twinkle_job is not None:
            try:
                self.root.after_cancel(self._twinkle_job)
            except Exception:
                pass
            self._twinkle_job = None
        if self.win is not None and self.win.winfo_exists():
            self.win.destroy()
        self.win = None

    def is_visible(self) -> bool:
        return self.win is not None and self.win.winfo_exists()

    def _gift_clicked(self) -> None:
        if not self._dragging:
            self.on_open_gift()

    def _on_press(self, event: tk.Event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y
        self._dragging = False

    def _on_drag(self, event: tk.Event) -> None:
        dx = event.x - self._drag_x
        dy = event.y - self._drag_y
        if not self._dragging and (abs(dx) > 4 or abs(dy) > 4):
            self._dragging = True
        if self._dragging and self.win is not None:
            self.x += dx
            self.y += dy
            self.win.geometry(f"+{int(self.x)}+{int(self.y)}")

    def _on_release(self, _event: tk.Event) -> None:
        if not self._dragging:
            self.on_call_pet(float(self.x))
        self._dragging = False

    def _on_right_click(self, event: tk.Event) -> None:
        try:
            self._menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._menu.grab_release()

    def _twinkle_loop(self) -> None:
        if self.win is None or not self.win.winfo_exists() or self.canvas is None:
            return
        self._twinkle_phase = (self._twinkle_phase + 1) % 4
        for idx, (oid, col_a, col_b) in enumerate(self._lights):
            lit = (idx + self._twinkle_phase) % 2 == 0
            self.canvas.itemconfig(oid, fill=col_a if lit else col_b)
        self._twinkle_job = self.root.after(420, self._twinkle_loop)


class SnowfallOverlay:
    """Lightweight, click-through falling snow overlay across the screen."""

    def __init__(self, root: tk.Tk, width: int, height: int) -> None:
        self.root = root
        self.width = width
        self.height = height
        self.win: Optional[tk.Toplevel] = None
        self.canvas: Optional[tk.Canvas] = None
        self._job: Optional[str] = None
        self._flakes: List[dict] = []

    def show(self) -> None:
        if self.win is not None and self.win.winfo_exists():
            return
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", TRANSPARENT_COLOR)
        win.configure(bg=TRANSPARENT_COLOR)
        win.geometry(f"{self.width}x{self.height}+0+0")
        self.win = win

        c = tk.Canvas(win, width=self.width, height=self.height, bg=TRANSPARENT_COLOR, highlightthickness=0)
        c.pack()
        self.canvas = c

        _make_click_through(win)

        self._flakes.clear()
        symbols = ["❄", "✻", "•", "❅"]
        for _ in range(28):
            fx = float(random.randint(10, self.width - 10))
            fy = float(random.randint(0, self.height))
            sym = random.choice(symbols)
            size = random.randint(10, 16)
            cid = c.create_text(fx, fy, text=sym, fill="#FFFFFF", font=("Segoe UI", size))
            self._flakes.append({
                "id": cid,
                "x": fx,
                "y": fy,
                "vy": random.uniform(1.1, 2.3),
                "phase": random.uniform(0.0, 6.28),
            })

        self._tick()

    def hide(self) -> None:
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except Exception:
                pass
            self._job = None
        if self.win is not None and self.win.winfo_exists():
            self.win.destroy()
        self.win = None

    def is_visible(self) -> bool:
        return self.win is not None and self.win.winfo_exists()

    def _tick(self) -> None:
        if self.win is None or not self.win.winfo_exists() or self.canvas is None:
            return
        for f in self._flakes:
            f["y"] += f["vy"]
            f["phase"] += 0.06
            f["x"] += math.sin(f["phase"]) * 0.6
            if f["y"] > self.height + 10:
                f["y"] = -10.0
                f["x"] = float(random.randint(10, self.width - 10))
            self.canvas.coords(f["id"], f["x"], f["y"])
        self._job = self.root.after(40, self._tick)
