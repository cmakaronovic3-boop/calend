import calendar
import json
import os
import textwrap
from datetime import date, datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

import dots
from dots import CFG, DotButton, DotText, accent
from logic import Store, days_left_text, shift_month

BLACK = (0, 0, 0, 1)
CARD = (0.08, 0.08, 0.09, 1)
WHITE = (0.95, 0.95, 0.95)
MUTED = (0.5, 0.5, 0.54)
MONTHS = ("Январь Февраль Март Апрель Май Июнь Июль Август "
          "Сентябрь Октябрь Ноябрь Декабрь").split()
OPTIONS = [("appear", "Появление", dots.APPEAR),
           ("spring", "Пружина", [s[0] for s in dots.SPRINGS]),
           ("speed", "Скорость", [str(s) for s in dots.SPEEDS]),
           ("radius", "Точка", [str(r) for r in dots.RADII]),
           ("size", "Размер", [str(s) for s in dots.SIZES]),
           ("color", "Цвет", [str(i + 1) for i in range(len(dots.COLORS))]),
           ("grid", "Фон-сетка", ["нет", "да"])]


class Root(BoxLayout):
    def __init__(self, store, cfg_path, **kw):
        super().__init__(orientation="vertical", padding=dp(10), spacing=dp(6), **kw)
        self.store, self.cfg_path = store, cfg_path
        self.today = self.selected = date.today()
        self.year, self.month = self.today.year, self.today.month
        self.settings = False
        self.tasks_key = None
        self.build_ui()
        Clock.schedule_interval(self.tick, 1)

    def build_ui(self):
        self.clear_widgets()
        self.tasks_key = None
        top = BoxLayout(size_hint_y=None, height=dp(64))
        self.clock = DotText(datetime.now().strftime("%H:%M"), cell=8)
        top.add_widget(self.clock)
        top.add_widget(DotButton("*", self.toggle, bg=BLACK, size_hint_x=None, width=dp(44)))
        self.add_widget(top)
        if self.settings:
            for key, name, values in OPTIONS:
                self.add_widget(DotButton(f"{name}: {values[CFG[key]]}",
                                          lambda k=key, n=len(values): self.cycle(k, n),
                                          color=WHITE, size_hint_y=None, height=dp(44)))
            self.add_widget(BoxLayout())
            return

        head = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        head.add_widget(DotButton("<", lambda: self.move(-1), size_hint_x=0.18))
        self.title = DotButton("", self.go_today, bg=BLACK, color=WHITE)
        head.add_widget(self.title)
        head.add_widget(DotButton(">", lambda: self.move(1), size_hint_x=0.18))
        self.add_widget(head)

        grid = GridLayout(cols=7, spacing=dp(3), size_hint_y=None, height=dp(270))
        for name in ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"):
            grid.add_widget(DotText(name, cell=2, color=MUTED, animate=False))
        self.cells = []
        for i in range(42):
            cell = DotButton("", lambda n=i: self.pick(n))
            cell.snap = None
            self.cells.append(cell)
            grid.add_widget(cell)
        self.add_widget(grid)

        self.info = DotText("", cell=2, color=MUTED, size_hint_y=None, height=dp(36))
        self.add_widget(self.info)
        scroll = ScrollView()
        self.tasks = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.tasks.bind(minimum_height=self.tasks.setter("height"))
        scroll.add_widget(self.tasks)
        self.add_widget(scroll)

        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        box = RelativeLayout()
        self.entry = TextInput(multiline=False, background_normal="", background_active="",
                               background_color=CARD, foreground_color=(0, 0, 0, 0),
                               cursor_color=(0, 0, 0, 0))
        self.entry.bind(text=self.typed, on_text_validate=lambda *_: self.add_task())
        self.preview = DotText("Новая задача", cell=2.2, color=MUTED)
        box.add_widget(self.entry)
        box.add_widget(self.preview)
        row.add_widget(box)
        row.add_widget(DotButton("+", self.add_task, bg=accent() + (1,), color=(0, 0, 0),
                                 cell=4, size_hint_x=None, width=dp(56)))
        self.add_widget(row)
        self.refresh(animate=False)

    def typed(self, _widget, text):
        self.preview.style(WHITE if text else MUTED)
        self.preview.set(text[-22:] + "_" if text else "Новая задача")

    def tick(self, _dt):
        self.clock.set(datetime.now().strftime("%H:%M"))
        if date.today() != self.today:
            self.today = date.today()
            if not self.settings:
                self.refresh()

    def toggle(self):
        self.settings = not self.settings
        self.build_ui()

    def cycle(self, key, count):
        CFG[key] = (CFG[key] + 1) % count
        with open(self.cfg_path, "w", encoding="utf-8") as f:
            json.dump(CFG, f)
        self.build_ui()

    def move(self, delta):
        year, month = shift_month(self.year, self.month, delta)
        if 1 <= year <= 9999:
            self.year, self.month = year, month
            self.refresh()

    def go_today(self):
        self.selected, self.year, self.month = self.today, self.today.year, self.today.month
        self.refresh()

    def pick(self, index):
        day = self.days[index]
        if day:
            self.selected = date(self.year, self.month, day)
            self.refresh()

    def add_task(self):
        self.store.add(self.selected, self.entry.text)
        self.entry.text = ""
        self.refresh()

    def delete(self, index):
        self.store.remove(self.selected, index)
        self.refresh()

    def refresh(self, animate=True):
        self.title.dots.set(f"{MONTHS[self.month - 1]} {self.year}", animate)
        self.days = [d for week in calendar.Calendar().monthdayscalendar(self.year, self.month)
                     for d in week]
        self.days += [0] * (42 - len(self.days))
        for num, cell in zip(self.days, self.cells):
            day = date(self.year, self.month, num) if num else None
            chosen = day == self.selected
            is_today = day == self.today
            marked = bool(day and self.store.get(day))
            state = (num, chosen, is_today, marked)
            if state == cell.snap:
                continue  # клетка не изменилась - не трогаем
            cell.snap = state
            cell.background_color = accent() + (1,) if chosen else CARD if num else BLACK
            cell.dots.style((0, 0, 0) if chosen else None if is_today else WHITE, marked)
            cell.dots.set(str(num) if num else "", animate)
        self.info.set(f"{self.selected:%d.%m.%Y}\n{days_left_text(self.selected, self.today)}", animate)
        items = self.store.get(self.selected)
        key = (self.selected, tuple(items))
        if key == self.tasks_key:
            return  # список задач тот же - не пересоздаём и не анимируем заново
        self.tasks_key = key
        self.tasks.clear_widgets()
        if not items:
            self.tasks.add_widget(DotText("Задач нет", color=MUTED, animate=animate,
                                          size_hint_y=None, height=dp(40)))
        for i, item in enumerate(items):
            text = item if len(item) <= 70 else item[:69] + "."
            lines = textwrap.wrap(text, 24) or [" "]
            height = dp(22 * len(lines) + 22)
            row = BoxLayout(size_hint_y=None, height=height, spacing=dp(4))
            row.add_widget(DotText("\n".join(lines), cell=2.2, color=WHITE, animate=animate))
            row.add_widget(DotButton("×", lambda n=i: self.delete(n),
                                     size_hint_x=None, width=dp(44)))
            self.tasks.add_widget(row)


class CalendarApp(App):
    title = "Календарь"

    def build(self):
        Window.clearcolor = BLACK
        Window.softinput_mode = "below_target"
        cfg_path = os.path.join(self.user_data_dir, "settings.json")
        try:
            with open(cfg_path, encoding="utf-8") as f:
                saved = json.load(f)
            for key, _, values in OPTIONS:
                CFG[key] = int(saved.get(key, 0)) % len(values)
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        return Root(Store(os.path.join(self.user_data_dir, "tasks.json")), cfg_path)

    def on_pause(self):
        return True
