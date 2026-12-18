"""11.32 (В3-34 п. 3): закрытие выживших мутантов kpn/losses.py и kpn/status.py (data/results/v3_mutants_polnye.csv, прогон «после»)."""
import pytest
from nk.kpn.losses import LossLedger, business_loss, split_on_reorganization
from nk.kpn.status import social_sphere_org, astana_hub_participant


def test_ledger_small_amounts_not_lost():
    """НК ст. 339 п. 1: убыток в 0,5 тг тоже переносится и компенсируется (мутанты: loss > 0 -> loss > 1, income <= 0 -> income <= 1)."""
    x = LossLedger('business')
    x.add(2024, 0.5)
    assert x.losses == {2024: 0.5}
    assert x.compensate(2025, 0.5) == (0.0, 0.5)
    assert x.losses[2024] == 0.0


def test_ledger_income_one_tenge_compensated():
    x = LossLedger('business'); x.add(2024, 100.0)
    assert x.compensate(2025, 1.0) == (0.0, 1.0) and x.losses[2024] == 99.0


def test_business_loss_bank_subsidiary_exactly_zero_and_sign():
    """ст. 339: убыток дочерней организации банка не переносится: ровно 0 (мутант 0.0 -> 0.001); убыток есть при отрицательном значении формулы."""
    assert business_loss(-1_000_000, bank_subsidiary=True) == 0.0
    assert business_loss(-1_000_000) == 1_000_000 and business_loss(1_000_000) == 0.0 and business_loss(0.0) == 0.0


def test_split_shares_tolerance_not_loose():
    """ст. 344 п. 1: доли делятся ровно (мутант допуска 1e-9 -> 0,001: сумма долей 1,0005 должна давать ошибку)."""
    with pytest.raises(ValueError):
        split_on_reorganization({2024: 100.0}, [0.5, 0.5005])
    assert split_on_reorganization({2024: 100.0}, [0.4, 0.6]) == [{2024: 40.0}, {2024: 60.0}]


def test_social_sphere_defaults_and_boundaries():
    """ст. 15 п. 4: по умолчанию подакцизного дохода нет (мутант 0.0 -> 0.001); доход 0,5 тг подакцизного уже исключает (мутант > 0 -> > 1);
    90% ровно: соцсфера."""
    assert social_sphere_org(100.0, 90.0) is True
    assert social_sphere_org(100.0, 90.0, excise_income=0.5) is False
    assert social_sphere_org(1.0, 1.0) is True            # общий доход 1 тг (мутант total <= 1)
    assert social_sphere_org(0.0, 0.0) is False
    assert social_sphere_org(100.0, 89.99) is False


def test_astana_hub_defaults_and_small_income():
    """ст. 17 п. 1: linked_other_income по умолчанию 0 (мутант 0.0 -> 0.001); доход 0,5 тг не отсекается (мутанты total <= 1)."""
    assert astana_hub_participant(True, 100.0, 90.0) is True
    assert astana_hub_participant(True, 100.0, 89.9995) is False
    assert astana_hub_participant(True, 0.5, 0.5) is True
    assert astana_hub_participant(True, 0.0, 0.0) is False
    assert astana_hub_participant(True, 100.0, 90.0, year=2029) is False


def test_kpn_core_rates_and_small_amounts():
    """НК ст. 357 п. 2 пп. 4) абзац 2: игорный бизнес 25% (мутант 0.25 -> 0.276); пп. 4) абзац 1 банк 25%; пп. 5) 20%."""
    from nk.kpn.core import rate, kpn_year, LossBook, kpn_at_source
    assert rate('casino') == 0.25 and rate('bank') == 0.25 and rate('other') == 0.20
    assert rate('social') == 0.05 and rate('social', 2027) == 0.10
    # убыток в 0,5 тг (ст. 339 п. 1) записывается; прибыль 0,5 тг не считается убытком
    b = LossBook(); r = kpn_year(0.0, 0.5, 0.0, b)
    assert b.losses == {2026: 0.5} and (r.taxable_before_losses, r.loss_used, r.taxable, r.kpn) == (-0.5, 0.0, 0.0, 0.0)
    b2 = LossBook(); r2 = kpn_year(0.5, 0.0, 0.0, b2)
    assert b2.losses == {} and r2.taxable == 0.5 and r2.kpn == pytest.approx(0.1)
    # доход 0,5 тг компенсируется убытком прошлого года полностью
    b3 = LossBook(); b3.add(2025, 10.0)
    assert b3.apply(2026, 0.5) == (0.0, 0.5)
    # КПН у источника: отрицательный доход даёт ровно 0
    assert kpn_at_source(-5.0) == 0.0 and kpn_at_source(100.0) == pytest.approx(15.0)


