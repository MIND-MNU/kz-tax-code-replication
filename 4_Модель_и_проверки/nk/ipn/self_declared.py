"""ИПН, исчисляемый физическим лицом самостоятельно (НК ст. 405-415): даты признания, пересчёт валюты,
трудовой иммигрант, зачёты, налоговый период. Сборка облагаемой суммы по ст. 411 п. 1 и 5: nk/ipn/personal.py."""
from datetime import date, timedelta
from typing import Optional
from .params import Params
from .worker import ipn_scale
from nk.core.tri import UNKNOWN
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

P = Params()
IMMIGRANT_DEDUCTION_MRP = 14      # НК ст. 411 п. 4: вычет 14 МРП за каждый месяц
IMMIGRANT_FIXED_TAX_MRP = 4       # НК ст. 412 п. 4 пп. 1): 4 МРП за каждый месяц с минимального дохода
CFC_FOREIGN_CREDIT_RATE_MAX = 0.10   # НК ст. 413 п. 2: зачёт при эффективной ставке менее 10%


def recognition_date(kind: str, accrual: Optional[date] = None, due: Optional[date] = None,
                     paid: Optional[date] = None, recognized_before_2026: bool = False) -> Optional[date]:
    """НК ст. 405 п. 2: доходы ИП и ЧП (п. 1 пп. 2), 3)) по методу начисления: дата операции (accrual); остальные
    доходы: наиболее поздняя из даты, с которой доход подлежит получению (due), и даты получения (paid).
    kind: 'ip', 'practice' или любое другое значение.
    НК ст. 405 п. 2 ч. 2 (переходное): пп. 2) ч. 1 не применяется к доходам, подлежавшим получению и не полученным до
    01.01.2026, которые подлежали признанию до 01.01.2026 по прежнему закону (recognized_before_2026): в 2026 повторно
    не признаются (None)."""
    if kind in ('ip', 'practice'):
        return accrual
    if due is None or paid is None:
        return None
    if recognized_before_2026 and due < date(2026, 1, 1) <= paid:
        return None
    return max(due, paid)


def to_tenge(amount_fc: float, avg_annual_rate: float) -> float:
    """НК ст. 405 п. 3: пересчёт по среднеарифметическому официальному курсу за календарный год получения дохода."""
    return amount_fc * avg_annual_rate


def social_payment_deduction_year(accrual: date, paid: date) -> int:
    """НК ст. 410: вычет социальных платежей в периоде, на который приходится наиболее поздняя из дат: исчисления
    или уплаты взносов."""
    return max(accrual, paid).year


def labor_immigrant_excess(income_by_month: list[float], p: Params = P, *, received_total: Optional[float] = None,
                           permit_months: Optional[int] = None, months_next_year: int = 0, mrp_next_year: Optional[float] = None,
                           household_employer: bool = True, has_permit: bool = True) -> Optional[float]:
    """НК ст. 411 п. 4: превышение = доходы за каждый месяц минус минимальный облагаемый доход (40 МРП, ст. 373) минус
    14 МРП за месяц; по итогам периода, не меньше нуля.
    Пачка p15 (новые параметры только по имени; по умолчанию прежнее поведение; sources/nk/st_0411.txt:20-25, st_0373.txt:2-5):
    received_total: доходы, «полученные» за месяцы периода (п. 4); None: сумма income_by_month (прежнее: всё по договору получено).
    permit_months: число месяцев выполнения работ периода, «указанного в разрешении» (п. 4, ст. 373 п. 2); None: длина списка (прежнее);
    список income_by_month должен содержать доходы только за месяцы периода разрешения.
    months_next_year, mrp_next_year: последние months_next_year месяцев периода приходятся на следующий финансовый год: 40 МРП (через
    nk/ipn/income_kinds.py::labor_immigrant_income) и 14 МРП за эти месяцы по МРП на 1 января следующего года (в sources его нет,
    передаёт вызывающий; без него ValueError).
    household_employer, has_permit: ст. 373 п. 1: трудовой иммигрант - резидент только по трудовому договору с работодателем - физическим
    лицом в домашнем хозяйстве на основании разрешения; иначе п. 4 не применяется: None (общий порядок у налогового агента)."""
    if not (household_employer and has_permit):          # НК ст. 373 п. 1
        return None
    from .income_kinds import labor_immigrant_income
    months = len(income_by_month) if permit_months is None else permit_months
    minimum = labor_immigrant_income(0.0, months, p, months_next_year, mrp_next_year)   # ст. 373 п. 2 пп. 1): 40 МРП за месяц
    deduction = IMMIGRANT_DEDUCTION_MRP * (p.mrp * (months - months_next_year) + (mrp_next_year or 0.0) * months_next_year)
    income = sum(income_by_month) if received_total is None else received_total
    return max(income - minimum - deduction, 0.0)


