from nk.analysis.konst_srez import is_snyata, srez


def test_vse_stroki_vruchnuyu_i_polnota():
    f, s = srez()
    assert s["признак"].str.startswith("вручную: ").all()
    assert s["номер"].is_unique
    have = set(s["номер"])
    for r in f.itertuples():
        if is_snyata(r.заголовок):   # Е4-29 п. 3: общий признак снятия
            continue
        assert r.номер in have, r.номер


def test_ispravleniya_a3_37():
    f, s = srez()
    t = s.set_index("номер")["затронуто"]
    for n in ("Н3.6-18", "Н3.7-21", "Н3.7-23"):
        assert t[n] == "не затронуто"
    assert t["Н3.8-10"] == "соразмерность санкции"
    # Н3.4-24 с 11.12.2026 дубль Н2-4-19 (решение владельца), в срез не входит
    for n in "Н3.4-21 Н3.4-22 Н3.4-23 Н3.4-25 Н3.5-14 Н3.5-15 Н3.5-16 Н3.5-17 Н3.6-19 Н3.6-20 Н3.6-21 Н3.6-22 Н3.7-24 Н3.7-25 Н3.7-26".split():
        assert n in t.index


def test_klyuchi_ruchnoe_unikalny():
    """А3-76 п. 6: словарь RUCHNOE не должен иметь повторных ключей (последний молча затирает первый)."""
    import ast, collections, pathlib
    src = pathlib.Path(__file__).resolve().parents[1] / "nk/analysis/konst_ruchnoe.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "RUCHNOE" for t in node.targets):
            keys = [k.value for k in node.value.keys]
            dup = [k for k, c in collections.Counter(keys).items() if c > 1]
            assert not dup, dup
            return
    raise AssertionError("RUCHNOE не найден")


def test_csv_pokryvaet_ruchnoe():
    """Г3-53 п. 5: docs/v3/konstitucionnyi_srez_vse.csv совпадает с срезом (снятые находки в срез не входят); пересобирать: python3 -m nk.analysis.konst_srez."""
    import csv
    import pathlib
    from nk.analysis.konst_ruchnoe import RUCHNOE
    p = pathlib.Path(__file__).resolve().parents[1] / "docs/v3/konstitucionnyi_srez_vse.csv"
    with open(p, encoding="utf-8", newline="") as fh:
        have = {r["номер"] for r in csv.DictReader(fh)}
    f, s = srez()
    assert have == set(s["номер"])
    snyatye = {"Н3.5-44", "Н3.7-29", "Н3.8-11", "Н3.9-623-1", "Н2-13",  # Г4-74 п. 2: дубль Н2-Б2-19 в срез не входит; Н2-13 «Снято (Б2-18)», Е4-29 п. 3
               "Н2-4-38", "Н2-4-47", "Н3.7-48",  # сняты при перепроверке реестров 10.12.2026
               "Н3.2-30",  # 11.12.2026: дубль записи второй волны о ст. 700 п. 8 (Б3-91 п. 5), в сводных счётах второй раз не считается
               # 11.12.2026, решение владельца: 13 записей этапа 11 повторяют более ранние (метка «ДУБЛЬ»)
               "Н3.1-1", "Н3.1-3", "Н3.2-5", "Н3.2-6", "Н3.2-9", "Н3.2-11", "Н3.2-12", "Н3.4-1", "Н3.4-9", "Н3.4-24",
               "Н3.6-4", "Н3.7-18", "Н3.9-RK133-1"}
    assert set(RUCHNOE) - have <= snyatye
    assert {"Н3.2-33", "Н3.2-34"} <= have


def test_svodnaya_tablica_ravna_csv_a3_81():
    import pathlib
    from nk.analysis.konst_srez import svodnaya_tablica
    f, s = srez()
    md = (pathlib.Path(__file__).resolve().parents[1] / "docs" / "v3" / "konstitucionnyi_srez.md").read_text(encoding="utf-8")
    assert svodnaya_tablica(s) in md
    # сумма тем этапа 11 равна числу находок с темой
    d = s[s["этап"] == "этап 11"]
    assert (d["затронуто"] != "не затронуто").sum() == 246   # было 261: Н3.7-48 (равенство) снята при перепроверке 10.12.2026; 260 -> 259: Н3.2-30 (определённость) дубль записи второй волны, 11.12.2026; 259 -> 246: 13 дублей этапа 11 (решение владельца 11.12.2026), все с темой
