"""Пачка p15: правки nk/ipn/self_declared.py по карточкам перепроверки. Числа посчитаны по норме."""
from datetime import date

import pytest

from nk.ipn.params import Params
from nk.ipn.self_declared import (cfc_foreign_credit, cfc_kz_credit_414, labor_immigrant_excess, labor_immigrant_tax,
                                  must_file_declaration, tax_period)

MRP = 4325
P100 = 100_000_000


# ---- cfc_foreign_credit (НК ст. 413 п. 2, ст. 332, ст. 346 п. 4 ч. 5)

def test_413_reading_outside_list():
    # Р-22: вариант 'A' берёт ставку отчётного периода 12% (не менее 10%): 0
    assert cfc_foreign_credit(P100, 1.0, 0, [5, 5, 12], 'A') == 0
    # было: 'Б' (кириллица) молча считалось вариантом B (7 333 333); по норме перечень 'A', 'B'
    with pytest.raises(ValueError):
        cfc_foreign_credit(P100, 1.0, 0, [5, 5, 12], 'Б')


def test_413_p2_paid_state():
    # НК ст. 413 п. 2 ч. 2 пп. 1)-3): 100 000 000 x 1 x 7,5 / 100 = 7 500 000
    assert cfc_foreign_credit(P100, 1.0, 7.5, None, 'A') == 7_500_000
    for s in ('cfc_or_pe', 'cfc_creating_pe', 'controlled_person'):
        assert cfc_foreign_credit(P100, 1.0, 7.5, None, 'A', paid_state=s) == 7_500_000
    # иное государство: «положения настоящего пункта применяются» только к пп. 1)-3): 0
    assert cfc_foreign_credit(P100, 1.0, 7.5, None, 'A', paid_state='other') == 0
    with pytest.raises(ValueError):
        cfc_foreign_credit(P100, 1.0, 7.5, paid_state='pp1')


def test_413_p2_pp3_controlled_person():
    # НК ст. 332 п. 3 пп. 2): доля «более 50 процентов»; ровно 50% без контроля: не контролируемое лицо, зачёта нет
    st50 = dict(controlled_by_resident=False, resident_share=0.50, close_relative_of_resident_individual=False)
    st51 = dict(st50, resident_share=0.51)
    assert cfc_foreign_credit(P100, 1.0, 7.5, paid_state='controlled_person', controlled_person_status=st50) == 0
    assert cfc_foreign_credit(P100, 1.0, 7.5, paid_state='controlled_person', controlled_person_status=st51) == 7_500_000


def test_413_p2_part4_direct_and_indirect():
    # НК ст. 413 п. 2 ч. 4: прямое 30% при 7,5% и косвенное 20% при 9%: 2 250 000 + 1 800 000 = 4 050 000
    assert cfc_foreign_credit(P100, 0.3, 7.5, additional_paths=((0.2, 9.0),)) == pytest.approx(4_050_000)
    # только прямое 50%: 3 750 000 (совпало)
    assert cfc_foreign_credit(P100, 0.5, 7.5) == 3_750_000
    # путь со ставкой 10% и более в зачёт не идёт: 2 250 000
    assert cfc_foreign_credit(P100, 0.3, 7.5, additional_paths=((0.2, 10.0),)) == pytest.approx(2_250_000)


def test_413_p2_documents_346_p4():
    # НК ст. 413 п. 2 последняя часть, ст. 346 п. 4 ч. 5: без документов зачёта нет
    assert cfc_foreign_credit(P100, 1.0, 7.5, documents=False) == 0
    assert cfc_foreign_credit(P100, 1.0, 7.5, documents=True) == 7_500_000


def _cfc(**kw):
    base = dict(legal_entity_or_other_form=True, treaty_excluded=False, resident_share_constructive=1.0, resident_controls=True,
                effective_rate_value=0.075, haven_registered=False)   # ставка долей (nk.kpn2.cfc_status)
    base.update(kw)
    return base


