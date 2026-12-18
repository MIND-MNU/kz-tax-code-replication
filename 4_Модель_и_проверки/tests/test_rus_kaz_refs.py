"""Б3-14: построчная сверка номеров отсылок (nk/analysis/rus_kaz_refs.py)."""
from nk.analysis import rus_kaz_refs as r


def test_sk_refs_known_set():
    rows = {k: (a, b) for k, a, b in r.compare('social_rus.txt', 'social_kaz.txt', '263')}
    assert set(rows) == {'40', '87', '93', '94', '185', '196', '245', '263'}
    assert rows['196'] == (['2'], ['1'])                    # Н3.4-21
    assert rows['40'] == (['256'], ['255'])                 # Н3.4-20
    assert rows['245'] == (['4)', '4)'], ['1)', '1)'])      # Н3.4-20


def test_nk_refs_known_set():
    rows = {k: (a, b) for k, a, b in r.compare('nk2025_rus.txt', 'nk2025_kaz.txt', '848')}
    assert len(rows) == 13
    assert rows['370'] == (['399'], ['339']) and rows['821'] == (['426'], ['420']) and rows['592'] == (['9)'], ['19)'])
    assert rows['579'] == (['1', '577'], ['578'])


def test_strip_notes():
    t = 'Текст.\nПримечание ИЗПИ!\nПодпункт 75) с 01.01.2028 действует в редакции ст. 263\nСноска. Статья 5 изменена ст. 9\nДальше.'
    assert r.strip_notes(t) == 'Текст.\nДальше.'


def test_brackets_diff_counts():
    assert len(r.brackets_diff('nk2025_rus.txt', 'nk2025_kaz.txt')) == 17
    assert len(r.brackets_diff('social_rus.txt', 'social_kaz.txt')) == 2
