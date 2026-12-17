"""Запуск с перехватом вылетов: вместо закрытия показывает текст ошибки."""
import os
import sys
import traceback

# Сюда пишется ошибка, из-за которой приложение всё-таки закрылось
CRASH_FILE = os.path.join(os.environ.get("ANDROID_PRIVATE", "."), "crash.txt")


def format_error(exc):
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))


def save_crash(text):
    try:
        with open(CRASH_FILE, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass


def take_crash():
    try:
        with open(CRASH_FILE, encoding="utf-8", errors="replace") as f:
            text = f.read()
        os.remove(CRASH_FILE)
        return text
    except OSError:
        return ""


def excepthook(kind, exc, tb):
    save_crash("".join(traceback.format_exception(kind, exc, tb)))
    sys.__excepthook__(kind, exc, tb)


def error_view(text, on_close=None):
    from kivy.core.clipboard import Clipboard
    from kivy.metrics import dp, sp
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView

    box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
    box.add_widget(Label(text="Произошла ошибка", size_hint_y=None,
                         height=dp(40), font_size=sp(20), color=(1, 0.4, 0.4, 1)))
    # Показываем конец трассировки: там причина, и длинный текст не рисуется
    body = Label(text=text[-4000:], size_hint_y=None, font_size=sp(12), halign="left")
    body.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
              texture_size=lambda w, v: setattr(w, "height", v[1]))
    scroll = ScrollView()
    scroll.add_widget(body)
    box.add_widget(scroll)

    def add(title, action):
        b = Button(text=title, size_hint_y=None, height=dp(48))
        b.bind(on_release=lambda *_: action())
        box.add_widget(b)

    add("Скопировать текст", lambda: Clipboard.copy(text))
    if on_close:
        add("Продолжить", on_close)
    return box


def run():
    sys.excepthook = excepthook
    from kivy.app import App
    from kivy.base import ExceptionHandler, ExceptionManager
    from kivy.core.window import Window

    class CrashScreen(ExceptionHandler):
        shown = False

        def handle_exception(self, exc):
            text = format_error(exc)
            print(text, file=sys.stderr)
            if not self.shown:
                self.shown = True
                hidden = list(Window.children)
                for widget in hidden:
                    Window.remove_widget(widget)

                def close():
                    Window.remove_widget(view)
                    for widget in reversed(hidden):
                        Window.add_widget(widget)
                    self.shown = False

                view = error_view(text, close)
                Window.add_widget(view)
            return ExceptionManager.PASS

    ExceptionManager.add_handler(CrashScreen())

    old = take_crash()
    try:
        if old:
            raise RuntimeError("Прошлый запуск завершился ошибкой:\n" + old)
        from app import CalendarApp

        class SafeApp(CalendarApp):
            def build(self):
                try:
                    return super().build()
                except Exception as exc:
                    return error_view(format_error(exc))

        SafeApp().run()
    except Exception as exc:
        text = format_error(exc)

        class ErrorApp(App):
            def build(self):
                return error_view(text)

        ErrorApp().run()


if __name__ == "__main__":
    run()
