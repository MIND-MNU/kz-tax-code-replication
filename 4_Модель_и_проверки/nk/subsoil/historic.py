"""Платёж по возмещению исторических затрат (НК ст. 766-770, глава 88)."""
import math
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP = 4325.0
LUMP_LIMIT_MRP = 10_000     # ст. 769 п. 1 пп. 1), 2)
MIN_INSTALLMENT_MRP = 2_500
MAX_YEARS = 10


def is_payer(contract_activity: bool, state_incurred_costs: bool, solid_license: bool = False, license_after_2017: bool = False,
             territory_not_granted_before_2018: bool = False, exploration_only_contract: bool = False) -> bool:
    """НК ст. 767 п. 1, 2; ст. 769 п. 3: плательщик - недропользователь по контракту на месторождениях, где государство понесло затраты на геологическое
    изучение и разведку до заключения контракта. Не плательщик: лицензия на разведку или добычу ТПИ при одновременно: выдана после 31.12.2017, и территория не
    предоставлялась по контрактам до 1.1.2018. Контракт на разведку без последующей добычи: платёж не уплачивается (ст. 769 п. 3)."""
    if exploration_only_contract:
        return False
    if solid_license and license_after_2017 and territory_not_granted_before_2018:
        return False
    return bool(contract_activity and state_incurred_costs)


def amounts(total_costs: float, info_fee: float) -> dict:
    """НК ст. 768 п. 1: сумма затрат уплачивается: пп. 1) платёж по возмещению = размер по соглашению о конфиденциальности за минусом платы за геологическую
    информацию; пп. 2) плата за приобретение геологической информации. Сумма двух = total_costs."""
    return {'historic_payment': total_costs - info_fee, 'info_fee': info_fee}


def obligation_start(confidentiality_date: date, pre_2009_contract_without_agreement: bool = False, later_agreement_date: Optional[date] = None) -> date:
    """НК ст. 768 п. 2: обязательство возникает с даты соглашения о конфиденциальности; по контрактам до 1.1.2009, где соглашение не заключено, но должно быть
    заключено, - с даты его заключения."""
    return later_agreement_date if (pre_2009_contract_without_agreement and later_agreement_date) else confidentiality_date


def start_of_payment(commercial_discovery: Optional[date], production_phase: Optional[date], license_issued: Optional[date], contract_signed: Optional[date],
                     production_start: date, reading: str = 'A') -> date:
    """НК ст. 769 п. 1 часть первая: платёж уплачивается с начала добычи и наступления наиболее ранней из дат: объявление коммерческого обнаружения, переход
    на период добычи, выдача лицензии на добычу, заключение контракта на добычу. Р2-4-10: вариант А (по умолчанию): союз «и», берётся более поздняя из начала добычи
    и наиболее ранней даты; вариант Б ('B'): только наиболее ранняя дата, независимо от начала добычи (лицензия 01.03.2026, добыча 01.09.2026: А 01.09.2026, Б 01.03.2026);
    дат событий нет: начало добычи."""
    cands = [d for d in (commercial_discovery, production_phase, license_issued, contract_signed) if d]
    earliest = min(cands) if cands else production_start
    if reading == 'B':
        return earliest
    return max(production_start, earliest)


