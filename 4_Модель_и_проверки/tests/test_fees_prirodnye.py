import pytest
from datetime import date
from pathlib import Path
from nk.fees import plata_prirodnye as P

M = 4325
ROOT = Path(__file__).resolve().parent.parent


def test_tables_match_source():
    t29 = (ROOT / 'sources/nk/st_0629.txt').read_text(encoding='utf-8')
    t30 = (ROOT / 'sources/nk/st_0630.txt').read_text(encoding='utf-8')
    assert len(P.TABLES['hunting']) == 45 and len(P.TABLES['fishing']) == 24 and len(P.TABLES['other_animals']) == 21 and len(P.TABLES['wood']) == 16
    # каждое число таблицы есть в тексте нормы
    for t in ('hunting', 'fishing', 'other_animals'):
        for r in P.TABLES[t]:
            assert r['name'][:25] in t29
            for v in r['vals']:
                if v is not None:
                    assert str(v).replace('.', ',').rstrip('0') in t29 or str(int(v)) in t29
    for r in P.TABLES['wood']:
        assert r['name'][:20] in t30
    assert P.TABLES['hunting'][-1]['name'].startswith('перепел')


def test_payers_and_exempts():
    assert P.is_payer('water') and P.is_payer('forest_user')
    assert not P.is_payer('forest_user', fire_cut_over_100ha=True) and not P.is_payer('state_forest_owner', private_forest_afforestation=True)
    assert P.fauna_fee_exempt('marking') and not P.fauna_fee_exempt('trophy')
    assert P.object_not_charged('recreation') and P.timber_exempt('research')
    assert P.subdivision_decision_effective(2026) == date(2027, 1, 1)
    assert P.subdivision_decision_effective(2026, True, date(2026, 5, 10)) == date(2026, 5, 10)
    with pytest.raises(ValueError):
        P.is_payer('x')