def test_413_p2_cfc_status_332():
    from nk.kpn2.cfc_status import small_exclusion
    assert cfc_foreign_credit(P100, 1.0, 7.5, cfc_status=_cfc()) == 7_500_000
    # ст. 332 п. 1 пп. 1): договор и номинальная ставка более 75% ставки КПН: не КИК
    assert cfc_foreign_credit(P100, 1.0, 7.5, cfc_status=_cfc(treaty_excluded=True)) == 0
    # пп. 2): 24% без контроля: не КИК
    assert cfc_foreign_credit(P100, 0.24, 7.5, cfc_status=_cfc(resident_share_constructive=0.24, resident_controls=False)) == 0
    # пп. 3): средняя ставка 10% и не льготное государство: не КИК
    assert cfc_foreign_credit(P100, 1.0, 7.5, cfc_status=_cfc(effective_rate_value=0.10)) == 0
    # п. 2 часть пятая: не льготное государство и доход 194 МРП: исключение; 195 МРП: КИК
    assert cfc_foreign_credit(P100, 1.0, 7.5, cfc_status=_cfc(small_not_haven=small_exclusion(True, 194 * MRP))) == 0
    assert cfc_foreign_credit(P100, 1.0, 7.5, cfc_status=_cfc(small_not_haven=small_exclusion(True, 195 * MRP))) == 7_500_000


def test_413_p2_pe_status_332_p2():
    # ст. 332 п. 2 пп. 1): ПУ в льготном государстве: ПУ КИК; пп. 2) ставка 10% и более, не льготное: не ПУ КИК
    assert cfc_foreign_credit(P100, 1.0, 7.5, pe_status=dict(haven_registered=True, effective_rate_value=0.12)) == 7_500_000
    assert cfc_foreign_credit(P100, 1.0, 7.5, pe_status=dict(haven_registered=False, effective_rate_value=0.10)) == 0
    assert cfc_foreign_credit(P100, 1.0, 7.5, pe_status=dict(haven_registered=False, effective_rate_value=0.075)) == 7_500_000


# ---- tax_period (НК ст. 415)

def test_415_events_outside_year():
    # п. 3 пп. 2): снятие 01.08.2026: 01.01-01.08 (совпало)
    assert tax_period(date(2026, 1, 1), None, date(2026, 8, 1), 2026, 'A') == (date(2026, 1, 1), date(2026, 8, 1))
    # снятие 01.11.2025: к 2026 году п. 3 не относится, п. 1 календарный год (было 01.01.2026-01.11.2025)
    assert tax_period(date(2026, 1, 1), None, date(2025, 11, 1), 2026, 'A') == (date(2026, 1, 1), date(2026, 12, 31))
    # п. 2 пп. 2): постановка 10.04.2026: 10.04-31.12 (совпало)
    assert tax_period(date(2026, 1, 1), date(2026, 4, 10), None, 2026, 'A') == (date(2026, 4, 10), date(2026, 12, 31))
    # постановка 01.03.2027: к 2026 году п. 2 не относится (было 01.03.2027-31.12.2026)
    assert tax_period(date(2026, 1, 1), date(2027, 3, 1), None, 2026, 'A') == (date(2026, 1, 1), date(2026, 12, 31))


def test_415_two_periods_in_year():
    # п. 2 пп. 1) и п. 3 пп. 1): постановка 10.04, снятие 01.08: 10.04-01.08 (совпало)
    assert tax_period(date(2026, 1, 1), date(2026, 4, 10), date(2026, 8, 1), 2026, 'A') == (date(2026, 4, 10), date(2026, 8, 1))
    # снятие 01.03.2026 и новая постановка 01.09.2026: два периода (п. 3 пп. 2) и п. 2 пп. 2)), было 01.09-01.03
    with pytest.raises(ValueError):
        tax_period(date(2026, 1, 1), date(2026, 9, 1), date(2026, 3, 1), 2026, 'A')


# ---- labor_immigrant_excess (НК ст. 411 п. 4, ст. 373)

def test_411_p4_received_and_permit_months():
    # совпало: 12 x 300 000 - 12 x (40 + 14) x 4 325 = 3 600 000 - 2 802 600 = 797 400
    assert labor_immigrant_excess([300000] * 12) == 797_400
    # п. 4 «доходы, полученные»: декабрь получен в январе, получено 3 300 000: 3 300 000 - 2 802 600 = 497 400
    assert labor_immigrant_excess([300000] * 12, received_total=3_300_000) == 497_400
    # ст. 373 п. 2 пп. 1), ст. 411 п. 4 «указанного в разрешении»: 10 месяцев: 3 600 000 - 10 x 54 x 4 325 = 1 264 500
    assert labor_immigrant_excess([300000] * 12, permit_months=10) == 1_264_500


