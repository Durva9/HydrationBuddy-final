"""
Hydration Buddy - a tiny desktop water reminder companion.

Uses a real walking + drinking animation sequence (extracted from your video,
background-removed and cropped to a consistent canvas). She walks in from the
right edge of your screen with an actual leg-moving walk cycle, stops near the
clock, asks you to drink water, plays a real drink animation when you confirm,
then turns and walks back off screen.

Folder layout expected:
    hydration_buddy.py
    assets/
        walk/
            f_001.png ... f_063.png   <- walk cycle (legs moving)
            f_064.png ... f_144.png   <- raise bottle + drink sequence

Author: built for you 💧
"""

import json
import queue
import threading
import traceback
import tkinter as tk
from datetime import datetime, date
from pathlib import Path

from PIL import Image, ImageTk, ImageDraw, ImageOps
import pystray

# --------------------------------------------------------------------------
# Configuration & storage
# --------------------------------------------------------------------------
APP_DIR = Path.home() / "HydrationBuddy"
APP_DIR.mkdir(exist_ok=True)
DATA_FILE = APP_DIR / "hydration_data.json"
CONFIG_FILE = APP_DIR / "config.json"
LOG_FILE = APP_DIR / "error.log"

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
WALK_DIR = ASSETS_DIR / "walk"

DEFAULT_CONFIG = {
    "reminder_minutes": 30,   # how often the buddy checks in
    "snooze_minutes": 10,     # how long a snooze lasts
    "daily_goal": 8           # glasses per day, just for tracking/fun
}


def log_error(context):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n--- {datetime.now()} | {context} ---\n")
        f.write(traceback.format_exc())
        f.write("\n")


def load_config():
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text())
            return {**DEFAULT_CONFIG, **cfg}
        except Exception:
            pass
    CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2))
    return dict(DEFAULT_CONFIG)


def load_data():
    today = date.today().isoformat()
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text())
            if data.get("date") == today:
                return data
        except Exception:
            pass
    return {"date": today, "count": 0}


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2))


# --------------------------------------------------------------------------
# Tray icon image (simple original water-drop, drawn in code - no assets needed)
# --------------------------------------------------------------------------
def make_tray_image():
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon(
        [(32, 6), (52, 40), (52, 46), (46, 54), (18, 54), (12, 46), (12, 40)],
        fill=(64, 156, 255, 255),
    )
    d.ellipse((12, 30, 52, 58), fill=(64, 156, 255, 255))
    d.ellipse((22, 24, 30, 32), fill=(180, 220, 255, 255))
    return img


# --------------------------------------------------------------------------
# The walking buddy: a real walk-cycle + drink animation (from your video)
# walks in from the right, stops near the clock, shows a speech bubble asking
# you to drink water, plays a real drinking animation on confirm, then turns
# and walks back off. Borderless + transparent window so only the
# character/bubble/buttons are visible (no box).
# --------------------------------------------------------------------------
KEY_COLOR = "#ff00fe"  # magic transparent color (Windows -transparentcolor trick)

WALK_FRAME_COUNT = 63     # f_001..f_063 = walk cycle (legs moving)
TOTAL_FRAME_COUNT = 144   # f_064..f_144 = raise bottle + drink

WALK_TICK_MS = 45         # ms between walk-cycle frame advances
DRINK_TICK_MS = 45        # ms between drink-sequence frame advances
MOVE_TICK_MS = 25         # ms between position updates while walking


