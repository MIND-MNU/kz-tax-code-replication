"""Пункт 11.32: тесты, добавленные против выживших мутантов (data/results/v3_mutants.csv)."""
from datetime import date
import pytest
from nk.social import sn
from nk.ipn.params import Params

P = Params()


def test_sn_payment_deadline_25th_next_month():
    # НК ст. 560 п. 1: 25 число следующего месяца, декабрь переходит на январь. Было без переноса; по норме перенос с нерабочего дня (ст. 64 п. 2 ч. 2, задание I7):
    # 25.04.2026 суббота -> 27.04.2026; арифметика месяца проверяется вариантом reading_64='A' (без переноса)
    assert sn.payment_deadline(date(2026, 3, 31)) == date(2026, 4, 27)
    assert sn.payment_deadline(date(2026, 3, 31), reading_64='A') == date(2026, 4, 25)
    assert sn.payment_deadline(date(2026, 12, 31)) == date(2027, 1, 25)
    assert sn.payment_deadline(date(2026, 11, 30)) == date(2026, 12, 25)


def test_sn_return_deadline_15th_second_month():
    # НК ст. 562 п. 1: 15 число второго месяца после квартала. Было без переноса; по норме перенос с нерабочего дня (ст. 64 п. 2 ч. 2, п. 4; задание I7):
    # арифметика месяца проверяется вариантом reading_64='A', перенос: 15.11.2026 вс -> 16.11.2026, 15.08.2026 сб -> 17.08.2026
    assert sn.return_deadline(date(2026, 3, 31), reading_64='A') == date(2026, 5, 15)
    assert sn.return_deadline(date(2026, 9, 30), reading_64='A') == date(2026, 11, 15)
    assert sn.return_deadline(date(2026, 12, 31), reading_64='A') == date(2027, 2, 15)
    assert sn.return_deadline(date(2026, 6, 30), reading_64='A') == date(2026, 8, 15)
    assert sn.return_deadline(date(2026, 9, 30)) == date(2026, 11, 16) and sn.return_deadline(date(2026, 6, 30)) == date(2026, 8, 17)


def test_sn_min_object_14_mrp_boundary():
    # НК ст. 556 п. 3: объект ровно 14 МРП считается от 14 МРП, на тенге выше от самого объекта (вариант Б развилки Р-19, min_object='B', по умолчанию; ст. 557 п. 3 это СН ИП 2 МРП за себя)
    from nk.social.contrib import social_tax
    from nk.ipn.worker import opv, vosms
    lo = social_tax(1.0)
    assert abs(lo - 0.06 * 14 * P.mrp) < 1e-6
    # доход с базой чуть выше 14 МРП: налог = 6% базы, не меньше минимума
    g = 14 * P.mrp / 0.88 + 100
    assert social_tax(g) >= lo - 1e-6


# --- В3-34: выжившие мутанты nk/ipn/personal.py и nk/social/sn.py ---
def test_personal_threshold_8500_mrp_exactly():
    """НК ст. 411 п. 1 абз. 6: вычеты применяются при доходе строго выше 8500 МРП = 36 762 500 тг: ровно на пороге не применяются."""
    from nk.ipn.personal import Person, taxable_self
    thr = 8500 * P.mrp
    assert thr == 36_762_500
    assert taxable_self(Person(self_income=thr, social_payments=1_000_000)) == thr
    assert taxable_self(Person(self_income=thr + 1, social_payments=1_000_000)) == thr + 1 - 1_000_000


def test_personal_abz_A_components():
    """Р-6 вариант A: уменьшения и вычеты применяются всегда; доходы агента добавляются только выше 8500 МРП."""
    from nk.ipn.personal import Person, taxable_self
    assert taxable_self(Person(self_income=10e6, agent_income=5e6, reductions_400=1e6, social_payments=2e6), abz='A') == 7e6
    assert taxable_self(Person(self_income=30e6, agent_income=10e6, reductions_400=1e6, social_payments=2e6), abz='A') == 37e6
    # не применённый у агента базовый вычет: 2 месяца по 30 МРП (ст. 409 п. 2) уменьшают базу
    x = Person(self_income=40e6, social_payments=1e6, base_months=2)
    assert taxable_self(x) == 40e6 - 1e6 - 2 * 30 * P.mrp