def labor_immigrant_tax(income_by_month: list[float], p: Params = P, *, months_next_year: int = 0, mrp_next_year: Optional[float] = None,
                        household_employer: bool = True, has_permit: bool = True, breakdown: bool = False, year: int = 2026):
    """НК ст. 412 п. 4: 4 МРП за каждый месяц (пп. 1)) плюс по ставке ст. 363 пп. 1) с превышения (пп. 2)).
    Пачка p15 (новые параметры только по имени; по умолчанию прежнее поведение; sources/nk/st_0412.txt:14-16):
    months_next_year, mrp_next_year: последние months_next_year месяцев списка приходятся на следующий год: 4 МРП за них по МРП на 1 января
    следующего года (пп. 1)); превышение считается и облагается шкалой ст. 363 пп. 1) («за календарный год») отдельно за каждый год,
    порог 8 500 МРП по МРП своего года (пп. 2) «по окончании налогового периода», ст. 415 п. 1: календарный год).
    household_employer, has_permit: ст. 373 п. 1 (не трудовой иммигрант - резидент: п. 4 не применяется, None).
    breakdown=True: словарь {'minimum': налог пп. 1), 'minimum_due': срок (ст. 419 п. 2), 'excess': {год: (налог пп. 2), срок декларации,
    срок уплаты)}}; срок декларации 15 сентября следующего года (ст. 418 п. 2), уплата не позднее десяти календарных дней после него
    (ст. 419 п. 1); нерабочий день переносится (ст. 64 п. 2, nk/core/calendar.py::next_workday). year: год первого месяца списка."""
    excess_all = labor_immigrant_excess(income_by_month, p, months_next_year=months_next_year, mrp_next_year=mrp_next_year,
                                        household_employer=household_employer, has_permit=has_permit)
    if excess_all is None:
        return None
    months = len(income_by_month)
    n1 = months - months_next_year
    minimum_tax = IMMIGRANT_FIXED_TAX_MRP * (p.mrp * n1 + (mrp_next_year or 0.0) * months_next_year)
    if months_next_year:
        from dataclasses import replace
        p2 = replace(p, mrp=mrp_next_year)
        parts = {year: ipn_scale(labor_immigrant_excess(income_by_month[:n1], p), p) if n1 else 0.0,
                 year + 1: ipn_scale(labor_immigrant_excess(income_by_month[n1:], p2), p2)}
    else:
        parts = {year: ipn_scale(excess_all, p)}
    if not breakdown:
        return minimum_tax + sum(parts.values())
    from nk.core.calendar import next_workday
    excess = {y: (t, next_workday(date(y + 1, 9, 15)), next_workday(date(y + 1, 9, 15) + timedelta(days=10))) for y, t in parts.items()}
    return {'minimum': minimum_tax, 'minimum_due': 'до получения (продления) разрешения трудовому иммигранту (НК ст. 419 п. 2)',
            'excess': excess}


def foreign_tax_credit(foreign_tax_paid: float, ipn_kz_on_foreign_income: float, has_document: bool = True,
                       due_abroad_by_treaty: Optional[float] = None, exempt_income: bool = False,
                       reduced_by_255: bool = False) -> float:
    """НК ст. 413 п. 1: зачёт «в порядке, определенном статьей 346»: наименьшая из сумм: уплачено за рубежом, налог по
    международному договору (due_abroad_by_treaty, если задан; ст. 346 п. 3 пп. 2)), ИПН в РК с этого дохода (пп. 3));
    нет зачёта без документа (ст. 346 п. 1), по освобождённым доходам и уменьшаемым по ст. 255 (ст. 346 п. 2). Расчёт
    отдельно по каждому государству (ст. 346 п. 3): вызывать для каждого государства отдельно."""
    from ..kpn.payment import foreign_tax_credit as _kpn_credit
    treaty = foreign_tax_paid if due_abroad_by_treaty is None else due_abroad_by_treaty
    return _kpn_credit(foreign_tax_paid, treaty, ipn_kz_on_foreign_income, has_document, exempt_income, reduced_by_255)


def cfc_max_effective_rate_credit(profit: float, share: float, rates_pct: list) -> float:
    """НК ст. 413 п. 2 ч. 3: при налоге в двух и более государствах в зачёт принимается налог с максимальной эффективной
    ставкой: берётся max(rates_pct), далее Нз = П x Д x Сэ / 100% (с условием менее 10%, `cfc_foreign_credit`)."""
    if not rates_pct:
        return 0.0
    return cfc_foreign_credit(profit, share, max(rates_pct))


def cfc_direct_indirect_credit(direct_credit: float, indirect_credit: float) -> float:
    """НК ст. 413 п. 2 ч. 4: при прямом и косвенном владении сумма зачёта рассчитывается отдельно по прямому и по
    косвенному владению и складывается."""
    return max(direct_credit, 0.0) + max(indirect_credit, 0.0)


CFC_PAID_STATES = ('cfc_or_pe', 'cfc_creating_pe', 'controlled_person', 'other')


