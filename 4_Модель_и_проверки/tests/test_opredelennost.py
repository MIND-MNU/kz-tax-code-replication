from nk.analysis.opredelennost import scan, ZAVISIT_OT_AKTA, SRC


def test_scan_all_articles():
    df = scan()
    assert len(df) == 848


def test_zavisit_articles_exist_and_calc():
    df = scan().set_index("статья")
    for n in ZAVISIT_OT_AKTA:
        assert n in df.index
        assert df.loc[n, "расчётная"]
        assert (SRC / f"st_{n:04d}.txt").exists()


def test_zavisit_16_iz_51():
    df = scan()
    c = df[df["раздел"].isin([4, 5, 6, 7, 9, 10, 11, 12, 16, 20]) & df["расчётная"]]
    assert len(c) == 51 and len(ZAVISIT_OT_AKTA) == 16 and 582 in ZAVISIT_OT_AKTA and 726 in ZAVISIT_OT_AKTA
    assert set(ZAVISIT_OT_AKTA) <= set(c["статья"]) and round(100 * 16 / 51, 1) == 31.4
    assert set(c[c["местные_органы"] > 0]["статья"]) >= {582, 726}


def test_norm_figures_in_text():
    t = (SRC / "st_0503.txt").read_text(encoding="utf-8")
    assert "16 процентов" in t and "5 процентов" in t and "10 процентов" in t
    assert "230 000-кратного" in (SRC / "st_0363.txt").read_text(encoding="utf-8")
    assert "в размере 4 процентов" in (SRC / "st_0726.txt").read_text(encoding="utf-8")


def test_mrp_variants_and_hardness():
    from nk.analysis.opredelennost import mrp_variants, hardness
    v, total = mrp_variants()
    assert total == 150 and len(v) == 31
    assert {417, 422, 423} == set().union(*[s for k, s in v.items() if "31 декабря" in k])
    assert 557 in set().union(*[s for k, s in v.items() if "дату" in k])
    h = hardness()
    assert len(h) == 51 and h.iloc[0]["индекс"] >= h.iloc[-1]["индекс"]


def test_kalendar_2026():
    from nk.analysis.sroki import build, summary
    import datetime as dt
    d = build()
    s = summary(d).set_index("профиль")
    t0 = s.loc["ТОО на ОУР, НДС, работники, не плательщик авансов КПН"]
    t1 = s.loc["ТОО на ОУР, НДС, работники, плательщик авансов КПН"]
    t2 = s.loc["ТОО на ОУР, НДС, работники, авансы КПН и текущие платежи по имуществу"]
    assert (t0["событий_в_год"], t0["максимум_в_день"]) == (104, 8) and (t1["событий_в_год"], t1["максимум_в_день"]) == (117, 9)
    assert (t2["событий_в_год"], t2["максимум_в_день"]) == (122, 10)
    assert s.loc["ИП на упрощёнке, работники, за себя, земля, транспорт, имущество", "максимум_в_день"] == 10
    assert s.loc["самозанятый", "событий_в_год"] == 12
    # 25.01.2026 воскресенье -> 26.01.2026
    assert d[(d["срок_по_тексту"] == "2026-01-25")]["срок_с_переносом"].iloc[0] == "2026-01-26"
    assert dt.date(2026, 5, 25).weekday() == 0


def test_razmery():
    from nk.analysis.razmery import table, check_text, MRP
    t = table()
    assert check_text() == []
    assert t["порог_МРП"].is_monotonic_increasing
    assert t.set_index("код").loc["упрощёнка", "порог_тенге"] == 600000 * MRP == 2_595_000_000
    assert t.set_index("код").loc["ндс", "порог_тенге"] == 43_250_000
    # Н3.5-10 снята нормой: упрощенец НДС не платит (НК ст. 722 п. 4 пп. 2)), налог 4% от 45 млн
    assert 0.04 * 45_000_000 == 1_800_000
    import pathlib
    st = (pathlib.Path(__file__).resolve().parents[1] / "sources" / "nk" / "st_0722.txt").read_text(encoding="utf-8")
    assert "не являются плательщиками налога на добавленную стоимость" in st


def test_razmery_bands_i_okno():
    import pandas as pd
    from nk.analysis.razmery import bands, oyr_vs_simplified, table, MRP
    t = table().set_index("код")
    assert t.loc["авансы_кпн", "порог_МРП"] == 600000 == t.loc["упрощёнка", "порог_МРП"]
    assert t.loc["банки_страховые", "порог_тенге"] == 3_000_000 * MRP
    # граница: ровно 10 000 МРП остаётся в нижней ступени (НК ст. 99 п. 4 пп. 2): «превышает»)
    b = bands(pd.Series([10000 * MRP, 10000 * MRP + 1, 3600 * MRP]))
    assert b.set_index("от_МРП").loc[0, "субъектов"] == 1 and b.set_index("от_МРП").loc[8500, "субъектов"] == 1 and b.set_index("от_МРП").loc[10000, "субъектов"] == 1
    r = oyr_vs_simplified("A").set_index("форма")
    # было 423 ТОО, у которых упрощёнка дороже; после правок ядра (docs/v5/yadro/w1a_nds_eksport.md, w1b_platezhi_rabotodatelya.md) и пересборки
    # v3_poisk.csv (R1, docs/v5/yadro/r1_peresborka.md) 491: число снято с данных
    # I11a п. 16 (НДС в цене закупок и у плательщика, docs/v5/yadro/i11a.md раздел 16): было 491, стало 117: число снято с данных
    assert r.loc["ИП", "субъектов"] == 550 and r.loc["ТОО", "упрощёнка_дороже"] == 117
    # ручной расчёт субъекта 724 (docs/v3/razmery.md раздел 5)
    assert round(0.16 * (129555230 - 75456225) + 0.2 * 14325982 + 0.05 * (14325982 - 0.2 * 14325982) + 0.06 * 39773023 * 0.88) == 14194092


