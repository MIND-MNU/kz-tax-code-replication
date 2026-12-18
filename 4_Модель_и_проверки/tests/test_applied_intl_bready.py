from nk.applied.intl import bready as b


def test_handbook_points_reproduced():
    # Methodology Handbook, ред. 2 (дек. 2025), гл. 8, табл. 34-36: столп I 11 / 13 (всего 24), столп II 14 / 15 (всего 29)
    assert b.total_points(b.PILLAR_I, 'FFP') == 11 and b.total_points(b.PILLAR_I, 'SBP') == 13
    assert b.total_points(b.PILLAR_II, 'FFP') == 14 and b.total_points(b.PILLAR_II, 'SBP') == 15
    assert sum(r[2] for r in b.PILLAR_III) == 100 and len(b.PILLAR_III) == 7
    assert b.N_INDICATORS == {'I': 13, 'II': 15, 'III': 7}


def test_slides_2023_kept_as_history_only():
    assert b.total_points(b.SLIDES_2023_PILLAR_I, 'FFP') == 10 and b.total_points(b.SLIDES_2023_PILLAR_I, 'SBP') == 12


def test_vat_refund_components_1_2_4():
    c = b.vat_refund_components_nk2025()
    # НК ст. 125 п. 2: три круга плательщиков, п. 3: три запрета: ограничения есть, компонента ii баллов не получает
    assert c['available'] and c['restricted'] and c['ffp'] == 0.5 and c['sbp'] == 0.5 and c['of'] == 1.0


def test_struktura_csv_matches_handbook():
    import csv
    from pathlib import Path
    rows = list(csv.reader(open(Path(__file__).resolve().parents[1] / 'docs/v4/intl/bready/struktura.csv', encoding='utf-8')))[1:]
    codes = [r[0] for r in rows]
    assert len(codes) == len(set(codes)) == 28  # 9 + 12 + 7 подкатегорий
    p1 = [r for r in rows if r[0].startswith('1.')]
    assert abs(sum(float(r[4]) for r in p1) - 100) < 0.05
    assert abs(sum(float(r[4]) for r in rows if r[0].startswith('2.')) - 100) < 0.05
    assert sum(float(r[4]) for r in rows if r[0].startswith('3.')) == 100


def test_vat_refund_legal_days():
    d = b.vat_refund_legal_days()
    assert d == {'simplified': 21, 'thematic': 80}  # НК ст. 127 п. 4 и ст. 128 п. 5; 15.05.2026 + 55 рабочих дней = 03.08.2026, 06.07.2026 праздник
    assert d['thematic'] > 30 >= 0 and d['simplified'] <= 30


def test_kz_published_numbers():
    # B-READY 2025: общий 69,2, налогообложение 55,2 (вторичный источник); DB2020: 64 место, 78,2, 186 часов, 28,4%
    # (первичный: Economy Profile of Kazakhstan DB2020, openknowledge.worldbank.org)
    assert b.KZ_BREADY_2025['taxation'] < b.KZ_BREADY_2025['overall']
    assert b.KZ_DB2020['hours'] == 186 and b.KZ_DB2020['ttcr_pct_profit'] == 28.4 and b.KZ_DB2020['score'] == 78.2


def test_handbook_internal_inconsistencies_recorded():
    """12.T4, проверка метода (запуск 35, исполнитель 7). Handbook (vendor/v4, ред. 2) внутренне расходится:
    1) текст раздела 6.2 даёт столп II «31 балл (14 FFP, 16 SBP)», таблица 36 даёт 29 (14 FFP, 15 SBP); модуль берёт таблицу (29);
    2) по таблице 36 два показателя с одинаковыми баллами (2.1.1 и 2.1.2, по 2 балла) получают разные пересчитанные значения 6,50 и 5,50;
       сумма категории 2.1 (25,00) при этом сходится. Модуль копирует значения таблицы (struktura.csv), не пересчитывает их."""
    import csv
    from pathlib import Path
    text = Path('vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_bready_handbook_ed2_gl8_taxation.txt').read_text(encoding='utf-8')
    assert 'total score of 31 points (14 points on firm flexibility and 16 points on' in text
    assert b.total_points(b.PILLAR_II, 'FFP') + b.total_points(b.PILLAR_II, 'SBP') == 29
    with open('docs/v4/intl/bready/struktura.csv', encoding='utf-8') as f:
        rescaled = {r[0]: float(r[4]) for r in csv.reader(f) if r and r[0].startswith('2.1.')}
    assert rescaled == {'2.1.1': 6.5, '2.1.2': 5.5, '2.1.3': 6.5, '2.1.4': 6.5}
    assert abs(sum(rescaled.values()) - 25.0) < 1e-9
