import pytest
from datetime import date
from pathlib import Path
from nk.fees import plata_eco as E

M = 4325
ROOT = Path(__file__).resolve().parent.parent


def test_tables_shape_and_source():
    assert [len(E.T[k]) for k in ('p2', 'p3_1', 'p3_2', 'p4', 'p5', 'p6', 'p7', 'p8_1', 'p8_2', 'p9', 'p10', 'p11_1', 'p11_2', 'p12')] == [16, 16, 16, 16, 8, 3, 13, 13, 13, 13, 19, 19, 19, 19]
    t = (ROOT / 'sources/nk/st_0639.txt').read_text(encoding='utf-8')
    assert 'Бенз(а)пирен' in t and E.rate_mrp('p2', '16') == 996.6 and E.rate_mrp('p5', '8') == 199320 and E.rate_mrp('p2', '4') == 3986
    assert E.rate_mrp('p6', '2') == 0.45 and E.rate_mrp('p11_2', '1.1.1') == 24.03 and E.rate_mrp('p12', '1.2.6.3') == 0.04
    assert E.SULFUR_MRP_PER_T == 3.77


def test_step_ratios_and_typos_n2_2_9():
    """ступени 2028 и 2031 вдвое и втрое от 2026: исключения в самом тексте нормы (Н2-2-9)"""
    odd = []
    for a, b, c in (('p2', 'p3_1', 'p3_2'), ('p7', 'p8_1', 'p8_2'), ('p10', 'p11_1', 'p11_2')):
        A = {r['id']: r['vals'][0] for r in E.T[a] if r['vals']}
        B = {r['id']: r['vals'][0] for r in E.T[b] if r['vals']}
        C = {r['id']: r['vals'][0] for r in E.T[c] if r['vals']}
        odd += [(a, k) for k in A if abs(B[k] / A[k] - 2) > 0.01 or abs(C[k] / A[k] - 3) > 0.01]
    assert odd == [('p2', '14'), ('p7', '9')]
    assert E.rate_mrp('p3_1', '14') == 1569 and E.rate_mrp('p8_1', '9') == 0.16 and E.rate_mrp('p8_2', '9') == 0.24
    for fam in ('p2', 'p7', 'p10'):
        base = {'p2': 'p4', 'p7': 'p9', 'p10': 'p12'}[fam]
        assert [r['vals'] for r in E.T[fam]] == [r['vals'] for r in E.T[base]]


def test_payers_object():
    assert E.is_payer(1) and E.is_payer(3) and not E.is_payer(4) and not E.is_payer(2, kfh_regime_activity=True)
    assert E.subdivision_decision_effective(2026) == date(2027, 1, 1)
    assert E.object_volume(120, 1, norm=100) == 100 and E.object_volume(120, 3, declared=110) == 110 and E.object_volume(50, 2, norm=100) == 50


def test_table_selection():
    assert E.table_key('air', 2026, 1) == 'p2' and E.table_key('air', 2028, 1) == 'p3_1' and E.table_key('air', 2031, 1) == 'p3_2' and E.table_key('air', 2030, 1, life_support=True) == 'p4'
    assert E.table_key('water', 2029, 2) == 'p7' and E.table_key('waste', 2035, 3) == 'p10' and E.table_key('waste', 2035, 1) == 'p11_2'
    with pytest.raises(ValueError):
        E.table_key('air', 2026, 2, cat23_reading='B')


def test_fee_and_units():
    assert E.fee('air', '1', 100, 2026, 1) == 100 * 20 * M
    assert E.fee('air', '1', 100, 2026, 1, has_cep=True) == 0
    assert E.rate_unit('p2', '16') == 'kg' and E.rate_unit('p2', '16', 't') == 't' and E.rate_unit('p2', '4') == 't'
    assert E.rate_unit('p10', '1.2.6.1') == 'GBq' and E.rate_unit('p10', '1.1.1') == 't'
    assert E.mobile_fee('2', 10) == 10 * 0.45 * M and E.flare_fee('8', 1, 2026, 1) == 199320 * M and E.flare_fee('8', 1, 2026, 1, top50=True) == 2 * 199320 * M
    assert E.sulfur_fee(100) == 100 * 3.77 * M


def test_coefficients_top50_other():
    # 2026-2027 «иные плательщики» из перечня 50: ×2 к п. 2, 5, 7, 10, 13
    assert E.coefficient(2026, 1, True, 'other', 'p2') == 2 and E.coefficient(2026, 1, True, 'other', 'p4') == 1
    assert E.fee('air', '1', 100, 2026, 1, top50=True) == 100 * 20 * M * 2
    assert E.fee('air', '1', 100, 2028, 1, top50=True) == 100 * 40 * M * 4        # 8-кратная нагрузка к ставке 2026
    assert E.fee('air', '1', 100, 2031, 1, top50=True) == 100 * 60 * M * 8
    assert E.fee('air', '1', 100, 2031, 1) == 100 * 60 * M * 2 and E.fee('air', '1', 100, 2034, 1) == 100 * 60 * M * 4
    assert E.coefficient(2037, 1, True, 'other', 'p3_2') == 1.0 and E.coefficient(2036, 1, True, 'other', 'p3_2') == 8


