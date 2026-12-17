import calendar
import os
from datetime import date, datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from logic import Store, days_left_text, digit_points, morph_pairs, shift_month, spring_step

BLACK = (0, 0, 0, 1)
CARD = (0.08, 0.08, 0.09, 1)
TEXT = (0.95, 0.95, 0.95, 1)
MUTED = (0.45, 0.45, 0.48, 1)
ACCENT = (0.35, 0.85, 1, 1)
MONTHS = ("Январь Февраль Март Апрель Май Июнь Июль Август "
          "Сентябрь Октябрь Ноябрь Декабрь").split()


class DotClock(Widget):
    """Точечные часы: при смене времени точки переезжают на пружине."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.text = datetime.now().strftime("%H%M")
        self.pairs = [morph_pairs(digit_points(c), digit_points(c)) for c in self.text]
        self.x_, self.v = 1.0, 0.0
        self.anim = None
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_interval(self.tick, 1)

    def tick(self, _dt):
        now = datetime.now().strftime("%H%M")
        if now == self.text:
            return
        self.pairs = [morph_pairs(digit_points(a), digit_points(b))
                      for a, b in zip(self.text, now)]
        self.text, self.x_, self.v = now, 0.0, 0.0
        if self.anim:
            self.anim.cancel()
        self.anim = Clock.schedule_interval(self.step, 1 / 60)

    def step(self, dt):
        self.x_, self.v = spring_step(self.x_, self.v, min(dt, 0.05))
        done = abs(1 - self.x_) < 0.002 and abs(self.v) < 0.02
        if done:
            self.x_ = 1.0
        self.draw()
        return not done

    def draw(self, *_):
        # 4 цифры по 5 колонок, 3 промежутка и двоеточие: 25 колонок
        cell = min(self.width / 25, self.height / 7)
        left = self.x + (self.width - cell * 25) / 2
        top = self.y + (self.height + cell * 7) / 2
        r = cell * 0.42
        t = self.x_
        self.canvas.clear()
        with self.canvas:
            def dot(col, row, alpha):
                Color(ACCENT[0], ACCENT[1], ACCENT[2], alpha)
                Ellipse(pos=(left + (col + 0.5) * cell - r, top - (row + 0.5) * cell - r),
                        size=(2 * r, 2 * r))

            for offset, pairs in zip((0, 6, 14, 20), self.pairs):
                for (ax, ay), (bx, by), a0, a1 in pairs:
                    alpha = max(0.0, min(1.0, a0 + (a1 - a0) * t))
                    dot(offset + ax + (bx - ax) * t, ay + (by - ay) * t, alpha)
            dot(12, 2, 1)
            dot(12, 4, 1)


def button(text, on_press, bg=CARD, color=TEXT, **kw):
    b = Button(text=text, background_normal="", background_down="",
               background_color=bg, color=color, **kw)
    b.bind(on_release=lambda *_: on_press())
    return b


def label(text, **kw):
    kw.setdefault("color", TEXT)
    return Label(text=text, **kw)


class Root(BoxLayout):
    def __init__(self, store, **kw):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(8), **kw)
        self.store = store
        self.today = self.selected = date.today()
        self.year, self.month = self.today.year, self.today.month

        self.add_widget(DotClock(size_hint_y=None, height=dp(80)))

        head = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        head.add_widget(button("<", lambda: self.move(-1), size_hint_x=0.18))
        self.title = button("", self.go_today, bg=BLACK, font_size=sp(19))
        head.add_widget(self.title)
        head.add_widget(button(">", lambda: self.move(1), size_hint_x=0.18))
        self.add_widget(head)

        self.grid = GridLayout(cols=7, spacing=dp(3), size_hint_y=None, height=dp(276))
        self.add_widget(self.grid)

        self.info = label("", size_hint_y=None, height=dp(28), color=MUTED)
        self.add_widget(self.info)

        scroll = ScrollView()
        self.tasks = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.tasks.bind(minimum_height=self.tasks.setter("height"))
        scroll.add_widget(self.tasks)
        self.add_widget(scroll)

        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        self.entry = TextInput(hint_text="Новая задача", multiline=False,
                               background_normal="", background_active="",
                               background_color=CARD, foreground_color=TEXT,
                               cursor_color=ACCENT, padding=(dp(10), dp(12)))
        self.entry.bind(on_text_validate=lambda *_: self.add_task())
        row.add_widget(self.entry)
        row.add_widget(button("+", self.add_task, bg=ACCENT, color=BLACK,
                              size_hint_x=None, width=dp(56), font_size=sp(24)))
        self.add_widget(row)
        self.refresh()
        Clock.schedule_interval(self.check_day, 30)

    def check_day(self, _dt):
        if date.today() != self.today:
            self.today = date.today()
            self.refresh()

    def move(self, delta):
        year, month = shift_month(self.year, self.month, delta)
        if 1 <= year <= 9999:
            self.year, self.month = year, month
            self.refresh()

    def go_today(self):
        self.select(self.today)

    def select(self, day):
        self.selected, self.year, self.month = day, day.year, day.month
        self.refresh()

    def add_task(self):
        self.store.add(self.selected, self.entry.text)
        self.entry.text = ""
        self.refresh()

    def delete(self, index):
        self.store.remove(self.selected, index)
        self.refresh()

    def refresh(self):
        self.title.text = f"{MONTHS[self.month - 1]} {self.year}"
        self.grid.clear_widgets()
        for name in ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"):
            self.grid.add_widget(label(name, color=MUTED))
        weeks = calendar.Calendar().monthdayscalendar(self.year, self.month)
        weeks += [[0] * 7] * (6 - len(weeks))
        for week in weeks:
            for num in week:
                if not num:
                    self.grid.add_widget(Widget())
                    continue
                day = date(self.year, self.month, num)
                selected = day == self.selected
                text = f"{num}\n•" if self.store.get(day) else str(num)
                color = BLACK if selected else ACCENT if day == self.today else TEXT
                self.grid.add_widget(button(
                    text, lambda d=day: self.select(d), bg=ACCENT if selected else CARD,
                    color=color, halign="center", line_height=0.8))
        self.info.text = (f"{self.selected:%d.%m.%Y}, "
                          f"{days_left_text(self.selected, self.today)}")
        self.tasks.clear_widgets()
        items = self.store.get(self.selected)
        if not items:
            self.tasks.add_widget(label("Задач нет. Напишите первую внизу.",
                                        color=MUTED, size_hint_y=None, height=dp(40)))
        for i, item in enumerate(items):
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4))
            text = label(item, halign="left", valign="middle", shorten=True,
                         shorten_from="right")
            text.bind(size=lambda w, s: setattr(w, "text_size", s))
            row.add_widget(text)
            row.add_widget(button("×", lambda n=i: self.delete(n),
                                  size_hint_x=None, width=dp(44)))
            self.tasks.add_widget(row)


class CalendarApp(App):
    title = "Календарь"

    def build(self):
        Window.clearcolor = BLACK
        Window.softinput_mode = "below_target"
        return Root(Store(os.path.join(self.user_data_dir, "tasks.json")))

    def on_pause(self):
        return True
