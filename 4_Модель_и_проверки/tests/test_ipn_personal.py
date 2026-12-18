import pytest
from nk.ipn.personal import Person, ipn_due, taxable_self, total_income
from nk.ipn.worker import ipn_scale
A = pytest.approx


def test_small_rent_gross():
    # 12 x 200 000 = 2 400 000, ниже 8500 МРП (36 762 500): вычеты не применяются, 10% = 240 000
    assert ipn_due(Person(rent_gross=2400000, rent_expenses=600000)) == A(240000)


def test_small_rent_net():
    # 2 400 000 - 600 000 = 1 800 000 -> 180 000
    assert ipn_due(Person(rent_gross=2400000, rent_expenses=600000), rent_net=True) == A(180000)


def test_over_threshold_with_deductions():
    # доход 40 000 000, соцплатежи 2 000 000, 12 мес. базового вычета 1 557 000 -> 36 443 000 < 36 762 500: 10% = 3 644 300
    x = Person(self_income=40000000, social_payments=2000000, base_months=12)
    assert taxable_self(x) == A(36443000)
    assert ipn_due(x) == A(3644300)


def test_agent_credit():
    # агент удержал 1 000 000, начислено у агента 20 000 000, самостоятельно 20 000 000 (всего 40 000 000, ниже вычетов выше)
    x = Person(self_income=20000000, agent_income=20000000, social_payments=2000000, base_months=12, agent_tax_withheld=1000000)
    assert ipn_due(x) == A(3644300 - 1000000)


def test_reductions():
    # было 6 000 000 (уменьшение и ниже порога); по норме в варианте Б Р-6 (docs/razvilki.md, ст. 411 п. 1 последний абзац) уменьшения
    # ст. 400 п. 1 и вычеты применяются только выше 8500 МРП: 10 000 000 ниже порога, уменьшения нет; вариант А уменьшает всегда
    assert taxable_self(Person(self_income=10000000, reductions_400=4000000)) == A(10000000)
    assert taxable_self(Person(self_income=10000000, reductions_400=4000000), abz='A') == A(6000000)


def test_foreign_credit_can_go_negative():
    assert ipn_due(Person(self_income=1000000, foreign_tax_credit=150000)) == A(100000 - 150000)


def test_total():
    assert total_income(Person(self_income=1, agent_income=2, property_gain=3, rent_gross=4)) == 10


def test_r6_variants_rent_example():
    """Пример аудита (Н-2): аренда 2 400 000, базовый вычет за 12 месяцев не применялся у агента."""
    x = Person(rent_gross=2400000, base_months=12)
    assert ipn_scale(taxable_self(x, abz='B')) == 240000.0
    assert ipn_scale(taxable_self(x, abz='A')) == pytest.approx((2400000 - 360 * 4325) * 0.10)
    assert ipn_scale(taxable_self(x, abz='A')) == pytest.approx(84300.0)


def test_r6_variant_a_agent_income_added_only_above_threshold():
    x = Person(self_income=1000000, agent_income=5000000, base_months=0)
    assert taxable_self(x, abz='A') == 1000000          # вместе меньше 8500 МРП: доходы агента не добавляются
    y = Person(self_income=1000000, agent_income=40000000, base_months=0)
    assert taxable_self(y, abz='A') == 41000000