def test_sn_ip_default_without_employees():
    """НК ст. 557 п. 3: ИП без работников платит за себя 2 МРП (8 650 тг); работников по умолчанию нет (мутант 0 -> 1)."""
    from nk.social.sn import sn_ip
    assert sn_ip() == 2 * 4325 and sn_ip(3) == (2 + 3) * 4325
    assert sn_ip(0, False) == 0.0 and sn_ip(2, True, suspended=True) == 2 * 4325


def test_social_rules_constants_and_boundaries():
    """11.32: nk/social/rules.py, выжившие 9, 10, 13, 20, 77, 104, 109, 110, 116, 119, 137, 179, 194, 198, 220: константы норм и нули."""
    from datetime import date
    from nk.ipn.params import Params
    from nk.social import rules as R
    p = Params()
    assert R.SO_RATE == 0.05 and R.SO_RATE_UNIFIED == 0.045 and R.OPPV_RATE == 0.05          # ст. 244 п. 1, 3; ст. 250 п. 1
    assert R.OPVR_RATE_BY_YEAR == {2024: 0.015, 2025: 0.025, 2026: 0.035, 2027: 0.045, 2028: 0.05}   # ст. 251 п. 1
    assert [R.pension_age('f', y) for y in (2022, 2023, 2027, 2028, 2029, 2030, 2031, 2040)] == [61.0, 61.0, 61.0, 61.5, 62.0, 62.5, 63.0, 63.0]
    assert R.pension_age('m', 2026) == 63.0
    assert R.EMPLOYER_EXEMPT_ART26 == {1, 5, 7, 11, 12, 13}                                 # ОСМС ст. 27 п. 3 пп. 1)
    assert R.opvr_exempt(40, 'm', date(1974, 12, 31)) and not R.opvr_exempt(40, 'm', date(1975, 1, 1))     # ст. 248 п. 6 пп. 6)
    assert R.oppv_exempt(63, 'm') and not R.oppv_exempt(62.9, 'm')
    # самозанятый: 1% с дохода не выше 300 МРП (1 297 500), СО до 7 МЗП
    # было: доход выше порога считался молча; по НК ст. 718 п. 2 пп. 3) лицо не самозанятый (ValueError), пределы проверяются в режиме 'cap'
    with pytest.raises(ValueError):
        R.self_employed_contrib(2_000_000, p=p)
    e = R.self_employed_contrib(2_000_000, p=p, above_threshold='cap')
    assert e['opv'] == e['opvr'] == pytest.approx(0.01 * 300 * 4325) and e['so'] == pytest.approx(0.01 * 7 * 85000) and e['osms'] == pytest.approx(0.01 * 20 * 85000)   # К-1.18: ОСМС ст. 28 п. 5-2, не более 20 МЗП (было 20 000)
    e2 = R.self_employed_contrib(100_000, p=p)
    assert e2['opv'] == e2['opvr'] == e2['so'] == pytest.approx(1000.0)
    assert R.self_employed_contrib(600_000, threshold_mrp=100, p=p, above_threshold='cap')['opv'] == pytest.approx(0.01 * 100 * 4325)
    # ГПХ: база не меньше нуля, предел 7 МЗП, ровно 0
    assert R.so_gph(10_000, 20_000) == 0.0 and R.so_gph(1_000_000, 0.0) == pytest.approx(0.05 * 7 * 85000)
    assert R.so_gph(100_000, 10_000, 5_000) == pytest.approx(0.05 * 85_000)
    # помощник, дипломат: отрицательные суммы дают ровно 0
    assert R.so_helper(-5.0) == 0.0 and R.osms_helper(-5.0) == 0.0 and R.diplomat_income_base(-5.0) == 0.0
    assert R.so_helper(1000.0) == pytest.approx(50.0) and R.osms_helper(1000.0) == pytest.approx(20.0)


def test_reading_b_children5_only_for_mothers_of_five_art207_p3():
    """В3-93 п. 4, Соцкодекс ст. 207 п. 3, развилка Р-28 вариант B: предел 53 года только для женщины, родившей 5 и более детей.
    Женщина 55 лет без этого признака в 2026 году (возраст 61) подлежит страхованию при любом чтении; с признаком не подлежит только при B."""
    from nk.social.rules import so_subject as f
    kw = dict(category='worker', year=2026)
    assert f(age=55, sex='f', children5=False, reading='B', **kw) is True
    assert f(age=55, sex='f', children5=True, reading='B', **kw) is False
    assert f(age=55, sex='f', children5=True, reading='A', **kw) is True
    assert f(age=52, sex='f', children5=True, reading='B', **kw) is True
    assert f(age=55, sex='m', children5=True, reading='B', **kw) is True
