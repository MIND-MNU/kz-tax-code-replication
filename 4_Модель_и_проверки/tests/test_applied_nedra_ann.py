"""12.17 (9.10): АНН против общего порядка и раздельный учёт. Ручной расчёт примеров и свойства (пороги, монотонность)."""
import pytest

from nk.applied.nedra_ann.model import (BBL_PER_T, Field, Undertaking, aetr, allocate_general, allocate_two_contracts,
                                        ann_after_tax_per_bbl, choice_reopens, compare, dead_zone, end_of_contract_ann,
                                        regret, steady_year)

K = 1_000_000 * BBL_PER_T * 500      # тенге на 1 долл./барр. при 1 млн т в год и курсе 500


def test_ann_steady_by_hand_export_2026():
    # цена 100, затраты 50: база 50 долл./барр.; ставка ст. 814 «до 100 включительно» 30%; КПН 20% с той же базы (АНН не вычитается, ст. 272 п. 2 пп. 5))
    a = steady_year(Field(price=100, cost=50, rules=2026), 'ann')
    assert a['АНН'] == pytest.approx(0.30 * 50 * K)
    assert a['КПН'] == pytest.approx(0.20 * 50 * K)
    assert a['рентный налог'] == 0.0           # ст. 835: объёмы плательщика АНН освобождены и в 2026 году


def test_general_steady_by_hand_export_2026():
    # НДПИ 2026 при 1 млн т: 8% (ст. 778 п. 1 пп. 1)); рентный налог при 100 долл.: 19% (ст. 749), НДПИ-плательщик в 2026 не освобождён (ст. 835)
    g = steady_year(Field(price=100, cost=50, rules=2026), 'general')
    assert g['НДПИ'] == pytest.approx(0.08 * 100 * K)
    assert g['рентный налог'] == pytest.approx(0.19 * 100 * K)
    # КПН: (100 - 50 - 8 - 19) x 20% = 4,6; чистый доход 18,4; вычеты 77; 25% вычетов 19,25 > 18,4: налога на сверхприбыль нет
    assert g['КПН'] == pytest.approx(4.6 * K)
    assert g['НСП'] == pytest.approx(0.0)
    assert g['государство'] / K == pytest.approx(31.6)


def test_general_2027_no_rent_tax_and_table_rate():
    g = steady_year(Field(price=100, cost=50, rules=2027), 'general')
    assert g['рентный налог'] == 0.0           # ст. 746 ч. 1 абз. 3 с 2027 года
    assert g['НДПИ'] == pytest.approx(0.41 * 100 * K)   # строка «до 1 000 000 т», столбец 100


def test_domestic_high_cost_ann_heavier_2026():
    # Н4.17-2: НПЗ РК, затраты 50, цена 100: общий 20,53, АНН 25,0 долл./барр.; разница 16 316 млн тг
    c = compare(Field(price=100, cost=50, channel='domestic', rules=2026))
    assert c['выгоднее'] == 'общий'
    assert round(c['разница'] / 1e6) == -16316
    assert c['АНН долл/барр'] == pytest.approx(25.0)


def test_export_same_field_ann_lighter():
    c = compare(Field(price=100, cost=50, channel='export', rules=2026))
    assert c['выгоднее'] == 'АНН' and round(c['разница'] / 1e6) == 24090


def test_aetr_base_case_matches_fari_scale():
    # базовый нефтяной проект 9.5.7 (FARI): 60 долл., затраты 25, 2027: общий порядок 126,1% (с налогом на сверхприбыль), АНН 33,0%
    f = Field()
    assert aetr(f, 'general') == pytest.approx(126.1, abs=0.05)
    assert aetr(f, 'ann') == pytest.approx(33.0, abs=0.05)


def test_dead_zone_formula_and_drop_at_threshold():
    # порог 50, затраты 25: прибыль после налогов на пороге 0,8 x 25 = 20; при 50,01: 0,74 x 25,01 = 18,507
    assert ann_after_tax_per_bbl(50, 25) == pytest.approx(20.0)
    assert ann_after_tax_per_bbl(50.01, 25.01) == pytest.approx(18.5074)
    dz = dead_zone(50, 25)
    assert dz == pytest.approx(25 * 0.06 / 0.74)
    assert ann_after_tax_per_bbl(50 + dz, 25 + dz) == pytest.approx(20.0)


def test_ann_after_tax_monotone_between_thresholds():
    xs = [ann_after_tax_per_bbl(p, p - 25) for p in (50.5, 55, 60)]
    assert xs == sorted(xs)


def test_allocation_changes_ann_not_kpn():
    u = Undertaking()
    r1, r4 = allocate_general(u, 1), allocate_general(u, 4)
    assert r1['КПН'] == r4['КПН'] == pytest.approx(6.4e9)
    assert r1['доля контракта, %'] == 83.33 and r4['доля контракта, %'] == 54.55
    # (83,33% - 54,55%) x 10 млрд x 24% = 690 720 000
    assert r4['АНН'] - r1['АНН'] == pytest.approx(690_720_000)


def test_two_contracts_methods():
    a2 = allocate_two_contracts(5e9, (1.0, 3.0), (60.0, 40.0), 2, 90.0, 40e9, 0, 0)
    a6 = allocate_two_contracts(5e9, (1.0, 3.0), (60.0, 40.0), 6, 90.0, 40e9, 0, 0)
    assert a2['АНН'] - a6['АНН'] == pytest.approx(0.24 * (0.60 - 0.25) * 5e9)


def test_contract_end_switch_311():
    x310 = end_of_contract_ann(2e9, 0.8e9, 90.0, True, '310')
    x311 = end_of_contract_ann(2e9, 0.8e9, 90.0, True, '311')
    assert x310['АНН'] - x311['АНН'] == pytest.approx(0.24 * 0.8e9)
    lost = end_of_contract_ann(0.5e9, 0.8e9, 90.0, False, '310')
    assert lost['АНН'] == 0.0 and lost['потеряно для АНН'] == pytest.approx(0.3e9)


def test_regret_irreversible_choice():
    f = Field(cost=50, channel='domestic', rules=2026)
    x = regret(f, 60, 100)
    assert x['выбрано'] == 'ann' and round(x['потеря'] / 1e6) == 16316
    assert regret(f, 100, 100)['потеря'] == 0.0


def test_choice_reopens_switch():
    assert not choice_reopens(True, 'general', 'A')
    assert choice_reopens(True, 'general', 'B')
    assert not choice_reopens(True, 'ann', 'B')
    with pytest.raises(ValueError):
        choice_reopens(True, 'ann', 'C')


def test_bad_inputs():
    with pytest.raises(ValueError):
        Field(channel='x')
    with pytest.raises(ValueError):
        Field(rules=2025)