def test_411_p4_mrp_next_year():
    # ноябрь 2026 - февраль 2027, МРП 2027 условно 4 500: 1 200 000 - 2 x 54 x 4 325 - 2 x 54 x 4 500 = 246 900
    assert labor_immigrant_excess([300000] * 4, Params(mrp=4325), months_next_year=2, mrp_next_year=4500) == 246_900
    with pytest.raises(ValueError):
        labor_immigrant_excess([300000] * 4, months_next_year=2)


def test_373_p1_not_labor_immigrant():
    # ст. 373 п. 1: работодатель не физическое лицо в домашнем хозяйстве или нет разрешения: п. 4 ст. 411 не применяется
    assert labor_immigrant_excess([300000] * 12, household_employer=False) is None
    assert labor_immigrant_excess([300000] * 12, has_permit=False) is None


# ---- labor_immigrant_tax (НК ст. 412 п. 4, ст. 363 пп. 1))

def test_412_p4_scale_per_calendar_year():
    x = 20_000_000 + 54 * MRP
    # совпало (один год): 2 x 4 x 4 325 + 10% x 8 500 x 4 325 + 15% x (40 000 000 - 36 762 500) = 4 196 475
    assert labor_immigrant_tax([x, x]) == pytest.approx(4_196_475)
    # декабрь 2026 и январь 2027 (МРП 2027 условно 4 325): превышение по 20 000 000 в каждом году ниже 8 500 МРП:
    # 2 x 4 x 4 325 + 10% x 40 000 000 = 34 600 + 4 000 000 = 4 034 600
    assert labor_immigrant_tax([x, x], months_next_year=1, mrp_next_year=4325) == pytest.approx(4_034_600)


def test_412_p4_pp1_mrp_next_year():
    # 2 x 4 x 4 325 + 2 x 4 x 4 500 + 10% x 246 900 = 34 600 + 36 000 + 24 690 = 95 290
    assert labor_immigrant_tax([300000] * 4, Params(mrp=4325), months_next_year=2, mrp_next_year=4500) == pytest.approx(95_290)
    # совпало: 4 x 4 x 4 325 + 10% x (1 200 000 - 4 x 54 x 4 325) = 69 200 + 26 580 = 95 780
    assert labor_immigrant_tax([300000] * 4, Params(mrp=4325)) == pytest.approx(95_780)


def test_412_p4_pp2_deadlines():
    # 12 x 4 x 4 325 = 207 600 до получения разрешения (ст. 419 п. 2); 10% x 797 400 = 79 740 в декларации:
    # срок 15.09.2027 (ст. 418 п. 2, среда), уплата 25.09.2027 (суббота) переносится на 27.09.2027 (ст. 419 п. 1, ст. 64 п. 2)
    r = labor_immigrant_tax([300000] * 12, breakdown=True)
    assert r['minimum'] == 207_600
    assert r['excess'] == {2026: (pytest.approx(79_740), date(2027, 9, 15), date(2027, 9, 27))}
    assert labor_immigrant_tax([300000] * 12) == pytest.approx(207_600 + 79_740)


def test_412_p4_not_labor_immigrant():
    assert labor_immigrant_tax([300000] * 12, household_employer=False) is None


# ---- must_file_declaration (НК ст. 417, ст. 422 п. 6, ст. 846)

def test_417_pp2_founder_share_and_nko():
    # пп. 2) «владеющие более 10 процентов ... за исключением учредителей (участников) некоммерческих организаций»
    assert must_file_declaration(special_status=True)                       # совпало
    assert must_file_declaration(founder_share=0.11)
    assert not must_file_declaration(founder_share=0.10)
    assert not must_file_declaration(founder_share=0.50, nko_founder=True)


def test_417_pp4_pp5_on_dec31():
    over = 1000 * MRP + 1                                                    # 4 325 001
    assert must_file_declaration(foreign_account_amount=over)               # совпало
    # деньги были на счёте в течение года, сняты до 31 декабря: остаток на 31.12 ноль
    assert not must_file_declaration(foreign_account_balances={date(2026, 6, 1): over, date(2026, 11, 30): 0.0})
    assert must_file_declaration(foreign_account_balances={date(2026, 6, 1): 0.0, date(2026, 12, 31): over})
    # пп. 5): имущество продано до 31 декабря
    assert must_file_declaration(foreign_or_registered_property=True)       # совпало
    assert not must_file_declaration(foreign_or_registered_property=True, property_disposed=date(2026, 10, 1))