def test_sn_return_deadline_non_quarter_month():
    """НК ст. 562 п. 1: второй месяц после отчётного: из октября декабрь (месяц 12 не переходит на следующий год), из ноября январь."""
    assert sn.return_deadline(date(2026, 10, 31)) == date(2026, 12, 15)
    assert sn.return_deadline(date(2026, 11, 30)) == date(2027, 1, 15)


def test_personal_rent_net_and_excess_edges():
    """НК ст. 411 п. 1, ст. 409 п. 2: доход от аренды (расходы только при rent_net), неотрицательные суммы."""
    from nk.ipn.personal import Person, taxable_self
    assert taxable_self(Person(rent_gross=1000.0), rent_net=True) == 1000.0
    assert taxable_self(Person(rent_gross=1000.0, rent_expenses=300.0), rent_net=True) == 700.0
    assert taxable_self(Person(rent_gross=1000.0, rent_expenses=300.0), rent_net=False) == 1000.0
    assert taxable_self(Person(rent_gross=100.0, rent_expenses=300.0), rent_net=True) == 0.0
    over = 40_000_000.0
    assert taxable_self(Person(self_income=over, base_excess=-5.0)) == over


def test_sn_object_employer_boundaries():
    """НК ст. 556 п. 2, 3: объект = доход - ОПВ - ВОСМС - ст. 429 - ст. 681 пп. 12); от 1 тг до 14 МРП считается от 14 МРП (60 550 тг), кроме месяца найма и увольнения."""
    from nk.social.sn import object_employer
    m14 = 14 * P.mrp
    assert m14 == 60_550
    assert object_employer(100e6, 10e6, 2e6, exempt_429=3e6, exempt_681_12=1e6) == 84e6
    assert object_employer(0.0, 0.0, 0.0) == 0.0
    assert object_employer(1.0, 0.0, 0.0) == m14
    assert object_employer(m14, 0.0, 0.0) == m14
    assert object_employer(m14 + 1, 0.0, 0.0) == m14 + 1
    assert object_employer(100_000.0, 0.0, 0.0, hire_or_dismiss_month=True) == 100_000.0
    assert object_employer(50_000.0, 0.0, 0.0, hire_or_dismiss_month=True) == 50_000.0
    # развилка Р-19: 'B' сравнивает с 14 МРП объект после вычетов, 'A' доход до исключений
    assert object_employer(70_000.0, 0.0, 0.0, exempt_429=20_000.0) == m14
    assert object_employer(70_000.0, 0.0, 0.0, exempt_429=20_000.0, min_object='A') == 50_000.0


# --- В3-34: выжившие мутанты nk/kpn (перенос убытков ст. 339, соцсфера ст. 15, кооператив ст. 16) ---
def test_loss_carry_ten_years_boundary_kpn_core():
    """НК ст. 339 п. 1: убыток переносится на десять периодов: убыток 2015 года в 2025 (разница 10) доступен, 2014 (11) нет, в год убытка нет."""
    from nk.kpn.core import LossBook
    b = LossBook({2015: 100.0, 2014: 50.0})
    assert b.apply(2025, 1000.0) == (900.0, 100.0)            # 2014 истёк, 2015 разница ровно 10
    assert b.losses[2014] == 50.0
    assert LossBook({2025: 70.0}).apply(2025, 100.0) == (100.0, 0.0)   # в период убытка не применяется
    assert LossBook({2024: 70.0}).apply(2025, 100.0) == (30.0, 70.0)
    assert LossBook({2024: 70.0}).apply(2025, 0.0) == (0.0, 0.0)
    assert LossBook({2024: 70.0}).apply(2025, -5.0) == (-5.0, 0.0)
    assert LossBook({2024: 100.0}).apply(2025, 100.0) == (0.0, 100.0)   # использован ровно весь доход
    b2 = LossBook(); b2.add(2024, 0.0); assert b2.losses == {}
    b2.add(2024, 5.0); b2.add(2024, 7.0); assert b2.losses == {2024: 12.0}


