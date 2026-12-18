"""Исполнение налоговых обязательств в натуральной форме (НК ст. 818, 819, глава 93)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)


def _second_month(year: int, quarter: int, day: int) -> date:
    m = 3 * quarter + 2
    return date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, day)


def royalty_in_kind_allowed(contract_provides_in_kind: bool, government_decided_recipient: bool) -> bool:
    """НК ст. 818 п. 1: замена денежной формы роялти и доли РК по разделу продукции натуральной временно, полностью или частично при одновременном: пп. 1) соглашение (контракт) о разделе
    продукции или контракт, утверждённый Президентом (ст. 755), предусматривает передачу в натуре; пп. 2) решением Правительства определён получатель от имени государства."""
    return bool(contract_provides_in_kind and government_decided_recipient)


def current_payments(proceeds: float, recoverable_costs: float, reading: str = 'A', nonconforming_costs: float = 0.0, reading_169: str = 'A',
                     year: Optional[int] = None, quarter: Optional[int] = None, received_year: Optional[int] = None, reading_170: str = 'A'):
    """НК ст. 818 п. 7 часть третья: текущие платежи в бюджет = деньги, полученные в периоде от реализации ПИ, за минусом расходов по такой реализации, возмещаемых по порядку
    Правительства. Пример: выручка 1 000 млн, расходы 40 млн: 960 млн.
    Развилка Р3.9-171 (В4-58 п. 6): расходы больше полученных денег. reading='A' (по умолчанию, прежнее поведение): платёж равен нулю. reading='B': отрицательная разность
    тоже «размер» платежа, функция возвращает её со знаком минус (уменьшение платежа следующего периода или возврат; порядка Правительства в sources нет, NEED_SOURCES.md).
    nonconforming_costs: часть recoverable_costs, понесённая с нарушением принципов реализации (ст. 818 п. 2 пп. 2) ч. 2, sources/nk/st_0818.txt:8-15,
    например сверх «минимизации сопутствующих расходов»); какие расходы возмещаются, определяет порядок Правительства (акта в sources нет), признак задаёт
    вызывающий. Развилка Р3.9-169 (docs/razvilki.md, кто соблюдает принципы): reading_169='A' (по умолчанию, русский текст: реализующий получатель) такие
    расходы платёж не уменьшают; 'B' (государственный текст: недропользователь) принципы получателя не связывают, расходы вычитаются полностью.
    Пример: выручка 1 000 млн, расходы 100 млн, из них 60 млн сверх необходимого: А 1 000 - 40 = 960 млн, Б 900 млн.
    year, quarter: налоговый период платежа (если заданы, результат словарь {'amount', 'due', 'report_year', 'report_quarter'}). Срок: не позднее 25 числа
    второго месяца после квартала (ст. 818 п. 7 ч. 1, st_0818.txt:27) с переносом по ст. 64 п. 2 (nk/core/calendar.py::next_workday). received_year:
    год получения реализованных ископаемых; платёж I квартала по ископаемым, полученным за предыдущие периоды (received_year < year), отражается в
    дополнительном расчёте за IV квартал предыдущего года и перечисляется в срок п. 8 (ст. 818 п. 7 ч. 2, st_0818.txt:28; year_settlement_due,
    reading_170 развилка Р3.9-170). Пример: I квартал 2026: 25.05.2026; I квартал 2027 по ископаемым 2026 года: IV квартал 2026, 12.04.2027."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if reading_169 not in ('A', 'B'):
        raise ValueError(f"reading_169: допустимо 'A' или 'B' (развилка Р3.9-169), получено {reading_169!r}")
    costs = recoverable_costs - (nonconforming_costs if reading_169 == 'A' else 0.0)
    amount = proceeds - costs if reading == 'B' else max(proceeds - costs, 0.0)
    if year is None or quarter is None:
        return amount
    from nk.core.calendar import next_workday
    if quarter == 1 and received_year is not None and received_year < year:
        return {'amount': amount, 'due': year_settlement_due(year - 1, reading_170), 'report_year': year - 1, 'report_quarter': 4}
    return {'amount': amount, 'due': next_workday(current_payment_due(year, quarter)), 'report_year': year, 'report_quarter': quarter}


def periods() -> dict:
    """НК ст. 818 п. 3: налоговый период недропользователя - календарный квартал; получателя от имени государства (по деньгам от реализации) - календарный год."""
    return {'subsoil_user': 'quarter', 'recipient_money': 'year'}


def user_return_due(year: int, quarter: int) -> date:
    """НК ст. 818 п. 5: декларация недропользователя не позднее 15 числа второго месяца, следующего за кварталом."""
    return _second_month(year, quarter, 15)


