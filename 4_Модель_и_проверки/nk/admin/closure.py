"""НК ст. 74-78: исполнение налогового обязательства при ликвидации, реорганизации и прекращении деятельности: сроки и условия."""
from datetime import date, timedelta
from typing import Callable
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)


def add_workdays(start: date, n: int, is_workday: Callable[[date], bool]) -> date:
    """Рабочие дни, следующие за днём события (ст. 64 п. 1: срок течёт со следующего дня): n-й рабочий день после start."""
    d, k = start, 0
    while k < n:
        d += timedelta(days=1)
        if is_workday(d):
            k += 1
    return d


def closure_report_deadline(kind: str, event: date, is_workday: Callable[[date], bool], liquidation_reading: str = 'A',
                            report_obligated: bool = True, calendar_transfer_reading: str = 'B') -> date | None:
    """Срок ликвидационной налоговой отчётности (ст. 74 п. 2): 'liquidation' (ст. 75 п. 2): три рабочих дня со дня утверждения промежуточного ликвидационного баланса;
    'entrepreneur' (ст. 76 п. 1): не позднее 30 календарных дней со дня решения о прекращении деятельности; 'merger_accession' (ст. 77 п. 4): три рабочих дня со дня утверждения
    передаточного акта; 'split' (ст. 77 п. 5 пп. 1)): ликвидационная отчётность и налоговое заявление о проверке, три рабочих дня со дня решения о реорганизации;
    'spin_off' (ст. 77 п. 5 пп. 2)): только налоговое заявление о проведении проверки (ликвидационной отчётности нет), тот же срок; 'pe_transfer' (ст. 78 п. 3): 15 календарных дней со дня постановки
    нерезидента на учёт. Нерабочий последний день переносится на рабочий (ст. 64 п. 2).
    Развилка Р3.9-К4 (docs/razvilki.md) по 'liquidation': ст. 75 п. 2 говорит, что обязательство «возникает в течение трех рабочих дней», срока представления не называет.
    liquidation_reading='A' (по умолчанию): срок подачи равен трём рабочим дням; 'B': срока подачи в Кодексе нет, возвращается None. Для реорганизации (ст. 77 п. 4, 5) срок
    сформулирован как срок действия («в течение трех рабочих дней ... представляет»), развилки нет.
    liquidation_reading вне ('A', 'B'): ValueError при любом kind.
    Ст. 75 п. 2 (sources/nk/st_0075.txt строки 7-10): обязанность у ликвидируемого юрлица-резидента, прекращающего деятельность структурного подразделения или
    постоянного учреждения нерезидента и структурного подразделения резидента, «признано самостоятельным плательщиком»: report_obligated=False (факт, например
    филиал резидента, не признанный самостоятельным плательщиком): обязанности нет, None.
    Развилка Р2-4-21 (docs/v2/razvilki.md, ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt строка 7: переносится ли срок в календарных днях) для 'entrepreneur' и
    'pe_transfer': calendar_transfer_reading='B' (по умолчанию, прежнее): перенос на ближайший рабочий день; 'A': календарные дни без переноса.
    Пример: 'pe_transfer', 06.02.2026 + 15 = 21.02.2026 (сб): Б 23.02.2026, А 21.02.2026."""
    if liquidation_reading not in ('A', 'B'):
        raise ValueError(f"liquidation_reading: {liquidation_reading!r}, допустимо ('A', 'B') (Р3.9-К4)")
    if calendar_transfer_reading not in ('A', 'B'):
        raise ValueError(f"calendar_transfer_reading: {calendar_transfer_reading!r}, допустимо ('A', 'B') (Р2-4-21)")
    if kind == 'liquidation':
        if not report_obligated:
            return None
        if liquidation_reading == 'B':
            return None
        return add_workdays(event, 3, is_workday)
    if kind in ('merger_accession', 'split', 'spin_off'):
        return add_workdays(event, 3, is_workday)
    if kind == 'entrepreneur':
        end = event + timedelta(days=30)
    elif kind == 'pe_transfer':
        end = event + timedelta(days=15)
    else:
        raise ValueError(kind)
    if calendar_transfer_reading == 'A':
        return end
    while not is_workday(end):
        end += timedelta(days=1)
    return end


