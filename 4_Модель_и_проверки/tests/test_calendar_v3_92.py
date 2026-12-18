import datetime as dt
from nk.core import calendar as C
from nk.analysis import sroki


def test_nerabochie_2026_po_zakonu_o_prazdnikah():
    off = C.non_working_days(2026)
    # ст. 5 ч. 3: 8 марта (воскресенье) переносится на 9 марта (15 марта до 01.07.2026 не праздник: 306-VIII ст. 1 п. 26, ст. 2 п. 1, В3-94), 25 октября (воскресенье) на 26 октября, 9 мая (суббота) на 11 мая
    for d in [(3, 9), (10, 26), (5, 11), (3, 24), (3, 25)]:
        assert dt.date(2026, *d) in off
    assert dt.date(2026, 3, 15) not in off and dt.date(2026, 3, 16) not in off and dt.date(2027, 3, 15) in C.non_working_days(2027)
    assert dt.date(2026, 3, 25) not in C.non_working_days(2026, 'one')   # Р3.5-15: один перенос


def test_perenos_sroka():
    assert C.next_workday(dt.date(2026, 3, 25)) == dt.date(2026, 3, 26)
    assert C.next_workday(dt.date(2026, 10, 25)) == dt.date(2026, 10, 27)
    assert C.next_workday(dt.date(2026, 3, 7)) == dt.date(2026, 3, 10)


def test_sroki_66_sdvigov():
    d = sroki.build()
    assert len(d) == 477 and int(d["перенос"].sum()) == 189   # без праздников 123, сдвигаются 66 сроков (В3-92)


def test_add_workdays_p3():
    import datetime as dt
    from nk.core.calendar import add_workdays
    assert add_workdays(dt.date(2026, 3, 6), 1) == dt.date(2026, 3, 10)
    assert add_workdays(dt.date(2026, 3, 2), 10) == dt.date(2026, 3, 17)


def test_social_shift_a132_variants():
    a, b = sroki.build('A'), sroki.build('B')
    soc = a.apply(lambda r: sroki.is_social(r["обязанность"], r["норма"]), axis=1)
    diff = a["срок_с_переносом"] != b["срок_с_переносом"]
    assert len(a) == len(b) == 477 and int(diff.sum()) == 115 and (diff & ~soc).sum() == 0
    assert int(a["перенос"].sum()) == int(b["перенос"].sum()) == 189
    assert set(b[diff]["срок_по_тексту"]) == {"2026-01-25", "2026-03-25", "2026-04-25", "2026-07-25", "2026-10-25"}
    assert set(b[diff]["срок_с_переносом"]) == {"2026-01-23", "2026-03-20", "2026-04-24", "2026-07-24", "2026-10-23"}
    assert (b[soc]["срок_с_переносом"] <= b[soc]["срок_по_тексту"]).all()
    assert sroki.build()["срок_с_переносом"].equals(a["срок_с_переносом"])   # по умолчанию А