def cfc_foreign_credit(profit: float, share: float, effective_rate_pct: float, rates_3_periods: Optional[list] = None, reading: str = 'A', *,
                       paid_state: Optional[str] = None, controlled_person_status: Optional[dict] = None, documents: bool = True,
                       cfc_status: Optional[dict] = None, pe_status: Optional[dict] = None, additional_paths: tuple = ()) -> float:
    """НК ст. 413 п. 2: Нз = П x Д x Сэ / 100%; применяется, если эффективная ставка иностранного налога менее 10%.
    effective_rate_pct в процентах (например 7.5); share Д доля участия или контроля от 0 до 1.
    Развилка Р-22 (Сэ «исчисленная в соответствии со статьей 332»), если задан rates_3_periods (ставки за отчётный и два предыдущих периода, отчётный последний):
    'A' (по умолчанию): Сэ по пп. 18) п. 3 ст. 332 (ставка отчётного периода, как в КПН ст. 346 п. 4); 'B': среднее по пп. 3) п. 3 ст. 332;
    иное значение reading: ValueError.
    Пачка p15 (новые параметры только по имени; по умолчанию прежнее поведение; sources/nk/st_0413.txt:9-20):
    paid_state: государство уплаты иностранного налога (ч. 2 п. 2: «в государствах, в которых зарегистрированы»): 'cfc_or_pe' (пп. 1) КИК или ПУ КИК),
    'cfc_creating_pe' (пп. 2) КИК, создавшая ПУ), 'controlled_person' (пп. 3) контролируемое лицо при косвенном владении), 'other' (иное государство:
    положения п. 2 не применяются, зачёт 0); None: государство уплаты одно из пп. 1)-3) (прежнее поведение); иное значение: ValueError.
    controlled_person_status: аргументы nk.kpn2.cfc_status.controlled_person (НК ст. 332 п. 3 пп. 2)) при paid_state='controlled_person': лицо не
    контролируемое (например, доля резидента ровно 50% без контроля): зачёт 0.
    documents: документы части пятой п. 4 ст. 346 (ч. 6 п. 2 ст. 413: «должны быть в наличии»; sources/nk/st_0346.txt:31-36): нет: зачёт 0.
    cfc_status: аргументы nk.kpn2.cfc_status.is_cfc (НК ст. 332 п. 1, п. 2 часть пятая и шестая; малое исключение 195 МРП передаётся как
    small_not_haven = small_exclusion(...)): лицо не КИК: прибыль по ст. 399 не включается, зачёт 0.
    pe_status: аргументы nk.kpn2.cfc_status.pe_of_cfc (НК ст. 332 п. 2), если П прибыль ПУ: подразделение не ПУ КИК: зачёт 0.
    additional_paths: другие пути владения или контроля ((Д, Сэ), ...) (ч. 4 п. 2: зачёт «рассчитывается отдельно по каждому прямому и
    косвенному владению», отнесению подлежит сумма); условие «менее 10 процентов» проверяется по каждому пути.
    Пример: П 100 000 000, прямое 0,3 при Сэ 7,5 и косвенное 0,2 при Сэ 9: 2 250 000 + 1 800 000 = 4 050 000."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading {reading!r}: допустимы 'A', 'B' (развилка Р-22)")
    if paid_state is not None and paid_state not in CFC_PAID_STATES:
        raise ValueError(f"paid_state {paid_state!r}: допустимы {CFC_PAID_STATES} или None")
    if rates_3_periods:
        effective_rate_pct = rates_3_periods[-1] if reading == 'A' else sum(rates_3_periods) / len(rates_3_periods)
    if profit <= 0 or not documents or paid_state == 'other':   # НК ст. 413 п. 2 ч. 2 и ч. 6
        return 0.0
    if paid_state == 'controlled_person' and controlled_person_status is not None:
        from nk.kpn2.cfc_status import controlled_person
        if not controlled_person(**controlled_person_status):     # НК ст. 332 п. 3 пп. 2)
            return 0.0
    if cfc_status is not None:
        from nk.kpn2.cfc_status import is_cfc
        if not is_cfc(**cfc_status):                              # НК ст. 332 п. 1, п. 2 ч. 5-6
            return 0.0
    if pe_status is not None:
        from nk.kpn2.cfc_status import pe_of_cfc
        if not pe_of_cfc(**pe_status):                            # НК ст. 332 п. 2
            return 0.0
    total = 0.0
    for d, r in ((share, effective_rate_pct),) + tuple(additional_paths):   # НК ст. 413 п. 2 ч. 4
        if r < CFC_FOREIGN_CREDIT_RATE_MAX * 100:
            total += profit * d * r / 100.0
    return total


def cfc_kz_withholding_credit(d_income: float, kz_rate_pct: float, effective_rate_pct: float,
                              dividends: bool = False, applies_413_p2: bool = True, documents: bool = True) -> float:
    """НК ст. 414 п. 1 пп. 2): Нв = Д x (Ск - Сэ) / 100%; Д без дивидендов (dividends: доход в виде дивидендов даёт 0);
    Ск менее 10% (иначе 0); условие части второй: резидент применяет ст. 413 п. 2 (applies_413_p2) и Ск больше Сэ.
    К-1.9: п. 2: «Положения подпункта 1) или 2) пункта 1 настоящей статьи применяются при наличии у физического лица – резидента копий следующих
    документов» (documents; по умолчанию True, прежнее поведение): без копий документов 0, как в cfc_kz_withholding_credit_pp1. Раньше условие
    проверяла только сборка cfc_kz_credit_414. Пример: Д 1 000 000, Ск 8%, Сэ 5%: с документами 30 000, без документов 0."""
    if dividends or not applies_413_p2 or kz_rate_pct >= 10 or kz_rate_pct <= effective_rate_pct or not documents:
        return 0.0
    return d_income * (kz_rate_pct - effective_rate_pct) / 100.0


def cfc_kz_withholding_credit_pp1(kpn_withheld: float, kz_rate_pct: float, dividends: bool = False,
                                  applies_413_p2: bool = False, documents: bool = True, *, income_in_cfc_profit: bool = True,
                                  withheld_in_tax_period: bool = True, profit_taxed_current_or_previous: bool = True) -> float:
    """НК ст. 414 п. 1 пп. 1): зачёт суммы КПН, удержанного у источника в РК с дохода КИК из источников в РК, включённого в прибыль
    КИК по ст. 399, за исключением КПН с дивидендов (dividends: 0); только при ставке удержания менее 10% и если резидент
    не применяет ст. 413 п. 2 (applies_413_p2: 0); п. 2: нужны копии документов (documents).
    Пачка p15 (только по имени, по умолчанию прежнее; sources/nk/st_0414.txt:3): income_in_cfc_profit: доход «включенного в финансовую
    прибыль контролируемой иностранной компании, подлежащую налогообложению (обложенную налогом) ... в соответствии со статьей 399»
    (False: прибыль освобождена по ст. 399 п. 2 или доход исключён по ст. 399 п. 3: 0); withheld_in_tax_period: КПН удержан «в налоговом
    периоде» (False: 0); profit_taxed_current_or_previous: прибыль обложена «в отчетном или предыдущем налоговом периоде» (False: 0)."""
    if dividends or applies_413_p2 or kz_rate_pct >= 10 or not documents:
        return 0.0
    if not (income_in_cfc_profit and withheld_in_tax_period and profit_taxed_current_or_previous):
        return 0.0
    return max(kpn_withheld, 0.0)


def cfc_kz_credit_414(kpn_withheld: float, d_income: float, kz_rate_pct: float, effective_rate_pct: float,
                      dividends: bool = False, applies_413_p2: bool = False, documents: bool = True, *, income_in_cfc_profit: bool = True,
                      withheld_in_tax_period: bool = True, profit_taxed_current_or_previous: bool = True,
                      rates_3_periods: Optional[list] = None, reading: str = 'A') -> float:
    """НК ст. 414 п. 1: порядки пп. 1) и пп. 2) альтернативны («в одном из следующих порядков»): не оба сразу, берётся один
    (наибольший для резидента из применимых; пп. 1) при применении ст. 413 п. 2 неприменим).
    Пачка p15 (только по имени, по умолчанию прежнее; sources/nk/st_0413.txt:9, st_0414.txt:3-10): ст. 413 п. 2 применяется только
    при Сэ менее 10%: при Сэ 10% и более флаг applies_413_p2 не действует (резидент п. 2 ст. 413 не применяет, открыт пп. 1)).
    income_in_cfc_profit, withheld_in_tax_period, profit_taxed_current_or_previous: условия пп. 1), см. cfc_kz_withholding_credit_pp1.
    rates_3_periods, reading: развилка Р-22 (docs/razvilki.md) для Сэ, как в cfc_foreign_credit: 'A' ставка отчётного периода (последняя),
    'B' среднее за три периода (ст. 332 п. 3 пп. 3)); иное значение: ValueError. Пример: Д 1 000 000, Ск 8, ставки 5, 5, 12: A 0,
    B 1 000 000 x (8 - 22/3) / 100 = 6 666,67."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading {reading!r}: допустимы 'A', 'B' (развилка Р-22)")
    if rates_3_periods:
        effective_rate_pct = rates_3_periods[-1] if reading == 'A' else sum(rates_3_periods) / len(rates_3_periods)
    applies_413_p2 = applies_413_p2 and effective_rate_pct < CFC_FOREIGN_CREDIT_RATE_MAX * 100   # НК ст. 413 п. 2 ч. 2: «менее 10 процентов»
    a = cfc_kz_withholding_credit_pp1(kpn_withheld, kz_rate_pct, dividends, applies_413_p2, documents, income_in_cfc_profit=income_in_cfc_profit,
                                      withheld_in_tax_period=withheld_in_tax_period,
                                      profit_taxed_current_or_previous=profit_taxed_current_or_previous)
    b = cfc_kz_withholding_credit(d_income, kz_rate_pct, effective_rate_pct, dividends, applies_413_p2, documents)
    return max(a, b)


