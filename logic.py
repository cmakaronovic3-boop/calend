"""Логика без интерфейса: даты, задачи, шрифт 5x7, пружина."""
import json
import os
from datetime import date

FONT = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
}


def digit_points(ch):
    rows = FONT[ch].split()
    return [(x, y) for y, row in enumerate(rows) for x, v in enumerate(row) if v == "1"]


def morph_pairs(old, new):
    """Пары (откуда, куда, альфа_старт, альфа_конец) для перетекания цифр."""
    def near(p, pts):
        px, py = p
        best, best_d = None, None
        for q in pts:
            d = (px - q[0]) ** 2 + (py - q[1]) ** 2
            if best_d is None or d < best_d:
                best, best_d = q, d
        return best

    left = list(old)
    pairs = []
    for target in new:
        if left:
            src = near(target, left)
            left.remove(src)
            pairs.append((src, target, 1.0, 1.0))
        else:
            src = near(target, old) if old else target
            pairs.append((src, target, 0.0, 1.0))
    for src in left:
        pairs.append((src, near(src, new) if new else src, 1.0, 0.0))
    return pairs


def spring_step(x, v, dt, stiffness=170.0, damping=0.7):
    """Пружина от 0 к 1 с малыми подшагами."""
    c = 2 * damping * stiffness ** 0.5
    steps = max(1, int(dt * 240) + 1)
    h = dt / steps
    for _ in range(steps):
        v += (stiffness * (1 - x) - c * v) * h
        x += v * h
    return x, v


def shift_month(year, month, delta):
    index = year * 12 + month - 1 + delta
    return index // 12, index % 12 + 1


def days_left_text(day, today):
    n = (day - today).days
    if n < 0:
        return "просрочено"
    return {0: "сегодня", 1: "завтра"}.get(n, f"дней до срока: {n}")


class Store:
    """Задачи по датам в JSON-файле."""

    def __init__(self, path):
        self.path = path
        try:
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)
        except (OSError, ValueError):
            self.data = {}
        if not isinstance(self.data, dict):
            self.data = {}

    def get(self, day: date):
        return self.data.get(day.isoformat(), [])

    def add(self, day: date, text):
        text = text.strip()
        if text:
            self.data.setdefault(day.isoformat(), []).append(text)
            self._save()

    def remove(self, day: date, index):
        items = self.data.get(day.isoformat(), [])
        if 0 <= index < len(items):
            items.pop(index)
            if not items:
                del self.data[day.isoformat()]
            self._save()

    def _save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False)
        os.replace(tmp, self.path)
