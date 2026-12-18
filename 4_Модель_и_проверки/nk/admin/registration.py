"""НК ст. 94-109: налоговая регистрация: сроки, предельный порог оборота, реестр бездействующих налогоплательщиков, принудительное прекращение деятельности."""
import calendar
from datetime import date, timedelta
from typing import Callable
from nk.admin.closure import add_workdays

THRESHOLD_MRP = 10000        # ст. 99 п. 4 пп. 2): предельный порог оборота
DORMANT_MONTHS = 12          # ст. 108 п. 1
FORCED_CLOSURE_DEBT_MRP = 6  # ст. 109 п. 1 пп. 9)
EXCISE_NONFILING_MONTHS = 3  # ст. 105 п. 3 пп. 3)


def turnover_threshold(mrp: float = 4325.0) -> float:
    """НК ст. 99 п. 4 пп. 2): предельный порог оборота 10 000 МРП на 1 января финансового года (43 250 000 тг на 2026 год)."""
    return THRESHOLD_MRP * mrp


VAT_NOT_REGISTERED_SUBJECTS = ('state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual')   # ст. 99 п. 3 пп. 1)-5)


def vat_turnover_start(kind: str, event: date, year: int) -> date:
    """НК ст. 101 п. 2: оборот для порога определяется: пп. 1) с даты государственной (учётной) регистрации - вновь созданное юридическое лицо-резидент, структурное подразделение
    нерезидента ('new_legal_entity'); пп. 2) с даты постановки на учёт ИП - физлицо, вновь вставшее на учёт ИП ('new_ip'); пп. 3) с даты перехода на общеустановленный порядок -
    применявший специальный налоговый режим ('from_special_regime'); пп. 4) с 1 января текущего календарного года - иной налогоплательщик ('other')."""
    if kind in ('new_legal_entity', 'new_ip', 'from_special_regime'):
        return event
    if kind == 'other':
        return date(year, 1, 1)
    raise ValueError(kind)


def vat_registration_required(subject: str, turnover_p1_449: float, turnover_p2_449: float, mrp: float = 4325.0) -> bool:
    """НК ст. 99 п. 3, п. 4, ст. 101 п. 1: обязательной постановке на учёт плательщика НДС подлежит налогоплательщик, оборот которого превышает предельный порог 10 000 МРП на 1 января
    финансового года (п. 4 пп. 2)). Не подлежат: государственное учреждение, структурное подразделение юридического лица-резидента, лицо, занимающееся частной практикой, применяющий
    специальный налоговый режим, физическое лицо (п. 3 пп. 1)-5)). Оборот (п. 4 пп. 1)) = обороты пп. 1) и 2) п. 1 ст. 449 (пп. 1): облагаемый оборот по реализации; пп. 2): оборот плательщика НДС при приобретении работ, услуг от нерезидента по ст. 454)
    нарастающим итогом с даты по ст. 101 п. 2 (vat_turnover_start)."""
    if subject in VAT_NOT_REGISTERED_SUBJECTS:
        return False
    return (turnover_p1_449 + turnover_p2_449) > turnover_threshold(mrp)


