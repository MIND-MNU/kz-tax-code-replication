"""Б3-26: подписи строк таблиц НК в русском и казахском текстах (nk/analysis/podpisi_tablic.py)."""
from nk.analysis import podpisi_tablic as P


def test_podpisi_known_set():
    r, s = P.compare()
    got = set(zip(r['статья'], r['строка'].astype(str)))
    assert got == {('749', '19'), ('778', '20'), ('781', '25')}, got
    assert len(s) >= 15
    assert P.feat('до 38 долларов включительно', False)['включ'] and P.feat('38 доллардан жоғары', True)['свыше']


def test_pair_rows_645():
    """Б3-29: ст. 645 строка 5 (КВ-связь): рус «до 50 Вт включительно; - свыше 50 Вт», каз «50 Вт-қа дейін» без «қоса»."""
    r = P.pair_rows()
    assert list(r['статья']) == ['645'] and 'граница 50' in r.iloc[0]['расхождение']


def test_bound_lines_363_682():
    """Б3-29 п. 2: ст. 363 и 682 («до N-кратного МРП (включительно)» / «свыше N-кратного МРП») совпадают в рус и каз; ст. 423 (знак «не превышающей») исключена."""
    c, d = P.bound_compare()
    assert c == ['363', '682'] and d == []
