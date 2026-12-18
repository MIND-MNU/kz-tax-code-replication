from nk.analysis import nk115


def test_nk115_complete():
    rows = nk115.build()
    assert len(rows) == 107
    assert {c for _, _, _, c, _ in rows} <= set(nk115.CLASS_NAMES)
    assert all(len(n) > 20 for *_, n in rows)


def test_nk115_counts():
    from collections import Counter
    c = Counter(r[3] for r in nk115.build())
    assert c == {"Г": 37, "Д": 20, "П": 23, "У": 12, "И": 12, "Ж": 3}


def test_konst_srez_covers_all_findings():
    from nk.analysis import konst_srez
    f, s = konst_srez.srez()
    covered = set(s["номер"])
    for r in f.itertuples():
        if konst_srez.is_snyata(r.заголовок):  # Е4-29 п. 3: общий признак снятия
            continue
        assert r.номер in covered, r.номер
    assert len(f) >= 290


def test_termin55():
    from nk.analysis import termin55
    b = termin55.build()
    assert len(b) == 55
    assert {r[4] for r in b} <= {"Л", "В", "О", "Н"}
    assert {r[5] for r in b} <= {"да", "нет"}


def test_termin55_a3_36():
    from nk.analysis import termin55
    b = {r[0]: r for r in termin55.build()}
    for n, tp in ((2, "В"), (14, "В"), (8, "О"), (34, "О"), (43, "О"), (53, "В"), (54, "О")):
        assert b[n][4] == tp, n
    assert "280" in b[8][6] and "211 п. 1 пп. 5)" in b[34][6] and "801" in b[43][6]
    from collections import Counter
    assert Counter(r[4] for r in b.values()) == {"Л": 23, "В": 23, "О": 9}
