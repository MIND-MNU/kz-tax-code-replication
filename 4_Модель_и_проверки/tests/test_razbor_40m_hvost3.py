"""11.40м-хвост, запуск 10: оценочные пометки ст. 7-30, проверка цитат по sources/."""
import csv

R = "docs/v3/opredelennost_model_razbor.csv"
COL = "итог (источник: модель, проверено по sources/nk)"


def _t(n):
    return open(f"sources/nk/st_{n:04d}.txt", encoding="utf8").read()


def test_quotes():
    assert "других подобных прав" in _t(7)
    assert "обладающая коммерческой ценностью" in _t(7)
    assert "полную реализацию имущественных" in _t(7)
    assert "числовой или порядковый показатель важности" in _t(8)
    assert "лучших экономических условий" in _t(8)
    assert "возможность определять решения" in _t(14)
    assert "ухудшающие положение налогоплательщика" in _t(23)
    assert "индивидуального характера" in _t(29)
    assert "с целью неуплаты" in _t(30)
    assert "иное по смыслу разъяснение" in _t(30)


def test_rows():
    rows = [r for r in csv.DictReader(open(R, encoding="utf8"))
            if "11.40м-хвост, оценочное, запуск 10" in r["сверка с реестрами"]]
    assert len(rows) == 10
    assert all(r[COL].startswith("отклонено") and len(r[COL]) > 60 for r in rows)