class SpriteBuddy:
    STATE_IN = "walking_in"
    STATE_RAISE = "raising_bottle"
    STATE_IDLE = "idle"
    STATE_DRINKING = "drinking"
    STATE_LOWER = "lowering_bottle"
    STATE_OUT = "walking_out"

    RAISE_SPLIT = 10   # frames 0-9  (orig 64-73): bottle rising to chin
    SIP_END = 22        # frames 10-21 (orig 74-85): actual tilt + sip motion
                        # after this the source footage is just a static hold,
                        # so we stop there and lower the bottle ourselves

    def __init__(self, root, on_drank, on_snooze):
        self.root = root
        self.on_drank = on_drank
        self.on_snooze = on_snooze
        self.win = None
        self.state = None
        self.x = 0
        self.target_x = 0
        self.y = 0
        self.step = 6
        self._after_id = None  # single timer handle - only ONE animation loop ever runs

        # frame data, loaded lazily once root exists
        self.walk_frames = []          # facing left, walking in
        self.walk_frames_flipped = []  # facing right, walking out
        self.drink_frames = []         # raise bottle + drink
        self.walk_idx = 0
        self.drink_idx = 0
        self.lower_idx = 0
        self.idle_toggle = 0

    def _cancel_timer(self):
        """Stop any pending scheduled tick so we never have two loops racing."""
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _ensure_sprites(self):
        if self.walk_frames:
            return
        pil_frames = []
        for i in range(1, TOTAL_FRAME_COUNT + 1):
            path = WALK_DIR / f"f_{i:03d}.png"
            pil_frames.append(Image.open(path).convert("RGBA"))

        walk_pil = pil_frames[:WALK_FRAME_COUNT]
        drink_pil = pil_frames[WALK_FRAME_COUNT:]

        self.walk_frames = [ImageTk.PhotoImage(im) for im in walk_pil]
        self.walk_frames_flipped = [
            ImageTk.PhotoImage(ImageOps.mirror(im)) for im in walk_pil
        ]
        # drink frames are mirrored to match the flipped facing used for
        # walking-in/idle, so there's no jarring flip when drinking starts;
        # she only turns to face the other way when she actually leaves.
        self.drink_frames = [ImageTk.PhotoImage(ImageOps.mirror(im)) for im in drink_pil]

    def is_showing(self):
        return self.win is not None

    def show(self, streak_count):
        try:
            self._show_impl(streak_count)
        except Exception:
            log_error("SpriteBuddy.show")
            raise

    def _show_impl(self, streak_count):
        if self.win is not None:
            return  # already out and about

        self._ensure_sprites()
        sprite_w = self.walk_frames[0].width()
        sprite_h = self.walk_frames[0].height()

        w = max(280, sprite_w + 100)      # guarantee the sprite + bubble fit, never clipped
        self.top_pad = 160                # room above the sprite for bubble+count+buttons
        h = sprite_h + self.top_pad
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        margin = 24
        self.y = sh - sprite_h - 70      # stand just above the taskbar
        self.target_x = sw - w - margin  # fully on-screen, clear of the right edge
        self.x = sw + 40                 # start just off-screen to the right

        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=KEY_COLOR)
        try:
            self.win.attributes("-transparentcolor", KEY_COLOR)  # Windows-only
        except tk.TclError:
            pass
        self.win.geometry(f"{w}x{h}+{self.x}+{self.y - self.top_pad}")

        # sync walking speed to the walk-cycle length so she finishes roughly
        # one full gait cycle right as she arrives, instead of freezing mid-stride
        distance = self.x - self.target_x
        self.step = max(2, round(distance / WALK_FRAME_COUNT))

        # --- comic-style speech box: black border, white fill, message +
        # today's glass count stacked together inside the SAME box ---
        self.bubble_box = tk.Frame(
            self.win, bg="white", highlightthickness=3,
            highlightbackground="black", highlightcolor="black", bd=0,
        )
        self.bubble_label = tk.Label(
            self.bubble_box, text="Time to drink water to stay healthy! and have glowing skin ♡",
            font=("Segoe UI", 11, "bold"), bg="white", fg="#1b1b1b",
            wraplength=220, justify="center", padx=10,
        )
        self.sub_label = tk.Label(
            self.bubble_box,
            text=f"Today: {streak_count} glass{'es' if streak_count != 1 else ''}",
            font=("Segoe UI", 9, "bold"), bg="white", fg="#1b1b1b",
        )
        self.bubble_label.pack(side="top", pady=(8, 2))
        self.sub_label.pack(side="top", pady=(0, 8))

        self.btn_frame = tk.Frame(self.win, bg=KEY_COLOR)
        self.yes_btn = tk.Button(
            self.btn_frame, text="YES, I DRANK", font=("Segoe UI", 9, "bold"),
            bg="#4caf50", fg="white", activebackground="#43a047",
            relief="solid", bd=2, highlightbackground="black",
            highlightthickness=2, padx=8, pady=5,
            command=self._drank,
        )
        self.snooze_btn = tk.Button(
            self.btn_frame, text="SNOOZE", font=("Segoe UI", 9, "bold"),
            bg="white", fg="#1b1b1b", activebackground="#eeeeee",
            relief="solid", bd=2, highlightbackground="black",
            highlightthickness=2, padx=8, pady=5,
            command=self._snooze,
        )
        self.yes_btn.grid(row=0, column=0, padx=4)
        self.snooze_btn.grid(row=0, column=1, padx=4)

        self.sprite_label = tk.Label(self.win, bg=KEY_COLOR, bd=0)
        self.sprite_label.pack(side="bottom", pady=(0, 4))

        self.walk_idx = 0
        self.state = self.STATE_IN
        self.sprite_label.configure(image=self.walk_frames_flipped[0])

        self._cancel_timer()
        self._animate()

    # ---- single unified loop: one timer only, ever, for the whole lifecycle ----
    def _animate(self):
        try:
            self._animate_impl()
        except Exception:
            log_error("SpriteBuddy._animate")
            self._destroy()

    def _animate_impl(self):
        if self.win is None:
            return

        if self.state == self.STATE_IN:
            self.x = max(self.x - self.step, self.target_x)
            self.walk_idx = (self.walk_idx + 1) % len(self.walk_frames_flipped)
            self.sprite_label.configure(image=self.walk_frames_flipped[self.walk_idx])
            self.win.geometry(f"+{self.x}+{self.y - self.top_pad}")
            if self.x <= self.target_x:
                self.state = self.STATE_RAISE
                self.drink_idx = 0
                self._after_id = self.root.after(DRINK_TICK_MS, self._animate)
            else:
                self._after_id = self.root.after(WALK_TICK_MS, self._animate)

        elif self.state == self.STATE_RAISE:
            # she brings the bottle up to her mouth BEFORE the reminder appears
            if self.drink_idx < self.RAISE_SPLIT:
                self.sprite_label.configure(image=self.drink_frames[self.drink_idx])
                self.drink_idx += 1
                self._after_id = self.root.after(DRINK_TICK_MS, self._animate)
            else:
                self.state = self.STATE_IDLE
                self._reveal_message()
                self._after_id = self.root.after(900, self._animate)

        elif self.state == self.STATE_OUT:
            self.x += self.step
            self.walk_idx = (self.walk_idx + 1) % len(self.walk_frames)
            self.sprite_label.configure(image=self.walk_frames[self.walk_idx])
            self.win.geometry(f"+{self.x}+{self.y - self.top_pad}")
            if self.x > self.root.winfo_screenwidth():
                self._destroy()
            else:
                self._after_id = self.root.after(WALK_TICK_MS, self._animate)

        elif self.state == self.STATE_IDLE:
            # she's already holding the bottle up near her mouth, waiting on you —
            # hold that pose steady (no need to sway, she's mid-gesture)
            self.sprite_label.configure(image=self.drink_frames[self.RAISE_SPLIT - 1])
            self._after_id = self.root.after(900, self._animate)

        elif self.state == self.STATE_DRINKING:
            if self.drink_idx < self.SIP_END:
                self.sprite_label.configure(image=self.drink_frames[self.drink_idx])
                self.drink_idx += 1
                self._after_id = self.root.after(DRINK_TICK_MS, self._animate)
            else:
                # source footage just holds still after this, so we bring the
                # bottle back down ourselves rather than looking frozen
                self.state = self.STATE_LOWER
                self.lower_idx = self.RAISE_SPLIT - 1
                self._after_id = self.root.after(DRINK_TICK_MS, self._animate)

        elif self.state == self.STATE_LOWER:
            # play the raise frames backwards to bring the bottle back to her side
            if self.lower_idx >= 0:
                self.sprite_label.configure(image=self.drink_frames[self.lower_idx])
                self.lower_idx -= 1
                self._after_id = self.root.after(DRINK_TICK_MS, self._animate)
            else:
                self._begin_walk_out()

    def _reveal_message(self):
        self.bubble_box.pack(side="top", pady=(4, 0))
        self.btn_frame.pack(side="top", pady=(6, 4))

    def _drank(self):
        self._hide_message()
        self._cancel_timer()          # stop whatever loop (idle) was pending
        self.state = self.STATE_DRINKING
        self.drink_idx = self.RAISE_SPLIT  # continue from where the raise left off
        self._animate()
        self.on_drank()

    def _begin_walk_out(self):
        self._cancel_timer()          # stop whatever loop was pending before switching
        self.state = self.STATE_OUT
        self.walk_idx = 0
        self._animate()

    def _snooze(self):
        self._hide_message()
        self.on_snooze()
        self._begin_walk_out()

    def _hide_message(self):
        self.bubble_box.pack_forget()
        self.btn_frame.pack_forget()

    def _destroy(self):
        self._cancel_timer()
        if self.win is not None:
            self.win.destroy()
            self.win = None
        self.state = None