def ipn_payable(computed: float, foreign_credit: float = 0.0, kpn_credit: float = 0.0, withheld_at_source: float = 0.0) -> float:
    """НК ст. 412 п. 3: к уплате = исчисленный - зачёт ст. 413 - зачёт ст. 414 - исчисленный у источника
    (если доход агента включён в облагаемую сумму). Отрицательный результат даёт 0 к уплате (возврат: процедура)."""
    return max(computed - foreign_credit - kpn_credit - withheld_at_source, 0.0)


def _last_day_415(deregistered: date, reading_91: str) -> date:
    """НК ст. 415 п. 2 пп. 1), п. 3: период длится «до дня снятия с регистрационного учета» (развилка Р3.9-91): 'A' день снятия входит в период,
    'B' последний день периода предшествует дню снятия."""
    if reading_91 not in ('A', 'B'):
        raise ValueError(reading_91)
    return deregistered if reading_91 == 'A' else deregistered - timedelta(days=1)


def tax_period(start_of_year: date, registered: Optional[date] = None, deregistered: Optional[date] = None,
               year: int = 2026, reading_91: str = 'A') -> tuple[date, date]:
    """НК ст. 415: налоговый период календарный год; ИП и ЧП: первый период с даты постановки на учёт (п. 2),
    последний до даты снятия (п. 3). Возвращает (начало, конец). reading_91: развилка Р3.9-91, входит ли день снятия в период
    ('A' входит, по умолчанию; 'B' не входит). Пример: учёт 10.04.2026, снятие 01.08.2026: А 10.04-01.08 (114 дней), Б 10.04-31.07 (113 дней)."""
    y0, y1 = date(year, 1, 1), date(year, 12, 31)
    # Пачка p15: п. 2 и п. 3 относятся к году, в котором наступило событие (sources/nk/st_0415.txt): постановка в следующем году или снятие
    # в прошлом году к периоду year не относятся, период по п. 1 календарный год. Снятие раньше новой постановки в том же году даёт два
    # периода (последний по п. 3 и первый по п. 2): одним кортежем не выразить, ValueError.
    a = registered if registered and y0 < registered <= y1 else y0
    b = _last_day_415(deregistered, reading_91) if deregistered and y0 <= deregistered <= y1 else y1
    if a != y0 and b != y1 and deregistered < registered:
        raise ValueError(f'ст. 415: снятие {deregistered} раньше постановки {registered} в {year} году: два налоговых периода')
    return a, b


