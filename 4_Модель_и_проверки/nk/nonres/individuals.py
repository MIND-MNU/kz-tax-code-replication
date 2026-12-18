"""Физические лица-нерезиденты: ИПН у источника, иностранный персонал, трудовые иммигранты, декларации (НК ст. 692-697)."""
from datetime import date, timedelta
from typing import Optional
from nk.nonres.rates import tax_at_source
from nk.nonres.withholding import month_end_plus_25
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325
IMMIGRANT_MIN_MRP = 40         # ст. 696 п. 1 пп. 1)
IMMIGRANT_ALLOWANCE_MRP = 14   # ст. 696 п. 2
FOREIGN_STAFF_UNDOCUMENTED_SHARE = 0.80   # ст. 693 п. 3


GROUPS_692 = ('art692_p3', 'other')
ASTANA_HUB_WORKER_UNTIL = 2029   # НК ст. 848 п. 2 пп. 3) (sources/nk/st_0848.txt строка 8): пп. 3) ст. 429 действует до 01.01.2029


def source_tax_individual(income: float, group: str, ytd_before: float = 0.0, mrp: int = MRP_2026, astana_hub_worker: bool = False,
                          threshold_reading: str = 'A', directed_by_unregistered_nonresident: bool = False, **kw) -> Optional[float]:
    """НК ст. 692 п. 1, 3: ИПН у источника с дохода физлица-нерезидента без вычетов. group: 'art692_p3' (трудовой договор с резидентом или нерезидентом-работодателем, материальная выгода
    от работодателя, гонорары и выплаты членам органа управления, надбавки за проживание, страховая выплата по пенсионному аннуитету, пенсионные выплаты НПФ-резидента):
    ставка ст. 682 п. 1 пп. 8) (10% до 8 500 МРП включительно, свыше налог с 8 500 МРП + 15%); 'other' (категории ст. 682, kw: category); иное значение group: ValueError.
    kw (haven, treaty_rate, year и прочие параметры tax_at_source) передаются в ставку ст. 682 и для 'art692_p3': п. 1 ст. 682 действует, «если иное не установлено пунктом 2»
    (лицо льготного государства 20%), и ставка международного договора применяется ко всему п. 1, в том числе к пп. 8).
    ytd_before: доход с начала года у того же агента. Развилка Р2-3-3 (docs/v2/razvilki.md): threshold_reading 'A' (по умолчанию): порог 8 500 МРП нарастающим итогом
    за налоговый период (ytd_before учитывается); 'B': порог к каждой выплате отдельно (ytd_before не учитывается); иное значение: ValueError.
    astana_hub_worker: работник участника «Астана Хаб» (ст. 692 п. 1 исключает доходы п. 4 ст. 738; ст. 429 пп. 3)): доход работника (group 'art692_p3') уменьшается, налог 0;
    уменьшение касается только «дохода работника» (ст. 429, вводная часть) и действует до 01.01.2029 (ст. 848 п. 2 пп. 3)); год берётся из kw['year'] (по умолчанию 2026).
    directed_by_unregistered_nonresident: доход ст. 693 п. 1 (иностранец, направленный нерезидентом, не зарегистрированным налогоплательщиком): ст. 692 п. 1 его исключает,
    база по ст. 693 п. 3 (art693_taxable_income, art693_tax): функция возвращает None."""
    if group not in GROUPS_692:
        raise ValueError(f'group: одно из {GROUPS_692}, получено {group!r}')
    if threshold_reading not in ('A', 'B'):
        raise ValueError(f"threshold_reading: 'A' или 'B', получено {threshold_reading!r}")
    if directed_by_unregistered_nonresident:    # НК ст. 692 п. 1: «за исключением доходов, указанных в пункте 1 статьи 693»
        return None
    if astana_hub_worker and group == 'art692_p3' and kw.get('year', 2026) < ASTANA_HUB_WORKER_UNTIL:
        return 0.0    # ст. 429 пп. 3): доход работника участника «Астана Хаб» уменьшается
    rest = {k: v for k, v in kw.items() if k != 'category'}
    if group == 'art692_p3':
        before = ytd_before if threshold_reading == 'A' else 0.0
        return tax_at_source('art693_p3', before + income, mrp=mrp, **rest) - tax_at_source('art693_p3', before, mrp=mrp, **rest)
    return tax_at_source(kw.get('category', 'other'), income, mrp=mrp, **rest)


