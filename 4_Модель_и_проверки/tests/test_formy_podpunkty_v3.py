"""В3-14 остаток: ссылки форм «подпунктом K пункта N статьи M НК», у которых подпункта нет в sources/nk: только строки, уже разобранные в находках
(Н3.7-16 КИК ст. 355 п. 5; Н3.7-22, Н3.7-27 п. 4: нумерация НК 2017 в формах 150, 110, 270)."""
from nk.analysis import formy_podpunkty as fp

KNOWN_LINES = {1043, 1468, 4619, 4627, 4661, 4664, 4666} | set(range(1392, 1402))


def test_podpunkty_tolko_izvestnye(tmp_path):
    rows = fp.run(tmp_path / 'x.csv')
    assert len(rows) == 168
    bad = [r for r in rows if r['итог'] != 'есть']
    assert len(bad) == 19
    assert all(r['строка_файла'] in KNOWN_LINES for r in bad), [r for r in bad if r['строка_файла'] not in KNOWN_LINES]
