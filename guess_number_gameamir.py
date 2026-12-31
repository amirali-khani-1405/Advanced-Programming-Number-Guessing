"""بازی حدس عدد با رابط گرافیکی (Tkinter)"""
import json
import random
import tkinter as tk
from pathlib import Path

# سطح: (بیشترین عدد، تعداد فرصت)
LEVELS = {"آسان": (50, 10), "متوسط": (100, 7), "سخت": (500, 9)}
RECORD_FILE = Path(__file__).with_name("records.json")

W, H = 520, 640
NIGHT, PURPLE, CARD = "#14123a", "#4b2a85", "#251f5c"
GOLD, PINK, CYAN, WHITE, MUTED = "#ffd166", "#ef476f", "#4cc9f0", "#ffffff", "#8d88b8"


def load_records():
    try:
        return json.loads(RECORD_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_records(records):
    try:
        RECORD_FILE.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def mix(a, b, t):
    """ترکیب دو رنگ برای ساخت پس‌زمینه‌ی طیفی"""
    x = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(p + (q - p) * t) for p, q in zip(x, y))


class GuessGame:
    def __init__(self, root):
        self.root = root
        self.records = load_records()
        self.level = "متوسط"
        self.round = 0
        root.title("بازی حدس عدد")
        root.resizable(False, False)
        self.c = tk.Canvas(root, width=W, height=H, highlightthickness=0)
        self.c.pack()
        self.entry = tk.Entry(self.c, font=("Tahoma", 24, "bold"), width=6, justify="center",
                              bd=0, bg=WHITE, fg=NIGHT, insertbackground=NIGHT)
        self.entry.bind("<Return>", lambda e: self.submit())
        self.draw_background()
        self.new_game()

    # ---------- رسم ----------
    def draw_background(self):
        for y in range(0, H, 4):
            self.c.create_rectangle(0, y, W, y + 4, fill=mix(NIGHT, PURPLE, y / H), width=0)
        for _ in range(70):
            x, y, r = random.randint(0, W), random.randint(0, H), random.choice((1, 1, 2))
            self.c.create_oval(x - r, y - r, x + r, y + r, fill=MUTED, width=0)

    def rounded(self, x1, y1, x2, y2, r, **kw):
        points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                  x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.c.create_polygon(points, smooth=True, **kw)

    def text(self, x, y, value, size=13, color=WHITE, bold=False, **kw):
        font = ("Tahoma", size, "bold" if bold else "normal")
        return self.c.create_text(x, y, text=value, font=font, fill=color, **kw)

    def button(self, x, y, w, label, color, action):
        tag = f"btn_{x}_{y}"
        self.rounded(x - w / 2, y - 21, x + w / 2, y + 21, 20, fill=color, tags=("ui", tag))
        self.text(x, y, label, 13, NIGHT, True, tags=("ui", tag))
        self.c.tag_bind(tag, "<Button-1>", lambda e: action())
        self.c.tag_bind(tag, "<Enter>", lambda e: self.c.config(cursor="hand2"))
        self.c.tag_bind(tag, "<Leave>", lambda e: self.c.config(cursor=""))

    def draw(self):
        self.c.delete("ui")
        self.text(W / 2, 45, "بازی حدس عدد", 28, GOLD, True, tags="ui")
        for i, name in enumerate(LEVELS):
            self.button(390 - i * 130, 100, 110, name,
                        CYAN if name == self.level else MUTED,
                        lambda n=name: self.set_level(n))

        # دایره‌ی عدد مخفی
        self.c.create_oval(190, 140, 330, 280, fill=CARD, outline=GOLD, width=6, tags="ui")
        shown = str(self.secret) if self.over else "؟"
        self.text(260, 210, shown, 46, GOLD, True, tags="ui")
        self.text(260, 310, self.message, 15, self.color, True, tags=("ui", "msg"))

        # نوار محدوده: با هر حدس کوچک‌تر می‌شود
        left, right = 50, 470
        span = self.max_number - 1
        x1 = left + (self.low - 1) / span * (right - left)
        x2 = left + (self.high - 1) / span * (right - left)
        self.rounded(left, 345, right, 369, 12, fill=CARD, tags="ui")
        self.c.create_rectangle(x1, 349, max(x2, x1 + 4), 365, fill=CYAN, width=0, tags="ui")
        self.text(left, 388, str(self.low), color=CYAN, bold=True, tags="ui")
        self.text(right, 388, str(self.high), color=CYAN, bold=True, tags="ui")

        # قلب‌ها = فرصت‌های باقی‌مانده
        total = LEVELS[self.level][1]
        for i in range(total):
            x = 260 + (i - (total - 1) / 2) * 34
            self.text(x, 420, "♥", 24, PINK if i < self.attempts_left else CARD, tags="ui")

        if self.over:
            self.button(260, 485, 180, "بازی دوباره", GOLD, self.new_game)
        else:
            self.rounded(245, 460, 400, 510, 20, fill=WHITE, tags="ui")
            self.c.create_window(322, 485, window=self.entry, tags="ui")
            self.button(165, 485, 130, "حدس بزن", GOLD, self.submit)

        for i, (guess, hint) in enumerate(self.guesses):
            x, y = 440 - (i % 5) * 90, 545 + (i // 5) * 36
            self.rounded(x - 38, y - 15, x + 38, y + 15, 14, fill=CARD, tags="ui")
            self.text(x, y, f"{hint} {guess}", 12, bold=True, tags="ui")

        best = self.records.get(self.level, "-")
        self.text(260, 618, f"رکورد این سطح: {best}", 11, MUTED, tags="ui")

    # ---------- منطق ----------
    def set_level(self, name):
        self.level = name
        self.new_game()

    def new_game(self):
        self.round += 1  # توقف انیمیشن‌های دور قبل
        self.c.delete("confetti")
        self.max_number, self.attempts_left = LEVELS[self.level]
        self.secret = random.randint(1, self.max_number)
        self.low, self.high = 1, self.max_number
        self.guesses = []
        self.over = False
        self.message, self.color = f"عددی بین ۱ تا {self.max_number} حدس بزن", WHITE
        self.entry.delete(0, "end")
        self.draw()
        self.entry.focus_set()

    def submit(self):
        if self.over:
            return
        try:
            guess = int(self.entry.get())
        except ValueError:
            guess = 0
        if not 1 <= guess <= self.max_number:
            self.message, self.color = f"یک عدد بین ۱ تا {self.max_number} وارد کن", PINK
            self.draw()
            self.shake()
            return

        self.entry.delete(0, "end")
        self.attempts_left -= 1
        won = guess == self.secret
        hint = "✓" if won else ("▲" if guess < self.secret else "▼")
        self.guesses.append((guess, hint))

        if won:
            count = len(self.guesses)
            if count < self.records.get(self.level, count + 1):
                self.records[self.level] = count
                save_records(self.records)
            self.over = True
            self.message, self.color = f"آفرین! با {count} حدس برنده شدی", GOLD
        else:
            if guess < self.secret:
                self.low = max(self.low, guess + 1)
                word = "بزرگ‌تر"
            else:
                self.high = min(self.high, guess - 1)
                word = "کوچک‌تر"
            close = abs(guess - self.secret) <= self.max_number * 0.05
            self.message = f"{'داغ شدی! ' if close else ''}عدد {word} است"
            self.color = PINK if close else CYAN
            if self.attempts_left == 0:
                self.over = True
                self.message, self.color = "فرصت‌هایت تمام شد!", PINK
        self.draw()
        if won:
            self.confetti()
        else:
            self.shake()

    # ---------- انیمیشن ----------
    def shake(self, moves=(10, -20, 20, -20, 10)):
        if moves:
            self.c.move("msg", moves[0], 0)
            self.root.after(40, lambda: self.shake(moves[1:]))

    def confetti(self):
        pieces = []
        for _ in range(90):
            x, y = random.randint(0, W), random.randint(-H, 0)
            item = self.c.create_rectangle(x, y, x + 7, y + 11, width=0, tags="confetti",
                                           fill=random.choice((GOLD, PINK, CYAN, WHITE)))
            pieces.append((item, random.randint(6, 13)))
        current = self.round

        def fall(steps=0):
            if current != self.round:
                return
            for item, speed in pieces:
                self.c.move(item, random.randint(-2, 2), speed)
            if steps < 200:
                self.root.after(25, fall, steps + 1)
            else:
                self.c.delete("confetti")

        fall()


if __name__ == "__main__":
    window = tk.Tk()
    GuessGame(window)
    window.mainloop()
