"""Правки ядра, пачка p26 (nk/nds/payers.py, nk/nds/payment.py): ожидаемые значения по тексту норм (sources/nk)."""
from datetime import date

import pytest

from nk.nds import payers as PY
from nk.nds import payment as PM


# --- payers.py::must_register (НК ст. 99 п. 3, п. 8; ст. 101 п. 1, п. 5 пп. 1)) ---
def test_must_register_subjects_99_p3_p8():
    # порог 10 000 МРП x 4 325 = 43 250 000 (ст. 99 п. 4 пп. 2)): оборот 43 250 001 выше порога
    assert PY.must_register(43_250_001) is True                      # обычный налогоплательщик, прежнее поведение
    assert PY.must_register(43_250_000) is False
    for s in ('state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual'):
        assert PY.must_register(43_250_001, subject=s) is False       # ст. 99 п. 3 пп. 1)-5): не подлежат
    assert PY.must_register(43_250_001, subject='foreign_internet_company') is False   # ст. 99 п. 8: только условная по ст. 102
    with pytest.raises(ValueError):
        PY.must_register(43_250_001, subject='гос_учреждение')


def test_must_register_trust_manager_101_p5():
    # ст. 101 п. 5 пп. 1): учредитель плательщик НДС: заявление в явочном порядке при любом обороте
    assert PY.must_register(0, trust_founder_vat_payer=True) is True
    assert PY.must_register(0) is False                              # учредитель не плательщик, оборот 0


# --- payers.py::turnover_class (НК ст. 449 п. 1, ст. 454 п. 1, 3) ---
def test_turnover_class_nonresident_purchase_454():
    f = PY.turnover_class
    assert f('nonresident_purchase') == 'taxable'                                   # ст. 454 п. 1: место реализации РК, возмездно
    assert f('nonresident_purchase', place_in_kz=False) == 'non_taxable'            # ст. 454 п. 1: место реализации не РК
    assert f('nonresident_purchase', for_consideration=False) == 'non_taxable'      # ст. 454 п. 1: «на возмездной основе»
    assert f('nonresident_purchase', exempt=True) == 'non_taxable'                  # п. 3 пп. 1): работы, услуги ст. 474
    assert f('nonresident_purchase', in_customs_value=True) == 'non_taxable'        # п. 3 пп. 2)
    assert f('nonresident_purchase', exempt_legal_art17=True) == 'non_taxable'      # п. 3 пп. 3), до 01.01.2029
    assert f('nonresident_purchase', exempt_legal_art17=True, year=2029) == 'taxable'   # ст. 848 п. 2 пп. 3): с 2029 не действует
    assert f('nonresident_purchase', in_taxable_import=True) == 'non_taxable'       # п. 3 пп. 4)
    assert f('nonresident_purchase', nonresident_branch_turnover=True) == 'non_taxable'   # п. 3 пп. 5)
    assert f('nonresident_purchase', vat_included_by_foreign_company=True) == 'non_taxable'   # п. 3 пп. 6)
    # Р3.9-К454: импортёр без регистрации: вариант А (не плательщик для ст. 454) / вариант Б (плательщик) задаёт вызывающий
    assert f('nonresident_purchase', vat_payer=False) == 'non_taxable'
    assert f('nonresident_purchase', vat_payer=True) == 'taxable'


def test_turnover_class_sale_payer_and_remaining_goods_449():
    f = PY.turnover_class
    assert f('sale') == 'taxable'
    assert f('sale', vat_payer=False) == 'non_taxable'                              # ст. 449 п. 1 пп. 1): «плательщиком»
    assert f('remaining_goods') == 'taxable'
    assert f('remaining_goods', owned_before_liquidation_report=False) == 'non_taxable'   # ст. 449 п. 1 пп. 3) ч. 3
    assert f('remaining_goods', reorganized_into_payers=True, reorganization_form='merger') == 'non_taxable'   # последняя часть п. 1
    assert f('remaining_goods', reorganized_into_payers=True, reorganization_form='division') == 'taxable'
    with pytest.raises(ValueError):
        f('remaining_goods', reorganized_into_payers=True, reorganization_form='слияние')