def additional_report_payment_deadline(submitted: date, reading_64: str = 'B') -> date:
    """НК ст. 75 п. 5 часть вторая: платежи по дополнительной отчётности ликвидируемого: не позднее 10 календарных дней со дня её представления. Ст. 74 п. 3: уплата налогов,
    платежей и социальных платежей, отражённых в очередной отчётности по ч. 2 п. 2 и в ликвидационной отчётности (при прекращении деятельности ИП и лица частной практики): тот же срок,
    не позднее десяти календарных дней со дня представления ликвидационной налоговой отчётности.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(submitted + timedelta(days=10), reading_64)


def entrepreneur_closure_payment_deadline(liquidation_report_submitted: date) -> date:
    """НК ст. 74 п. 3: срок уплаты по очередной и ликвидационной отчётности ИП и лица частной практики: десять календарных дней со дня представления ликвидационной отчётности."""
    return additional_report_payment_deadline(liquidation_report_submitted)


CLOSURE_KINDS = ('legal_entity', 'entrepreneur', 'separation')


def closure_conditions_met(tax_debt: float = 0.0, social_debt: float = 0.0, overpaid: float = 0.0, vat_excess_offset: float = 0.0, kind: str = 'legal_entity',
                           audit_conducted: bool = True) -> bool:
    """НК ст. 75 п. 7 (ликвидационный баланс), ст. 76 п. 3 (снятие ИП с учёта), ст. 77 п. 6 (разделительный баланс; без пп. НДС): одновременно: нет налоговой задолженности и
    задолженности по социальным платежам; нет излишне уплаченных сумм (подлежащих возврату) и превышения НДС в зачёт над начисленным. Для ИП и лица частной практики (kind='entrepreneur', ст. 76 п. 3) условия по превышению НДС нет (в отличие от ст. 75 п. 7 пп. 2)):
    ИП с превышением НДС 500 000, без долгов и переплат, может сняться с учёта.
    kind='separation' (ст. 77 п. 6, разделительный баланс): условий пп. 1), 2) о превышении НДС нет, как у ИП: юрлицо с превышением НДС 500 000 условия выполняет.
    kind вне CLOSURE_KINDS: ValueError. Ст. 77 п. 6 (sources/nk/st_0077.txt строка 12): соответствие условиям «по итогам проведенной налоговой проверки»:
    при kind='separation' и audit_conducted=False (проверка по заявлению п. 5 не проведена) False; по умолчанию True (прежнее)."""
    if kind not in CLOSURE_KINDS:
        raise ValueError(f'kind: {kind!r}, допустимо {CLOSURE_KINDS} (НК ст. 75 п. 7, ст. 76 п. 3, ст. 77 п. 6)')
    if kind == 'separation' and not audit_conducted:
        return False
    if kind in ('entrepreneur', 'separation'):
        return tax_debt <= 0 and social_debt <= 0 and overpaid <= 0
    return tax_debt <= 0 and social_debt <= 0 and overpaid <= 0 and vat_excess_offset <= 0


def founders_residual_debt(debt: float, property_proceeds: float, founders_liable: bool = False) -> float:
    """НК ст. 75 п. 3: задолженность ликвидируемого погашается за счёт его денег и от продажи имущества; недостающая часть погашается учредителями (участниками) только в случаях,
    установленных законами РК (founders_liable). Возвращает остаток к взысканию с учредителей."""
    rest = max(debt - max(property_proceeds, 0.0), 0.0)
    return rest if founders_liable else 0.0


def overpayment_offset_and_refund(overpaid: float, debt: float) -> tuple[float, float]:
    """НК ст. 75 п. 4, ст. 77 п. 3, ст. 78 п. 6: излишне уплаченное ликвидируемым (реорганизуемым) зачитывается в погашение его задолженности, остаток возвращается.
    Возвращает (зачтено, возвращено)."""
    off = min(max(overpaid, 0.0), max(debt, 0.0))
    return off, max(overpaid, 0.0) - off
