"""В3-34 п. 3 (исполнитель 7): закрытие выживших мутантов первого прохода: границы «ровно на пороге» и знаки в базе ИПН, период ст. 358, реклама ст. 724 п. 6 пп. 2)."""
from datetime import date
import pytest
from nk.ipn.personal import Person, taxable_self
from nk.ipn.params import Params
from nk.kpn.rates import tax_period
from nk.regimes.rules import simplified_income

P = Params()
T = P.scale_threshold      # 8500 x 4325 = 36 762 500


def test_taxable_self_threshold_is_strict_variant_B():
    """НК ст. 411 п. 1: вычеты и уменьшения только при превышении 8500 МРП; ровно на пороге их нет (Gt, не GtE)."""
    x = Person(self_income=T, reductions_400=1_000_000, social_payments=500_000)
    # было T - 1 000 000 (уменьшения ст. 400 вычитались и на пороге); по норме варианта Б Р-6 (docs/razvilki.md, ст. 411 п. 1 последний абзац)
    # уменьшения, как и вычеты, только при превышении 8500 МРП: на пороге ни социальные платежи, ни уменьшения не вычитаются
    assert taxable_self(x, P, abz='B') == T
    y = Person(self_income=T + 1, reductions_400=1_000_000, social_payments=500_000)
    assert taxable_self(y, P, abz='B') == T + 1 - 1_000_000 - 500_000 - 0   # выше порога вычитаются социальные платежи


def test_taxable_self_signs_variant_A():
    x = Person(self_income=10_000_000, agent_income=2_000_000, reductions_400=1_000_000, social_payments=700_000)
    assert taxable_self(x, P, abz='A') == 10_000_000 - 1_000_000 - 700_000           # доход агента ниже порога не добавляется
    z = Person(self_income=T, agent_income=2_000_000)
    assert taxable_self(z, P, abz='A') == T + 2_000_000                                # выше порога доход агента включается
    w = Person(self_income=T - 2_000_000, agent_income=2_000_000)
    assert taxable_self(w, P, abz='A') == T - 2_000_000                                # ровно на пороге не добавляется


def test_tax_period_boundaries_art358():
    a, b, _ = tax_period(created=date(2026, 1, 1), liquidated=date(2026, 12, 31))
    assert (a, b) == (date(2026, 1, 1), date(2026, 12, 31))
    a, b, _ = tax_period(created=date(2026, 1, 2), liquidated=date(2026, 12, 30))
    assert (a, b) == (date(2026, 1, 2), date(2026, 12, 30))
    a, b, _ = tax_period(created=date(2025, 6, 1))
    assert a == date(2026, 1, 1)


def test_ad_goods_threshold_5_mrp_exact():
    unit = 5 * P.mrp
    assert simplified_income(ad_goods_items=((unit, 10),)) == 0.0                      # ровно 5 МРП за единицу: не доход
    assert simplified_income(ad_goods_items=((unit + 1, 10),)) == (unit + 1) * 10     # выше: доход


def test_employer_osms_exempt_subpoints_art27_p3():
    """Закон об ОСМС ст. 27 п. 3 пп. 1): работодатель освобождён за лиц ст. 26 п. 1 пп. 1), 5), 7), 11), 12), 13) и только за них."""
    from nk.social.rules import osms_exempt
    # было: подпункты 1-19 все допустимы, работник освобождён при любом; по норме пп. 2), 14) исключены, 16)-19) нет (ValueError),
    # а пп. 3), 4), 6), 10), 15) только для неработающих (ст. 26 п. 1 последняя часть): работник с доходом не освобождён
    for k in range(1, 20):
        if k in (2, 14) or k > 15:
            with pytest.raises(ValueError):
                osms_exempt('state_paid_category', 'employer', k)
            continue
        assert osms_exempt('state_paid_category', 'employer', k) == (k in (1, 5, 7, 11, 12, 13)), k
        assert osms_exempt('state_paid_category', 'employee', k) is (k not in (3, 4, 6, 10, 15)), k


def test_loss_book_zero_and_negative_not_stored_and_ten_year_edge():
    from nk.kpn.core import LossBook
    b = LossBook()
    b.add(2020, 0.0)
    b.add(2020, -5.0)
    assert b.losses == {}
    b.add(2016, 100.0)
    b.add(2015, 100.0)
    taxable, used = b.apply(2026, 150.0)          # ст. 340 п. 1: 10 лет: убыток 2015 (11 лет) не переносится, 2016 (ровно 10) переносится
    assert (taxable, used) == (50.0, 100.0)
    assert b.apply(2015, 10.0) == (10.0, 0.0)     # убыток текущего года не применяется к себе


def test_rent_net_subtracts_expenses():
    """НК ст. 411 п. 1 (развилка Р-4): при rent_net расходы вычитаются из арендного дохода, иначе нет."""
    x = Person(rent_gross=1_000_000, rent_expenses=400_000)
    for abz in ('A', 'B'):
        assert taxable_self(x, P, rent_net=True, abz=abz) == 600_000
        assert taxable_self(x, P, rent_net=False, abz=abz) == 1_000_000


def test_agri_with_subsidies_sums_parts():
    """НК ст. 357 п. 3: субсидии входят в доход вида деятельности: (9 000 000 + 1 000 000) x 3% = 300 000; кооператив: x 6%."""
    from nk.kpn.rates import agri_with_subsidies
    assert round(agri_with_subsidies(9_000_000, 1_000_000, 'agri')) == 300_000
    assert round(agri_with_subsidies(9_000_000, 1_000_000, 'agri_coop')) == 600_000
    assert round(agri_with_subsidies(9_000_000, 1_000_000, 'agri_coop', coop_has_land=False)) == 2_000_000   # ст. 16 п. 2: без земли общая ставка 20%


def test_simplified_income_every_item_added_not_subtracted():
    """НК ст. 724 п. 2 пп. 1)-9): каждый вид дохода входит со знаком плюс (мутанты Add -> Sub)."""
    for k in ('sales', 'debt_writeoff', 'claim_assignment', 'penalties', 'budget_funds', 'inventory_surplus',
              'free_property_business', 'rent_reimbursed', 'rent_offset'):
        assert simplified_income(**{k: 1000.0}) == 1000.0, k
    assert simplified_income(sales=1, debt_writeoff=2, claim_assignment=4, penalties=8, budget_funds=16, inventory_surplus=32,
                             free_property_business=64, rent_reimbursed=128, rent_offset=256) == 511.0