def tax_period_3vl(start_of_year: date, registered=None, deregistered=None, year: int = 2026, reading_91: str = 'A'):
    """НК ст. 415 п. 2, 3 (М-1): как tax_period, но дата постановки на учёт или снятия может быть UNKNOWN (не известна проверяющему).
    None означает «события в году не было». Возвращает (начало, конец); граница, зависящая от неизвестной даты, равна UNKNOWN.
    Неизвестная дата всегда даёт UNKNOWN."""
    from nk.core.tri import UNKNOWN
    y0, y1 = date(year, 1, 1), date(year, 12, 31)
    if registered is not UNKNOWN and deregistered is not UNKNOWN:
        return tax_period(start_of_year, registered, deregistered, year, reading_91)
    a = UNKNOWN if registered is UNKNOWN else tax_period(start_of_year, registered, None, year, reading_91)[0]
    b = UNKNOWN if deregistered is UNKNOWN else tax_period(start_of_year, None, deregistered, year, reading_91)[1]
    return a, b


FOREIGN_ACCOUNT_MRP = 1000            # НК ст. 417 п. 1 пп. 4)
ACQUISITION_THRESHOLD_MRP = 20000     # НК ст. 417 п. 1 пп. 6)
INCOME_8500_MRP = 8500                # НК ст. 417 п. 1 пп. 8)
DIVIDEND_FILING_MRP = 230000          # НК ст. 417 п. 1 пп. 9)


