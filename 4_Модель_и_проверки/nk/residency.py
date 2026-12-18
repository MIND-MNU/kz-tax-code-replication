"""Резидентство и объём налогообложения (НК ст. 221-225, 232). Постоянные учреждения нерезидентов (ст. 226-231) вне первой волны."""
from datetime import date, timedelta

PERMANENT_STAY_DAYS = 183           # ст. 222 п. 2 пп. 1)
PERMANENT_STAY_DAYS_AIFC = 90       # ст. 222 п. 2 пп. 2): инвестиционный резидент МФЦА


# --- ст. 221 ---
def taxed_in_kz(resident: bool, source_in_kz: bool, pe_activity_related: bool = False, has_pe: bool = False) -> bool:
    """НК ст. 221 п. 1-2: резидент платит с доходов из источников в РК и за её пределами; нерезидент с доходов из источников в РК; нерезидент с постоянным
    учреждением также с доходов из-за пределов РК, связанных с деятельностью этого учреждения."""
    if resident:
        return True
    if source_in_kz:
        return True
    return has_pe and pe_activity_related


# --- ст. 222 ---
def days_in_kz_12_months(stays: list[tuple[date, date]], period_end: date) -> int:
    """НК ст. 222 п. 2: число дней в РК (включая дни приезда и отъезда) за последовательные двенадцать месяцев, оканчивающихся в налоговом периоде
    (period_end): окно (period_end - 12 месяцев, period_end]. stays: интервалы пребывания (приезд, отъезд) включительно."""
    try:
        start = period_end.replace(year=period_end.year - 1)
    except ValueError:
        start = period_end.replace(year=period_end.year - 1, day=28)
    start = start + timedelta(days=1)
    total = 0
    for a, b in stays:
        lo, hi = max(a, start), min(b, period_end)
        if hi >= lo:
            total += (hi - lo).days + 1
    return total


def max_days_in_kz(stays: list[tuple[date, date]], year: int) -> int:
    """НК ст. 222 п. 2: «в любом последовательном двенадцатимесячном периоде, оканчивающемся в данном налоговом периоде»: максимум числа дней в РК по всем окнам,
    оканчивающимся в каждый день года. Пример: в РК 01.03.2025-31.10.2025 (245 дней), в 2026 ни дня: окно, оканчивающееся 01.01.2026, даёт 245 (>= 183), лицо резидент за 2026,
    хотя `days_in_kz_12_months(..., 31.12.2026)` = 0 (см. находку в docs/nahodki.md)."""
    d, end = date(year, 1, 1), date(year, 12, 31)
    best = 0
    while d <= end:
        best = max(best, days_in_kz_12_months(stays, d))
        d += timedelta(days=1)
    return best


def permanent_stay(days: int, aifc_investment_resident: bool = False) -> bool:
    """НК ст. 222 п. 2: не менее 183 календарных дней; для инвестиционного резидента МФЦА не менее 90."""
    return days >= (PERMANENT_STAY_DAYS_AIFC if aifc_investment_resident else PERMANENT_STAY_DAYS)


def center_of_interests_in_kz(citizen_or_permit: bool, relatives_in_kz: bool | None, housing_available: bool) -> bool:
    """НК ст. 222 п. 3: три условия одновременно: гражданство, разрешение на проживание или вид на жительство; супруг и (или) близкие родственники
    проживают в РК (при их наличии: None, если родственников нет); доступное для проживания недвижимое имущество в РК."""
    return citizen_or_permit and (relatives_in_kz is None or relatives_in_kz) and housing_available


SPECIAL_RESIDENT_CASES = {'state_secondment', 'transport_crew', 'military_abroad', 'state_property_abroad', 'study_treatment_abroad', 'teacher_scientist_abroad'}


def special_resident(case: str, citizen_or_applicant: bool) -> bool:
    """НК ст. 222 п. 4: независимо от времени проживания резидент: командированный органами власти (и члены семьи), член экипажа при регулярных
    международных перевозках, военнослужащий за рубежом, работающий на объекте собственности РК за рубежом, находящийся за рубежом для обучения или лечения,
    преподаватель и научный работник на период услуг (работ); только гражданин РК или подавший заявление о гражданстве или о постоянном проживании."""
    if case not in SPECIAL_RESIDENT_CASES:
        raise ValueError(case)
    return citizen_or_applicant


