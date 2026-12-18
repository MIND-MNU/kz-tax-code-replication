"""М-1, правило закрытия, часть (2): таблица обоснований без кода по модулям nonres и fees в docs/v4/m1_neizvestno.md полна:
каждая функция верхнего уровня этих модулей с параметром-фактом по умолчанию (True, False, None) и без пары _3vl стоит в таблице
со всеми такими параметрами."""
import ast
import glob

DOC = "docs/v4/m1_neizvestno.md"


def _functions():
    out = []
    for mod in ("nonres", "fees"):
        for f in sorted(glob.glob(f"nk/{mod}/*.py")):
            tree = ast.parse(open(f, encoding="utf8").read())
            names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
            for n in tree.body:
                if not isinstance(n, ast.FunctionDef) or n.name.endswith("_3vl") or n.name + "_3vl" in names:
                    continue
                a = n.args
                pairs = list(zip(a.args[len(a.args) - len(a.defaults):], a.defaults))
                pairs += [(p, d) for p, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]
                facts = [p.arg for p, d in pairs if isinstance(d, ast.Constant) and (d.value is True or d.value is False or d.value is None)]
                if facts:
                    out.append((mod, f, n.name, facts))
    return out


def _table_rows():
    rows = {}
    for line in open(DOC, encoding="utf8"):
        c = [x.strip() for x in line.split("|")]
        if len(c) >= 8 and c[1] in ("nonres", "fees") and c[2].startswith("nk/"):
            rows[(c[2], c[3])] = c
    return rows


def test_tablica_polna():
    rows = _table_rows()
    funcs = _functions()
    assert len(funcs) >= 148
    for mod, f, name, facts in funcs:
        assert (f, name) in rows, (f, name)
        r = rows[(f, name)]
        assert r[1] == mod
        for fact in facts:
            assert fact + "=" in r[4], (f, name, fact)
        assert r[5].startswith("НК") or "заголовку файла" in r[5]
        assert r[6].startswith("вне первой волны"), (f, name)
    assert len(rows) == len(funcs)


def test_moduli_ne_v_pervoi_volne():
    # основание «вне первой волны»: CLAUDE.md называет нерезидентов вне волны; платежи в бюджет (раздел 14) в объём первой волны не входят
    t = open("CLAUDE.md", encoding="utf8").read()
    assert "Вне волны: акцизы, недропользование, нерезиденты" in t
    ogl = open("sources/nk/_оглавление.md", encoding="utf8").read()
    assert "РАЗДЕЛ 15. НАЛОГООБЛОЖЕНИЕ НЕРЕЗИДЕНТОВ" in ogl and "РАЗДЕЛ 14. ПЛАТЕЖИ В БЮДЖЕТ" in ogl


def test_norma_fakta():
    """Замечание аудитора 5 (запуск 15, docs/nity.md): столбец «норма» называет норму, за которой стоит факт с умолчанием."""
    rows = _table_rows()
    want = {
        ("nk/fees/gosposhlina_667.py", "notary_fee"): "ст. 667 п. 1 пп. 12), 16), 17), 21)",
        ("nk/nonres/pe.py", "pe_formed"): "ст. 226 п. 2",
        ("nk/nonres/pe_tax.py", "pe_deductible_expense"): "ст. 688 п. 7 пп. 5)",
        ("nk/nonres/treaty_agent.py", "withholding_with_treaty"): "ст. 698 п. 3",
        ("nk/nonres/treaty_refund.py", "filing_window"): "п. 8 и ст. 65 п. 2",
        ("nk/fees/plata_eco.py", "is_payer"): "ст. 637 п. 3",
        ("nk/fees/plata_misc.py", "ad_monthly_fee"): "ст. 653 п. 2 ч. 2",
        ("nk/fees/plata_misc.py", "mining_fee"): "ст. 659 п. 1, 2",
        ("nk/fees/plata_prirodnye.py", "slash_fee"): "ст. 630 п. 3 пп. 4)",
        ("nk/fees/plata_prirodnye.py", "hunting_fee"): "ст. 632 п. 1 ч. 2",
        ("nk/fees/plata_prirodnye.py", "water_fee"): "ст. 628 п. 1 ч. 2",
    }
    for key, norma in want.items():
        assert norma in rows[key][5], (key, rows[key][5])
    src = lambda n: open(f"sources/nk/st_{n:04d}.txt", encoding="utf8").read()
    assert "увеличиваются в два раза" in src(653)
    assert "для иностранных граждан при проведении охоты" in src(632)
    assert "При превышении фактических объемов забора воды" in src(628)
    assert "Участие нерезидента в капитале юридического лица" in src(229)