def vat_registration_deadline(exceeded: date, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 101 п. 3: налоговое заявление о постановке плательщика НДС на учёт подаётся при превышении предельного порога оборота, не позднее пяти рабочих дней со дня превышения."""
    return add_workdays(exceeded, 5, is_workday)


def _add_months(d: date, n: int) -> date:
    """Месяц спустя: день сохраняется, при отсутствии такого дня последний день месяца (31.01.2028 + 1 = 29.02.2028)."""
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _next_workday(d: date, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 64 п. 2 ч. 2: если последний день срока нерабочий, срок оканчивается в ближайший следующий рабочий день."""
    while not is_workday(d):
        d += timedelta(days=1)
    return d


# ст. 104 п. 1: виды деятельности (activity в registration_deadline): пп. 1) 'petrol_production', пп. 2) 'petrol_sale', пп. 3) 'alcohol_production',
# пп. 4) 'alcohol_sale', пп. 5) 'tobacco_production' и 'tobacco_wholesale', пп. 6) 'gambling', пп. 7) 'excise_assembly', пп. 8) 'ecommerce'.
ACTIVITY_KINDS_104 = ('petrol_production', 'petrol_sale', 'alcohol_production', 'alcohol_sale', 'tobacco_production', 'tobacco_wholesale', 'gambling',
                      'excise_assembly', 'ecommerce')
# ст. 104 п. 4: учёт на основании уведомления только по пп. 1), 2), 5) (кроме производства табачных изделий), 6)-8); остальные (п. 3) по лицензии, срока п. 5 нет.
ACTIVITY_NOTICE_104 = ('petrol_production', 'petrol_sale', 'tobacco_wholesale', 'gambling', 'excise_assembly', 'ecommerce')


def registration_deadline(kind: str, event: date, is_workday: Callable[[date], bool] | None = None, founder_vat_payer: bool = True,
                          personnel_over_183_days: bool = False, activity: str | None = None, notice: str = 'start',
                          termination_reading: str = 'A') -> date | None:
    """Сроки регистрации: 'nonresident_pe' (ст. 95 п. 2 пп. 1), 2), 5)): 30 календарных дней со дня начала деятельности или решения о месте эффективного управления;
    'nonresident_insurer_agent' (ст. 95 п. 2 пп. 4)): 30 календарных дней с даты начала деятельности, определённой по п. 2 ст. 231; 'trust_manager' (ст. 101 п. 5 пп. 1)): пять рабочих
    дней с даты договора доверительного управления (при плательщике НДС - учредителе); 'ip_change' (ст. 97 п. 3): 10 рабочих дней со дня изменения данных;
    'foreign_company_letter' (ст. 102 п. 3): один месяц с даты первого платежа покупателя; 'foreign_company_change' (ст. 102 п. 3 ч. 2): 10 рабочих дней;
    'activity_notice' (ст. 104 п. 5): не позднее трёх рабочих дней ДО начала отдельного вида деятельности (дата начала event). Календарные сроки, последний день которых нерабочий,
    переносятся на ближайший рабочий (ст. 64 п. 2 ч. 2): 27.02.2026 + 30 = 29.03.2026 (вс) -> 30.03.2026.
    Ст. 95 п. 2 «до» события (последний день: накануне event, переноса по ст. 64 п. 2 нет, он вёл бы за событие): 'nonresident_property_agent' (пп. 3)), 'nonresident_bank_account'
    (пп. 6)), 'nonresident_subsoil_shares' (пп. 7)); обязанность без срока (None): 'nonresident_securities_681' (пп. 8)), 'diplomatic_mission' (пп. 9)).
    personnel_over_183_days (ст. 95 п. 2 пп. 4), исключение): деятельность через персонал нерезидента более 183 дней в 12 месяцев под пп. 4) не подпадает: None (срок по иному
    подпункту определяет вызывающий). founder_vat_payer (ст. 101 п. 5): False - учредитель (выгодоприобретатель) не плательщик НДС, срок пп. 1) от договора не действует,
    постановка по общим правилам статьи (пп. 2), срок п. 3 от дня превышения порога): None. activity (ст. 104 п. 1, ACTIVITY_KINDS_104): None - вид не указан (прежний
    расчёт); виды, по которым учёт не по уведомлению (п. 4: пп. 3), 4), производство табачных изделий): None. notice (ст. 104 п. 4, 5): 'start' - уведомление о начале;
    'termination' - о прекращении, развилка Р3.9-A35: termination_reading 'A' (по умолчанию) срока в Кодексе нет, None; 'B' три рабочих дня до прекращения (event).
    Календарь по умолчанию: nk.core.calendar.is_workday (праздники и переносы по закону о праздниках); время окончания последнего дня (ст. 64 п. 2 пп. 1), 2)) дата не передаёт."""
    if is_workday is None:
        from nk.core.calendar import is_workday   # ст. 64 п. 2 ч. 2: нерабочие дни с праздниками, не только суббота и воскресенье
    wd0 = is_workday
    if kind in ('nonresident_property_agent', 'nonresident_bank_account', 'nonresident_subsoil_shares'):
        return event - timedelta(days=1)      # ст. 95 п. 2 пп. 3), 6), 7): «до приобретения (реализации)», «до открытия», «до приобретения акций, долей»
    if kind in ('nonresident_securities_681', 'diplomatic_mission'):
        return None                           # ст. 95 п. 2 пп. 8), 9): обязанность есть, срока в норме нет
    if kind == 'nonresident_insurer_agent' and personnel_over_183_days:
        return None                           # ст. 95 п. 2 пп. 4): «за исключением деятельности, осуществляемой через работников ... более ста восьмидесяти трех»
    if kind in ('nonresident_pe', 'nonresident_insurer_agent'):
        return _next_workday(event + timedelta(days=30), wd0)
    if kind == 'foreign_company_letter':
        return _next_workday(_add_months(event, 1), wd0)
    if kind == 'trust_manager':
        if not founder_vat_payer:
            return None                       # ст. 101 п. 5 пп. 2): «в иных случаях ... в соответствии с положениями настоящей статьи»
        return add_workdays(event, 5, wd0)
    wd = is_workday
    if kind in ('ip_change', 'foreign_company_change'):
        return add_workdays(event, 10, wd)
    if kind == 'activity_notice':
        if activity is not None and activity not in ACTIVITY_KINDS_104:
            raise ValueError(f'activity: {activity!r}, допустимо {ACTIVITY_KINDS_104} или None')
        if notice not in ('start', 'termination'):
            raise ValueError(f"notice: {notice!r}, допустимо 'start', 'termination'")
        if termination_reading not in ('A', 'B'):
            raise ValueError(f"termination_reading: {termination_reading!r}, допустимо 'A', 'B'")
        if activity is not None and activity not in ACTIVITY_NOTICE_104:
            return None                       # ст. 104 п. 4: уведомление только по пп. 1), 2), 5) (кроме производства табачных изделий), 6)-8)
        if notice == 'termination' and termination_reading == 'A':
            return None                       # Р3.9-A35 вариант А: срок п. 5 отсчитан только «до начала осуществления»
        d, k = event, 0
        while k < 3:
            d -= timedelta(days=1)
            if wd(d):
                k += 1
        return d
    raise ValueError(kind)


DORMANT_SUBJECTS = ('legal_entity_resident', 'nonresident_permanent_establishment', 'nonresident_structural_unit', 'individual_entrepreneur')   # ст. 108 п. 1 ч. 3


def is_dormant(months_since_last_report: int, subject: str = 'legal_entity_resident', reporting_suspended: bool = False) -> bool:
    """НК ст. 108 п. 1: в реестр бездействующих налогоплательщиков включается налогоплательщик, самостоятельно не представляющий налоговую отчётность в течение 12 месяцев после
    представления последней отчётности. Ч. 3: положения применяются к юридическому лицу-резиденту, юридическому лицу-нерезиденту, осуществляющему деятельность через постоянное учреждение или
    структурное подразделение, индивидуальному предпринимателю (subject из DORMANT_SUBJECTS), кроме налогоплательщиков, приостановивших представление отчётности по Кодексу (reporting_suspended)."""
    if subject not in DORMANT_SUBJECTS or reporting_suspended:
        return False
    return months_since_last_report >= DORMANT_MONTHS


def excise_nonfiling_deregistration(months_after_deadline: int) -> bool:
    """НК ст. 105 п. 3 пп. 3): снятие с учёта налогоплательщика, осуществляющего виды деятельности ст. 104 п. 1 пп. 1), 2), 3), 5), 7), при непредставлении декларации по акцизу
    в течение трёхмесячного периода со дня, следующего за днём срока её представления."""
    return months_after_deadline >= EXCISE_NONFILING_MONTHS


def forced_closure_debt_condition(debt: float, mrp: float = 4325.0) -> bool:
    """НК ст. 109 п. 1 пп. 9): принудительное прекращение деятельности возможно при отсутствии задолженности по налогам и платежам, таможенным платежам и налогам свыше 6 МРП
    на 1 января финансового года (одно из девяти условий, остальные процедурные)."""
    return debt <= FORCED_CLOSURE_DEBT_MRP * mrp
