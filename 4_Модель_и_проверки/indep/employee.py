"""Работник и договор ГПХ: ИПН у источника, ОПВ, ОПВР, СО, ОСМС, СН.

Только налогообложение у источника выплаты, месяц за месяцем, ИПН нарастающим итогом (НК ст. 441).
Допущения (всё остальное по тексту норм):
- весь доход облагаемый (ст. 429 исключения не применяются, кроме параметра exempt_429);
- базовый вычет применяется у этого агента всегда (ст. 437 п. 2-3), заявление подано.
"""
from dataclasses import dataclass, field
from .constants import *


def ipn_annual(taxable: float) -> float:
    """НК ст. 363 пп. 1) и ст. 441: 10% до 8500 МРП, свыше 15% с превышения."""
    thr = IPN_THRESHOLD_MRP * MRP
    if taxable <= 0:
        return 0.0
    if taxable <= thr:
        return taxable * IPN_RATE_LOW
    return thr * IPN_RATE_LOW + (taxable - thr) * IPN_RATE_HIGH


@dataclass
class Month:
    income: float
    opv: float = 0.0
    opvr: float = 0.0
    so: float = 0.0
    osms_employee: float = 0.0
    osms_employer: float = 0.0
    ipn_base: float = 0.0
    sn: float = 0.0
    ipn_cum: float = 0.0


def opv_employee(income: float, retired_exempt: bool = False) -> float:
    """Соцкодекс ст. 249 п. 1 пп. 1): 10% от дохода, не более 50 МЗП. Пенсионеры: ст. 248 (не уплачиваются)."""
    if retired_exempt:
        return 0.0
    return OPV_RATE * min(income, OPV_CAP_MZP * MZP)


def opvr(income: float, exempt: bool = False) -> float:
    """Соцкодекс ст. 251: 3,5% в 2026, база не менее МЗП и не более 50 МЗП; освобождения п. 6 ст. 248."""
    if exempt or income <= 0:
        return 0.0
    base = min(max(income, OPVR_MIN_MZP * MZP), OPVR_CAP_MZP * MZP)
    return OPVR_RATE * base


def so_employee(income: float, opv: float, retired_exempt: bool = False) -> float:
    """Соцкодекс ст. 244, 245 п. 1: 5% от (доход минус ОПВ), не более 7 МЗП, не менее МЗП."""
    if retired_exempt or income <= 0:
        return 0.0
    base = income - opv
    base = min(base, SO_CAP_MZP * MZP)
    base = max(base, SO_MIN_MZP * MZP)
    return SO_RATE * base


def osms_employee(income: float) -> float:
    """Закон об ОСМС ст. 28 п. 1, п. 5, п. 5-2: 2% от дохода, не более 20 МЗП."""
    return OSMS_EMPLOYEE_RATE * min(income, OSMS_EMPLOYEE_CAP_MZP * MZP)


def osms_employer(income: float) -> float:
    """Закон об ОСМС ст. 27 п. 1, п. 2-2: 3% от дохода, не более 40 МЗП."""
    return OSMS_EMPLOYER_RATE * min(income, OSMS_EMPLOYER_CAP_MZP * MZP)


def sn_month(income: float, opv: float, osms_emp: float, hire_or_fire_month: bool = False, agri: bool = False) -> float:
    """НК ст. 556 п. 1-3, ст. 557 п. 1, ст. 558 п. 1: 6% от (расходы минус ОПВ минус ОСМС работника).

    agri (ст. 557 п. 2): объект связан с производством, переработкой и реализацией с/х продукции собственного производства: ставка 1,8%.
    Ст. 556 п. 3: если объект (после исключений) от 1 тг до 14 МРП, то считается от 14 МРП (кроме месяца найма и увольнения).
    """
    base = income - opv - osms_emp
    if base <= 0:
        return 0.0
    if not hire_or_fire_month and base < SN_MIN_BASE_MRP * MRP:
        base = SN_MIN_BASE_MRP * MRP
    return (SN_RATE_AGRI if agri else SN_RATE) * base


