from nk.analysis import formy_glavy as G


def test_formy_glavy():
    r = G.refs()
    assert len(r) == 29
    d = {x[0]: x for x in r}
    assert d[3383][2] == [27] and "ПРОИЗВОДНЫМ" in d[3383][3][0].upper() and d[186][2] == [31] and "ЦИФРОВЫМИ АКТИВАМИ" in d[186][3][0].upper()
    assert d[9757][2] == [64, 65, 66] and "ЗЕМЕЛЬН" not in d[9757][3][2].upper() and "ИМУЩЕСТВО" in d[9757][3][2].upper()
    assert "СПЕЦИАЛЬНЫХ ЭКОНОМИЧЕСКИХ ЗОН" in G.chapters()[80].upper() and "ИНВЕСТИЦИОН" in G.chapters()[81].upper()
    assert set(G.KNOWN_WRONG) <= set(d)
    # НК ст. 592 п. 5 пп. 3) и ст. 601 ч. 1 в sources: «главы 80», «главами 64, 65 и 66»
    s592 = (G.SRC / "nk" / "st_0592.txt").read_text(encoding="utf-8")
    assert "соглашение об инвестициях с учетом положений главы 80" in s592
    assert "главами 64, 65 и 66" in (G.SRC / "nk" / "st_0601.txt").read_text(encoding="utf-8")
    assert "соглашение об инвестициях" in (G.SRC / "nk" / "st_0736.txt").read_text(encoding="utf-8")


def test_formy_glavy_razdel_v3_32():
    d = {}
    for x in G.refs():
        d.setdefault(x[0], []).append(x)
    # В3-32 п. 1: «главой N раздела M»
    assert [x[2] for x in d[2701]] == [[94], [39, 40, 41, 42, 43], [74], [56, 57, 58]]
    assert d[2995][0][2] == [94] and d[3068][0][2] == [94]
    assert "ЕДИНЫЙ ПЛАТЕЖ" in d[2995][0][3][0].upper()
