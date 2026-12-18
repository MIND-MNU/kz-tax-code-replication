"""11.2: проверки текста. Падает на новой ошибке текста, которой нет в разобранном списке docs/v3/tekst_baseline.csv."""
import pathlib
import pandas as pd
from nk.analysis import tekst

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = pd.read_csv(ROOT / 'docs/v3/tekst_baseline.csv').fillna('')


def test_no_new_text_findings():
    cur = set(tekst.all_findings()['ключ'])
    known = set(BASE['вид'] + '|' + BASE['откуда'] + '|' + BASE['куда'])
    assert not (cur - known), f'новое срабатывание, разобрать и записать в baseline: {sorted(cur - known)[:5]}'
    assert not (known - cur), f'в baseline лишние строки (дефект исправлен или проверка изменена): {sorted(known - cur)[:5]}'


def test_every_finding_classified():
    assert set(BASE['класс']) <= {'настоящий дефект', 'намеренное (переходная норма)', 'ложное', 'структура', 'кандидат (проверить по первоисточнику)', 'типографский (на расчёт не влияет)'}
    assert (BASE['пояснение'] != '').all()


def test_real_defects_listed():
    real = BASE[BASE['класс'] == 'настоящий дефект']
    keys = set(real['откуда'])
    assert {'НК ст. 510 п. 3', 'НК ст. 705 п. 6', 'НК ст. 705', 'НК ст. 541 п. 1', 'НК ст. 700 п. 6', 'ОСМС ст. 14 п. 6', 'ОСМС ст. 30 п. 8'} <= keys
    assert 'НК ст. 830' in keys and 'НК ст. 173' not in keys      # Б3-11: ст. 830 «пункт 4 статьи 615» (пунктов три) настоящий дефект с однозначной целью; ст. 173 типографский (Б3-2)
    assert any(k.startswith('ОСМС ст. 30 п. 6') for k in keys)


def test_checks_fire_on_synthetic_text():
    st, ex = tekst.structure(['Статья 1. Т', '1. Первый', '1) а', '2) Исключен Законом', '2. Второй', 'Исключение лиц'])
    assert set(st['1']) == {'1)', '2)'} and ('пп', '1', '2)') in ex and ('п', '2') not in ex
    assert tekst.WORD_PP_BAD.search('в пункте 3) настоящей') and tekst.WORD_P_BAD.search('подпункт 3 пункта')


def test_no_duplicate_article_numbers_and_no_gaps():
    for act, d in {'nk': 'НК', 'social': 'СК', 'osms': 'ОСМС'}.items():
        files = list((ROOT / 'sources' / act).glob('st_*.txt'))
        assert len(files) == len(tekst.o.load_articles()[d]), f'{d}: две статьи с одним номером'
    assert not [r for r in tekst.check_numbering().itertuples() if r.вид == 'пропуск в нумерации статей']


def test_bare_reference_b3_4():
    from nk.analysis import tekst as T
    d = T.check_bare()
    assert len(d) == 1 and d.iloc[0]['откуда'] == 'ОСМС ст. 30' and d.iloc[0]['куда'] == 'НК ст. 720'


def test_notes_table_b3_9():
    from nk.analysis import tekst as T
    d = T.notes_table()
    assert len(d) == 51 and set(d['вид']) <= {'действует до', 'вводится в действие', 'приостановлено'}
    assert not (d['статус_на'].str.contains('уже не действует')).any()
    from nk.analysis import otsylki as o
    assert o.NOTE.search('Подпункт 18) действует до 01.01.2030 в соответствии с п.п. 4) п.2 ст.848')


def test_suspensions_text_b3_22():
    """Б3-22: шесть приостановок, заданных текстом статей 831, 841-843; таблица docs/v3/tekst_deistvie.csv = 51 примечание + 6 приостановок + 5 истёкших переходных частей."""
    from nk.analysis import tekst as T
    s = T.suspensions_text_table()
    assert len(s) == 6 and set(s['статья']) == {'831', '841', '842', '843'}
    assert (s['статус_на'].str.contains('приостановлено')).all()
    t = pd.read_csv(ROOT / 'docs/v3/tekst_deistvie.csv').fillna('')
    assert len(t) == 62 and (t['вид'] == 'приостановлено текстом статьи').sum() == 6


