"""Плата за пользование земельными участками и участками недр (НК ст. 617-624, параграф 1 главы 70). Ставки в МРП на 1 число налогового периода."""
from datetime import date, timedelta
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325
# НК ст. 621 п. 1 таблица: ставки за 1 блок по периодам действия лицензии на разведку: (с месяца, по месяц, ((верхняя граница числа блоков, МРП), ...))
EXPLORATION = ((1, 36, ((70, 15), (120, 30), (float('inf'), 40))),
               (37, 60, ((60, 23), (100, 50), (float('inf'), 60))),
               (61, 84, ((50, 32), (100, 60), (float('inf'), 80))),
               (85, 10**9, ((30, 60), (80, 80), (float('inf'), 100))))
EXTRACTION_MRP_PER_KM2 = 450            # ст. 621 п. 1 таблица, строка 5
UNUSED_CONSTRUCTION_MULT, UNUSED_AGRI_MULT = 10, 40       # ст. 622 п. 9, 10
CURRENT_DATES = ((2, 25), (5, 25), (8, 25), (11, 25))      # ст. 622 п. 4


def is_payer(received: str, kfh_special_regime_use: bool = False, concessionaire_within_5y: bool = False) -> bool:
    """НК ст. 618: плательщики: получившие земельный участок во временное возмездное землепользование (аренду), или участок недр по лицензии на разведку или добычу ТПИ.
    Не плательщики: КФХ-спецрежим по участкам режима; концессионер по участкам договора концессии в течение срока договора, но не более пяти лет со дня решения о предоставлении
    (дальнейшие освобождения ст. 618 п. 3: см. реестр). received: 'land_lease' | 'subsoil_license'."""
    if received == 'land_lease' and (kfh_special_regime_use or concessionaire_within_5y):
        return False
    return received in ('land_lease', 'subsoil_license')


def exploration_rate_mrp(month_of_license: int, blocks: int, boundary: str = 'older_group') -> float:
    """НК ст. 621 п. 1: ставка за 1 блок (МРП) по месяцу действия лицензии на разведку и числу блоков. Границы «менее 70 / от 70 до 120 / от 120 и больше»
    перекрываются при ровно 120 (60, 100, 50, 80, 30): берётся строка с большей ставкой (Р2-9 вариант А). Обрыв: 69 блоков по 15, 70 блоков по 30 (Н2-16).
    Р2-9 (Б2-19): boundary 'older_group' (вариант А, по умолчанию) или 'younger_group' (вариант Б: ровно 120 блоков по 30 МРП, 120 x 30 x 4 325 = 15 570 000 вместо 20 760 000)."""
    if boundary not in ('older_group', 'younger_group'):
        raise ValueError(boundary)
    for lo, hi, grades in EXPLORATION:
        if lo <= month_of_license <= hi:
            # границы: менее X -> первая; от X до Y -> вторая; от Y и больше -> третья (на границе Y: старшая)
            (x, r1), (y, r2), (_, r3) = grades
            if blocks < x:
                return r1
            if blocks < y or (boundary == 'younger_group' and blocks == y):
                return r2
            return r3
    raise ValueError(month_of_license)


def exploration_fee(month_of_license: int, blocks: int, mrp: float = MRP_2026, boundary: str = 'older_group') -> float:
    """НК ст. 621 п. 1, ст. 623 п. 1: годовая сумма платы = ставка за 1 блок × число блоков × МРП."""
    return exploration_rate_mrp(month_of_license, blocks, boundary) * blocks * mrp


def extraction_fee(area_km2: float, mrp: float = MRP_2026) -> float:
    """НК ст. 621 п. 1 строка 5: с 1 месяца действия лицензии на добычу: 450 МРП за 1 кв. км."""
    return EXTRACTION_MRP_PER_KM2 * area_km2 * mrp


def land_lease_floor(plata: float, land_tax: float) -> float:
    """НК ст. 621 п. 2, ст. 622 п. 3: плата по остальным земельным участкам: по земельному законодательству, но не ниже земельного налога (без коэффициентов 0 и 0,1 ст. 582 п. 2, 3);
    у физлица по участкам пп. 2) ст. 599: не ниже налога на имущество физлиц."""
    return max(plata, land_tax)


