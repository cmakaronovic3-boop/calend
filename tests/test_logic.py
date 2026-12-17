from datetime import date

from logic import (FONT, Store, days_left_text, digit_points, morph_pairs,
                   shift_month, spring_step)


def test_font_and_morph():
    for a in FONT:
        assert len(FONT[a].split()) == 7
        for b in FONT:
            end = {p[1] for p in morph_pairs(digit_points(a), digit_points(b)) if p[3] == 1}
            assert end == set(digit_points(b))


def test_dates():
    assert shift_month(2026, 12, 1) == (2027, 1)
    assert shift_month(2026, 1, -1) == (2025, 12)
    assert days_left_text(date(2026, 1, 2), date(2026, 1, 1)) == "завтра"


def test_spring():
    x, v = 0.0, 0.0
    for _ in range(180):
        x, v = spring_step(x, v, 1 / 60)
    assert abs(x - 1) < 0.01


def test_store(tmp_path):
    path = str(tmp_path / "t.json")
    day = date(2026, 12, 17)
    Store(path).add(day, " физика ")
    store = Store(path)
    assert store.get(day) == ["физика"]
    store.remove(day, 0)
    assert Store(path).get(day) == []
