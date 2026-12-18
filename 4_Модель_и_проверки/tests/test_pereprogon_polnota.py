"""Полнота перепрогона (tools/pereprogon_polnota.py): файлы аудиторов по схеме, контрольный набор ссылается на единицы списка."""
import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pereprogon_lib as L  # noqa: E402
import pereprogon_polnota as P  # noqa: E402

AUDIT = sorted(p for d in L.PP.glob("audit*") if d.is_dir() for p in d.glob("*.csv") if p.name != "vremya.csv") if L.PP.exists() else []


@pytest.mark.parametrize("path", AUDIT or [None], ids=[f"{p.parent.name}/{p.name}" for p in AUDIT] or ["net_audita"])
def test_fail_auditora_po_skheme(path):
    if path is None:
        pytest.skip("файлов аудиторов пока нет")
    has, v = P.audit_ok(path)
    assert has and not v.startswith("ошибка схемы"), f"{path.relative_to(ROOT)}: {v}"


def test_kontrolnyi_nabor_na_edinicy():
    """Контрольный набор лежит вне репозитория (PEREPROGON_KONTROL); без переменной тест пропускается."""
    p = P.kontrol_put()
    if not p:
        pytest.skip("PEREPROGON_KONTROL не задан: контрольный набор вне репозитория")
    units = {r["единица"] for r in csv.DictReader(open(L.PP / "edinicy.csv", encoding="utf-8"))}
    for r in csv.DictReader(open(p, encoding="utf-8")):
        ids = [x.strip() for x in r["единицы"].split(";") if x.strip()]
        if ids == ["вне единиц"]:
            continue
        assert ids and all(i in units for i in ids), (r["источник"], ids)


def test_audit_skhema(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("# единица: Н-1\n# аудитор: 1\n# проверка 1 цитаты: да\n# проверка 2 условия: нет: п. 3 sources/nk/st_0001.txt:5\n"
                 "# проверка 3 ожидаемое: да\n# вердикт: возврат: пропущено условие п. 3\n", encoding="utf-8")
    assert P.audit_ok(p) == (True, "возврат")
    p.write_text("# единица: Н-1\n# вердикт: ок\n", encoding="utf-8")
    assert P.audit_ok(p)[1].startswith("ошибка схемы")


def test_audit_spor_i_zamechanie(tmp_path):
    """Версия 2: вердикт «спор» с цитатой и ссылкой на sources принимается, без них нет; строки «# замечание» не мешают."""
    p = tmp_path / "x.csv"
    base = "# единица: Н-1\n# аудитор: 1\n# проверка 1 цитаты: да\n# проверка 2 условия: да\n# проверка 3 ожидаемое: да\n"
    p.write_text(base + "# вердикт: спор: «не является доходом» sources/nk/st_0370.txt:16\n# замечание: x\n", encoding="utf-8")
    assert P.audit_ok(p) == (True, "спор")
    p.write_text(base + "# вердикт: спор: не согласен\n", encoding="utf-8")
    assert P.audit_ok(p)[1].startswith("ошибка схемы")


def test_audit_iskal_uslovie(tmp_path):
    """Версия 2.1: находка «держится» и «проверка 2 условия: да» требует «# искал условие» со ссылкой на sources."""
    p = tmp_path / "Н-1.csv"
    base = "# единица: Н-1\n# аудитор: 1\n# проверка 1 цитаты: да\n# проверка 2 условия: да\n# проверка 3 ожидаемое: да\n# вердикт: принято\n"
    p.write_text(base, encoding="utf-8")
    assert P.audit_ok(p, "держится")[1].startswith("ошибка схемы") and P.audit_ok(p, "условие не названо") == (True, "принято")
    p.write_text(base + "# искал условие: льготник ст. 597 п. 2, sources/nk/st_0597.txt:5: в записи нет, общее условие\n", encoding="utf-8")
    assert P.audit_ok(p, "держится") == (True, "принято")


def test_net_kontrolnogo_nabora_v_dereve():
    """Версия 2, изменение 5: контрольный набор и подсадные не лежат в репозитории."""
    assert not (L.PP / "kontrolnyi_nabor.csv").exists()
    assert not list(L.PP.rglob("*podsadn*"))


def test_podsadnye_dopusk(tmp_path, monkeypatch):
    """Игрушечный список подсадных: найден по регулярному выражению в файле единицы; допуск: не меньше двух третей."""
    (tmp_path / "a.csv").write_text("# итог: условие не названо\n", encoding="utf-8")
    (tmp_path / "b.csv").write_text("# итог: держится\n", encoding="utf-8")
    (tmp_path / "c.csv").write_text("x,квартал,y\n", encoding="utf-8")
    pod = tmp_path / "pod.csv"
    pod.write_text("единица,известный дефект,признак\nA,x,^# итог: условие не названо\nB,x,опровергается\nC,x,КВАРТАЛ\nD,x,x\n",
                   encoding="utf-8")
    monkeypatch.setenv("PEREPROGON_PODSADNYE", str(pod))
    monkeypatch.setattr(L, "ROOT", tmp_path)
    units = {u: {"файл": f"{u.lower()}.csv", "исполнитель": "1"} for u in "ABCD"}
    res = P.podsadnye_po_ispolnitelyam(units)["1"]
    assert res == [("A", True, True), ("B", True, False), ("C", True, True), ("D", False, False)]
    assert P.dopusk(res) == (3, 2, True)
    assert P.dopusk(res[:2]) == (2, 1, False)
    monkeypatch.delenv("PEREPROGON_PODSADNYE")
    assert P.podsadnye() == []


def test_pervaya_pachka(tmp_path, monkeypatch):
    """--pervaya-pachka: подсадные исполнителя входят все, остальное по порядку правил, пачка перемешана по хешу."""
    import pereprogon_edinicy as E
    rows = [{"слой": s, "единица": u, "исполнитель": "1", "файл": f"docs/v5/pereprogon/1/{u}.csv"}
            for s, u in [("А0", "Н-1"), ("А0", "Н-2"), ("А1", "nk/a.py::f"), ("Б", "nk/x.py::g"), ("Б", "nk/subsoil/y.py::h"),
                         ("Б", "nk/z.py::k")]]
    (tmp_path / "edinicy.csv").write_text(
        "слой,единица,исполнитель,файл\n" + "".join(f"{r['слой']},{r['единица']},1,{r['файл']}\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(E, "PP", tmp_path)
    b = E.pervaya_pachka(3, 1, ["nk/z.py::k"])
    assert {r["единица"] for r in b} == {"nk/z.py::k", "Н-1", "Н-2"}
    assert [r["единица"] for r in E.poryadok(rows)][3:] == ["nk/subsoil/y.py::h", "nk/x.py::g", "nk/z.py::k"]