def must_file_declaration(self_income_non_business: float = 0.0, worker_scale_income: float = 0.0,
                          worker_income_only_source_at_agent: bool = False, dividends: float = 0.0,
                          acquisitions_total: float = 0.0, foreign_account_amount: float = 0.0,
                          foreign_or_registered_property: bool = False, digital_assets: bool = False,
                          special_status: bool = False, mrp: int = 4325, asset_declaration_filer: bool = False,
                          diplomatic_exempt: bool = False, resident: bool = True, *, year: int = 2026,
                          founder_share: Optional[float] = None, nko_founder: bool = False,
                          foreign_account_balances: Optional[dict] = None, property_disposed: Optional[date] = None,
                          asset_declaration_year: Optional[int] = None, acquisitions_excluded_derivatives: float = 0.0,
                          worker_agents_count: Optional[int] = None, worker_line2_rate_applied: Optional[bool] = None,
                          diplomatic_foreign_citizen: Optional[bool] = None, diplomatic_family_lives_together: Optional[bool] = None,
                          prelim_other_deductions_2025: bool = False) -> bool:
    """НК ст. 417 п. 1 вводная часть: декларацию представляют физические лица - резиденты (resident, по умолчанию True:
    прежнее поведение; нерезидент по ст. 222 обязанности не имеет, False). НК ст. 417 п. 1: декларацию о доходах и имуществе подают, если выполнено одно из условий: пп. 1)-2) особый
    статус (special_status); пп. 3) получен доход, облагаемый самостоятельно (кроме ИП); пп. 4) деньги на счетах в иностранных
    банках на 31 декабря в сумме более 1000 МРП (foreign_account_amount); пп. 5) имущество, подлежащее регистрации, иностранные бумаги, золото; пп. 6) приобретено имущества более
    20 000 МРП; пп. 7) цифровые активы; пп. 8) доходы по шкале ст. 363 пп. 1) более 8500 МРП, кроме работника, у которого
    единственный доход у источника с ставкой 15%; пп. 9) дивиденды более 230 000 МРП.
    mrp: показатель на 31 декабря отчётного периода (на эту дату определяются пп. 4)-6), 8)-9)).
    Последний абзац п. 1: пп. 5) и 6) не применяются к исполняющему в текущем периоде обязанность подать декларацию об
    активах и обязательствах по ст. 422 (asset_declaration_filer).
    Пачка p15 (новые параметры только по имени; по умолчанию прежнее поведение; sources/nk/st_0417.txt:2-25, 34; st_0846.txt:2):
    year: отчётный год. founder_share, nko_founder: пп. 2) для учредителя (участника) и его супруга отдельно от special_status: основание
    при доле «более 10 процентов» и не для учредителей (участников) некоммерческих организаций (special_status остаётся для пп. 1) и
    руководителей). foreign_account_balances: {дата: остаток} по счетам в иностранных банках: для пп. 4) берётся остаток «по состоянию
    на 31 декабря» (последняя дата не позже 31.12.year) вместо foreign_account_amount. property_disposed: дата отчуждения имущества пп. 5):
    отчуждено до 31.12.year: на 31 декабря его нет, основания нет. asset_declaration_year: год, за который исполняется обязанность по
    ст. 422 (часть вторая п. 1: «в текущем отчетном периоде»; ст. 422 п. 6: декларация об активах подаётся один раз): флаг
    asset_declaration_filer освобождает только при asset_declaration_year == year (None: прежнее). acquisitions_excluded_derivatives:
    стоимость ПФИ, исполняемых приобретением или реализацией базового актива, входящая в acquisitions_total (пп. 6) их исключает).
    worker_agents_count, worker_line2_rate_applied: пп. 8) исключение только при доходе работника у одного источника (count == 1) и
    применённой ставке строки 2 (15%); None: признак входит во флаг worker_income_only_source_at_agent (прежнее).
    diplomatic_foreign_citizen, diplomatic_family_lives_together: п. 3 только для иностранных граждан и лиц без гражданства и членов
    их семей, «проживающих вместе с ними»: False отменяет освобождение по флагу diplomatic_exempt; None: прежнее.
    prelim_other_deductions_2025: ст. 846: заявление налоговому агенту о предварительной сумме прочих вычетов за 2025 год: при year == 2025
    декларация обязательна."""
    if prelim_other_deductions_2025 and year == 2025:   # НК ст. 846 (переходное положение, не через ст. 417)
        return True
    if not resident:           # НК ст. 417 п. 1 вводная часть: только резиденты
        return False
    if diplomatic_exempt and diplomatic_foreign_citizen is not False and diplomatic_family_lives_together is not False:
        return False           # НК ст. 417 п. 3: иностранные граждане и лица без гражданства из дипломатических представительств и члены семей
    dec31 = date(year, 12, 31)
    if foreign_account_balances is not None:             # НК ст. 417 п. 1 пп. 4): «по состоянию на 31 декабря»
        known = [d for d in foreign_account_balances if d <= dec31]
        foreign_account_amount = foreign_account_balances[max(known)] if known else 0.0
    if property_disposed is not None and property_disposed < dec31:   # НК ст. 417 п. 1 пп. 5): «по состоянию на 31 декабря»
        foreign_or_registered_property = False
    if asset_declaration_year is not None and asset_declaration_year != year:   # НК ст. 417 п. 1 ч. 2, ст. 422 п. 6
        asset_declaration_filer = False
    founder = founder_share is not None and founder_share > 0.10 and not nko_founder   # НК ст. 417 п. 1 пп. 2)
    if worker_agents_count is not None and worker_agents_count != 1:   # НК ст. 417 п. 1 пп. 8): «единственным источником»
        worker_income_only_source_at_agent = False
    if worker_line2_rate_applied is False:                             # пп. 8): «применена ставка ... в строке 2»
        worker_income_only_source_at_agent = False
    if special_status or founder or digital_assets or foreign_account_amount > FOREIGN_ACCOUNT_MRP * mrp:
        return True
    if foreign_or_registered_property and not asset_declaration_filer:
        return True
    if self_income_non_business > 0:
        return True
    acquisitions = acquisitions_total - max(acquisitions_excluded_derivatives, 0.0)   # НК ст. 417 п. 1 пп. 6)
    if acquisitions > ACQUISITION_THRESHOLD_MRP * mrp and not asset_declaration_filer:
        return True
    if worker_scale_income > INCOME_8500_MRP * mrp and not worker_income_only_source_at_agent:
        return True
    return dividends > DIVIDEND_FILING_MRP * mrp


