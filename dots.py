import random

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.widget import Widget

from glyphs import points
from logic import morph_pairs, spring_step

APPEAR = ["Россыпь", "Волна", "Сразу"]
SPRINGS = [("Пружина", 0.7, 170), ("Мягко", 1.0, 55), ("Резко", 0.45, 900), ("Без", 1.0, 100000)]
SPEEDS = [1, 1.6, 0, 0.6]
RADII = [0.42, 0.5, 0.3]
SIZES = [1.0, 0.82, 0.66]
COLORS = [(0.35, 0.85, 1), (1, 1, 1), (1, 0.35, 0.35), (1, 0.65, 0.2),
          (1, 0.9, 0.3), (0.4, 0.9, 0.45), (0.75, 0.55, 1)]
CFG = {"appear": 0, "spring": 0, "speed": 0, "radius": 0, "size": 0, "color": 0, "grid": 0}


def accent():
    return COLORS[CFG["color"] % len(COLORS)]


class DotText(Widget):
    def __init__(self, text="", cell=2.6, color=None, **kw):
        super().__init__(**kw)
        self.cell, self.color = cell, color
        self.text, self.mark, self.event = None, False, None
        self.pairs, self.boxes = [], []
        self.t, self.v, self.cols, self.rows = 1.0, 0.0, 1, 7
        self.bind(pos=self.draw, size=self.draw)
        self.set(text)

    def layout(self, text):
        lines = text.split("\n")
        cols = max(1, max(len(s) for s in lines) * 6 - 1)
        rows = len(lines) * 9 - 2
        chars, boxes = [], []
        for j, line in enumerate(lines):
            start = -(len(line) * 6 - 1) / 2
            for i, ch in enumerate(line):
                ox, oy = start + i * 6, j * 9 - rows / 2
                boxes.append((ox, oy))
                chars.append([(ox + x, oy + y) for x, y in points(ch)])
        return chars, boxes, cols, rows

    def set(self, text):
        if text == self.text:
            self.draw()
            return
        first = not self.text
        chars, self.boxes, self.cols, self.rows = self.layout(text)
        old = [] if first else self.layout(self.text)[0]
        self.text = text
        mode = APPEAR[CFG["appear"]]
        self.kind = "in" if first else "morph"
        self.pairs = []
        rnd = random.Random(3 if mode == "Россыпь" else 11)
        if first:
            for p in (p for c in chars for p in c):
                if mode == "Россыпь":
                    src = (rnd.uniform(-self.cols, self.cols) / 2,
                           rnd.uniform(-self.rows, self.rows))
                    delay = 0.0
                else:
                    src = (p[0], p[1] + rnd.uniform(2, 5))
                    delay = 0.5 * (p[0] + self.cols / 2) / self.cols
                self.pairs.append((src, p, 0.0, 1.0, delay))
        else:
            for i in range(max(len(old), len(chars))):
                a = old[i] if i < len(old) else []
                b = chars[i] if i < len(chars) else []
                if not a and b:
                    a = [b[0]]
                self.pairs += [q + (0.0,) for q in morph_pairs(a, b)]
        if self.event:
            self.event.cancel()
            self.event = None
        self.t, self.v, self.time = 0.0, 0.0, 0.0
        instant = (SPEEDS[CFG["speed"]] == 0 or (first and mode == "Сразу")
                   or (not first and SPRINGS[CFG["spring"]][0] == "Без"))
        if instant:
            self.t, self.kind = 1.0, "morph"
        else:
            self.event = Clock.schedule_interval(self.step, 1 / 60)
        self.draw()

    def step(self, dt):
        speed = SPEEDS[CFG["speed"]] or 1
        dt = min(dt, 0.05)
        if self.kind == "in":
            self.time += dt / (0.7 * speed)
            self.t = min(1.0, self.time)
            done = self.t >= 1
        else:
            _, damping, stiffness = SPRINGS[CFG["spring"]]
            self.t, self.v = spring_step(self.t, self.v, dt, stiffness / speed ** 2, damping)
            done = abs(1 - self.t) < 0.003 and abs(self.v) < 0.03
            if done:
                self.t = 1.0
        self.draw()
        if done:
            self.event = None
        return not done

    def draw(self, *_):
        self.canvas.clear()
        if not self.text:
            return
        c = min(dp(self.cell) * SIZES[CFG["size"]], self.width / self.cols, self.height / self.rows)
        r = c * RADII[CFG["radius"]]
        cx, cy = self.center
        rgb = self.color or accent()

        def dot(x, y, a, rad):
            Color(rgb[0], rgb[1], rgb[2], a)
            Ellipse(pos=(cx + (x + 0.5) * c - rad, cy - (y + 0.5) * c - rad),
                    size=(2 * rad, 2 * rad), segments=8)

        with self.canvas:
            if CFG["grid"]:
                for ox, oy in self.boxes:
                    for x in range(5):
                        for y in range(7):
                            dot(ox + x, oy + y, 0.1, r)
            for (ax, ay), (bx, by), a0, a1, delay in self.pairs:
                t = self.t
                if self.kind == "in":
                    k = max(0.0, min(1.0, (t - delay) / (1 - delay)))
                    t = 1 - (1 - k) ** 3
                alpha = max(0.0, min(1.0, a0 + (a1 - a0) * t))
                grow = 0.4 + 0.6 * alpha if self.kind == "in" else 1
                dot(ax + (bx - ax) * t, ay + (by - ay) * t, alpha, r * grow)
            if self.mark:
                dot(-0.5, self.rows / 2 + 0.5, 1, max(r, dp(2)))


class DotButton(Button):
    def __init__(self, text, action, bg=(0.08, 0.08, 0.09, 1), cell=2.6, color=None, **kw):
        super().__init__(background_normal="", background_down="", background_color=bg, **kw)
        self.dots = DotText(text, cell=cell, color=color)
        self.add_widget(self.dots)
        self.bind(pos=self.sync, size=self.sync, on_release=lambda *_: action())

    def sync(self, *_):
        self.dots.pos = (self.x + 2, self.y + 4)
        self.dots.size = (self.width - 4, self.height - 8)
