from datetime import date
import pytest
from nk.ipn.self_declared import (cfc_foreign_credit, cfc_kz_credit_414, cfc_kz_withholding_credit, cfc_kz_withholding_credit_pp1, foreign_tax_credit, ipn_payable,
                                  labor_immigrant_excess, labor_immigrant_tax, recognition_date,
                                  social_payment_deduction_year, tax_period, to_tenge)

MRP = 4325


def test_recognition_dates():
    assert recognition_date('ip', accrual=date(2026, 3, 1), paid=date(2026, 9, 1)) == date(2026, 3, 1)
    assert recognition_date('rent', due=date(2026, 3, 1), paid=date(2026, 5, 1)) == date(2026, 5, 1)
    assert recognition_date('rent', due=date(2026, 6, 1), paid=date(2026, 5, 1)) == date(2026, 6, 1)
    assert recognition_date('rent', due=date(2026, 6, 1)) is None


def test_currency_and_social_year():
    assert to_tenge(100, 480) == 48000
    assert social_payment_deduction_year(date(2026, 12, 20), date(2027, 1, 10)) == 2027


def test_immigrant_excess_and_tax():
    inc = [100 * MRP] * 2          # 2 месяца по 100 МРП
    ex = labor_immigrant_excess(inc)
    assert ex == (200 - 80 - 28) * MRP
    assert labor_immigrant_tax(inc) == 8 * MRP + 0.10 * ex
    assert labor_immigrant_excess([10 * MRP]) == 0


def test_foreign_credit_limits():
    assert foreign_tax_credit(500, 300) == 300
    assert foreign_tax_credit(200, 300) == 200
    assert foreign_tax_credit(200, 300, has_document=False) == 0


def test_cfc_credits():
    assert cfc_foreign_credit(1000, 0.5, 5) == 25
    assert cfc_foreign_credit(1000, 0.5, 10) == 0
    assert cfc_kz_withholding_credit(1000, 5, 2) == 30
    assert cfc_kz_withholding_credit(1000, 2, 5) == 0


def test_payable():
    assert ipn_payable(1000, 100, 50, 200) == 650
    assert ipn_payable(100, 100, 50) == 0


def test_tax_period():
    assert tax_period(date(2026, 1, 1)) == (date(2026, 1, 1), date(2026, 12, 31))
    assert tax_period(date(2026, 1, 1), registered=date(2026, 4, 10)) == (date(2026, 4, 10), date(2026, 12, 31))
    assert tax_period(date(2026, 1, 1), registered=date(2026, 4, 10), deregistered=date(2026, 8, 1)) == (date(2026, 4, 10), date(2026, 8, 1))


from nk.ipn.self_declared import declaration_deadlines, must_file_declaration


def test_must_file():
    assert not must_file_declaration()
    assert must_file_declaration(self_income_non_business=1)
    assert must_file_declaration(foreign_account_amount=1000 * MRP + 1)
    assert not must_file_declaration(foreign_account_amount=1000 * MRP)
    assert must_file_declaration(foreign_or_registered_property=True)
    assert not must_file_declaration(foreign_or_registered_property=True, asset_declaration_filer=True)   # ст. 417 п. 1 посл. абз.
    assert not must_file_declaration(acquisitions_total=20000 * MRP + 1, asset_declaration_filer=True)
    assert must_file_declaration(acquisitions_total=20000 * MRP + 1)
    assert not must_file_declaration(acquisitions_total=20000 * MRP)
    assert must_file_declaration(worker_scale_income=8500 * MRP + 1)
    assert not must_file_declaration(worker_scale_income=9000 * MRP, worker_income_only_source_at_agent=True)
    assert must_file_declaration(dividends=230000 * MRP + 1)
    assert not must_file_declaration(dividends=230000 * MRP)


def test_deadlines():
    assert declaration_deadlines(2026, reading_64='A') == {'declaration': date(2027, 9, 15), 'payment': date(2027, 9, 25)}  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert declaration_deadlines(2026) == {'declaration': date(2027, 9, 15), 'payment': date(2027, 9, 27)}   # 25.09.2027 суббота
    assert declaration_deadlines(2026, 'ip', reading_64='A') == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 10)}  # было без переноса; с I10 перенос по умолчанию (Р3.9-К22), арифметика: вариант 'A'
    assert declaration_deadlines(2026, 'ip')['payment'] == date(2027, 4, 12)   # 10.04.2027 суббота


from nk.ipn.self_declared import self_declared_sale_applies


def test_self_declared_sale():
    assert self_declared_sale_applies(False, False, False)
    assert not self_declared_sale_applies(True, False, False)
    assert not self_declared_sale_applies(False, True, False)
    assert not self_declared_sale_applies(False, False, True)


def test_recognition_date_transitional_405_p2_ch2():
    """НК ст. 405 п. 2 ч. 2: аренда за декабрь 2025, оплачена 20.01.2026, признана до 2026: повторно не признаётся."""
    assert recognition_date('rent', due=date(2025, 12, 31), paid=date(2026, 1, 20),
                            recognized_before_2026=True) is None
    assert recognition_date('rent', due=date(2025, 12, 31), paid=date(2026, 1, 20)) == date(2026, 1, 20)
    assert recognition_date('rent', due=date(2026, 1, 5), paid=date(2026, 1, 20),
                            recognized_before_2026=True) == date(2026, 1, 20)