def individual_resident(days_12m: int, citizen_or_permit: bool = False, relatives_in_kz: bool | None = None, housing_available: bool = False,
                        aifc_investment_resident: bool = False, special_case: str | None = None, citizen_or_applicant: bool = False) -> bool:
    """НК ст. 222 п. 1: резидент при постоянном пребывании (п. 2) или центре жизненных интересов в РК (п. 3), либо по специальным случаям п. 4."""
    if special_case is not None and special_resident(special_case, citizen_or_applicant):
        return True
    return permanent_stay(days_12m, aifc_investment_resident) or center_of_interests_in_kz(citizen_or_permit, relatives_in_kz, housing_available)


# --- ст. 223 ---
def legal_entity_resident(created_in_kz: bool, effective_management_in_kz: bool = False) -> bool:
    """НК ст. 223 п. 1: резидент: создано по праву РК, либо по праву иностранного государства, но место эффективного управления (место проведения
    собрания фактического органа управления, п. 2) в РК."""
    return created_in_kz or effective_management_in_kz


# --- ст. 224 ---
def confirmation_period(kind: str, event_date: date | None = None, year: int | None = None, registration_date: date | None = None) -> tuple[date, date]:
    """НК ст. 224 п. 3: период подтверждения резидентства: 'individual_event' с даты случая до конца того календарного года (пп. 1)); 'calendar_year' за
    календарный год (пп. 2), 3)); 'legal_first_year' с даты регистрации до конца года (пп. 4))."""
    if kind == 'individual_event':
        return event_date, date(event_date.year, 12, 31)
    if kind == 'calendar_year':
        return date(year, 1, 1), date(year, 12, 31)
    if kind == 'legal_first_year':
        return registration_date, date(registration_date.year, 12, 31)
    raise ValueError(kind)


def confirmation_year_allowed(year: int, current_year: int) -> bool:
    """НК ст. 224 п. 4: резидентство подтверждается за прошедший и (или) текущий календарные годы."""
    return year <= current_year


# --- ст. 225 ---
def nonresident(resident_by_code: bool, resident_by_treaty: bool = True) -> bool:
    """НК ст. 225 п. 1: нерезидент не является резидентом по Кодексу или международному договору об избежании двойного налогообложения."""
    return not (resident_by_code and resident_by_treaty)


# --- ст. 232: сроки процедуры взаимного согласования ---
def mutual_agreement_deadlines(application: date) -> dict:
    """НК ст. 232 п. 4, 5: отказ в принятии заявления в пять рабочих дней (приближённо: пять дней без выходных не считаем), рассмотрение сорок пять
    календарных дней со дня получения."""
    return {'refusal_to_accept_working_days': 5, 'review_until': application + timedelta(days=45)}


# --- М-1: третье значение «неизвестно» (docs/v4/m1_neizvestno.md); None на входе = факт не задан ---
def individual_resident_3vl(days_12m: int | None, citizen_or_permit: bool | None, relatives_in_kz, housing_available: bool | None,
                            aifc_investment_resident: bool | None = False, special_case: str | None = 'нет',
                            citizen_or_applicant: bool | None = False):
    """НК ст. 222 п. 1-4 с третьим значением. special_case: случай п. 4 (SPECIAL_RESIDENT_CASES), 'нет' (по умолчанию): случая п. 4 нет, None: не задано;
    citizen_or_applicant: гражданин РК или подавший заявление (п. 4 ч. 2), None: не задано. Случай п. 4 при гражданстве или заявлении даёт True независимо
    от остальных критериев; при незаданном случае и не точно «нет» гражданства исход «нерезидент» не следует из нормы: UNKNOWN.
    Основания п. 1-3. relatives_in_kz: True/False, либо 'нет родственников' (родственников нет, условие п. 3 пп. 2 не применяется),
    либо UNKNOWN/None: не известно. Резидент, если известно хотя бы одно из оснований; не резидент, только если оба основания точно не выполнены."""
    from nk.core.tri import UNKNOWN, and3, or3
    stay = UNKNOWN if days_12m is None or aifc_investment_resident is None else permanent_stay(days_12m, aifc_investment_resident)
    if days_12m is not None and aifc_investment_resident is None:
        # без признака МФЦА порог 183 или 90: при днях меньше 90 нет, при 183 и более да, между ними неизвестно
        stay = False if days_12m < PERMANENT_STAY_DAYS_AIFC else (True if days_12m >= PERMANENT_STAY_DAYS else UNKNOWN)
    rel = True if relatives_in_kz == 'нет родственников' else (UNKNOWN if relatives_in_kz is None else relatives_in_kz)
    center = and3(citizen_or_permit, rel, housing_available)
    if special_case == 'нет':
        p4 = False
    else:
        if special_case is not None and special_case not in SPECIAL_RESIDENT_CASES:
            raise ValueError(special_case)
        p4 = and3(True if special_case is not None else UNKNOWN, citizen_or_applicant)
    return or3(stay, center, p4)