def test_loss_ledger_boundaries():
    from nk.kpn.losses import LossLedger
    L = LossLedger('business', {2015: 100.0, 2014: 50.0, 2025: 9.0})
    assert L.compensate(2025, 1000.0) == (900.0, 100.0)
    assert L.expired(2025) == 50.0 and L.expired(2024) == 0.0
    assert LossLedger('business', {2024: 100.0}).compensate(2025, 100.0) == (0.0, 100.0)
    assert LossLedger('business', {2024: 100.0}).compensate(2025, 0.0) == (0.0, 0.0)
    assert LossLedger('business', {2024: 100.0}).compensate(2025, 60.0) == (0.0, 60.0)
    x = LossLedger('business'); x.add(2024, 0.0); assert x.losses == {}
    x.add(2024, 4.0); x.add(2024, 6.0); assert x.losses == {2024: 10.0}
    y = LossLedger('business', {2020: 5.0, 2021: 5.0}); assert y.compensate(2025, 7.0) == (0.0, 7.0) and y.losses == {2020: 0.0, 2021: 3.0}


def test_kpn_year_edges():
    """НК ст. 236 п. 1, ст. 339 п. 1, ст. 345: нулевая база, убыток года, уменьшение ст. 337 до зачёта убытков."""
    from nk.kpn.core import kpn_year, LossBook
    r = kpn_year(100.0, 100.0, 0.0, LossBook())
    assert (r.taxable_before_losses, r.taxable, r.kpn) == (0.0, 0.0, 0.0)
    b = LossBook(); r = kpn_year(100.0, 130.0, 0.0, b)
    assert r.taxable_before_losses == -30.0 and b.losses == {2026: 30.0} and r.kpn == 0.0
    b = LossBook({2025: 20.0}); r = kpn_year(1000.0, 0.0, 300.0, b)
    assert (r.loss_used, r.taxable, r.kpn) == (20.0, 680.0, 136.0)
    r = kpn_year(1000.0, 0.0, 0.0, LossBook(), credits=10.0, withheld_at_source=5.0)
    assert r.kpn == 200.0 - 15.0


def test_social_sphere_and_coop_boundaries():
    """НК ст. 15 п. 1: ровно 90% совокупного дохода достаточно; ст. 16 п. 2: кооператив без земли и не пчеловодство."""
    from nk.kpn.status import social_sphere_org, agri_coop_provisions_apply
    assert social_sphere_org(100.0, 90.0) and not social_sphere_org(100.0, 89.99)
    assert social_sphere_org(100.0, 85.0, art15_p3_income=5.0) and not social_sphere_org(100.0, 90.0, excise_income=0.01)
    assert not social_sphere_org(0.0, 0.0)
    assert agri_coop_provisions_apply(True) and agri_coop_provisions_apply(False, True) and not agri_coop_provisions_apply(False, False)


def test_sn_ip_defaults_and_personal_abz_A_rent():
    """НК ст. 557 п. 3: СН ИП за себя 2 МРП, по умолчанию без работников (за работника 1 МРП); Р-6 вариант A: аренда в базе (с расходами при rent_net)."""
    from nk.social.sn import sn_ip
    from nk.ipn.personal import Person, taxable_self
    assert sn_ip() == 2 * P.mrp
    assert sn_ip(employees_with_income=3) == 5 * P.mrp
    assert sn_ip(suspended=True, employees_with_income=1) == P.mrp
    assert taxable_self(Person(rent_gross=1000.0, rent_expenses=300.0), abz='A', rent_net=True) == 700.0
    assert taxable_self(Person(rent_gross=1000.0, rent_expenses=300.0), abz='A', rent_net=False) == 1000.0
    assert taxable_self(Person(rent_gross=100.0, rent_expenses=300.0), abz='A', rent_net=True) == 0.0


