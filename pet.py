"""Main Desktop Pet application using Python & Tkinter."""

import ctypes
import ctypes.wintypes
from datetime import datetime
import math
import random
import tkinter as tk
from typing import List, Optional, Set, Tuple

from christmas import ChristmasTreeProp, SnowfallOverlay
from games import MiniGamesWindow
from pomodoro import PomodoroManager
from sound import play_effect
from sprites import SpriteBank
from stats import PetStats
from todo import TodoWindow

# Enable Windows High-DPI awareness for crisp sprites and sharp text
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

TRANSPARENT_COLOR = "#010203"
SPRITE_SCALE = 4          # 32x32 * 4 = 128x128 px for pixel pets
CANVAS_W = 200
CANVAS_H = 260


def get_foreground_rect(ignore_hwnds: Set[int]) -> Optional[Tuple[int, int, int, int]]:
    """Return (left, top, right, bottom) of the active foreground window if suitable to perch on."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd or hwnd in ignore_hwnds or not user32.IsWindowVisible(hwnd):
            return None
        rect = ctypes.wintypes.RECT()
        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            w = rect.right - rect.left
            h = rect.bottom - rect.top
            # Ignore tiny, offscreen, or maximized/fullscreen windows
            if w > 180 and h > 100 and rect.top > 40:
                return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return None


def time_greeting(name: str) -> str:
    now = datetime.now()
    if now.month == 12 and now.day == 25:
        return f"Merry Christmas! 🎄 {name} wishes you a cozy day ♥"
    hour = now.hour
    if 5 <= hour < 12:
        return f"Good morning! {name} is ready for a great day ♥"
    if 12 <= hour < 17:
        return f"Good afternoon! Need a focus buddy? ♥"
    if 17 <= hour < 22:
        return f"Good evening! Let's take it cozy tonight~"
    return f"Up late? Remember to rest soon! ♥"


def get_work_area() -> Tuple[int, int, int, int]:
    """Return Windows usable screen work area (left, top, right, bottom) excluding taskbar."""
    try:
        rect = ctypes.wintypes.RECT()  # type: ignore[attr-defined]
        SPI_GETWORKAREA = 0x0030
        if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, 1920, 1040


class DesktopPet:
    """Interactive pixel-art Desktop Pet with care stats, roaming, and Pomodoro timer."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Desktop Pet")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANSPARENT_COLOR)
        self.root.configure(bg=TRANSPARENT_COLOR)

        self.stats = PetStats.load()
        self.canvas_w = max(180, self.stats.pet_size)
        self.canvas_h = max(200, self.stats.pet_size + 60)
        self.sprites = SpriteBank(
            pet_type=self.stats.pet_type,
            scale=SPRITE_SCALE,
            girl_height=self.stats.pet_size,
            santa_hat=self.stats.santa_hat,
        )

        # Screen geometry (6px bottom pad in sprite -> +6 puts shoes flush on taskbar)
        _, _, self.work_right, self.work_bottom = get_work_area()
        self.x: float = float(max(60, self.work_right - 240))
        self.ground_y: float = float(self.work_bottom - self.canvas_h + 6)
        self.y: float = self.ground_y

        self.root.geometry(f"{self.canvas_w}x{self.canvas_h}+{int(self.x)}+{int(self.y)}")

        self.canvas = tk.Canvas(
            self.root,
            width=self.canvas_w,
            height=self.canvas_h,
            bg=TRANSPARENT_COLOR,
            highlightthickness=0,
        )
        self.canvas.pack()

        init_img = self.sprites.get("idle_0", "right")
        self.sprite_item = self.canvas.create_image(
            self.canvas_w // 2,
            self.canvas_h - init_img.height() // 2,
            image=init_img,
        )

        # State machine
        self.state: str = "idle"  # idle, walk, sleep, happy, eat, held, focus, dance, jump
        self.direction: str = "left"
        self.movement_mode: str = "roam"  # roam, follow, stay
        self.gravity_enabled: bool = True
        self.anim_frame: int = 0
        self.state_ticks_left: int = 40
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.walk_speed: float = 2.0
        self._current_floor_y: float = self.ground_y

        # Fetch strawberry mini-game target
        self.fetch_target_x: Optional[float] = None
        self.strawberry_win: Optional[tk.Toplevel] = None

        # Drag tracking
        self._drag_start_x: int = 0
        self._drag_start_y: int = 0
        self._dragging: bool = False

        # Floating particles: [canvas_id, ttl]
        self.particles: List[List[int]] = []

        # Popups
        self.bubble_win: Optional[tk.Toplevel] = None
        self.bubble_job: Optional[str] = None
        self.status_win: Optional[tk.Toplevel] = None

        # Pomodoro & To-Do
        self.pomodoro = PomodoroManager(
            self.root,
            on_focus_start=self._on_focus_start,
            on_focus_end=self._on_focus_end,
            on_reminder=self._on_reminder,
        )
        self.todo = TodoWindow(
            self.root,
            self.stats,
            on_task_done=self._on_todo_done,
        )
        self.games = MiniGamesWindow(
            self.root,
            self.stats.pet_name,
            on_reward=self._on_game_reward,
        )

        # Christmas props
        self.tree = ChristmasTreeProp(
            self.root,
            x=max(20, self.work_right - ChristmasTreeProp.W - 20),
            y=self.work_bottom - ChristmasTreeProp.H,
            on_open_gift=self.open_christmas_gift,
            on_call_pet=self._walk_to_tree,
        )
        self.snow = SnowfallOverlay(self.root, self.work_right, self.work_bottom)

        self._build_menu()
        self._bind_events()

        if self.stats.christmas_tree:
            self.tree.show()
        if self.stats.snow_enabled:
            self.snow.show()

        # Greet user
        self.say(time_greeting(self.stats.pet_name), duration_ms=4200)

        # Start loops
        self._animate_loop()
        self._physics_loop()
        self._stats_loop()
        self._wellness_loop()

    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0)

        self.feed_menu = tk.Menu(self.menu, tearoff=0)
        self.menu.add_cascade(label="Feed Treat", menu=self.feed_menu)

        self.menu.add_command(label="Pet", command=self.pet_buddy)
        self.menu.add_command(label="Dance!", command=self.dance_pet)
        self.menu.add_command(label="Jump!", command=self.jump_pet)
        self.menu.add_command(label="Throw Strawberry!", command=self.throw_strawberry)
        self.menu.add_command(label="Play Mini-Games...", command=self.games.open)

        xmas_menu = tk.Menu(self.menu, tearoff=0)
        xmas_menu.add_command(label="Toggle Christmas Tree 🎄", command=self.toggle_tree)
        xmas_menu.add_command(label="Toggle Falling Snow ❄️", command=self.toggle_snow)
        xmas_menu.add_command(label="Toggle Santa Hat 🎅", command=self.toggle_santa_hat)
        xmas_menu.add_separator()
        xmas_menu.add_command(label="Open Christmas Gift 🎁", command=self.open_christmas_gift)
        xmas_menu.add_command(label="Carol Dance! ♫", command=self.carol_dance)
        xmas_menu.add_command(label="Throw Snowball! ❄️", command=lambda: self.throw_strawberry(symbol="❄️", label="snowball"))
        self.menu.add_cascade(label="Christmas & Snow 🎄", menu=xmas_menu)

        self.menu.add_command(label="Nap / Wake Up", command=self.toggle_sleep)
        self.menu.add_separator()
        self.menu.add_command(label="To-Do List...", command=self.todo.open)
        self.menu.add_command(label="Pomodoro & Reminders...", command=self.pomodoro.open_window)
        self.menu.add_command(label="Status & Rename...", command=self.open_status_window)
        self.menu.add_separator()

        move_menu = tk.Menu(self.menu, tearoff=0)
        move_menu.add_command(label="Roam Desktop", command=lambda: self.set_movement_mode("roam"))
        move_menu.add_command(label="Follow Mouse", command=lambda: self.set_movement_mode("follow"))
        move_menu.add_command(label="Stay Put", command=lambda: self.set_movement_mode("stay"))
        self.menu.add_cascade(label="Movement Mode", menu=move_menu)

        pet_menu = tk.Menu(self.menu, tearoff=0)
        pet_menu.add_command(label="Strawberry Girl", command=lambda: self.switch_pet("girl"))
        pet_menu.add_command(label="Pixel Cat", command=lambda: self.switch_pet("cat"))
        pet_menu.add_command(label="Shiba Inu", command=lambda: self.switch_pet("shiba"))
        self.menu.add_cascade(label="Switch Character", menu=pet_menu)

        size_menu = tk.Menu(self.menu, tearoff=0)
        size_menu.add_command(label="Small (150px)", command=lambda: self.set_pet_size(150))
        size_menu.add_command(label="Medium (200px)", command=lambda: self.set_pet_size(200))
        size_menu.add_command(label="Large (250px)", command=lambda: self.set_pet_size(250))
        self.menu.add_cascade(label="Size", menu=size_menu)

        self.menu.add_command(label="Toggle Sit on Windows", command=self.toggle_sit_on_windows)
        self.menu.add_command(label="Toggle Sound Effects", command=self.toggle_sound)
        self.menu.add_command(label="Toggle Wellness Nudges (20m)", command=self.toggle_wellness)
        self.menu.add_command(label="Toggle Gravity", command=self.toggle_gravity)
        self.menu.add_separator()
        self.menu.add_command(label="Quit", command=self.quit_app)

    def _refresh_feed_menu(self) -> None:
        self.feed_menu.delete(0, "end")
        for treat_name, amount in self.stats.unlocked_treats():
            self.feed_menu.add_command(
                label=f"{treat_name} (+{int(amount)})",
                command=lambda n=treat_name, a=amount: self.feed_pet(a, n),
            )
        if self.stats.pomodoros_completed < 5:
            self.feed_menu.add_separator()
            self.feed_menu.add_command(
                label="Complete Pomodoros to unlock more!",
                state="disabled",
            )

    def _bind_events(self) -> None:
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<Double-Button-1>", lambda _e: self.open_status_window())

    # --- Mouse Handlers ---
    def _on_press(self, event: tk.Event) -> None:
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._dragging = False

    def _on_drag(self, event: tk.Event) -> None:
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        if not self._dragging and (abs(dx) > 4 or abs(dy) > 4):
            self._dragging = True
            self.state = "held"
            self.vy = 0.0
        if self._dragging:
            self.x = max(0.0, min(float(self.work_right - self.canvas_w), self.x + dx))
            self.y = max(0.0, min(float(self.work_bottom - self.canvas_h), self.y + dy))
            self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
            self._reposition_bubble()

    def _on_release(self, _event: tk.Event) -> None:
        if self._dragging:
            self._dragging = False
            self.state = "focus" if self.pomodoro.running and self.pomodoro.mode == "work" else "idle"
            self.state_ticks_left = 10
        else:
            self.pet_buddy()

    def _on_right_click(self, event: tk.Event) -> None:
        self._refresh_feed_menu()
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # --- Actions ---
    def feed_pet(self, amount: float = 25.0, treat_name: str = "snack") -> None:
        msg = self.stats.feed(amount=amount, treat_name=treat_name)
        self.stats.save()
        if not (self.pomodoro.running and self.pomodoro.mode == "work"):
            self.state = "eat"
            self.state_ticks_left = 14
        play_effect("feed", self.stats.sound_enabled)
        self.spawn_hearts(2)
        self.say(msg)

    def pet_buddy(self) -> None:
        msg = self.stats.pet()
        self.stats.save()
        if self.state != "held" and not (self.pomodoro.running and self.pomodoro.mode == "work"):
            self.state = "happy"
            self.state_ticks_left = 14
        play_effect("pet", self.stats.sound_enabled)
        self.spawn_hearts(3)
        self.say(msg, duration_ms=2200)

    def dance_pet(self) -> None:
        if self.state == "held":
            return
        self.state = "dance"
        self.state_ticks_left = 20
        play_effect("dance", self.stats.sound_enabled)
        self.spawn_particles("♪", "#FF8FA3", count=3)
        self.say("♪ La la la~ ♪", duration_ms=2400)

    def jump_pet(self) -> None:
        if self.state == "held":
            return
        self.state = "jump"
        self.state_ticks_left = 24
        if self.y >= self._current_floor_y - 4:
            self.vy = -10.5
        play_effect("jump", self.stats.sound_enabled)
        self.spawn_particles("★", "#FFD166", count=3)
        self.say("Wheee!", duration_ms=1800)

    def throw_strawberry(self, symbol: str = "🍓", label: str = "strawberry") -> None:
        if self.strawberry_win is not None and self.strawberry_win.winfo_exists():
            self.strawberry_win.destroy()
        tx = random.randint(40, max(120, self.work_right - 80))
        ty = int(self.y + self.canvas_h - 36)
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", TRANSPARENT_COLOR)
        win.configure(bg=TRANSPARENT_COLOR)
        tk.Label(
            win,
            text=symbol,
            font=("Segoe UI", 18),
            fg="#FFFFFF" if symbol == "❄️" else "#FF5C6C",
            bg=TRANSPARENT_COLOR,
        ).pack()
        win.geometry(f"+{tx}+{ty}")
        self.strawberry_win = win
        self.fetch_target_x = float(tx - self.canvas_w // 2)
        self.state = "walk"
        self.state_ticks_left = 80
        self.say(f"Ooh, a {label}! Wait for me!", duration_ms=2000)

    def toggle_tree(self) -> None:
        self.stats.christmas_tree = not self.stats.christmas_tree
        self.stats.save()
        if self.stats.christmas_tree:
            self.tree.show()
            self.say("Christmas tree is up! 🎄")
        else:
            self.tree.hide()
            self.say("Tree tucked away!")

    def toggle_snow(self) -> None:
        self.stats.snow_enabled = not self.stats.snow_enabled
        self.stats.save()
        if self.stats.snow_enabled:
            self.snow.show()
            self.say("Let it snow! ❄️")
        else:
            self.snow.hide()
            self.say("Snowfall paused!")

    def toggle_santa_hat(self) -> None:
        self.stats.santa_hat = not self.stats.santa_hat
        self.stats.save()
        self.sprites.set_santa_hat(self.stats.santa_hat)
        self.say("Festive Santa hat ON! 🎅" if self.stats.santa_hat else "Santa hat OFF!")

    def open_christmas_gift(self) -> None:
        gifts = [
            ("Hot Cocoa ☕", 25.0),
            ("Gingerbread Cookie 🍪", 25.0),
            ("Candy Cane 🍬", 20.0),
            ("Warm Scarf 🧣", 15.0),
        ]
        gift_name, boost = random.choice(gifts)
        self.stats.feed(boost, gift_name)
        self.stats.happiness = min(100.0, self.stats.happiness + 12)
        self.stats.save()
        if self.state != "held":
            self.state = "happy"
            self.state_ticks_left = 55
        play_effect("gift", self.stats.sound_enabled)
        self.spawn_particles("★", "#FFD166", count=5)
        self.spawn_hearts(3)
        self.say(f"Opened a gift: {gift_name}! 🎁♥", duration_ms=3600)

    def carol_dance(self) -> None:
        if self.state == "held":
            return
        self.state = "dance"
        self.state_ticks_left = 64
        play_effect("jingle", self.stats.sound_enabled)
        self.spawn_particles("♫", "#FF5C6C", count=4)
        self.spawn_particles("★", "#FFD166", count=3)
        self.say("♫ Jingle bells, jingle bells~ 🎄", duration_ms=3200)

    def _walk_to_tree(self, tree_x: float) -> None:
        self.fetch_target_x = max(10.0, tree_x - self.canvas_w + 20)
        self.state = "walk"
        self.state_ticks_left = 90
        self.say("Heading to the Christmas tree! 🎄", duration_ms=2200)

    def set_pet_size(self, height: int) -> None:
        self.stats.pet_size = height
        self.stats.save()
        self.sprites.set_girl_height(height)
        self.canvas_w = max(180, height)
        self.canvas_h = max(200, height + 60)
        self.ground_y = float(self.work_bottom - self.canvas_h + 6)
        self.y = min(self.y, self.ground_y)
        self.canvas.configure(width=self.canvas_w, height=self.canvas_h)
        self.root.geometry(f"{self.canvas_w}x{self.canvas_h}+{int(self.x)}+{int(self.y)}")
        self.say(f"Resized to {height}px!")

    def toggle_sit_on_windows(self) -> None:
        self.stats.sit_on_windows = not self.stats.sit_on_windows
        self.stats.save()
        self.say("Window perching ON!" if self.stats.sit_on_windows else "Window perching OFF!")

    def toggle_sound(self) -> None:
        self.stats.sound_enabled = not self.stats.sound_enabled
        self.stats.save()
        if self.stats.sound_enabled:
            play_effect("pet", True)
        self.say("Sound ON!" if self.stats.sound_enabled else "Sound Muted")

    def toggle_wellness(self) -> None:
        self.stats.wellness_nudges = not self.stats.wellness_nudges
        self.stats.save()
        self.say("20m eye-rest nudges ON!" if self.stats.wellness_nudges else "Wellness nudges OFF")

    def toggle_sleep(self) -> None:
        if self.state == "sleep":
            self.state = "idle"
            self.state_ticks_left = 10
            self.say(f"{self.stats.pet_name} woke up! *stretch*")
        else:
            self.state = "sleep"
            self.state_ticks_left = 999
            self.say("Zzz... nap time~")

    def set_movement_mode(self, mode: str) -> None:
        self.movement_mode = mode
        labels = {"roam": "Roaming freely!", "follow": "Following your cursor!", "stay": "Staying right here!"}
        self.say(labels.get(mode, ""))

    def switch_pet(self, pet_type: str) -> None:
        self.stats.pet_type = pet_type
        self.sprites.load_pet(pet_type)
        self.stats.save()
        names = {"girl": "Strawberry Girl", "cat": "Pixel Cat", "shiba": "Shiba Inu"}
        self.say(f"Switched to {names.get(pet_type, pet_type)}!")

    def toggle_gravity(self) -> None:
        self.gravity_enabled = not self.gravity_enabled
        self.say("Gravity ON (snaps to bottom)" if self.gravity_enabled else "Gravity OFF (free float)")

    # --- Pomodoro Callbacks ---
    def _on_focus_start(self) -> None:
        self.state = "focus"
        self.say("Focus mode ON! Let's get things done!")

    def _on_focus_end(self, completed_work: bool) -> None:
        if completed_work:
            self.stats.pomodoros_completed += 1
            self.stats.focus_minutes += 25
            self.stats.happiness = min(100.0, self.stats.happiness + 10)
            self.stats.save()
            self.state = "happy"
            self.state_ticks_left = 20
            play_effect("pomodoro", self.stats.sound_enabled)
            self.spawn_hearts(5)
        elif self.state == "focus":
            self.state = "idle"
            self.state_ticks_left = 8

    def _on_todo_done(self, task_text: str) -> None:
        self.stats.happiness = min(100.0, self.stats.happiness + 8)
        self.stats.save()
        if self.state != "held":
            self.state = "happy"
            self.state_ticks_left = 48
        play_effect("todo", self.stats.sound_enabled)
        self.spawn_particles("★", "#FFD166", count=4)
        self.say(f"Yay! Finished: {task_text} ★", duration_ms=3400)

    def _on_game_reward(self, happiness_boost: float, message: str, sound_kind: str) -> None:
        self.stats.happiness = min(100.0, self.stats.happiness + happiness_boost)
        self.stats.save()
        if self.state != "held" and not (self.pomodoro.running and self.pomodoro.mode == "work"):
            self.state = "dance" if sound_kind == "dance" else "happy"
            self.state_ticks_left = 48
        play_effect(sound_kind, self.stats.sound_enabled)
        self.spawn_particles("★", "#FFD166", count=4)
        self.say(message, duration_ms=3200)

    def _on_reminder(self, text: str) -> None:
        self.spawn_hearts(3)
        self.say(text, duration_ms=6000)

    # --- Visual Effects & Speech Bubble ---
    def spawn_particles(self, symbol: str = "♥", color: str = "#FF6B8B", count: int = 3) -> None:
        for _ in range(count):
            hx = self.canvas_w // 2 + random.randint(-36, 36)
            hy = 36 + random.randint(-10, 12)
            item = self.canvas.create_text(
                hx, hy, text=symbol, fill=color, font=("Segoe UI", 13, "bold")
            )
            self.particles.append([item, 32])

    def spawn_hearts(self, count: int = 3) -> None:
        self.spawn_particles("♥", "#FF6B8B", count=count)

    def say(self, text: str, duration_ms: int = 3200) -> None:
        if not text:
            return
        if self.bubble_job is not None:
            self.root.after_cancel(self.bubble_job)
            self.bubble_job = None

        if self.bubble_win is None or not self.bubble_win.winfo_exists():
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.configure(bg="#2B2129")
            lbl = tk.Label(
                win,
                text=text,
                font=("Segoe UI", 9, "bold"),
                bg="#FFF8F0",
                fg="#2B2129",
                padx=10,
                pady=5,
                wraplength=210,
                justify="center",
            )
            lbl.pack(padx=2, pady=2)
            self.bubble_win = win
            self._bubble_label = lbl
        else:
            self._bubble_label.configure(text=text)

        self.bubble_win.update_idletasks()
        self._reposition_bubble()
        self.bubble_job = self.root.after(duration_ms, self._hide_bubble)

    def _reposition_bubble(self) -> None:
        if self.bubble_win is None or not self.bubble_win.winfo_exists():
            return
        bw = self.bubble_win.winfo_reqwidth()
        bh = self.bubble_win.winfo_reqheight()
        bx = int(self.x + self.canvas_w // 2 - bw // 2)
        bx = max(8, min(self.work_right - bw - 8, bx))
        by = max(8, int(self.y - bh + 4))
        self.bubble_win.geometry(f"+{bx}+{by}")

    def _hide_bubble(self) -> None:
        self.bubble_job = None
        if self.bubble_win is not None and self.bubble_win.winfo_exists():
            self.bubble_win.destroy()
        self.bubble_win = None

    # --- Status & Rename Popup ---
    def open_status_window(self) -> None:
        if self.status_win is not None and self.status_win.winfo_exists():
            self.status_win.lift()
            return

        win = tk.Toplevel(self.root)
        win.title(f"{self.stats.pet_name}'s Status")
        win.geometry("280x270")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.configure(bg="#FFF8F0")
        self.status_win = win

        mood_tag, mood_msg = self.stats.mood()
        tk.Label(
            win,
            text=f"{self.stats.pet_name} • {mood_tag}",
            font=("Segoe UI", 12, "bold"),
            bg="#FFF8F0",
            fg="#2B2129",
        ).pack(pady=(12, 2))
        tk.Label(win, text=mood_msg, font=("Segoe UI", 9), bg="#FFF8F0", fg="#7A6558").pack(pady=(0, 10))

        for label, val, color in [
            ("Hunger", self.stats.hunger, "#FFB36B"),
            ("Happiness", self.stats.happiness, "#FF8FA3"),
            ("Energy", self.stats.energy, "#78C8FF"),
        ]:
            row = tk.Frame(win, bg="#FFF8F0")
            row.pack(fill="x", padx=20, pady=4)
            tk.Label(row, text=f"{label}: {int(val)}%", width=14, anchor="w", bg="#FFF8F0", fg="#2B2129", font=("Segoe UI", 9)).pack(side="left")
            bar_bg = tk.Frame(row, bg="#E5DDD5", height=12, width=120)
            bar_bg.pack(side="left", fill="x", expand=True)
            bar_bg.pack_propagate(False)
            tk.Frame(bar_bg, bg=color, width=max(2, int(1.2 * val))).pack(side="left", fill="y")

        tk.Label(
            win,
            text=f"Pomodoros completed: {self.stats.pomodoros_completed}",
            font=("Segoe UI", 9, "bold"),
            bg="#FFF8F0",
            fg="#E87548",
        ).pack(pady=(10, 6))

        rename_row = tk.Frame(win, bg="#FFF8F0")
        rename_row.pack(pady=6)
        name_var = tk.StringVar(value=self.stats.pet_name)
        tk.Entry(rename_row, textvariable=name_var, width=14).pack(side="left", padx=4)

        def save_name() -> None:
            new_name = name_var.get().strip()
            if new_name:
                self.stats.pet_name = new_name[:18]
                self.stats.save()
                self.say(f"Call me {self.stats.pet_name}!")
                win.destroy()

        tk.Button(
            rename_row,
            text="Rename",
            bg="#FFB36B",
            fg="#2B2129",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            command=save_name,
        ).pack(side="left", padx=4)

    # --- Loops ---
    def _animate_loop(self) -> None:
        self.anim_frame = (self.anim_frame + 1) % 12

        # Update floating particles with gentle sinusoidal drift
        alive: List[List[int]] = []
        for p in self.particles:
            item_id, ttl = p
            if ttl > 0:
                drift_x = math.sin(ttl * 0.35) * 1.1
                self.canvas.move(item_id, drift_x, -1.4)
                alive.append([item_id, ttl - 1])
            else:
                self.canvas.delete(item_id)
        self.particles = alive

        # Occasional sleepy Zzz particle
        if self.state == "sleep" and self.anim_frame == 0 and random.random() < 0.45:
            self.spawn_particles("Z", "#A5B4FC", count=1)

        # Pick 12-frame sprite (pixel pets step every 3 ticks)
        valid_states = ("idle", "walk", "sleep", "happy", "eat", "held", "focus", "dance", "jump")
        state_key = self.state if self.state in valid_states else "idle"
        idx = self.anim_frame if self.stats.pet_type == "girl" else (self.anim_frame // 3)
        frame_name = f"{state_key}_{idx}"

        img = self.sprites.get(frame_name, self.direction)
        self.canvas.itemconfig(self.sprite_item, image=img)
        self.canvas.coords(self.sprite_item, self.canvas_w // 2, self.canvas_h - img.height() // 2)

        # State transitions
        if self.state not in ("held", "sleep", "focus"):
            self.state_ticks_left -= 1
            if self.state_ticks_left <= 0:
                self._choose_next_state()

        self.root.after(50, self._animate_loop)

    def _choose_next_state(self) -> None:
        if self.movement_mode == "stay":
            self.state = "idle"
            self.state_ticks_left = 45
            return

        if self.movement_mode == "follow":
            self.state = "walk"
            self.state_ticks_left = 24
            return

        # Roam mode
        if self.stats.energy < 18 and random.random() < 0.45:
            self.state = "sleep"
            self.state_ticks_left = 110
            return

        roll = random.random()
        if roll < 0.45:
            self.state = "walk"
            self.direction = random.choice(["left", "right"])
            self.walk_speed = random.uniform(1.4, 2.4)
            self.state_ticks_left = random.randint(40, 85)
        elif roll < 0.56:
            self.state = "dance"
            self.state_ticks_left = 48
            self.spawn_particles("♪", "#FF8FA3", count=2)
        elif roll < 0.64:
            self.state = "jump"
            self.state_ticks_left = 24
            if self.y >= self._current_floor_y - 4:
                self.vy = -9.5
        else:
            self.state = "idle"
            self.state_ticks_left = random.randint(40, 75)

    def _ignore_hwnds(self) -> Set[int]:
        hwnds: Set[int] = set()
        for win in (
            self.root,
            self.bubble_win,
            self.status_win,
            self.strawberry_win,
            self.pomodoro.window,
            self.todo.window,
            self.games.window,
            self.tree.win,
            self.snow.win,
        ):
            if win is not None:
                try:
                    if win.winfo_exists():
                        hwnds.add(int(win.winfo_id()))
                        parent = ctypes.windll.user32.GetParent(int(win.winfo_id()))
                        if parent:
                            hwnds.add(int(parent))
                except Exception:
                    pass
        return hwnds

    def _physics_loop(self) -> None:
        moved = False

        if self.state != "held":
            # Determine floor (either active window top edge or taskbar ground)
            floor_y = self.ground_y
            if self.stats.sit_on_windows:
                fg = get_foreground_rect(self._ignore_hwnds())
                if fg is not None:
                    w_left, w_top, w_right, _ = fg
                    pet_center_x = self.x + self.canvas_w / 2.0
                    perch_y = float(w_top - self.canvas_h + 6)
                    if w_left <= pet_center_x <= w_right and self.y <= perch_y + 18 and perch_y > 10:
                        floor_y = min(self.ground_y, perch_y)
            self._current_floor_y = floor_y

            # Realistic gravity & jump arc
            if self.gravity_enabled and (self.y < floor_y or self.vy < 0):
                self.vy = min(14.0, self.vy + 0.75)
                self.y += self.vy
                if self.y >= floor_y:
                    self.y = floor_y
                    self.vy = 0.0
                moved = True
            elif self.gravity_enabled and self.y > floor_y and abs(self.y - floor_y) <= 18:
                self.y = floor_y
                self.vy = 0.0
                moved = True
            else:
                self.vy = 0.0

            # Compute target horizontal velocity with smooth easing
            target_vx = 0.0

            if self.fetch_target_x is not None:
                dx = self.fetch_target_x - self.x
                if abs(dx) <= 14:
                    self.fetch_target_x = None
                    self.vx = 0.0
                    if self.strawberry_win is not None and self.strawberry_win.winfo_exists():
                        self.strawberry_win.destroy()
                    self.strawberry_win = None
                    self.stats.feed(15.0, "caught strawberry")
                    self.stats.save()
                    self.state = "happy"
                    self.state_ticks_left = 48
                    play_effect("catch", self.stats.sound_enabled)
                    self.spawn_hearts(4)
                    self.say("Caught the strawberry! 🍓♥", duration_ms=2600)
                else:
                    self.state = "walk"
                    self.direction = "right" if dx > 0 else "left"
                    target_vx = 3.8 if dx > 0 else -3.8
            elif self.state == "walk":
                if self.movement_mode == "follow":
                    mx = self.root.winfo_pointerx() - self.canvas_w // 2
                    dx = mx - self.x
                    if abs(dx) > 18:
                        self.direction = "right" if dx > 0 else "left"
                        target_vx = max(-3.5, min(3.5, dx * 0.05))
                    else:
                        self.state = "idle"
                        target_vx = 0.0
                else:
                    target_vx = self.walk_speed if self.direction == "right" else -self.walk_speed

            # Smooth momentum / friction
            if target_vx != 0.0:
                self.vx += (target_vx - self.vx) * 0.16
            else:
                self.vx *= 0.82
                if abs(self.vx) < 0.08:
                    self.vx = 0.0

            if self.vx != 0.0:
                self.x += self.vx
                if self.x <= 10:
                    self.x = 10.0
                    self.vx = 0.0
                    self.direction = "right"
                elif self.x >= self.work_right - self.canvas_w - 10:
                    self.x = float(self.work_right - self.canvas_w - 10)
                    self.vx = 0.0
                    self.direction = "left"
                moved = True

            if moved:
                self.root.geometry(f"+{int(round(self.x))}+{int(round(self.y))}")
                self._reposition_bubble()

        self.root.after(20, self._physics_loop)

    def _wellness_loop(self) -> None:
        if self.stats.wellness_nudges and self.state != "sleep":
            play_effect("pet", self.stats.sound_enabled)
            self.spawn_particles("★", "#78C8FF", count=2)
            self.say("20-20-20 check! Look away for 20s & sip water~", duration_ms=5000)
        self.root.after(20 * 60 * 1000, self._wellness_loop)

    def _stats_loop(self) -> None:
        if self.state == "sleep":
            self.stats.rest_tick()
            if self.stats.energy >= 98 and self.state_ticks_left > 100:
                self.state = "idle"
                self.state_ticks_left = 10
                self.say("All rested up! ★")
        else:
            self.stats.active_tick()

        # Gentle care reminders
        if self.stats.hunger < 20 and random.random() < 0.35:
            self.say(f"{self.stats.pet_name} is hungry! Right-click to feed 🐟")
        elif self.stats.happiness < 25 and random.random() < 0.35:
            self.say(f"Click {self.stats.pet_name} for some pets ♥")

        self.stats.save()
        self.root.after(30000, self._stats_loop)

    def quit_app(self) -> None:
        self.stats.save()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    DesktopPet().run()