def test_expired_transition_b3_21():
    from nk.analysis import tekst as T
    e = T.expired_transition_table()
    assert len(e) == 5 and set(e['акт']) == {'СК', 'ОСМС'}
    t = pd.read_csv(ROOT / 'docs/v3/tekst_deistvie.csv').fillna('')
    assert (t['вид'] == 'срок по переходной норме истёк, часть напечатана без пометки').sum() == 5


def test_structure_refs_b389():
    """Б3-89: отсылки НК на параграф, главу и раздел «настоящего Кодекса»: одна несуществующая цель (ст. 700 п. 8: параграфа 1 главы 11 нет), остальные существуют."""
    from nk.analysis import tekst
    d = tekst.check_structure_refs()
    assert len(d) == 1 and d.iloc[0].откуда == 'НК ст. 700' and d.iloc[0].куда == 'НК гл. 11 пар. 1' and d.iloc[0].вид == 'несуществующий параграф'
    chap, art_chap, parag = tekst._toc()
    assert parag['10'] == {'1', '2', '3'} and '11' not in parag and chap['11'] == '3' and art_chap['132'] == '11' and art_chap['135'] == '11'


def test_826_ref_subject_b388():
    """Б3-88: ст. 826 п. 4 пп. 2) ссылается на ст. 509 и главу 51, парная ст. 454 п. 3 пп. 4) на ст. 518 и главу 52; в ст. 509 слов «облагаемого импорта» нет, ст. 518 озаглавлена «Определение размера облагаемого импорта»; НДС по ст. 827 п. 1: 160 000 и 320 000."""
    from nk.ecom import foreign_vat as fv
    s = lambda n: (ROOT / f'sources/nk/st_{n:04d}.txt').read_text(encoding='utf-8')
    assert 'статьей 509' in s(826) and 'главой 51' in s(826) and 'статьей 518' in s(454) and 'главой 52' in s(454)
    assert 'облагаемого импорта' not in s(509) and s(518).startswith('Статья 518. Определение размера облагаемого импорта')
    assert fv.vat_amount(1_000_000) == 160_000 and fv.vat_amount(1_000_000) * 2 == 320_000 and fv.vat_excluded(1_000_000, 0, True) == 0


def test_structure_refs_next_article_and_lists_b391():
    """Б3-91 п. 3: заголовок «Параграф N.» в конце файла относится к главе следующей статьи (глава 26: параграфы 1-6, у главы 24 параграфов нет); перечни «главами 39, 40 и 43» входят в проверку (5 перечней)."""
    from nk.analysis import tekst
    chap, art_chap, parag = tekst._toc()
    assert parag['26'] == {'1', '2', '3', '4', '5', '6'} and '24' not in parag and '1' in parag['3'] and '1' in parag['15']
    n = sum(len(tekst.CHAPLIST_REF.findall((ROOT / f).read_text(encoding='utf-8'))) for f in map(str, (p.relative_to(ROOT) for p in (ROOT / 'sources/nk').glob('st_*.txt'))))
    assert n == 5 and len(tekst.check_structure_refs()) == 1


def test_future_notes_b393():
    """Б3-93 п. 10: 84 сноски Соцкодекса о будущих изменениях с 01.01.2027 (74 / 8 / 2 по законам), 36 исключаемых статей по тексту сносок; в НК и ОСМС 0."""
    from nk.analysis import tekst as T
    d = T.future_notes_table()
    assert len(d) == 84 and set(d['акт']) == {'СК'} and set(d['дата']) == {'2027-01-01'}
    assert d['закон'].value_counts().to_dict() == {'306-VIII': 74, '334-VIII': 8, '321-VIII': 2}
    ex = d[(d['вид'] == 'исключить') & (d['статья'] != '')]
    assert len(set(ex['статья'])) == 36 and {'119', '112', '195-2'} <= set(ex['статья'])
    assert (d['статья'] == '').sum() == 17
    t = pd.read_csv(ROOT / 'docs/v3/tekst_budushchee.csv').fillna('')
    assert len(t) == 84


def test_this_point_b3_115():
    """Б3-115: «настоящего пункта» в статьях без пунктов: ровно НК ст. 314, 366, 474 (два места в 474)."""
    d = tekst.check_this_point()
    assert sorted(zip(d['акт'], d['статья'])) == [('НК', '314'), ('НК', '366'), ('НК', '474'), ('НК', '474')]
    assert list(pd.read_csv(ROOT / 'docs/v3/tekst_etot_punkt.csv', dtype=str)['статья']) == list(d['статья'])