def employee_year(monthly_incomes, retired: bool = False, opvr_exempt: bool = False, social_deduction_mrp: float = 0.0, opv_exempt: bool = False, osms_exempt: bool = False):
    """Годовой расчёт по работнику, нарастающим итогом (НК ст. 441).

    Возвращает словарь итогов за год. Месяц с нулевым доходом не создаёт обязательств.
    social_deduction_mrp: социальный вычет НК ст. 404 п. 1 (5000 МРП пп. 1), 882 МРП пп. 2)), вычитается из накопленной базы за год. opv_exempt: ОПВ не платится
    (Соцкодекс ст. 248 п. 3 пп. 2), инвалидность 1, 2 группы бессрочно), социальные отчисления тогда от дохода без ОПВ; ОПВР для такого лица задаётся opvr_exempt.
    osms_exempt (В3-17 п. 9): лицо с инвалидностью (закон об ОСМС ст. 26 п. 1 пп. 12)): взносы работника не платятся (ст. 28 п. 7 пп. 1)), отчисления работодателя не платятся
    (ст. 27 п. 3 пп. 1)); вычет ОСМС из базы ИПН и исключение из объекта СН (НК ст. 556 п. 2 пп. 2)) тогда нулевые.
    """
    cum_base = 0.0
    cum_tax = 0.0
    tot = dict(income=0.0, opv=0.0, opvr=0.0, so=0.0, osms_employee=0.0, osms_employer=0.0, ipn=0.0, sn=0.0)
    basic_used = 0.0
    for inc in monthly_incomes:
        if inc <= 0:
            continue
        opv = opv_employee(inc, retired or opv_exempt)
        osms = 0.0 if osms_exempt else osms_employee(inc)
        ded = min(BASIC_DEDUCTION_MONTH_MRP * MRP, BASIC_DEDUCTION_YEAR_MRP * MRP - basic_used)
        basic_used += ded
        # НК ст. 439 п. 1: доход минус вычеты ст. 401 п. 1 (социальные платежи ст. 402 и базовый ст. 403)
        base = max(inc - opv - osms - ded, 0.0)
        cum_base += base
        tax_cum = ipn_annual(max(cum_base - social_deduction_mrp * MRP, 0.0))
        ipn_m = tax_cum - cum_tax
        cum_tax = tax_cum
        tot["income"] += inc
        tot["opv"] += opv
        tot["opvr"] += opvr(inc, opvr_exempt or retired)
        tot["so"] += so_employee(inc, opv, retired)
        tot["osms_employee"] += osms
        tot["osms_employer"] += 0.0 if osms_exempt else osms_employer(inc)
        tot["ipn"] += ipn_m
        tot["sn"] += sn_month(inc, opv, osms)
    return tot


def gph_payment(amount: float):
    """Договор ГПХ у источника выплаты, одна выплата за месяц (НК ст. 439 п. 2).

    ОПВ 10% (Соцкодекс ст. 248 п. 2, ст. 249), СО 5% от (сумма минус ОПВ), ОСМС 2% (ст. 28 п. 1);
    ИПН 10%: сумма минус ОПВ минус ОСМС минус СО минус 30 МРП (ст. 439 п. 2, ст. 402, ст. 437 п. 3 пп. 2)).
    СН не платится: объект только доходы ст. 426 (ст. 556 п. 1 пп. 1)).
    """
    opv = OPV_RATE * min(amount, OPV_CAP_MZP * MZP)
    osms = OSMS_EMPLOYEE_RATE * min(amount, OSMS_EMPLOYEE_CAP_MZP * MZP)
    so = SO_RATE * min(amount - opv, SO_CAP_MZP * MZP)
    base = max(amount - opv - osms - so - BASIC_DEDUCTION_MONTH_MRP * MRP, 0.0)
    return dict(opv=opv, osms=osms, so=so, ipn=ipn_annual(base), base=base)
