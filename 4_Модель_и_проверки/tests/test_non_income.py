"""НК ст. 365-370: пределы суточных, 30 дней найма, 5 МРП рекламного товара, реестр исключений."""
import pytest
from nk.ipn.non_income import (NON_INCOME, advert_gift_taxable, per_diem_taxable, relocation_rent_taxable,
                               taxable_amount)

MRP = 4325


def test_per_diem_rk_within_limit():
    assert per_diem_taxable(6 * MRP * 10, 10) == 0.0


def test_per_diem_rk_excess():
    assert per_diem_taxable(7 * MRP * 10, 10) == pytest.approx(MRP * 10)


def test_per_diem_abroad_limit_8():
    assert per_diem_taxable(8 * MRP * 5, 5, abroad=True) == 0.0
    assert per_diem_taxable(8 * MRP * 5 + 1, 5, abroad=True) == pytest.approx(1)


def test_per_diem_days_over_40_taxable():
    paid = 6 * MRP * 50
    assert per_diem_taxable(paid, 50) == pytest.approx(6 * MRP * 10)
    assert per_diem_taxable(paid, 50, limit_days=False) == 0.0


def test_relocation_30_days():
    assert relocation_rent_taxable(300000, 30, 10000) == 0.0
    assert relocation_rent_taxable(400000, 40, 10000) == pytest.approx(100000)


def test_advert_gift_threshold_5_mrp():
    assert advert_gift_taxable(5 * MRP, 3) == 0.0
    assert advert_gift_taxable(5 * MRP + 1, 3) == pytest.approx((5 * MRP + 1) * 3)


@pytest.mark.parametrize('kind', sorted(NON_INCOME))
def test_registry_excludes(kind):
    assert NON_INCOME[kind].startswith('НК ст. 36') or NON_INCOME[kind].startswith('НК ст. 370')
    assert taxable_amount(kind, 123456.0) == 0.0


def test_other_kind_is_income():
    assert taxable_amount('премия', 1000.0) == 1000.0


from nk.ipn.income_kinds import INCOME_KINDS, labor_immigrant_income, taxed_by_agent


def test_labor_immigrant_minimum_applies():
    assert labor_immigrant_income(100000, 3) == 40 * MRP * 3


def test_labor_immigrant_excess():
    assert labor_immigrant_income(300000 * 2, 2) == 600000


def test_income_kinds_17_and_agent_split():
    assert len(INCOME_KINDS) == 17
    assert [k for k in INCOME_KINDS if not taxed_by_agent(k)] == [2, 12, 13, 14, 17]


from nk.ipn.income_kinds import (currency_gain_tenge, included_income, is_tax_agent, worker_noncash_income)


@pytest.mark.parametrize('p,exp', [('ip', True), ('private_practice', True), ('legal_resident', True),
                                   ('nonresident_permanent_establishment', True), ('internet_platform_operator', True),
                                   ('lottery_operator', True), ('individual', False), ('ip_outside_business', False),
                                   ('diplomatic', False), ('international_org', False)])
def test_tax_agent(p, exp):
    assert is_tax_agent(p) is exp


def test_noncash_income():
    assert worker_noncash_income(property_received=100) == pytest.approx(116)
    assert worker_noncash_income(property_received=100, receivable_created=True) == 0
    assert worker_noncash_income(goods_sold_price=60, goods_book_value=100) == 40
    assert worker_noncash_income(goods_sold_price=160, goods_book_value=100) == 0
    assert worker_noncash_income(services_price=10, services_cost=30, debt_forgiven=5) == 25


def test_included_income_and_currency():
    assert included_income(7, 100, bond_discount=30) == 70
    assert included_income(5, 100) == 100
    with pytest.raises(ValueError):
        included_income(6, 1)
    assert currency_gain_tenge(1500, 1000, 480) == 500 * 480
    assert currency_gain_tenge(900, 1000, 480) == 0


def test_noncash_vat_only_for_vat_payer():
    """НК ст. 372 п. 4: НДС «соответствующая сумма»: работодатель на упрощёнке (не плательщик НДС) не добавляет 16%."""
    assert worker_noncash_income(property_received=100, vat_applies=False) == pytest.approx(100)
    assert worker_noncash_income(works_received=50, vat_applies=True) == pytest.approx(58)


def test_shift_work_meals_limit_366_8():
    from nk.ipn.non_income import shift_work_meals_taxable
    assert shift_work_meals_taxable(6 * 4325 * 30, 30) == 0
    assert shift_work_meals_taxable(7 * 4325 * 30, 30) == 4325 * 30       # превышение 1 МРП за день облагается
    assert shift_work_meals_taxable(6 * 4325 * 60, 60) == 0                # предела в 40 дней нет


def test_a82_excise_in_worker_income():
    assert worker_noncash_income(property_received=100_000, excise=20_000) == pytest.approx(136_000)


def test_per_diem_40_days_fork_g2_16():
    assert per_diem_taxable(6 * MRP * 50, 50) == pytest.approx(6 * MRP * 10)         # A: первые 40 дней освобождены
    assert per_diem_taxable(6 * MRP * 50, 50, reading='B') == 6 * MRP * 50           # B: свыше 40 дней освобождения нет


def test_training_no_trip():
    from nk.ipn.non_income import training_no_trip_taxable
    mrp = 4325
    # деньги до 6 МРП за день: не доход; превышение входит в доход (НК ст. 366 пп. 17))
    assert training_no_trip_taxable(6 * mrp * 10, 10) == 0.0
    assert training_no_trip_taxable(7 * mrp * 10, 10) == mrp * 10
    assert training_no_trip_taxable(8 * mrp * 10, 10, abroad=True) == 0.0
    # проживание: норма акта неизвестна: было 0.0 (предел не применялся), по норме проживание освобождается только «в пределах норм,
    # установленных уполномоченным органом» (ст. 366 пп. 17) абз. 3), без нормы результат не определён: ValueError; задана: превышение в доход
    with pytest.raises(ValueError):
        training_no_trip_taxable(0, 10, lodging_paid=500000)
    assert training_no_trip_taxable(0, 10, lodging_paid=500000, lodging_norm_per_day=40000) == 100000


def test_training_no_trip_not_related_a131():
    from nk.ipn.non_income import training_no_trip_taxable
    mrp = 4325
    # НК ст. 366 пп. 17) вводная часть: специальность не связана с деятельностью работодателя, вся сумма доход
    assert training_no_trip_taxable(7 * mrp * 10, 10, related_to_activity=False) == 302_750
    assert training_no_trip_taxable(7 * mrp * 10, 10, related_to_activity=False, tuition_paid=400_000) == 702_750
