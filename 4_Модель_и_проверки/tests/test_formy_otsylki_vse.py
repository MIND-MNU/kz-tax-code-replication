"""В3-14 п. 1: отсылки форм «статьей/статьями N» берутся все, включая перечни и ссылки внутри 200 знаков до «Налогового кодекса»."""
import collections
from nk.analysis import formy_otsylki_vse as f


def test_all_numbers_of_list(tmp_path):
    rows = f.run(tmp_path / 'x.csv')
    by_line = collections.defaultdict(set)
    for r in rows:
        by_line[r['строка_файла']].add(r['статья'])
    assert {'237', '239', '250', '242'} <= by_line[402]
    assert {'698', '699', '700', '701'} <= by_line[3320]


def test_refs_after_other_ref(tmp_path):
    rows = f.run(tmp_path / 'x.csv')
    got = {(r['строка_файла'], r['статья']) for r in rows}
    for line, art in [(2311, '273'), (2884, '654'), (3491, '691'), (3968, '209'), (1384, '339')]:
        assert (line, art) in got, (line, art)
    assert len(rows) >= 1700


def test_n3728_numbers():
    """Н3.7-28: ИПН нерезидента у источника без вычетов; цифры находки."""
    from nk.nonres.individuals import source_tax_individual
    assert source_tax_individual(5_000_000, 'art692_p3') == 500_000
    mrp = 4325
    assert round((5_000_000 - 30 * mrp * 3) * 0.10) == 461_075
    assert round(500_000 - 461_075) == 38_925
    assert round((5_000_000 - 882 * mrp) * 0.10) == 118_535
    assert round(500_000 / 118_535, 1) == 4.2


def test_ranges_expanded(tmp_path):
    """В3-17 п. 2: диапазон «статьями 274-282» записан по каждой статье."""
    assert f.expand('274-282') == [str(i) for i in range(274, 283)]
    assert f.expand('63-1') == ['63-1']
    rows = f.run(tmp_path / 'x.csv')
    by = collections.defaultdict(set)
    for r in rows:
        by[r['строка_файла']].add(r['статья'])
    assert any({'275', '276', '281'} <= v for v in by.values())


def test_verdikty_table_complete(tmp_path):
    """В3-14: у каждого кандидата «предмет не найден» есть вердикт; ни одного «не разобрано»."""
    from nk.analysis import formy_verdikty as v
    rows = v.run(tmp_path / 'v.csv')
    assert len(rows) >= 290   # В3-58 п. 3: у статей с одинаковым заголовком кандидаты считаются по разделу налога, их стало меньше
    assert all(r['вердикт'] != 'не разобрано' for r in rows)
    assert any('Н3.7-14' in r['вердикт'] and 'ст. 722' in r['вердикт'] for r in rows)   # В3-25: Н3.7-29 снята, объединена с Н3.7-14


def test_v3_58_same_title_articles_checked_by_tax_section(tmp_path):
    """В3-58 п. 3: статьи с одинаковым заголовком («Ставки налога» 357/363/557/607) не получают «предмет совпал» по заголовку: сверяется раздел НК с налогом формы."""
    rows = f.run(tmp_path / 'o.csv')
    by = {(r['строка_файла'], r['статья']): r['итог'] for r in rows}
    assert by[(3593, '357')].startswith('кандидат: статья другого налога (раздел 5), форма 220 (раздел 6)')   # ставка КПН в форме ИПН (Н3.5-18)
    assert by[(3471, '357')].startswith('кандидат: статья другого налога (раздел 5)')                           # Н3.7-19
    assert any(r['итог'] == 'предмет совпал (раздел налога)' for r in rows) and any(r['итог'].startswith('исключение по норме') for r in rows)
    assert f.sections()['357'] == 5 and f.sections()['363'] == 6


def test_formy_otsylki_perechni_v387(tmp_path):
    """В3-87 п. 2: перечни пунктов и подпунктов разворачиваются; не найдены два места (строки 1386 и 4598)."""
    from nk.analysis import formy_otsylki as g
    rows = g.run(tmp_path / 'x.csv')
    assert len(rows) >= 834
    bad = {(r['строка_файла'], r['итог']) for r in rows if r['итог'] != 'есть'}
    assert (1386, 'нет пункта') in bad and (4598, 'нет подпункта') in bad
    ok = [r for r in rows if r['строка_файла'] == 345 and '[п. 2]' in r['ссылка']]
    assert ok and ok[0]['итог'] == 'есть'


def test_v3_88_refs_without_nk_words(tmp_path):
    """В3-88 п. 2: ссылки без «Налогового кодекса» сразу после номера (пары, «1статьи», «НК», «части первой статьи») разобраны."""
    from nk.analysis import formy_otsylki as g
    rows = g.run(tmp_path / 'o.csv')
    got = {(r['строка_файла'], r['ссылка']): r['итог'] for r in rows}
    def has(line, part):
        return [v for (n, k), v in got.items() if n == line and part in k]
    assert has(4551, 'пунктом 1 статьи 399') == ['есть']
    assert has(8458, 'пунктом 1статьи 755') == ['есть']
    assert has(9742, 'подпункте 10) части первой статьи 536') == ['есть']
    assert has(9031, 'ст. 623') == ['есть']
    assert has(4565, 'ст. 399') and set(has(4565, 'ст. 399')) == {'есть'}


def test_v3_88_example_220_02_012():
    """В3-88 п. 1: ИП на ОУР, ремонт арендованного здания 3 000 000 тг: амортизация 10%, разница базы, ИПН 10%, КПН 20%."""
    amort = 3_000_000 * 10 // 100
    diff = 3_000_000 - amort
    assert (amort, diff, diff * 10 // 100, diff * 20 // 100) == (300_000, 2_700_000, 270_000, 540_000)