def declaration_deadlines(year: int, kind: str = 'general', reading_64: str = 'B') -> dict:
    """НК ст. 418 п. 1, ст. 419 п. 1: декларация о доходах и имуществе до 15 сентября следующего года, налог не позднее
    десяти календарных дней после срока подачи. ст. 420 п. 2, ст. 421 п. 1: декларация ИП по предпринимательской
    деятельности до 31 марта следующего года, налог не позднее десяти календарных дней после срока подачи.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    from datetime import timedelta
    due = date(year + 1, 9, 15) if kind == 'general' else date(year + 1, 3, 31)
    return {'declaration': shift_64(due, reading_64), 'payment': shift_64(due + timedelta(days=10), reading_64)}


def self_declared_sale_applies(in_ip_or_practice_income: bool, in_self_employed_regime_income: bool,
                               payer_is_tax_agent: bool) -> bool:
    """НК ст. 407 п. 1: параграф применяется к доходу физлица от реализации товаров, работ, услуг, если доход не включён
    в доход ИП, ЧП или специального режима для самозанятых и получен от лица, не являющегося налоговым агентом."""
    return not in_ip_or_practice_income and not in_self_employed_regime_income and not payer_is_tax_agent


def must_file_declaration_3vl(self_income_non_business=0.0, worker_scale_income=0.0, worker_income_only_source_at_agent=False, dividends=0.0,
                              acquisitions_total=0.0, foreign_account_amount=0.0, foreign_or_registered_property=False, digital_assets=False,
                              special_status=False, mrp: int = 4325, asset_declaration_filer=False, diplomatic_exempt=False, resident=True):
    """НК ст. 417 п. 1, 3 (М-1): те же правила, что в must_file_declaration, но любой факт может быть None или UNKNOWN.
    Возвращает True, False или UNKNOWN. Установленное основание подачи даёт True, если не установлено освобождение п. 3;
    установленное освобождение даёт False; resident (НК ст. 417 п. 1 вводная часть): False даёт False, None или UNKNOWN
    дают UNKNOWN, если нет установленного освобождения; если ни одно основание не установлено и хоть один факт неизвестен: UNKNOWN."""
    from nk.core.tri import UNKNOWN, and3, or3

    def unk(x):
        return x is None or x is UNKNOWN

    def over(x, limit):
        return UNKNOWN if unk(x) else x > limit

    def not3(x):
        return UNKNOWN if unk(x) else (not x)

    grounds = or3(special_status, digital_assets, over(foreign_account_amount, FOREIGN_ACCOUNT_MRP * mrp),
                  and3(foreign_or_registered_property, not3(asset_declaration_filer)),
                  over(self_income_non_business, 0),
                  and3(over(acquisitions_total, ACQUISITION_THRESHOLD_MRP * mrp), not3(asset_declaration_filer)),
                  and3(over(worker_scale_income, INCOME_8500_MRP * mrp), not3(worker_income_only_source_at_agent)),
                  over(dividends, DIVIDEND_FILING_MRP * mrp))
    return and3(and3(not3(diplomatic_exempt), UNKNOWN if unk(resident) else resident), grounds)


def foreign_tax_credit_3vl(foreign_tax_paid: float, ipn_kz_on_foreign_income: float, has_document=UNKNOWN, due_abroad_by_treaty=UNKNOWN,
                           exempt_income=UNKNOWN, reduced_by_255=UNKNOWN):
    """Вариант foreign_tax_credit с «неизвестно» (М-1 часть 61, НК ст. 413 п. 1, ст. 346 п. 1-3): документ об уплате иностранного налога (has_document),
    освобождение дохода и уменьшение по ст. 255 (ст. 346 п. 2) по умолчанию не заданы (True, False, None или UNKNOWN), как в kpn/payment.foreign_tax_credit_3vl.
    Сумма налога, подлежащая уплате по международному договору (due_abroad_by_treaty, ст. 346 п. 3 пп. 2)): число, None (установлено, что предела по
    договору нет, как None в исходной функции) или UNKNOWN (по умолчанию: не установлено, есть ли такой предел и каков он). При незаданном пределе зачёт лежит от 0 до наименьшей из двух остальных сумм: исход известен, только если и без предела зачёт 0.
    Пример: уплачено 150 000, ИПН в РК с дохода 100 000, документ есть, исключений нет, предел по договору не задан: UNKNOWN (от 0 до 100 000;
    исходная функция дала бы 100 000); документа нет: 0.0 при любом остальном."""
    from ..kpn.payment import foreign_tax_credit_3vl as _kpn_credit_3vl
    if due_abroad_by_treaty is UNKNOWN:
        top = _kpn_credit_3vl(foreign_tax_paid, foreign_tax_paid, ipn_kz_on_foreign_income, has_document, exempt_income, reduced_by_255)
        return 0.0 if (top is not UNKNOWN and top == 0) else UNKNOWN
    treaty = foreign_tax_paid if due_abroad_by_treaty is None else due_abroad_by_treaty
    return _kpn_credit_3vl(foreign_tax_paid, treaty, ipn_kz_on_foreign_income, has_document, exempt_income, reduced_by_255)


def _cfc_kz_pp2_with_documents(d_income, kz_rate_pct, effective_rate_pct, dividends, applies_413_p2, documents):
    """НК ст. 414 п. 1 пп. 2) вместе с п. 2 (копии документов): без документов 0. С К-1.9 условие п. 2 проверяет сама cfc_kz_withholding_credit."""
    return cfc_kz_withholding_credit(d_income, kz_rate_pct, effective_rate_pct, dividends, applies_413_p2, documents)


def cfc_kz_withholding_credit_3vl(d_income: float, kz_rate_pct: float, effective_rate_pct: float, dividends=UNKNOWN, applies_413_p2=UNKNOWN, documents=UNKNOWN):
    """Вариант cfc_kz_withholding_credit с «неизвестно» (М-1 часть 61, НК ст. 414 п. 1 пп. 2), п. 2): доход в виде дивидендов (dividends), применение
    резидентом ст. 413 п. 2 (applies_413_p2) и наличие копий документов п. 2 (documents) по умолчанию не заданы (True, False, None или UNKNOWN).
    Условие п. 2 «Положения подпункта 1) или 2) пункта 1 настоящей статьи применяются при наличии у физического лица - резидента копий следующих
    документов» с К-1.9 проверяет и исходная функция (параметр documents, по умолчанию «да»): без документов 0. Перебор доопределений: исход известен, если он один (ставка Ск 10% и более, Ск не больше Сэ или нулевой доход: 0.0 при любых фактах).
    Пример: Д 1 000 000, Ск 8%, Сэ 5%, факты не заданы: UNKNOWN (исходная функция дала бы 30 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(_cfc_kz_pp2_with_documents, {'dividends': (True, False), 'applies_413_p2': (True, False), 'documents': (True, False)},
                     d_income=d_income, kz_rate_pct=kz_rate_pct, effective_rate_pct=effective_rate_pct, dividends=dividends,
                     applies_413_p2=applies_413_p2, documents=documents)


def cfc_kz_withholding_credit_pp1_3vl(kpn_withheld: float, kz_rate_pct: float, dividends=UNKNOWN, applies_413_p2=UNKNOWN, documents=UNKNOWN):
    """Вариант cfc_kz_withholding_credit_pp1 с «неизвестно» (М-1 часть 61, НК ст. 414 п. 1 пп. 1), п. 2): налог удержан с дивидендов (dividends), резидент
    применяет ст. 413 п. 2 (applies_413_p2), копии документов п. 2 есть (documents): по умолчанию не заданы (True, False, None или UNKNOWN).
    Перебор доопределений в cfc_kz_withholding_credit_pp1: ставка удержания 10% и более или удержанного налога нет: 0.0 при любых фактах.
    Пример: удержано 80 000 по ставке 8%, факты не заданы: UNKNOWN (исходная функция дала бы 80 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(cfc_kz_withholding_credit_pp1, {'dividends': (True, False), 'applies_413_p2': (True, False), 'documents': (True, False)},
                     kpn_withheld=kpn_withheld, kz_rate_pct=kz_rate_pct, dividends=dividends, applies_413_p2=applies_413_p2, documents=documents)


def cfc_kz_credit_414_3vl(kpn_withheld: float, d_income: float, kz_rate_pct: float, effective_rate_pct: float, dividends=UNKNOWN, applies_413_p2=UNKNOWN,
                          documents=UNKNOWN):
    """Вариант cfc_kz_credit_414 с «неизвестно» (М-1 часть 61, НК ст. 414 п. 1-2): сборка двух порядков («в одном из следующих порядков»); дивиденды,
    применение ст. 413 п. 2 и копии документов по умолчанию не заданы (True, False, None или UNKNOWN). Перебор доопределений в cfc_kz_credit_414:
    исход известен, если он один. Применение ст. 413 п. 2 не задано, остальное установлено: исход известен, только если пп. 1) и пп. 2) дают одну сумму.
    Пример: удержано 80 000, Д 1 000 000, Ск 8%, Сэ 5%, не дивиденды, документы есть, применение ст. 413 п. 2 не задано: UNKNOWN (80 000 по пп. 1)
    или 30 000 по пп. 2); исходная функция дала бы 80 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(cfc_kz_credit_414, {'dividends': (True, False), 'applies_413_p2': (True, False), 'documents': (True, False)},
                     kpn_withheld=kpn_withheld, d_income=d_income, kz_rate_pct=kz_rate_pct, effective_rate_pct=effective_rate_pct,
                     dividends=dividends, applies_413_p2=applies_413_p2, documents=documents)