def source_withholding_deadline(withhold_date: date) -> date:
    """НК ст. 692 п. 5, 6: удержание не позднее дня выплаты; перечисление до 25 числа месяца, следующего за месяцем, в котором налог подлежит удержанию (п. 8 часть последняя: то же)."""
    return month_end_plus_25(withhold_date)


def fx_to_tenge(amount_fc: float, official_rate_on_payment_day: float) -> float:
    """НК ст. 692 п. 7 и ст. 693 п. 6: доход в иностранной валюте пересчитывается по официальному курсу на дату выплаты."""
    return amount_fc * official_rate_on_payment_day


def foreign_staff_base(staff_incomes_by_documents: Optional[float], payment_to_legal_entity: float, reading: str = 'A') -> Optional[float]:
    """НК ст. 692 п. 8 часть третья, ст. 226 п. 2 пп. 2): иностранный персонал, предоставленный нерезидентом без образования ПУ: база определяется агентом по документам нерезидента;
    удержание при выплате юрлицу-нерезиденту за услуги по предоставлению персонала; ставка пп. 8) п. 1 ст. 682 без вычетов (art693_tax). Нет документов: развилка Р2-3-22, находка Н2.3-33:
    А (по умолчанию): 80% выплаты по аналогии со ст. 693 п. 3; Б ('B'): правила на случай непредставления документов в п. 8 нет, база не определена (возвращается None;
    агент облагает всю выплату по ст. 682 как доход юрлица-нерезидента либо персонал платит сам по ст. 695). Пример: выплата 10 000 000 без документов: А 8 000 000, Б None."""
    if staff_incomes_by_documents is not None:
        return max(staff_incomes_by_documents, 0.0)
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    return payment_to_legal_entity * FOREIGN_STAFF_UNDOCUMENTED_SHARE if reading == 'A' else None


def art693_taxable_income(payment_to_entity: float, documented_income_presented: Optional[float] = None, benefit_from_non_employer_in_contract: float = 0.0,
                            all_documents_presented: bool = False, reading: str = 'A') -> float:
    """НК ст. 693 п. 3: база. Документы представлены полностью: доход по документам. Не представлены: 80% суммы, подлежащей выплате юрлицу-нерезиденту, равными долями на всех иностранцев;
    «при этом доход, указанный в настоящем пункте, подлежит уменьшению на сумму» дохода по документам (ч. 3 п. 3) и материальной выгоды от не-работодателя по договору. Развилка Р2-3-11, Н2.3-8:
    А (по умолчанию): доход по документам частично представленных документов облагается отдельно, недокументированная часть = 80% минус он; общая база = недокументированная часть + доход по документам.
    Б: доход по документам только уменьшает 80% и отдельно не прибавляется: база = 80% минус документы минус выгода.
    Пример: выплата 10 000 000, документы по двум иностранцам на 2 000 000: А 6 000 000 + 2 000 000 = 8 000 000 (налог 800 000); Б 6 000 000 (налог 600 000)."""
    docs = max(documented_income_presented or 0.0, 0.0)
    if all_documents_presented:
        return docs
    undoc = max(payment_to_entity * FOREIGN_STAFF_UNDOCUMENTED_SHARE - docs - max(benefit_from_non_employer_in_contract, 0.0), 0.0)
    return undoc + docs if reading == 'A' else undoc