# --- payment.py::rate (НК ст. 503 п. 1-4; ст. 848 п. 1: кодекс с 01.01.2026) ---
def test_rate_year_before_code():
    assert PM.rate('reduced', 2026) == 0.05 and PM.rate('reduced', 2027) == 0.10      # ст. 503 п. 2
    with pytest.raises(ValueError):
        PM.rate('reduced', 2025)                       # ставки п. 2 до 01.01.2026 нет
    with pytest.raises(ValueError):
        PM.rate('std', 2025)
    with pytest.raises(ValueError):
        PM.rate('reduce', 2026)


def test_rate_conditions_503():
    assert PM.rate('reduced', 2026, exempt=True) is None                       # ст. 503 п. 2 пп. 1), 2): ст. 474 пп. 28), ст. 479 п. 1 пп. 17)
    assert PM.rate('reduced', 2026, in_government_list=False) == 0.16          # п. 2 пп. 1): не из перечня Правительства: ставка п. 1
    assert PM.rate('reduced', 2026, medical_license=False) == 0.16             # п. 2 пп. 2): без лицензии: ставка п. 1
    assert PM.rate('press', 2026) == 0.10
    assert PM.rate('press', 2026, domestic=False) == 0.16                      # п. 3: только отечественные издания
    assert PM.rate('zero', 2026) == 0.0
    assert PM.rate('zero', 2026, zero_confirmed=False) == 0.16                 # п. 4 ч. 2: неподтверждённый оборот по ставке п. 1


# --- payment.py::period_end, tax_period (НК ст. 504, ст. 74 п. 2) ---
def test_period_end_quarter_guard():
    assert PM.period_end((2026, 1)) == date(2026, 3, 31) and PM.period_end((2026, 4)) == date(2026, 12, 31)
    for q in (0, 5):
        with pytest.raises(ValueError):
            PM.period_end((2026, q))


def test_tax_period_liquidation_period_end():
    # ст. 74 п. 2: ликвидационная отчётность за период с начала налогового периода до даты её представления
    assert PM.tax_period(date(2026, 5, 10)) == (2026, 2)
    assert PM.period_end((2026, 2), liquidation_declaration_date=date(2026, 5, 10)) == date(2026, 5, 10)
    with pytest.raises(ValueError):
        PM.period_end((2026, 2), liquidation_declaration_date=date(2026, 7, 10))     # дата вне квартала


# --- payment.py::payment_due (НК ст. 506, ст. 64 п. 2 ч. 2, ст. 103 п. 3) ---
def test_payment_due_workday_shift():
    assert PM.payment_due((2026, 1), 'period') == date(2026, 5, 25)            # понедельник, переноса нет
    assert PM.payment_due((2028, 3), 'period') == date(2028, 11, 27)           # 25.11.2028 суббота -> понедельник 27.11.2028
    assert PM.payment_due((2026, 3), 'liquidation', date(2026, 7, 10)) == date(2026, 7, 20)   # 10.07 + 10 дней = 20.07 (пн)
    assert PM.payment_due((2026, 3), 'liquidation', date(2026, 7, 8)) == date(2026, 7, 20)    # 18.07.2026 суббота -> 20.07
    with pytest.raises(ValueError):
        PM.payment_due((2026, 0), 'period')


def test_payment_due_liquidation_only_art_103():
    # ст. 506 пп. 3): только при снятии с учёта по ст. 103; иначе (условная постановка, ст. 103 п. 3) срок пп. 1): 25.11.2026 (среда)
    assert PM.payment_due((2026, 3), 'liquidation', date(2026, 7, 10), deregistered_under_103=False) == date(2026, 11, 25)


# --- payment.py::declaration_window (НК ст. 505, ст. 64 п. 2 ч. 2) ---
def test_declaration_window():
    assert PM.declaration_window((2026, 1)) == (date(2026, 4, 15), date(2026, 5, 15))
    assert PM.declaration_window((2026, 2)) == (date(2026, 7, 15), date(2026, 8, 17))   # 15.08.2026 суббота
    assert PM.declaration_window((2027, 1)) == (date(2027, 4, 15), date(2027, 5, 17))   # 15.05.2027 суббота
    for q in (0, 5):
        with pytest.raises(ValueError):
            PM.declaration_window((2026, q))
    assert PM.declaration_window((2026, 1), registered=False, art_447_sub=2) is None   # п. 1 ч. 2: импортёр без регистрации
    assert PM.declaration_window((2026, 1), liquidation=True) is None                  # п. 2: ликвидационная декларация, срок по ст. 103, главе 7