def test_base_excess_amount_ст411():
    """НК ст. 411 п. 1 абз. 8: превышение вычета у агента суммой: 30 МРП - 50 000 = 79 750 (МРП 4325)."""
    from nk.ipn.personal import Person, taxable_self
    from nk.ipn.params import Params
    p = Params()
    big = p.scale_threshold + 1000000
    a = Person(self_income=big)
    b = Person(self_income=big, base_excess=79750.0)
    assert taxable_self(a, p) - taxable_self(b, p) == 79750.0


def test_ipn_foreign_credit_346_413_414():
    """Доход за рубежом 1 000 000, ИПН в РК 100 000, удержано 150 000, по договору 50 000: зачёт 50 000."""
    from nk.ipn.self_declared import cfc_max_effective_rate_credit, cfc_direct_indirect_credit
    assert foreign_tax_credit(150000, 100000, due_abroad_by_treaty=50000) == 50000
    assert foreign_tax_credit(150000, 100000) == 100000
    assert foreign_tax_credit(150000, 100000, exempt_income=True) == 0
    assert foreign_tax_credit(150000, 100000, reduced_by_255=True) == 0
    assert cfc_max_effective_rate_credit(1000, 1, [3, 7, 5]) == 70
    assert cfc_direct_indirect_credit(30, 20) == 50
    assert cfc_kz_withholding_credit(1000, 5, 2, dividends=True) == 0
    assert cfc_kz_withholding_credit(1000, 12, 2) == 0
    assert cfc_kz_withholding_credit(1000, 5, 2, applies_413_p2=False) == 0


def test_must_file_diplomatic_417_p3():
    assert not must_file_declaration(dividends=230000 * MRP + 1, diplomatic_exempt=True)
    assert must_file_declaration(dividends=230000 * MRP + 1)


def test_cfc_effective_rate_razvilka_r22():
    r = [5, 5, 12]
    assert cfc_foreign_credit(100_000_000, 1, 0, rates_3_periods=r) == 0
    assert round(cfc_foreign_credit(100_000_000, 1, 0, rates_3_periods=r, reading='B')) == 7_333_333


def test_a129_cfc_414_pp1():
    assert cfc_kz_withholding_credit_pp1(300000, 15, dividends=True) == 0
    assert cfc_kz_withholding_credit_pp1(300000, 15) == 0
    assert cfc_kz_withholding_credit_pp1(50000, 5) == 50000
    assert cfc_kz_withholding_credit_pp1(50000, 5, dividends=True) == 0
    assert cfc_kz_withholding_credit_pp1(50000, 5, applies_413_p2=True) == 0
    assert cfc_kz_withholding_credit_pp1(50000, 5, documents=False) == 0
    assert cfc_kz_credit_414(50000, 1000, 5, 2) == 50000


def test_cfc_414_rate_exactly_10_percent_no_credit():
    # ст. 414 п. 1: «ставка менее 10 процентов»: ровно 10% зачёта не даёт
    assert cfc_kz_withholding_credit(1000, 10, 2) == 0
    assert cfc_kz_withholding_credit(1000, 9.99, 2) > 0
    assert cfc_kz_withholding_credit_pp1(50000, 10) == 0
    assert cfc_kz_withholding_credit_pp1(50000, 9.99) == 50000


def test_k1_9_cfc_kz_withholding_credit_documents_414_p2():
    """К-1.9. НК ст. 414 п. 2 (sources/nk/st_0414.txt, строка 11): «Положения подпункта 1) или 2) пункта 1 настоящей статьи применяются при наличии у
    физического лица – резидента копий следующих документов:». Государственный текст (sources/nk2025_kaz.txt, строки 7302-7305): «Осы баптың
    1-тармағының 1) немесе 2) тармақшасының ережелері резидент-жеке тұлғада мынадай: ... құжаттардың көшірмелері болған кезде қолданылады.»
    Пример по пп. 2) п. 1 (Нв = Д х (Ск - Сэ)/100 %): Д 1 000 000, Ск 8%, Сэ 5%: с копиями документов ИПН уменьшается на 30 000, без копий на 0.
    До правки cfc_kz_withholding_credit(1 000 000, 8, 5) давала 30 000 и параметра о документах не имела (условие проверяла только сборка)."""
    assert cfc_kz_withholding_credit(1_000_000, 8, 5) == 30_000                              # умолчание прежнее: документы есть
    assert cfc_kz_withholding_credit(1_000_000, 8, 5, documents=True) == 30_000
    assert cfc_kz_withholding_credit(1_000_000, 8, 5, documents=False) == 0
    assert cfc_kz_withholding_credit_pp1(80_000, 8, documents=False) == 0                    # парная функция пп. 1): то же условие
    # сборка: без документов 0 по обоим порядкам, с документами прежние суммы
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, applies_413_p2=True, documents=False) == 0
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, applies_413_p2=True, documents=True) == 30_000
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, applies_413_p2=False, documents=True) == 80_000