def test_water():
    assert P.water_taxable_volume(1000, {'canal_losses': 100, 'ecological_or_sanitary_release': 150}) == 750
    assert P.water_fee(1000, 2.0, limit=800) == 800 * 2 + 200 * 10
    assert P.water_fee(500, 2.0, has_permit=False) == 500 * 10      # без разрешения: всё как превышение
    assert P.water_fee(500, 2.0) == 1000
    assert P.water_deadline(2026, 1) == date(2026, 5, 25) and P.water_deadline(2026, 4) == date(2027, 2, 25)
    assert P.water_deadline(2026, 1, kfh_regime=True) == 'ст. 732'
    assert P.water_declaration_deadline(2026, 3, reading_64='A') == date(2026, 11, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert P.water_declaration_deadline(2026, 3) == date(2026, 11, 16)   # 15.11.2026 воскресенье
    assert P.heat_power_water_rate(True, 1, 3) == 1 and P.heat_power_water_rate(False, 1, 3) == 3
    assert P.declaration_required('water') == 'declaration' and P.declaration_required('fauna') == 'none' and P.declaration_required('water', True) == 'appendix_kfh'


def test_hunting_foreign_and_dashes():
    assert P.hunting_fee('1.1', 1) == 16 * M
    assert P.hunting_fee('1.1', 1, foreigner=True) == 160 * M
    assert P.hunting_fee('1.19', 2, kind='trade') == 8 * M and P.hunting_rate('1.19', 'amateur') == 5
    with pytest.raises(ValueError):
        P.hunting_rate('1.1', 'trade')            # «-»: промысловой охоты на лося нет
    assert P.hunting_rate('1.33', 'trade') == 0 and P.hunting_rate('1.34', 'amateur') == 0
    assert P.hunting_rate('1.10', 'trade', single_column='trade') == 4   # Р2-2-1 вариант А
    with pytest.raises(ValueError):
        P.hunting_rate('1.10', 'trade')   # по умолчанию (Б, А2-38) ставка отнесена к любительской охоте
    assert P.hunting_rate('1.10', 'amateur') == 4   # Р2-2-1 вариант Б (по умолчанию)
    assert P.hunting_rate('2.9', 'amateur') == 0.01


def test_fishing_and_others():
    assert P.fishing_rate('1.1') == 0.064 and P.fishing_rate('1.2') == 0 and P.fishing_rate('2.1.2') == 6.5 and P.fishing_rate('2.2.2') == 4.97
    assert P.fishing_fee('1.5', 1000) == pytest.approx(0.004 * 1000 * M)
    assert P.other_animals_rate('1.1') == 0.03 and P.other_animals_rate('4.5', 'kg') == 0.0043
    with pytest.raises(ValueError):
        P.other_animals_rate('1.1', 'kg')


def test_fish_installments_cliff():
    assert P.fish_installments(350, 2026) == []
    r = P.fish_installments(350.01, 2026)
    assert [d for d, _ in r] == [date(2026, 12, 25), date(2027, 3, 25), date(2027, 6, 25)]
    assert sum(a for _, a in r) == pytest.approx(350.01 * M, abs=0.05) and r[0][1] == pytest.approx(0.2 * 350.01 * M, abs=0.01)
    assert P.fauna_payment_before_permit(True, 350) and not P.fauna_payment_before_permit(True, 351) and P.fauna_payment_before_permit(False, 9999)


def test_wood_coefficients():
    assert P.wood_rate('1', 'large') == 1.48 and P.wood_rate('13', 'firewood') == 0.23
    # равнина: 1,1 x расстояние: 9,09 км -> 10 -> 1,30; 10 км -> 11 -> 1,20 (Н2-2-3)
    assert P.distance_coefficient(9.09) == 1.3 and P.distance_coefficient(10) == 1.2
    assert P.distance_coefficient(10, 'mountain') == 1.2 and P.distance_coefficient(6.6, 'mountain') == 1.3
    assert P.distance_coefficient(90.9) == 0.4 and P.distance_coefficient(100) == 0.3
    # рельеф: 20 км x 1,5 = 30 км -> 1,00 (вариант А)
    assert P.distance_coefficient(20, 'mountain') == 1.0
    assert P.wood_fee('1', 'large', 100, km=5) == pytest.approx(1.48 * 100 * 1.3 * M)
    assert P.wood_fee('1', 'medium', 10, use_distance=False, cut='intermediate') == pytest.approx(1.05 * 10 * 0.6 * M)
    assert P.wood_fee('1', 'small', 10, use_distance=False, slope_over_20=True, cut='selective_main') == pytest.approx(0.52 * 10 * 0.8 * 0.7 * M)
    assert P.slash_fee('1', 10, km=30, relief='plain') == pytest.approx(0.2 * 0.21 * 10 * 1.0 * M)


def test_sparse_rows_switch():
    assert P.wood_rate('9', 'firewood') == 0.6
    with pytest.raises(ValueError):
        P.wood_rate('9', 'large')
    assert P.wood_rate('9', 'large', sparse='left') == 0.6
    assert P.wood_rate('14', 'small') == 0.34 and P.wood_rate('14', 'firewood') == 0.18
    assert P.wood_rate('14', 'large', 'left') == 0.34 and P.wood_rate('14', 'medium', 'left') == 0.18


def test_forest_schedule():
    assert P.quarterly_deadlines(2026, 'long')[0] == date(2026, 4, 20)
    assert P.quarterly_deadlines(2026, 'long')[3] == date(2027, 1, 20) and P.quarterly_deadlines(2026, 'timber_standing')[3] == date(2027, 1, 15)
    assert sum(P.quarterly_installments(1001)) == pytest.approx(1001)
    assert P.wood_recalc(100, 50, 40) == -1000 and P.wood_recalc(100, 50, 60) == 1000
    assert P.cash_handover_days(9.99) == 3 and P.cash_handover_days(10) == 1
    assert P.forest_payment_before_permit(True)


def test_b221_fish_installments_reading_B():
    a = P.fish_installments(1000, 2026)
    assert [x for _, x in a] == [0.2 * 1000 * 4325, 0.4 * 1000 * 4325, 0.4 * 1000 * 4325]
    b = P.fish_installments(1000, 2026, reading='B', mrp_by_year={2026: 4325, 2027: 4600})
    assert [x for _, x in b] == [pytest.approx(0.2 * 1000 * 4325), pytest.approx(0.4 * 1000 * 4600), pytest.approx(0.4 * 1000 * 4600)]
    assert P.fish_installments(1000, 2026, reading='B') == a and P.fish_installments(350, 2026, reading='B') == []
    with pytest.raises(ValueError):
        P.fish_installments(1000, 2026, reading='C')