# --- payment.py::offset_method_applies (НК ст. 508 п. 1, 2; ст. 509 п. 3, 4) ---
def test_offset_method_applies_intl_lease_and_conditions():
    f = PM.offset_method_applies
    assert f('aircraft', True, True, True, False, True, False) is True          # пп. 2): финансовый лизинг не международный
    assert f('aircraft', True, False, True, False, True, True) is False         # международный лизинг исключён и в пп. 1), и в пп. 2)
    assert f('aircraft', True, False, False, False, True, True) is False
    assert f('equipment', True, False, False, False, True, False) is True       # пп. 1): не для реализации
    assert f('equipment', True, False, False, False, True, False, release_for_domestic_consumption=False) is False   # ст. 508 п. 1
    assert f('equipment', True, False, False, False, True, False, docs_530_submitted=False) is False                 # ст. 509 п. 3 пп. 1)
    assert f('equipment', True, False, False, False, True, False, tnved_docs_submitted=False) is False               # ст. 509 п. 3 пп. 2)
    assert f('road_freight_stock', True, False, False, False, True, False, excise_paid=False) is False               # ст. 509 п. 4


# --- payment.py::vat_accrued (НК ст. 502 п. 2, 4; ст. 503 п. 2, 4; ст. 464 п. 2-6; ст. 465 п. 2, 3) ---
def test_vat_accrued_year_and_zero_rate():
    f = PM.vat_accrued
    assert f(turnover_reduced=1_000_000, year=2026) == pytest.approx(50_000)
    with pytest.raises(ValueError):
        f(turnover_reduced=1_000_000, year=2025)                                     # ставки ст. 503 п. 2 до 2026 нет
    assert f(turnover_zero=1_000_000) == 0                                            # подтверждённый оборот главы 47: 0 x 1 000 000
    assert f(turnover_zero=1_000_000, zero_confirmed=False) == pytest.approx(160_000)   # ст. 503 п. 4 ч. 2: 16% x 1 000 000
    # неподтверждённый экспорт лекарства (ставка товара 5%): по ст. 503 п. 4 ч. 2 ставка п. 1, 160 000, не 50 000
    assert f(turnover_zero=1_000_000, zero_confirmed=False, year=2026) == pytest.approx(160_000)
    assert f(turnover_nonresident=1_000_000) == pytest.approx(160_000)               # ст. 502 п. 4: 16% x 1 000 000


def test_vat_accrued_adjustments_464_465():
    f = PM.vat_accrued
    # ст. 465 п. 2, 3: ставка на дату исходного оборота (2026: 5%) при корректировке в 2027
    assert f(adjustments_reduced=-1_000_000, year=2027) == pytest.approx(-100_000)
    assert f(adjustments_reduced=-1_000_000, year=2027, adjustments_reduced_rate_year=2026) == pytest.approx(-50_000)
    assert f(adjustments_reduced=1_000_000, year=2027, adjustments_reduced_rate_year=2026) == pytest.approx(50_000)
    # ст. 464 п. 6: уменьшение не больше ранее отражённого 500 000: 16% x 500 000 = 80 000
    assert f(0, adjustments_464_465=-500_000) == pytest.approx(-80_000)
    assert f(0, adjustments_464_465=-1_000_000, adjustment_decrease_limit=500_000) == pytest.approx(-80_000)
    # ст. 464 п. 3, 4, п. 2 пп. 1): корректировки нет: 16% x 1 000 000 = 160 000; с корректировкой 16% x 800 000 = 128 000
    assert f(1_000_000, adjustments_464_465=-200_000) == pytest.approx(128_000)
    assert f(1_000_000, adjustments_464_465=-200_000, error_correction=True) == pytest.approx(160_000)
    assert f(1_000_000, adjustments_464_465=-200_000, adjustment_documents=False) == pytest.approx(160_000)
    assert f(1_000_000, adjustments_464_465=-200_000, reimport_return=True) == pytest.approx(160_000)