def art693_per_person(taxable_total: float, staff_count: int, documented_staff_count: int = 0, reading: str = 'A') -> float:
    """НК ст. 693 п. 3 часть вторая: «распределяется равными долями на всех иностранных граждан и лиц без гражданства». Развилка Р2-3-11 (вторая часть): А (по умолчанию): делится на всех
    (staff_count); Б ('B'): только на иностранцев без документов (staff_count - documented_staff_count). Пример: недокументированная часть 6 000 000, четыре иностранца, документы по двум:
    А 1 500 000 на человека, Б 3 000 000 на каждого из двух без документов."""
    n = staff_count if reading == 'A' else staff_count - documented_staff_count
    return taxable_total / n if n > 0 else 0.0


def art693_applies(is_employee_or_contractor: bool, permanently_present: bool, para8_art692: bool = False) -> bool:
    """НК ст. 693 п. 1 часть третья: порядок применяется (кроме п. 8 ст. 692) при одновременном: работник или подрядчик (субподрядчик) нерезидента, не зарегистрированного налогоплательщиком РК,
    либо работник подрядчика; признан постоянно пребывающим (ст. 222 п. 2 пп. 1): 183 дня). Иначе материальная выгода от не-работодателя облагается по ставке ст. 682."""
    return is_employee_or_contractor and permanently_present and not para8_art692


def nonresident_unregistered_for_693(registered_taxpayer: bool, registered_only_for_bank_account_or_art687: bool = False) -> bool:
    """НК ст. 693 п. 1 часть вторая: не зарегистрированным налогоплательщиком признаётся и юрлицо-нерезидент, зарегистрированное в связи с открытием текущего счёта в банках-резидентах и (или) в связи
    с обязательствами по ст. 687."""
    return (not registered_taxpayer) or registered_only_for_bank_account_or_art687


def art693_tax(base: float, ytd_before: float = 0.0, mrp: int = MRP_2026) -> float:
    """НК ст. 693 п. 3, ст. 682 п. 1 пп. 8): ставка 10% до 8 500 МРП включительно, свыше налог с 8 500 МРП + 15% (нарастающим итогом за год)."""
    return tax_at_source('art693_p3', ytd_before + base, mrp=mrp) - tax_at_source('art693_p3', ytd_before, mrp=mrp)


def quarterly_report_deadline(quarter: int, year: int, reading_64: str = 'B') -> date:
    """НК ст. 694: декларация по ИПН и СН представляется агентом ежеквартально не позднее 15 числа второго месяца, следующего за кварталом (за IV квартал: 15 февраля).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 2, 15) if quarter == 4 else date(year, quarter * 3 + 2, 15), reading_64)


# --- ст. 695 ---
def self_assessed_tax(income: float, category: str = 'other', **kw) -> float:
    """НК ст. 695 п. 2: доходы физлица-нерезидента из источников в РК от лица, не являющегося налоговым агентом: ставка ст. 682 к начисленной сумме без вычетов."""
    return tax_at_source(category, income, **kw)


def self_assessed_payment_deadline(declaration_deadline: date, reading_64: str = 'B') -> date:
    """НК ст. 695 п. 3: самостоятельная уплата не позднее десяти календарных дней после срока декларации о доходах и имуществе за период.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(declaration_deadline + timedelta(days=10), reading_64)


# --- ст. 696 ---
def immigrant_min_income(months: int, mrp: int = MRP_2026) -> float:
    """НК ст. 696 п. 1 пп. 1): минимальный облагаемый доход: 40 МРП на 1 января финансового года за каждый месяц периода, указанного в заявлении на разрешение."""
    return IMMIGRANT_MIN_MRP * mrp * max(months, 0)


def immigrant_excess(income_by_permit_period: float, months: int, mrp: int = MRP_2026) -> float:
    """НК ст. 696 п. 1 пп. 2), п. 2: облагаемое превышение = доходы за период минус минимальный облагаемый доход минус 14 МРП за каждый месяц; при отрицательном результате превышения нет."""
    return max(income_by_permit_period - immigrant_min_income(months, mrp) - IMMIGRANT_ALLOWANCE_MRP * mrp * months, 0.0)