def test_versii():
    from nk.analysis.versii import changed_articles, sunset, repeats
    assert changed_articles() == [23, 55, 56, 332, 335, 370, 664, 665, 667, 668, 670, 672, 677]
    s = sunset()
    assert len(s) == 34 and s.groupby("до").size().to_dict() == {2027: 3, 2028: 4, 2029: 22, 2030: 4, 2031: 1}
    assert repeats() == {(337, "13"): [2027, 2029]}
    assert 0.2 * 10_000_000_000 == 2_000_000_000


def test_soglasovannost_chisla():
    M, Z = 4325, 85000
    assert 14 * M == 60550 and Z - 14 * M == 24450 and round(Z / (14 * M), 3) == 1.404
    assert (7 * Z, 20 * Z, 40 * Z, 50 * Z) == (595000, 1700000, 3400000, 4250000)
    assert round(1.4 * Z) == 119000 and 2 * M == 8650 and round(Z / M, 2) == 19.65
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "sources"
    assert "14-кратного" in (root / "nk" / "st_0556.txt").read_text(encoding="utf-8")
    assert "7-кратный минимальный размер заработной платы" in (root / "social_rus.txt").read_text(encoding="utf-8")
    assert "1,4-кратный минимальный размер заработной платы" in (root / "osms_rus.txt").read_text(encoding="utf-8")


def test_11_40_tablica():
    from nk.analysis.opredelennost import scan_paragraphs
    d = scan_paragraphs()
    assert set(d["документ"]) == {"НК", "СК", "ОСМС"}
    assert set(d["вид"]) == {"оценочное понятие", "усмотрение органа", "делегирование подзаконному акту", "делегирование маслихату"}
    assert d[(d["документ"] == "НК") & d["зависит_от_акта_вне_кодекса"]]["статья"].astype(int).isin([726, 582]).any()
    assert len(d) == 811


def test_konst_srez_vse():
    from nk.analysis.konst_srez import srez
    f, s = srez()
    assert len(f) >= 290 and s["номер"].nunique() >= 273
    assert set(s["затронуто"]) == {"равенство", "определённость", "собственность и предпринимательство, соразмерность",
                                   "обратная сила", "судебная защита", "не затронуто", "соразмерность санкции",
                                   "социальное обеспечение (не налог)", "собственность вкладчика (не налог)"}   # А3-41 п. 2: Н3.2-24 и Н3.4-16 не налог
    assert "Н3.5-6" in set(s[s["затронуто"] == "обратная сила"]["номер"])


def test_kalendar_uproshchenka_bez_sn():
    from nk.analysis.sroki import build, summary
    d = build()
    g = d[d["профиль"].str.startswith("ИП на упрощёнке")]
    assert not g["обязанность"].str.contains("СН").any()
    r = summary(d).set_index("профиль").loc[g["профиль"].iloc[0]]
    assert (r["событий_в_год"], r["платежей"], r["отчётов"], r["дат"], r["максимум_в_день"], r["переносов"]) == (120, 113, 7, 20, 10, 50)


def test_termin_scan():
    from nk.analysis.termin import scan, definitions
    rows, nd = scan()
    assert nd > 2000 and len(definitions()) > 200
    assert any(not r["определён_в_словаре"] for r in rows)
    assert any(r["определён_в_словаре"] for r in rows)


def test_termin_adjacency_and_113():
    import csv, os
    from nk.analysis import termin, termin113
    rows, _ = termin.scan()
    by = {r["оборот"]: r for r in rows}
    # ложные совпадения флага из А3-42 сняты
    for name in ("гарантированной суммы", "среднемесячного дохода"):
        assert not by[name]["определён_в_словаре"]
    assert by["налоговый период"]["определён_в_словаре"] and by["налоговый период"]["основание"].startswith("НК ст. 61")
    assert sum(r["определён_в_словаре"] for r in rows) == 103 and len(rows) == 168
    b = termin113.build()
    assert len(b) == 113 and {x[5] for x in b} <= {"Л", "В", "О", "Н"}
    assert sum(1 for x in b if x[5] == "Н") == 14  # первый проход А3-42; итог после А3-44: termin113_itog (Н 2 узкие строки)
    from nk.analysis import termin113_itog as I
    c, infl = I.total168()
    assert (c["Л"], c["В"], c["О1"], c["О2"], c["Н"], infl) == (68, 40, 40, 20, 0, 49)
