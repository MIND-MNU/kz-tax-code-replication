"""Сверка русского и казахского текстов НК (11.4)."""
from nk.analysis import rus_kaz
from nk.excise import tax


def test_articles_match_and_rates_differ():
    ru, kz, rows = rus_kaz.compare()
    assert len(ru) == len(kz) == 848
    assert not any(r[1].startswith("нет статьи") for r in rows)
    rows537 = [r for r in rows if r[0] == "537"]
    assert rows537 and "2805" in rows537[0][2] and "2850" in rows537[0][3]


def test_excise_text_switch():
    assert tax.rate(8) == 2805 and tax.rate(8, text="kaz") == 2850
    assert tax.rate(10) == 187 and tax.rate(10, text="kaz") == 180
    assert tax.rate(9, text="kaz") == tax.rate(9)


def test_social_code():
    ru, kz, rows = rus_kaz.compare("social_rus.txt", "social_kaz.txt")
    assert len(ru) == len(kz) == 273
    r58 = [r for r in rows if r[0] == "58"]
    assert r58 and "0.008" in r58[0][2] and "0.08" in r58[0][3]


def test_article_refs_b3_12():
    """Б3-12: сверка номеров статей-отсылок по счёту вхождений; ложные (статьи УК РК, переходные редакции с заголовком статьи) разобраны в docs/v3/rus_kaz.md."""
    rows = {r[0]: r for r in rus_kaz.compare_refs()}
    assert set(rows) == {"370", "579", "821", "845"}
    assert rows["370"][1:] == (["399"], ["339"])
    assert rows["579"][1:] == (["577"], ["578"])
    assert rows["821"][1:] == (["426"], ["420"])
    sk = {r[0]: r for r in rus_kaz.compare_refs("social_rus.txt", "social_kaz.txt", note_art="263")}
    assert sk["40"][1:] == (["256"], ["255"])
    assert set(sk) == {"20", "40", "263"}


def test_compare_subrefs_b3_12():
    """Б3-12, Б3-14: счёт номеров пунктов и подпунктов в отсылках; расхождения НК и СК разобраны (rus_kaz.md, Н3.4-20, Н3.4-21, Н3.4-22)."""
    from nk.analysis import rus_kaz as R
    nk = {r[0]: r for r in R.compare_subrefs()}
    assert set(nk) == {'104', '278', '592', '616', '778'}
    assert nk['778'][1] == {'п2': 1} and nk['592'][1] == {'пп9': 1} and nk['592'][2] == {'пп19': 1}
    sk = {r[0] for r in R.compare_subrefs('social_rus.txt', 'social_kaz.txt')}
    assert sk == {'87', '185', '196', '245', '263'}
    assert R.subpoint_refs_ru('подпунктами 1), 2) и 5) пункта 2 статьи 15') == {'пп1': 1, 'пп2': 1, 'пп5': 1, 'п2': 1}
    assert R.subpoint_refs_kz('осы баптың 2-тармағының 1), 2) және 4) тармақшаларында') == {'п2': 1, 'пп1': 1, 'пп2': 1, 'пп4': 1}


def test_compare_order_b3_12():
    """Б3-12 (таблицы по ячейкам, порядок чисел): набор чисел совпал, порядок различается только в НК ст. 436, 778 и СК ст. 85 (порядок слов и раскладка таблиц, значения те же)."""
    from nk.analysis import rus_kaz as R
    assert [r[0] for r in R.compare_order()] == ['436', '778']
    assert [r[0] for r in R.compare_order('social_rus.txt', 'social_kaz.txt')] == ['85']


def test_table_778_2027_cells_and_label():
    """Б3-12 (таблицы по ячейкам): ст. 778 п. 1 пп. 2), 190 ставок русского и казахского текстов равны ячейка в ячейку; подпись строки 10 в казахском тексте «10 000 000 тоннаға дейін» вместо «тоннадан жоғары» (Н3.4-23)."""
    from nk.analysis import rus_kaz as R
    rr, rk = R.table_778_2027()
    assert len(rr) == len(rk) == 10 and all(len(rr[n][1]) == 19 for n in rr)
    assert all(rr[n][1] == rk[n][1] for n in rr)
    assert rr["10"][0] == "свыше 10 000 000 тонн" and rk["10"][0] == "10 000 000 тоннаға дейін" and rk["9"][0] == "10 000 000 тоннаға дейін"
    assert rr["9"][1][0] == "29" and rr["10"][1][0] == "32"