def test_coefficients_monopoly_landfill():
    assert E.coefficient(2026, 1, True, 'monopoly', 'p4') == 0.6 and E.coefficient(2026, 2, False, 'monopoly', 'p4') == 0.3
    assert E.coefficient(2026, 2, False, 'monopoly', 'p12', '1.2.4') == 0.05 and E.coefficient(2026, 2, False, 'landfill', 'p12', '1.2.1') == 0.2
    assert E.coefficient(2032, 1, False, 'landfill', 'p11_2', '1.2.1') == 0.4 and E.coefficient(2035, 1, False, 'landfill', 'p11_2', '1.2.1') == 0.8
    assert E.coefficient(2032, 3, False, 'monopoly', 'p7') == 0.43 and E.coefficient(2032, 1, False, 'monopoly', 'p9') == 0.86
    # Н2-2-11: п. 9 у прочих I категории: 0,43 (2026), 0,43 (2028), 0,86 (2031), 0,72 (2034: после 0,86 снижение вместо 1,72)
    assert [E.coefficient(y, 1, False, 'monopoly', 'p9') for y in (2026, 2028, 2031, 2034)] == [0.43, 0.43, 0.86, 0.72]
    assert E.nuclear_test_waste_coefficient(True, '1.2.6.2') == 0 and E.nuclear_test_waste_coefficient(True, '1.2.6.4') == 1


def test_cliff_top50_2028():
    """Н2-2-12: те же выбросы, 100 т SOx: 2027 - 17,3 млн, 2028 - 69,2 млн (в 4 раза)"""
    assert E.fee('air', '1', 100, 2027, 1, top50=True) == 17_300_000 and E.fee('air', '1', 100, 2028, 1, top50=True) == 69_200_000


def test_dates():
    assert E.buyout_allowed(100, 2) and not E.buyout_allowed(100.01, 2) and not E.buyout_allowed(10, 3)
    assert E.buyout_deadline(2026) == date(2026, 3, 20) and E.buyout_deadline(2026, date(2026, 6, 10)) == date(2026, 7, 20) and E.buyout_deadline(2026, date(2026, 12, 3)) == date(2027, 1, 20)
    assert E.declaration_deadline(2026, 1, 500) == date(2026, 5, 15) and E.declaration_deadline(2026, None, 100) == date(2026, 3, 20)
    assert E.payment_deadline(2026, 3, 500) == date(2026, 11, 25) and E.payment_deadline(2026, 3, 50) == date(2026, 3, 20)
    # Р3.9-133: ровно 100 МРП: А (до 100 включительно) 20 марта, Б квартальная декларация (1 квартал: 15 мая)
    assert E.declaration_deadline(2026, 1, 100) == date(2026, 3, 20) and E.declaration_deadline(2026, 1, 100, boundary='A') == date(2026, 3, 20)
    assert E.declaration_deadline(2026, 1, 100, boundary='B') == date(2026, 5, 15)
    assert E.declaration_deadline(2026, 1, 99.99, boundary='B') == date(2026, 3, 20) and E.declaration_deadline(2026, 1, 100.01, boundary='A') == date(2026, 5, 15)
    with pytest.raises(ValueError):
        E.payment_deadline(2026, 3, 500, 'B')
    assert E.payment_place(False) == 'object_location' and E.payment_place(True, True) == 'registration_place' and E.payment_place(True, False) == 'taxpayer_location'
    assert E.who_calculates(3) == 'payer' and E.who_calculates(1, True) == 'tax_authority'


def test_cep_loss():
    assert E.cep_loss('milestone', milestone_reduction=0.29) == 'recalc_substance' and E.cep_loss('milestone', milestone_reduction=0.30) == 'none'
    assert E.cep_loss('program_end', markers_share_achieved=0.30) == 'recalc_unachieved' and E.cep_loss('program_end', markers_share_achieved=0.31) == 'none'
    assert E.cep_loss('revoked', markers_share_achieved=0.70) == 'recalc_unachieved' and E.cep_loss('revoked', markers_share_achieved=0.69) == 'recalc_all'
    with pytest.raises(ValueError):
        E.cep_loss('x')


def test_ash_coefficient_table_reading():
    a = E.fee('waste', '1.2.4', 1000, 2029, 1, life_support=True, top50=True, kind='monopoly')
    b = E.fee('waste', '1.2.4', 1000, 2029, 1, life_support=True, top50=True, kind='monopoly', table_reading='B')
    assert a == 570_900 and b == 2_854_500
    assert E.fee('waste', '1.2.4', 1000, 2026, 1, life_support=False, top50=True, kind='monopoly') == 285_450
    assert E.fee('waste', '1.2.4', 1000, 2026, 1, life_support=False, top50=True, kind='monopoly', table_reading='B') == 2_854_500