# --------------------------------------------------------------------------
# Main app: ties tkinter (main thread) + pystray (background thread) together
# --------------------------------------------------------------------------
class HydrationApp:
    def __init__(self):
        self.config = load_config()
        self.data = load_data()
        self.paused = False
        self.event_queue = queue.Queue()
        self._next_after_id = None  # single handle - only ONE reminder timer ever pending

        self.root = tk.Tk()
        self.root.withdraw()  # no main window, just tray + popups

        self.buddy = SpriteBuddy(self.root, self.log_drink, self.snooze)

        self.icon = pystray.Icon(
            "HydrationBuddy",
            make_tray_image(),
            "Hydration Buddy",
            menu=self._build_menu(),
        )

        self.tray_thread = threading.Thread(target=self.icon.run, daemon=True)
        self.tray_thread.start()

        self.root.after(1000, self._poll_queue)
        self._schedule_next(minutes=0.25)

    # ---- tray menu -------------------------------------------------
    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                "Show buddy now",
                lambda: self.event_queue.put("show_now"),
                default=True,
            ),
            pystray.MenuItem("Log a glass now", lambda: self.event_queue.put("drank")),
            pystray.MenuItem("Snooze 10 min", lambda: self.event_queue.put("snooze")),
            pystray.MenuItem(
                lambda item: "Resume reminders" if self.paused else "Pause reminders",
                lambda: self.event_queue.put("toggle_pause"),
            ),
            pystray.MenuItem("Quit", lambda: self.event_queue.put("quit")),
        )

    # ---- queue polling (tray thread -> queue -> tk main thread) -----
    def _poll_queue(self):
        try:
            while True:
                action = self.event_queue.get_nowait()
                try:
                    if action == "drank":
                        self.log_drink()
                    elif action == "snooze":
                        self.snooze()
                    elif action == "show_now":
                        self.buddy.show(self.data["count"])
                    elif action == "toggle_pause":
                        self.paused = not self.paused
                        self.icon.update_menu()
                    elif action == "quit":
                        self.quit()
                        return
                except Exception:
                    log_error(f"_poll_queue handling action={action}")
        except queue.Empty:
            pass
        self.root.after(500, self._poll_queue)

    # ---- core actions -------------------------------------------------
    def _schedule_next(self, minutes=None):
        # cancel any reminder timer already pending — without this, repeated
        # calls (button clicks, tray menu, snooze) stack up multiple timers
        # that each fire independently, which is why the popup was showing up
        # at random, overlapping intervals instead of the one you expect.
        if self._next_after_id is not None:
            try:
                self.root.after_cancel(self._next_after_id)
            except Exception:
                pass
            self._next_after_id = None
        mins = minutes if minutes is not None else self.config["reminder_minutes"]
        ms = int(mins * 60 * 1000)
        self._next_after_id = self.root.after(ms, self._trigger_popup)

    def _trigger_popup(self):
        if not self.paused:
            self.buddy.show(self.data["count"])
        else:
            self._schedule_next()

    def log_drink(self):
        self.data["count"] += 1
        save_data(self.data)
        self._schedule_next()

    def snooze(self):
        self._schedule_next(minutes=self.config["snooze_minutes"])

    def quit(self):
        try:
            self.icon.stop()
        except Exception:
            pass
        self.root.after(0, self.root.destroy)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    if not WALK_DIR.exists():
        raise SystemExit(
            f"Missing assets/walk folder: {WALK_DIR}\n"
            "Make sure 'assets/walk' (with f_001.png ... f_144.png) "
            "sits next to hydration_buddy.py."
        )
    app = HydrationApp()
    app.run()