def schedule(total: float, mrp_at_agreement: float, production_start_year: int, contract_quarters: int, pre_2009_mrp: Optional[float] = None,
             small_old_reading: str = 'A', contract_before_2009: bool = True, exploration_only_contract: bool = False,
             production_start: Optional[date] = None, commercial_discovery: Optional[date] = None, production_phase: Optional[date] = None,
             license_issued: Optional[date] = None, contract_signed: Optional[date] = None, start_reading: str = 'A') -> Optional[dict]:
    """НК ст. 769 п. 1 часть вторая: общий размер не более 10 000 МРП (на дату соглашения о конфиденциальности): единовременно до 10 апреля года,
    следующего за годом начала добычи. Больше: ежеквартально до 25 числа второго месяца, следующего за кварталом, равными долями в течение срока, не более срока
    контракта и не более 10 лет, в сумме не менее 2 500 МРП (последняя доля может быть меньше). Здесь: число кварталов n = min(40, контракт); доля = max(итог / n,
    2 500 МРП); кварталов фактически = ceil(итог / доля). Контракты до 2009: МРП на 1.1.2009 (pre_2009_mrp, закон о бюджете 2009 вне sources: NEED_SOURCES). Часть вторая для контрактов до 2009 действует только при не возмещённой сумме выше
    10 000 МРП 2009 года; при сумме не более норма молчит: small_old_reading 'A' (по умолчанию) общий порядок пп. 1) единовременно, 'B' квартальный график.
    Часть вторая требует двух признаков одновременно (sources/nk/st_0769.txt:10): контракт «заключенным до 1 января 2009 года» (contract_before_2009,
    по умолчанию True) и недропользователь «приступил к добыче полезных ископаемых до 1 января 2009 года» (production_start_year < 2009); без любого из них
    pre_2009_mrp не применяется, порог по МРП на дату соглашения о конфиденциальности (пп. 1), 2)). Пример: 13 000 000, МРП 4 325, добыча с 2010 года:
    13 000 000 <= 43 250 000, единовременно.
    Срок единовременного платежа 10 апреля переносится с нерабочего дня на ближайший рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt:7,
    nk/core/calendar.py::next_workday): за 2026 год 10.04.2027 суббота, срок 12.04.2027.
    exploration_only_contract: контракт на разведку без последующей добычи: платёж не уплачивается (ст. 769 п. 3, st_0769.txt:14), результат None.
    production_start (и даты событий commercial_discovery, production_phase, license_issued, contract_signed): если задано, начало уплаты считает
    start_of_payment (ст. 769 п. 1 ч. 1, развилка Р2-4-10: start_reading 'A' по умолчанию или 'B'), и квартальный график дополняется ключами 'start'
    (дата начала уплаты), 'first_due' (срок первой доли за квартал начала уплаты: 25 число второго месяца после квартала, пп. 2), с переносом по
    ст. 64 п. 2) и 'dues' (сроки всех долей). Пример: лицензия 01.03.2026, добыча 01.09.2026: А первая доля за III квартал, 25.11.2026; Б за I квартал, 25.05.2026."""
    from nk.core.calendar import next_workday
    if small_old_reading not in ('A', 'B'):
        raise ValueError(f"small_old_reading: допустимо 'A' или 'B' (развилка Р2-4-22), получено {small_old_reading!r}")
    if start_reading not in ('A', 'B'):
        raise ValueError(f"start_reading: допустимо 'A' или 'B' (развилка Р2-4-10), получено {start_reading!r}")
    if exploration_only_contract:
        return None
    if not (contract_before_2009 and production_start_year < 2009):
        pre_2009_mrp = None
    mrp = pre_2009_mrp if pre_2009_mrp else mrp_at_agreement
    if total <= LUMP_LIMIT_MRP * mrp and (not pre_2009_mrp or small_old_reading == 'A'):
        # контракты до 2009 с суммой не более 10 000 МРП 2009 года: норма молчит (Н2-4-54, Р2-4-22): А общий порядок пп. 1) единовременно; Б квартальный график
        return {'kind': 'lump', 'due': next_workday(date(production_start_year + 1, 4, 10)), 'amount': total}
    nmax = max(min(MAX_YEARS * 4, contract_quarters), 1)
    inst = max(total / nmax, MIN_INSTALLMENT_MRP * mrp)
    inst = min(inst, total)
    n = math.ceil(total / inst - 1e-12)
    last = total - inst * (n - 1)
    out = {'kind': 'quarterly', 'installment': inst, 'quarters': n, 'last': last}
    if production_start is not None:
        start = start_of_payment(commercial_discovery, production_phase, license_issued, contract_signed, production_start, start_reading)
        y, q = start.year, (start.month - 1) // 3 + 1
        dues = []
        for _ in range(n):
            dues.append(next_workday(installment_due(y, q)))
            y, q = (y + 1, 1) if q == 4 else (y, q + 1)
        out.update({'start': start, 'first_due': dues[0], 'dues': dues})
    return out


def foreign_currency_total(amount_fc: float, rate_last_workday_before_quarter: float) -> float:
    """НК ст. 769 п. 2 пп. 1): для определения общего размера в тенге сумма пересчитывается по рыночному курсу на последний рабочий день перед 1 числом квартала
    начала добычи после коммерческого обнаружения (для контрактов до 2009: по официальному курсу на последний день перед 1.1.2009)."""
    return amount_fc * rate_last_workday_before_quarter


def foreign_currency_installment(remaining_fc: float, official_rate_prev_dec31: float, remaining_quarters: int) -> float:
    """НК ст. 769 п. 2 пп. 2): для равномерного распределения остатка в валюте на квартальные платежи пересчёт на начало каждого года по официальному курсу
    последнего дня предыдущего года. Квартальная доля = остаток в тенге / оставшиеся кварталы."""
    return remaining_fc * official_rate_prev_dec31 / max(remaining_quarters, 1)


def installment_due(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 769 п. 1 пп. 2): не позднее 25 числа второго месяца, следующего за отчётным кварталом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = 3 * quarter + 2
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 25), reading_64)


def return_due(kind: str, year: int, quarter: Optional[int] = None, reading_64: str = 'B') -> date:
    """НК ст. 770: единовременный платёж (до 10 000 МРП): декларация не позднее 31 марта года, следующего за годом начала добычи (year - год начала добычи);
    больший: ежеквартально не позднее 15 числа второго месяца, следующего за кварталом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if kind == 'lump':
        return shift_64(date(year + 1, 3, 31), reading_64)
    m = 3 * quarter + 2
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 15), reading_64)