def lease_months(contract_start_month: int | None, contract_end_month: int | None) -> int:
    """НК ст. 622 п. 2: фактический срок: с начала периода (если участок был на праве на начало) или с 1 числа месяца возникновения права до 1 числа месяца прекращения либо до конца периода."""
    start = (contract_start_month - 1) if contract_start_month else 0
    end = (contract_end_month - 1) if contract_end_month else 12
    return max(0, end - start)


def lease_plata(annual_contract_sum: float, months: int) -> float:
    """НК ст. 622 п. 2: годовая сумма по расчёту уполномоченного органа × фактический срок / 12."""
    return round(annual_contract_sum * months / 12, 2)


def lease_installments(annual_or_period_sum: float, contract_month: int | None = None, individual_non_business: bool = False, contract_day: int | None = None) -> list[tuple[date, float]]:
    """НК ст. 622 п. 4, 5: равными долями 25 февраля, 25 мая, 25 августа, 25 ноября; договор после очередного срока: первым сроком следующий очередной срок (п. 4 ч. 2: договор 26 февраля:
    первый срок 25 мая; договор 25 февраля: ещё 25 февраля); физические лица по участкам вне предпринимательской деятельности: одним платежом не позднее 25 февраля, а договор после этого срока
    (после 25 февраля): не позднее 25 числа месяца, следующего за месяцем заключения (п. 5 ч. 2: договор в июне: 25 июля; в декабре: 25 января следующего года). Год берётся 2026.
    contract_day (Б2-19): день заключения договора; без него считается 1-е число месяца (прежнее поведение)."""
    y = 2026
    day = contract_day or 1
    if individual_non_business:
        if contract_month and (contract_month, day) > (2, 25):
            m = contract_month + 1
            return [(date(y + (1 if m > 12 else 0), m - 12 if m > 12 else m, 25), annual_or_period_sum)]
        return [(date(y, 2, 25), annual_or_period_sum)]
    dates = [date(y, m, d) for m, d in CURRENT_DATES]
    if contract_month:
        c = date(y, contract_month, day)
        dates = [dt for dt in dates if dt >= c] or [date(y + 1, 2, 25)]      # договор после 25 ноября: следующий очередной срок 25 февраля
    n = len(dates)
    return [(dt, round(annual_or_period_sum / n, 2)) for dt in dates]