def test_osms_employer_exempt_art26_subpoints():
    """ОСМС ст. 27 п. 3 пп. 1): работодатель освобождён за лиц ст. 26 п. 1 пп. 1), 5), 7), 11), 12), 13), не за остальных."""
    from nk.social.rules import osms_exempt
    for k in (1, 5, 7, 11, 12, 13):
        assert osms_exempt('state_paid_category', 'employer', k)
    for k in (3, 4, 6, 8, 9, 10, None):
        assert not osms_exempt('state_paid_category', 'employer', k)
    # было: пп. 2) и 14) принимались (False); по норме они исключены из ст. 26 п. 1 (sources/osms/st_0026.txt:37, 50): ValueError
    for k in (2, 14):
        with pytest.raises(ValueError):
            osms_exempt('state_paid_category', 'employer', k)
    assert osms_exempt('state_paid_category', 'employee', None)


def test_tax_period_art358_edges():
    """НК ст. 358 п. 1-5: созданное в первый день года или ликвидированное в последний день: границы не сдвигаются; позже: от дня создания."""
    from datetime import date
    from nk.kpn.rates import tax_period
    assert tax_period() == (date(2026, 1, 1), date(2026, 12, 31), 0)
    assert tax_period(created=date(2026, 1, 1)) [0] == date(2026, 1, 1)
    assert tax_period(created=date(2026, 1, 2))[0] == date(2026, 1, 2)
    assert tax_period(liquidated=date(2026, 12, 31))[1] == date(2026, 12, 31)
    assert tax_period(liquidated=date(2026, 12, 30))[1] == date(2026, 12, 30)
    assert tax_period(created=date(2025, 5, 5), liquidated=date(2027, 5, 5)) == (date(2026, 1, 1), date(2026, 12, 31), 0)
    assert tax_period(simplified_months=3)[2] == 3
    assert tax_period(year=2027) == (date(2027, 1, 1), date(2027, 12, 31), 0)


def test_simplified_income_ad_goods_boundary():
    """НК ст. 724 п. 2 пп. 2): рекламный товар стоимостью единицы не более 5 МРП (21 625 тг) не включается, больше включается целиком."""
    from nk.regimes.rules import simplified_income
    m5 = 5 * P.mrp
    assert simplified_income(ad_goods_items=((m5, 10),)) == 0.0
    assert simplified_income(ad_goods_items=((m5 + 1, 10),)) == (m5 + 1) * 10
    assert simplified_income(sales=100.0, adjustments=-30.0) == 70.0
    assert simplified_income(sales=100.0, joint_activity_part=40.0) == 60.0


def test_kpn_small_amounts_and_defaults():
    """НК ст. 357 п. 1 пп. 4) (казино 25%), ст. 339, ст. 344 п. 1: малые суммы не округляются до нуля, умолчания без зачётов."""
    import pytest
    from nk.kpn.core import rate, LossBook, kpn_year, kpn_at_source
    from nk.kpn.losses import LossLedger, business_loss, split_on_reorganization
    from nk.kpn.status import social_sphere_org, astana_hub_participant
    assert rate('casino') == 0.25
    assert LossBook({2024: 70.0}).apply(2025, 1.0) == (0.0, 1.0)
    r = kpn_year(100.5, 100.0, 0.0, LossBook())
    assert abs(r.kpn - 0.1) < 1e-9
    assert kpn_at_source(-5.0) == 0.0 and kpn_at_source(0.0) == 0.0
    b = LossBook(); b.add(2024, 0.5); assert b.losses == {2024: 0.5}
    L = LossLedger('business'); L.add(2024, 0.5); assert L.losses == {2024: 0.5}
    assert LossLedger('business', {2024: 70.0}).compensate(2025, 1.0) == (0.0, 1.0)
    assert business_loss(-5.0) == 5.0 and business_loss(5.0) == 0.0 and business_loss(-5.0, bank_subsidiary=True) == 0.0
    assert split_on_reorganization({2024: 10.0}, [0.5, 0.5]) == [{2024: 5.0}, {2024: 5.0}]
    with pytest.raises(ValueError):
        split_on_reorganization({2024: 10.0}, [0.5, 0.500001])
    assert social_sphere_org(1.0, 1.0) and astana_hub_participant(True, 1.0, 1.0)
    assert not astana_hub_participant(True, 0.0, 0.0) and not astana_hub_participant(False, 100.0, 100.0)
