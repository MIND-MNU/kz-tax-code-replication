"""11.1: парсер отсылок (nk/analysis/otsylki.py) и граф docs/v3/graf_otsylok.csv."""
import pathlib
import pandas as pd
from nk.analysis import otsylki as o
from scripts import sverka_graf as sg

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _p(line, host='НК', art='1'):
    return o.parse_line(host, art, '1', '', line)


def test_range_of_subitems_and_article():
    r = _p('подпунктами 2)-9) пункта 1 статьи 680 настоящего Кодекса')
    assert [x['подпункт_куда'] for x in r] == [f'{k})' for k in range(2, 10)]
    assert {x['статья_куда'] for x in r} == {'680'} and {x['пункт_куда'] for x in r} == {'1'}
    assert all(x['акт_куда'] == 'НК' and x['акт_явно'] for x in r)


def test_article_list_and_range():
    r = _p('статьями 222-224 и 230 настоящего Кодекса')
    assert [x['статья_куда'] for x in r] == ['222', '223', '224', '230']


def test_self_reference_and_part():
    r = _p('подпунктов 1) и 2) части первой пункта 1 настоящей статьи', art='332')
    assert {x['статья_куда'] for x in r} == {'332'} and {x['тип'] for x in r} == {'внутри статьи'}
    assert {x['часть_куда'] for x in r} == {'1'}


def test_other_act_and_hyphen_article():
    r = _p('статьей 245 Социального кодекса Республики Казахстан')
    assert r[0]['акт_куда'] == 'СК' and r[0]['статья_куда'] == '245'
    r = _p('пункта 2 статьи 351-1 Кодекса Республики Казахстан от 25 декабря 2017 года "О налогах"')
    assert r[0]['акт_куда'] == 'иной' and r[0]['статья_куда'] == '351-1'
    r = _p('частью третьей статьи 106 Гражданского процессуального кодекса Республики Казахстан')
    assert r[0]['акт_куда'] == 'иной'


def test_abbreviations_and_footnote_noise():
    r = _p('Статья 17 действует до 01.01.2029 в соответствии с п.п. 3) п.2 ст.848')
    assert any(x['статья_куда'] == '848' and x['пункт_куда'] == '2' and x['подпункт_куда'] == '3)' for x in r)
    assert not _p('ст. 2); от 05.07.2024 № 115-VIII', host='СК')


def test_legislation_reference():
    r = _p('в соответствии с законодательством Республики Казахстан о бухгалтерском учете и финансовой отчетности, если')
    assert r[0]['тип'] == 'законодательство'


def test_graph_file_complete_and_targets_exist():
    g = pd.read_csv(ROOT / 'docs/v3/graf_otsylok.csv', dtype=str).fillna('')
    assert len(g) > 4700   # Б3-10: после исключения примечаний Әділет 4787 строк
    assert set(g['акт_откуда']) == {'НК', 'СК', 'ОСМС'}
    bad = g[g['статья_цели_есть'] == '0']
    # единственная известная: СК ст. 24, примечание о будущей статье 24-1 (вводится с 01.01.2027)
    assert set(zip(bad['акт_откуда'], bad['статья_откуда'], bad['статья_куда'])) <= {('СК', '24', '24-1')}


def test_registry_covers_graph_except_known():
    gst, rst = sg.pairs()
    assert gst - rst <= {(a, b) for a, b in [('16', '17'), ('342', '343'), ('91', '848'), ('188', '848'), ('320', '848'),
                                             ('323', '848'), ('592', '848'), ('668', '848'), ('681', '848'), ('682', '848')]}


def test_genitive_plural_statei():
    """Б3-5: «статей 488 и 489» (родительный множественного) берётся парсером."""
    r = _p('статей 709, 710 и 711 настоящего Кодекса')
    assert [x['статья_куда'] for x in r] == ['709', '710', '711']
    r2 = _p('статей 38 – 41 настоящего Кодекса')
    assert [x['статья_куда'] for x in r2] == ['38', '39', '40', '41']


def test_notes_not_references_b3_10():
    """Б3-10: редакционные примечания Әділет не дают отсылок (docs/v3/audit2_primechaniya.csv: после правки 0 совпадений)."""
    import csv
    notes = {r['строка_примечания'] for r in csv.DictReader(open(ROOT / 'docs/v3/audit2_primechaniya.csv', encoding='utf-8'))}
    assert notes and all(o.NOTE.search(n) for n in notes)
    for ln in ('Статья 40 с изменениями, внесенными ст. 263 настоящего Кодекса (вводится в действие с 01.01.2024)',
               'Сноска. Статья 30 с изменениями, внесенными законами РК от 30.06.2017 № 80-VI',
               'Статью 87 предусматривается исключить Законом РК от 11.06.2026 № 306-VIII (вводится в действие с 01.01.2027).',
               'Подпункт 75) с 01.01.2028 действует в редакции предусмотренной ст. 263 настоящего Кодекса.',      # Б3-17: дата перед глаголом
               'Подпункт 79) с 01.01.2028 действует в редакции предусмотренной ст. 263 настоящего Кодекса.'):
        assert o.NOTE.search(ln)
    # настоящая норма не теряется
    assert not o.NOTE.search('Налогоплательщик исчисляет налог в соответствии со статьей 400 настоящего Кодекса.')
    assert not o.NOTE.search('Подпункт 4) применяется с 01.01.2028 в соответствии со статьей 263 настоящего Кодекса.')
    g = pd.read_csv(ROOT / 'docs/v3/graf_otsylok.csv', dtype=str).fillna('')
    assert not ((g['акт_откуда'] == 'СК') & (g['статья_откуда'] == '195-1') & (g['статья_куда'] == '195-2')).any()