def early_termination_deadline(end_month: int, year: int = 2026, reading_64: str = 'B') -> date:
    """НК ст. 622 п. 6: договор истёк или расторгнут до конца периода: сумма за фактический период не позднее 25 числа месяца, следующего за месяцем окончания.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = end_month + 1
    y = year + (1 if m > 12 else 0)
    return shift_64(date(y, m - 12 if m > 12 else m, 25), reading_64)


def unused_multiplier(construction_unused: bool, agri_unused: bool, row_27_30: bool = False, distressed_assets_org: bool = False, right_years: float | None = None) -> int:
    """НК ст. 622 п. 9, 10: участок для строительства, не используемый по назначению: плата увеличивается в десять раз (кроме строк 27-30 ст. 577); сельхозназначения, не используемый: в сорок раз;
    не применяется к организации по улучшению кредитных портфелей БВУ и её дочерним компаниям только если право землепользования не превышает трёх (п. 9, строительство) и пяти (п. 10, сельхоз) лет
    (Б2-19; right_years None: срок не задан, исключение применяется как раньше); с даты вручения предписания (п. 11, 12: сведения, расчёт налоговыми органами; доля периода: `unused_plata`).
    Пример: та организация, аренда сельхозземли 7 лет, не используется: 40, при 4 годах: 1."""
    if distressed_assets_org:
        if agri_unused:
            within = right_years is None or right_years <= 5
        else:
            within = right_years is None or right_years <= 3
        if within:
            return 1
    if agri_unused:
        return UNUSED_AGRI_MULT
    if construction_unused and not row_27_30:
        return UNUSED_CONSTRUCTION_MULT
    return 1


def unused_plata(annual_plata: float, months_before_notice: int, months_after_notice: int, multiplier: int) -> float:
    """НК ст. 622 п. 9, 10: увеличение с даты вручения предписания: до даты плата обычная, с даты в multiplier раз. Месяцы: доля периода в двенадцатых.
    Пример: годовая плата 120 000, предписание вручено с 1 июля, участок сельхоз: 120 000 x 6/12 + 120 000 x 6/12 x 40 = 2 460 000."""
    return round(annual_plata / 12 * (months_before_notice + months_after_notice * multiplier), 2)


def subsoil_plata_period(license_months_in_year: int, annual: float) -> float:
    """НК ст. 623 п. 3: при лицензии, полученной после 1 февраля или прекращённой в периоде: годовая плата × фактический период (месяцы) / 12."""
    return round(annual * license_months_in_year / 12, 2)


def subsoil_pay_dates(licensed_on_jan1_or_before_feb1: bool, expires_in_year: bool, expiry_quarter: int | None = None, year: int = 2026,
                      reading_2421: str = 'B') -> list[date]:
    """НК ст. 623 п. 1, 2, 4: годовая сумма не позднее 25 февраля (лицензия действует на 1 января или получена до 1 февраля включительно); если известно, что истекает в периоде: за фактический
    период тоже до 25 февраля; получена или прекращена после 1 февраля: не позднее 25 числа второго месяца квартала, следующего за кварталом события (expiry_quarter: 1..4).
    expires_in_year: на 1 февраля известно, что срок лицензии истекает в текущем периоде (п. 2, sources/nk/st_0623.txt строка 3). Лицензия действовала на 1 января,
    об истечении на 1 февраля известно не было (expires_in_year=False), действие прекращено после 1 февраля в квартале expiry_quarter: п. 1 («действия лицензии
    по состоянию на 1 января отчетного года и до его окончания», строка 2) не выполнен, срок по п. 4 (строка 6) «не позднее 25 числа второго месяца квартала,
    следующего за кварталом, в котором истек срок действия лицензии». expiry_quarter вне 1..4: ValueError.
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): последний день срока нерабочий: ближайший следующий рабочий день (nk/core/calendar.py::next_workday);
    развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос, 'A' без переноса. Пример: 25.02.2029 воскресенье: срок 26.02.2029."""
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421 {reading_2421!r}: допустимы ('A', 'B') (Р2-4-21)")
    if expiry_quarter is not None and expiry_quarter not in (1, 2, 3, 4):
        raise ValueError(f'expiry_quarter {expiry_quarter!r}: допустимы 1..4')

    def _shift(d: date) -> date:
        if reading_2421 == 'B':
            from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
            return next_workday(d)
        return d

    if licensed_on_jan1_or_before_feb1 and (expires_in_year or expiry_quarter is None):
        return [_shift(date(year, 2, 25))]
    if expiry_quarter is None:
        return []        # Б2-19, ст. 623 п. 4: срок привязан к кварталу истечения лицензии; для лицензии, действующей до конца года, срок уплаты не определён (Н2-Б2-19)
    q = expiry_quarter
    m = q * 3 + 2
    return [_shift(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 25))]


def report_deadline(after_feb20: bool, event_month: int | None = None, termination_date: date | None = None, year: int = 2026, reading_64: str = 'B') -> date:
    """НК ст. 624 п. 2-4: расчёт текущих платежей не позднее 20 февраля; договор или лицензия после 20 февраля: не позднее 20 числа месяца, следующего за месяцем заключения или получения;
    расторжение или прекращение после 20 февраля: дополнительный расчёт не позднее десяти календарных дней со дня окончания срока (расторжения).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if termination_date:
        return shift_64(termination_date + timedelta(days=10), reading_64)
    if after_feb20 and event_month:
        m = event_month + 1
        return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 20), reading_64)
    return shift_64(date(year, 2, 20), reading_64)