def test_417_part2_asset_declaration_current_period():
    # ст. 417 п. 1 ч. 2 «в текущем отчетном периоде», ст. 422 п. 6 «один раз»: подана в 2025, в 2026 нет: обязанность по пп. 5) есть
    assert not must_file_declaration(foreign_or_registered_property=True, asset_declaration_filer=True)   # совпало
    assert must_file_declaration(foreign_or_registered_property=True, asset_declaration_filer=True, asset_declaration_year=2025)
    assert not must_file_declaration(foreign_or_registered_property=True, asset_declaration_filer=True, asset_declaration_year=2026)


def test_417_pp6_derivatives_excluded():
    # 20 000 x 4 325 = 86 500 000; 90 000 000 - 10 000 000 (ПФИ с поставкой базового актива) = 80 000 000: основания нет
    assert must_file_declaration(acquisitions_total=90_000_000)             # совпало
    assert not must_file_declaration(acquisitions_total=90_000_000, acquisitions_excluded_derivatives=10_000_000)


def test_417_pp8_single_source_and_line2():
    # 8 500 x 4 325 = 36 762 500 < 40 000 000
    assert not must_file_declaration(worker_scale_income=40_000_000, worker_income_only_source_at_agent=True)   # совпало
    assert must_file_declaration(worker_scale_income=40_000_000, worker_income_only_source_at_agent=True, worker_agents_count=2)
    assert must_file_declaration(worker_scale_income=40_000_000, worker_income_only_source_at_agent=True, worker_line2_rate_applied=False)
    assert not must_file_declaration(worker_scale_income=40_000_000, worker_income_only_source_at_agent=True, worker_agents_count=1,
                                     worker_line2_rate_applied=True)


def test_417_p3_diplomatic():
    assert not must_file_declaration(self_income_non_business=1.0, diplomatic_exempt=True)    # совпало
    # гражданин РК, сотрудник посольства: п. 3 не распространяется
    assert must_file_declaration(self_income_non_business=1.0, diplomatic_exempt=True, diplomatic_foreign_citizen=False)
    # член семьи, проживающий отдельно
    assert must_file_declaration(self_income_non_business=1.0, diplomatic_exempt=True, diplomatic_family_lives_together=False)


def test_846_prelim_deductions_2025():
    # ст. 846: заявление о предварительной сумме прочих вычетов за 2025 год: декларация за 2025 год обязательна
    assert not must_file_declaration()                                       # совпало
    assert must_file_declaration(year=2025, prelim_other_deductions_2025=True)
    assert not must_file_declaration(year=2026, prelim_other_deductions_2025=True)


# ---- cfc_kz_credit_414 (НК ст. 414 п. 1, ст. 413 п. 2)

def test_414_p1_pp1_income_in_profit_and_period():
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, False, False, True) == 80_000            # совпало
    # доход не включён в облагаемую прибыль КИК (ст. 399 п. 2, п. 3): зачёта по пп. 1) нет
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, False, False, True, income_in_cfc_profit=False) == 0
    # удержан не в налоговом периоде или прибыль обложена не в отчётном и не в предыдущем периоде
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, False, False, True, withheld_in_tax_period=False) == 0
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, False, False, True, profit_taxed_current_or_previous=False) == 0


def test_414_p1_applies_413_only_below_10():
    # Сэ 5: ст. 413 п. 2 применяется, пп. 2): 1 000 000 x (8 - 5) / 100 = 30 000 (совпало)
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 5, False, True, True) == 30_000
    # Сэ 10: ст. 413 п. 2 неприменим («менее 10 процентов»), действует пп. 1): 80 000 (было 0)
    assert cfc_kz_credit_414(80_000, 1_000_000, 8, 10, False, True, True) == 80_000


def test_414_r22_reading():
    # Р-22: ставки 5, 5, 12: A Сэ 12 > Ск 8: 0; B Сэ 22/3: 1 000 000 x (8 - 22/3) / 100 = 6 666,67
    assert cfc_kz_credit_414(0, 1_000_000, 8, 12, False, True, True) == 0                      # совпало
    assert cfc_kz_credit_414(0, 1_000_000, 8, 12, False, True, True, rates_3_periods=[5, 5, 12], reading='A') == 0
    assert cfc_kz_credit_414(0, 1_000_000, 8, 12, False, True, True, rates_3_periods=[5, 5, 12], reading='B') == pytest.approx(6_666.67, abs=0.01)
    with pytest.raises(ValueError):
        cfc_kz_credit_414(0, 1_000_000, 8, 12, False, True, True, rates_3_periods=[5, 5, 12], reading='Б')