def recipient_calc_due(year: int, quarter: int) -> date:
    """НК ст. 818 п. 6 пп. 1): расчёт текущих платежей получателя не позднее 15 числа второго месяца, следующего за кварталом; после срока декларации п. 6 пп. 2) расчёт и изменения не допускаются."""
    return _second_month(year, quarter, 15)


def recipient_return_due(year: int, reading_64: str = 'B') -> date:
    """НК ст. 818 п. 6 пп. 2): годовая декларация получателя не позднее 31 марта следующего года.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 3, 31), reading_64)


def current_payment_due(year: int, quarter: int) -> date:
    """НК ст. 818 п. 7 часть первая: ежеквартальные текущие платежи не позднее 25 числа второго месяца, следующего за кварталом."""
    return _second_month(year, quarter, 25)


def prior_period_sales_report(first_quarter_sales_from_previous: float) -> dict:
    """НК ст. 818 п. 7 часть вторая: платежи по реализованным в первом квартале ПИ, полученным за предыдущие периоды, отражаются в дополнительном расчёте за IV квартал предыдущего года и
    перечисляются в срок п. 8 (10 календарных дней после срока декларации получателя)."""
    return {'report_quarter': 4, 'amount': first_quarter_sales_from_previous}


def year_settlement_due(year_of_transfer: int, reading_170: str = 'A') -> date:
    """НК ст. 818 п. 8: не позднее 10 календарных дней «после срока, установленного для представления декларации» (п. 6 пп. 2): 31 марта года,
    следующего за годом передачи); последний день, пришедшийся на нерабочий, переносится по ст. 64 п. 2 (nk/core/calendar.py::next_workday).
    Развилка Р3.9-170: 'A' (по умолчанию) десять дней от номинальной даты 31 марта; 'B' от срока декларации после переноса по ст. 64 п. 2.
    Пример: передача в 2026: 31.03.2027 среда, оба варианта 10.04.2027 (суббота) -> 12.04.2027; передача в 2028: 31.03.2029 суббота,
    А 10.04.2029, Б 02.04.2029 + 10 = 12.04.2029. Валюта: по контракту."""
    from datetime import timedelta
    from nk.core.calendar import next_workday
    decl = date(year_of_transfer + 1, 3, 31)
    if reading_170 == 'B':
        decl = next_workday(decl)
    elif reading_170 != 'A':
        raise ValueError(reading_170)
    return next_workday(decl + timedelta(days=10))


def unfulfilled_user(volume_due: float, volume_transferred: float, conventional_price: float) -> float:
    """НК ст. 818 п. 10, 11: не исполненное в срок обязательство недропользователя = (объём к передаче за период минус фактически переданный) x условная цена из контракта (при её
    отсутствии - по порядку Правительства)."""
    return max(volume_due - volume_transferred, 0.0) * conventional_price


def unfulfilled_recipient(volume_to_sell: float, volume_sold: float, weighted_actual_price: float, weighted_conventional_price: float) -> float:
    """НК ст. 818 п. 12: у получателя - (объём к реализации за год минус реализованный) x средневзвешенная фактическая цена года, но не ниже средневзвешенной условной цены (п. 11).
    Пример: к реализации 100, продано 80, фактическая цена 90, условная 100: 20 x 100 = 2 000."""
    return max(volume_to_sell - volume_sold, 0.0) * max(weighted_actual_price, weighted_conventional_price)


def ndpi_rent_in_kind_equivalent(ndpi_cash: float, rent_export_cash: float, in_kind_value: float) -> float:
    """НК ст. 819 п. 3: размер НДПИ и рентного налога на экспорт в натуре должен быть эквивалентен сумме, исчисленной в деньгах. Возвращает недоплату (положительное) или переплату."""
    return (ndpi_cash + rent_export_cash) - in_kind_value


def in_kind_terms_complete(recipient_named: bool, delivery_point_terms_named: bool) -> bool:
    """НК ст. 819 п. 4: допсоглашение должно указывать получателя от имени государства (пп. 1)) и пункт, условия и сроки поставки (пп. 2))."""
    return bool(recipient_named and delivery_point_terms_named)


def delivery_in_time(delivery_date: date, cash_due_date: date) -> bool:
    """НК ст. 819 п. 5: сроки передачи в натуре должны соответствовать срокам уплаты в деньгах."""
    return delivery_date <= cash_due_date


def liability_holder(shipped: bool) -> str:
    """НК ст. 819 п. 7 часть вторая: ответственность за полноту и своевременность перечисления в бюджет НДПИ и рентного налога, переданных в натуре, с даты фактической отгрузки несёт получатель
    от имени государства; до отгрузки - налогоплательщик."""
    return 'получатель от имени государства' if shipped else 'налогоплательщик'