def immigrant_tax(income_by_permit_period: float, months: int, mrp: int = MRP_2026, rate: float = 0.20) -> dict:
    """НК ст. 696: ИПН трудового иммигранта-нерезидента: с минимального облагаемого дохода (уплата до получения или продления разрешения, п. 3) и с превышения (за налоговый период, п. 4).
    Ставка в ст. 696 не указана: по умолчанию 20% по ст. 682 п. 1 пп. 1) (Р2-3-4).
    Функция для нерезидента (пребывание менее 183 дней, ст. 222 п. 2 пп. 1)); иммигрант, пребывающий не менее 183 дней в любом последовательном 12-месячном периоде, резидент (ст. 373, ст. 412 п. 4), не ст. 696.
    Пример: 5 месяцев, доход 2 500 000: минимум 865 000, превышение 2 500 000 - 865 000 - 302 750 = 1 332 250; налог 173 000 + 266 450 = 439 450."""
    mn = immigrant_min_income(months, mrp)
    ex = immigrant_excess(income_by_permit_period, months, mrp)
    return {'min_income': mn, 'excess': ex, 'tax_min': mn * rate, 'tax_excess': ex * rate, 'total': (mn + ex) * rate}


def immigrant_refund(paid_on_min_income: float, computed_tax_on_actual_income: float) -> dict:
    """НК ст. 696 п. 5: если уплаченный налог с минимального дохода превышает налог, исчисленный с дохода за период, превышение не является излишне уплаченным и не подлежит возврату
    и зачёту. Возвращает (к доплате, потеря)."""
    return {'to_pay': max(computed_tax_on_actual_income - paid_on_min_income, 0.0), 'lost': max(paid_on_min_income - computed_tax_on_actual_income, 0.0)}


def immigrant_excess_payment_deadline(declaration_deadline: date, reading_64: str = 'B') -> date:
    """НК ст. 696 п. 4: уплата налога с превышения не позднее десяти календарных дней после срока декларации о доходах и имуществе (по месту пребывания).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(declaration_deadline + timedelta(days=10), reading_64)


# --- ст. 697 ---
def individual_declaration_deadline(year: int, departed: Optional[date] = None, returned_before_july1: bool = False, immigrant: bool = False,
                                    uses_right: bool = False, reading_140: str = 'B', reading_64: str = 'B') -> date:
    """НК ст. 697 п. 1, 2: срок декларации о доходах и имуществе: по умолчанию не позднее 1 июля года, следующего за отчётным (п. 1 ч. 1, п. 2 ч. 2).
    п. 1 ч. 2: при выезде в течение периода без въезда до 1 июля нерезидент ВПРАВЕ представить декларацию и уплатить налог в течение текущего периода (за период с начала года
    до выезда): это право, срок остаётся 1 июля; uses_right=True (право использовано) даёт дату выезда (досрочная подача), иначе 1 июля.
    п. 2 ч. 3: трудовой иммигрант (пп. 24) п. 1 ст. 679) при выезде в течение периода ОБЯЗАН подать до даты выезда (immigrant=True, оговорки о возврате нет).
    Развилка Р3.9-140 (Е4-14, строка B 140): «до даты выезда» у трудового иммигранта. reading_140='B' (по умолчанию, прежнее поведение): день выезда входит в срок;
    reading_140='A': последний день срока канун выезда. От этого дня ст. 696 п. 4 считает десять календарных дней уплаты (immigrant_excess_payment_deadline).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if reading_140 not in ('A', 'B'):
        raise ValueError(reading_140)
    if immigrant and departed is not None:
        return departed - timedelta(days=1) if reading_140 == 'A' else departed
    if uses_right and departed is not None and not returned_before_july1:
        return departed
    return shift_64(date(year + 1, 7, 1), reading_64)


def immigrant_declaration_required(computed_tax: float, paid_on_min_income: float) -> bool:
    """НК ст. 697 п. 2: декларацию представляет трудовой иммигрант-нерезидент (пп. 24) п. 1 ст. 679), если исчисленный налог за период превышает налог, уплаченный с минимального облагаемого
    дохода; срок 1 июля; при выезде в течение периода: до даты выезда."""
    return computed_tax > paid_on_min_income
