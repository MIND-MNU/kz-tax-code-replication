"""НДС: счета-фактуры (НК ст. 491-501): обязанность выписки, форма, сроки, особые случаи, исправление, дополнение, отзыв."""
from datetime import date, timedelta
from typing import Optional

from nk.core.tri import UNKNOWN
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)


READINGS_64 = ('A', 'B')      # развилка Р2-4-21 (docs/v2/razvilki.md): перенос срока в календарных днях с нерабочего дня (НК ст. 64 п. 2 ч. 2)


# --- ст. 491 ---
NO_INVOICE_PAYMENT_KINDS = {'cash_register_receipt', 'payment_terminal', 'mobile_app_receipt', 'e_money_individual', 'utilities_bank_post_individual',
                            'passenger_ticket', 'gratuitous_to_individual', 'financial_ops_art_477', 'taxable_services_to_individual'}   # п. 2 пп. 1)-6)
RECEIPT_KINDS_12 = {'cash_register_receipt', 'payment_terminal', 'mobile_app_receipt', 'e_money_individual'}                          # пп. 1), 2)


def _shift_64(end: date, reading: str = 'A', is_workday=None) -> date:
    """Последний день срока в календарных днях. Развилка Р2-4-21 (НК ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt строка 8: «если последний день срока приходится
    на нерабочий день, то днем окончания установленного срока ... считается ближайший следующий за таким днем рабочий день»): 'A' без переноса;
    'B' перенос на ближайший рабочий день (календарь is_workday, по умолчанию nk/core/calendar.py::is_workday). Иное значение: ValueError."""
    if reading not in READINGS_64:
        raise ValueError(f"reading: {reading!r}, допустимо 'A' или 'B'")
    if reading == 'B':
        if is_workday is None:
            from nk.core.calendar import is_workday
        while not is_workday(end):
            end += timedelta(days=1)
    return end


INVOICE_KINDS = {''} | NO_INVOICE_PAYMENT_KINDS      # '': общий случай п. 1


def invoice_required(payer: bool, personal_property_of_ip: bool = False, kind: str = '', buyer_art_131_p1: bool = False,
                     art_208_goods: bool = False, buyer_consumer_or_micro: bool = False, foreign_ecom_art_826: bool = False,
                     turnover_date: date | None = None, request_date: date | None = None, reading: str = 'B', is_workday=None) -> bool:
    """НК ст. 491 п. 1-3: плательщик НДС обязан выписать счёт-фактуру при обороте по реализации; не при реализации личного имущества ИП;
    не нужна по п. 2 пп. 1)-6) (пп. 1), 2) не применяются к покупателям по ст. 131 п. 1), но только «если иное не установлено пунктом 3»:
    товары ст. 208 п. 1 пп. 8)-10) (art_208_goods) освобождены от выписки лишь по п. 3: покупателю физлицу для конечного потребления
    или субъекту микропредпринимательства (buyer_consumer_or_micro); освобождения п. 2 (чек ККМ и др.) к таким товарам не применяются.
    Пример: импортёр продаёт такой товар ТОО (не микро) на 1 000 000 тг с чеком ККМ: счёт-фактура нужна.
    kind: '' (общий случай) или вид п. 2 из NO_INVOICE_PAYMENT_KINDS; иное значение: ValueError.
    foreign_ecom_art_826: иностранная компания, плательщик НДС по ст. 826 п. 1, продаёт товары, услуги физлицам в электронной форме: по ст. 826 п. 3
    (sources/nk/st_0826.txt) выписка не требуется (nk/ecom/foreign_vat.py::invoice_required).
    request_date (с turnover_date): требование получателя выписать счёт-фактуру по п. 4 (случаи п. 2 пп. 1), 2) и п. 3) или п. 5 (проездной
    документ п. 2 пп. 4); здесь потребован счёт-фактура, а не документ о проезде): в срок 15 календарных дней поставщик обязан выписать
    (право и срок проверяет buyer_request_in_time; reading, is_workday: развилка Р2-4-21, по умолчанию 'B' с переносом по ст. 64 п. 2).
    Без требования (None): прежнее поведение.
    Пример: чек ККМ, оборот 01.03.2026, требование 16.03.2026: нужна; 17.03.2026: не нужна."""
    if kind not in INVOICE_KINDS:
        raise ValueError(f"kind: {kind!r}, допустимо '' или {sorted(NO_INVOICE_PAYMENT_KINDS)}")
    if not payer or personal_property_of_ip:
        return False
    if foreign_ecom_art_826:      # НК ст. 826 п. 3
        from nk.ecom.foreign_vat import invoice_required as foreign_invoice_required
        return foreign_invoice_required()
    if art_208_goods:
        base = not buyer_consumer_or_micro
    elif kind in NO_INVOICE_PAYMENT_KINDS:
        base = kind in RECEIPT_KINDS_12 and buyer_art_131_p1
    else:
        base = True
    if base or request_date is None:
        return base
    if turnover_date is None:
        raise ValueError('при требовании получателя нужна дата оборота turnover_date')
    return buyer_request_in_time(turnover_date, request_date, kind, art_208_goods, buyer_consumer_or_micro, buyer_art_131_p1=buyer_art_131_p1,
                                 reading=reading, is_workday=is_workday)      # НК ст. 491 п. 4, 5


def buyer_request_in_time(turnover_date: date, request_date: date, kind: str = '', art_208_goods: bool = False,
                          buyer_consumer_or_micro: bool = False, buyer_art_131_p1: bool = False, personal_property_of_ip: bool = False,
                          reading: str = 'B', is_workday=None) -> bool:
    """НК ст. 491 п. 4-5: получатель вправе потребовать счёт-фактуру в течение 15 календарных дней с даты оборота, но только в случаях
    п. 2 пп. 1), 2) (чек ККМ, терминал, мобильное приложение, электронные деньги), п. 3 (art_208_goods и buyer_consumer_or_micro) и,
    по п. 5, п. 2 пп. 4) (проездной документ: требовать документ о проезде или счёт-фактуру). В остальных случаях права нет.
    kind: '' или вид п. 2 (NO_INVOICE_PAYMENT_KINDS); иное значение: ValueError.
    buyer_art_131_p1 (п. 2 ч. 2): покупателю по ст. 131 п. 1 пп. 1), 2) п. 2 не применяются, счёт-фактура обязательна по п. 1 без требования,
    случая п. 4 нет: False. personal_property_of_ip (п. 1 ч. 2): обязанности выписки нет, требование не к такому обороту: False.
    Срок: 15 календарных дней со дня, следующего за датой оборота (ст. 64 п. 1); reading 'B' (развилка Р2-4-21): последний день нерабочий,
    срок до ближайшего рабочего (06.02.2026 + 15 = 21.02.2026 сб -> 23.02.2026 пн), по умолчанию; 'A' без переноса остаётся переключателем.
    Ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7) переносит срок исполнения налогового обязательства; срок требования получателя это срок права, а не
    обязательства: его перенос даёт только закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205); развилка Р3.9-К22 решена
    владельцем 10.12.2026: закон к срокам Кодекса применяется, умолчание перенос (docs/v5/yadro/i9.md). То же умолчание у nk/admin/np_invoice.py::buyer_request_in_time (ст. 208 п. 4)."""
    if kind not in INVOICE_KINDS:
        raise ValueError(f"kind: {kind!r}, допустимо '' или {sorted(NO_INVOICE_PAYMENT_KINDS)}")
    if personal_property_of_ip:
        return False
    if art_208_goods:
        allowed = buyer_consumer_or_micro
    else:
        allowed = (kind in RECEIPT_KINDS_12 and not buyer_art_131_p1) or kind == 'passenger_ticket'
    return allowed and request_date <= _shift_64(turnover_date + timedelta(days=15), reading, is_workday)


# --- ст. 492 ---
PAPER_REASONS = {'no_telecom': 0, 'technical_errors': 15, 'suspended_art_88': 15, 'emergency': 30}      # причина: срок ввода в систему, дней (0: не вводится)


def paper_invoice_allowed(reason: str) -> bool:
    """НК ст. 492 п. 1 пп. 1)-4): бумажный счёт-фактура допустим при отсутствии связи, технических ошибках, приостановлении выписки
    (ст. 88), чрезвычайной ситуации или положении."""
    return reason in PAPER_REASONS


def paper_entry_deadline(reason: str, ended: date, is_workday=None, reading: str = 'B') -> date | None:
    """НК ст. 492 п. 1: бумажный счёт-фактура вводится в систему электронных счетов-фактур: 15 дней с устранения ошибок или отмены приостановления,
    30 дней с завершения чрезвычайной ситуации; при отсутствии связи ввод не требуется (None).
    Развилка Р2-4-21 (ст. 64 п. 2 ч. 2): вариант Б ('B', по умолчанию, решение задания I7: ввод счёта-фактуры обязанность поставщика;
    относится ли она к налоговым обязательствам ст. 62 п. 2, спорно, docs/v5/yadro/i6.md класс Н; перенос в любом случае по закону «О правовых
    актах» ст. 14 п. 3 ч. 2, решение владельца 10.12.2026 по Р3.9-К22; то же умолчание у nk/admin/np_invoice.py::paper_entry_deadline, ст. 209 п. 1): последний день
    нерабочий, срок переносится на ближайший рабочий (07.02.2026 + 15 = 22.02.2026 вс -> 23.02.2026); вариант А ('A') без переноса.
    Без is_workday: календарь nk/core/calendar.py::is_workday (выходные и праздники); reading вне ('A', 'B'): ValueError."""
    if reason not in PAPER_REASONS:
        raise ValueError(reason)
    if reading not in READINGS_64:
        raise ValueError(f"reading: {reading!r}, допустимо 'A' или 'B'")
    d = PAPER_REASONS[reason]
    if not d:
        return None
    return _shift_64(ended + timedelta(days=d), reading, is_workday)


FOREIGN_CURRENCY_KINDS = {'subsoil_psa', 'export_zero_rate', 'intl_transport_zero_rate', 'zero_rate_art_473_p3'}     # п. 3 пп. 1)-4)


def foreign_currency_allowed(kind: str) -> bool:
    """НК ст. 492 п. 3: валюта указывается тенге, кроме пп. 1)-4) (СРП и недра, экспорт, международные перевозки, ст. 473 п. 3)."""
    return kind in FOREIGN_CURRENCY_KINDS


def invoice_mark(taxable: bool, place_in_kz: bool = True) -> str:
    """НК ст. 492 п. 5: по облагаемому обороту сумма НДС; по необлагаемому и освобождённому «Без НДС»; место реализации не РК: «Без НДС – не РК»."""
    if not place_in_kz:
        return 'Без НДС – не РК'
    return 'сумма НДС' if taxable else 'Без НДС'


# --- ст. 493: сроки ---
MONTHLY_KINDS = {'energy_water_gas', 'utilities', 'communications', 'rail_air_transport', 'forwarding_commission_wagon_operator', 'pipeline_system_operator',
                 'credit_services', 'banking_ops', 'long_contract_art_131', 'turnover_date_art_460_p2', 'toll_road_operator', 'state_corporation',
                 'payment_info_services'}      # п. 2 пп. 1)-13)


def _next_month_20(d: date) -> date:
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(y, m, 20)


def invoice_deadline(kind: str, turnover_date: date, payment_date: date | None = None, reading_64: str = 'B') -> date:
    """НК ст. 493: последняя дата выписки. 'regular' 15 дней (п. 1); перечень MONTHLY_KINDS: до 20 числа месяца, следующего за месяцем оборота (п. 2);
    'export' 20 дней (п. 3); 'lease_remuneration': до 20 числа месяца после квартала (п. 4); 'media' 15 дней (п. 5); 'additional' 15 дней (п. 7);
    'additional_successor' 180 дней; 'on_request' 30 дней (п. 8); 'nonresident_purchase' 5 дней со дня уплаты НДС (п. 9).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if kind == 'regular' or kind in ('media', 'additional'):
        return shift_64(turnover_date + timedelta(days=15), reading_64)
    if kind in MONTHLY_KINDS:
        return shift_64(_next_month_20(turnover_date), reading_64)
    if kind == 'export':
        return shift_64(turnover_date + timedelta(days=20), reading_64)
    if kind == 'lease_remuneration':
        q_end_month = ((turnover_date.month - 1) // 3 + 1) * 3
        return shift_64(_next_month_20(date(turnover_date.year, q_end_month, 1)), reading_64)
    if kind == 'additional_successor':
        return shift_64(turnover_date + timedelta(days=180), reading_64)
    if kind == 'on_request':
        return shift_64(turnover_date + timedelta(days=30), reading_64)
    if kind == 'nonresident_purchase':
        return shift_64(payment_date + timedelta(days=5), reading_64)
    raise ValueError(kind)


def invoice_on_time(kind: str, turnover_date: date, issue_date: date, payment_date: date | None = None, reading: str = 'B', is_workday=None,
                    direction: str = 'increase') -> bool:
    """НК ст. 493 п. 1: не ранее даты оборота и не позднее срока по виду; для периодических изданий допустима выписка заранее на весь год (п. 5).
    По приобретению от нерезидента (п. 9) счёт-фактура выписывается «после уплаты в бюджет НДС за нерезидента»: нижняя граница дата уплаты.
    Развилка Р2-4-21 (НК ст. 64 п. 2 ч. 2): reading 'B' (по умолчанию): последний день срока нерабочий, срок до ближайшего рабочего дня
    (is_workday, по умолчанию nk/core/calendar.py::is_workday): 31.01.2026 + 15 = 15.02.2026 вс -> 16.02.2026; 'A' без переноса. Иное: ValueError.
    direction для 'additional_successor' (п. 7 ч. 2, sources/nk/st_0493.txt строка 21: 180 дней только «в сторону увеличения»): 'increase'
    (по умолчанию) 180 дней; 'decrease': общий срок п. 7 ч. 1, 15 календарных дней. Иное значение: ValueError."""
    if direction not in ('increase', 'decrease'):
        raise ValueError(f"direction: {direction!r}, допустимо 'increase' или 'decrease'")
    if kind == 'additional_successor' and direction == 'decrease':      # НК ст. 493 п. 7 ч. 1
        kind = 'additional'
    if kind == 'nonresident_purchase':
        return payment_date <= issue_date <= _shift_64(invoice_deadline(kind, turnover_date, payment_date, reading_64='A'), reading, is_workday)   # перенос задаёт reading
    if kind == 'media' and issue_date < turnover_date and issue_date.year == turnover_date.year:
        return True
    return turnover_date <= issue_date <= _shift_64(invoice_deadline(kind, turnover_date, payment_date, reading_64='A'), reading, is_workday)   # перенос задаёт reading


# --- ст. 494, 495, 496, 497 ---
def forwarder_must_issue(is_vat_payer: bool) -> bool:
    """НК ст. 494 п. 1: экспедитор выписывает счёт-фактуру клиенту независимо от того, плательщик ли он НДС."""
    return True


def commission_invoice_turnover(price_to_buyer: float) -> float:
    """НК ст. 495 п. 1: оборот в счёте-фактуре комиссионера покупателю по стоимости, по которой комиссионер реализует покупателю."""
    return price_to_buyer


def commission_invoice_applies(principal_payer: bool, commission_agent_payer: bool) -> bool:
    """НК ст. 495 п. 1: порядок выписки комиссионером применяется, «если комитент и (или) комиссионер являются плательщиками НДС»:
    если оба не плательщики, не применяется."""
    return principal_payer or commission_agent_payer


def commission_invoice_split(principal_value: float, principal_payer: bool) -> tuple[float, float]:
    """НК ст. 495 п. 1 (счёт-фактура комиссионера покупателю): сумма оборота из счёта-фактуры комитента-плательщика включается в облагаемый
    (необлагаемый) оборот, а стоимость по документу комитента-неплательщика включается в необлагаемый оборот.
    Возвращает (облагаемая часть как в счёте комитента, необлагаемая). Пример: комитент-неплательщик, 1 000 000 тг: (0, 1 000 000)."""
    return (principal_value, 0.0) if principal_payer else (0.0, principal_value)


def joint_activity_invoice_consistent(total: float, shares: list[float], tol: float = 0.005, contract_shares: list[float] | None = None,
                                      requisites_ok: bool = True, purchase: bool = False, vat_total: float | None = None,
                                      psa_operator_consolidated: bool = False, advocate_office: bool = False) -> bool:
    """НК ст. 496 п. 1, 2; ст. 497 п. 2: в счёте-фактуре общая сумма и сумма на каждого участника (адвоката); сумма долей равна общей.
    contract_shares (ст. 496 п. 1 пп. 2), sources/nk/st_0496.txt строка 4: «согласно условиям договора о совместной деятельности»): доли участников по
    договору (в любых единицах); задано: сумма каждого участника = общая x доля / сумма долей (с допуском tol). None: не проверяется.
    requisites_ok (ст. 496 п. 1 пп. 1), п. 2 пп. 1); ст. 497 п. 1 пп. 1), 2)): реквизиты каждого участника в строке поставщика (получателя),
    у адвокатской конторы её реквизиты в строке поверенного и реквизиты каждого адвоката в строке поставщика; False: не соответствует.
    purchase (ст. 496 п. 2 пп. 2), строка 7: «общая сумма приобретения, в том числе суммы налога на добавленную стоимость, приходящиеся на каждого
    из участников»): при приобретении shares это суммы НДС участников, их сумма сверяется с НДС в общей сумме приобретения vat_total (обязателен,
    иначе ValueError); total это общая сумма приобретения. Пример: приобретение 1 120 000, НДС 120 000, участникам 72 000 и 48 000: верно.
    psa_operator_consolidated (ст. 496 п. 4, ст. 507 п. 3): оператор СРП сводно, счёт-фактура в общеустановленном порядке, ст. 496 не применяется: True.
    advocate_office (ст. 497 п. 1 пп. 2), п. 2 пп. 2): указываются только адвокаты, оказавшие помощь: сумма адвоката не больше 0: не соответствует."""
    if psa_operator_consolidated:      # НК ст. 496 п. 4
        return True
    if not requisites_ok:
        return False
    if advocate_office and any(x <= 0 for x in shares):      # НК ст. 497 п. 1 пп. 2), п. 2 пп. 2)
        return False
    if purchase:      # НК ст. 496 п. 2 пп. 2)
        if vat_total is None:
            raise ValueError('при приобретении нужна сумма НДС vat_total')
        base = vat_total
    else:
        base = total
    if contract_shares is not None:      # НК ст. 496 п. 1 пп. 2)
        if len(contract_shares) != len(shares) or sum(contract_shares) <= 0:
            raise ValueError('contract_shares: по одной доле на участника, сумма долей больше 0')
        if any(abs(x - base * c / sum(contract_shares)) > tol for x, c in zip(shares, contract_shares)):
            return False
    return abs(sum(shares) - base) <= tol


# --- ст. 499-501: исправление, дополнение, отзыв ---
ADDITIONAL_CASES = {1: 'turnover_adjustment_art_464', 2: 'art_213_violation'}


def electronic_invoice_effective(recipient_is_payer: bool, confirmed: bool = False, rejected: bool = False,
                                 days_since_receipt: int = 0) -> bool:
    """НК ст. 499 п. 4, ст. 500 п. 4, ст. 501 п. 2: исправленный, дополнительный счёт-фактура (и отзыв) вступают в силу: получатель плательщик НДС:
    только при подтверждении; не плательщик: если не отклонил в течение 10 календарных дней со дня получения."""
    if recipient_is_payer:
        return confirmed and not rejected
    if rejected and days_since_receipt <= 10:
        return False
    return True


def electronic_invoice_effective_3vl(recipient_is_payer: Optional[bool], confirmed: Optional[bool] = None, rejected: Optional[bool] = None,
                                     days_since_receipt: Optional[int] = None):
    """НК ст. 499 п. 4, ст. 500 п. 4, ст. 501 п. 2 с третьим значением (М-1): не известно, плательщик ли получатель, значит неизвестно, какое из двух правил
    (подтверждение или молчание 10 календарных дней) действует. Результат совпадает с electronic_invoice_effective, если оба исхода одной ветви однозначны;
    иначе UNKNOWN."""
    if recipient_is_payer is None:
        # плательщик: нужно подтверждение; не плательщик: достаточно не отклонить. Если обе ветви дают один исход, он известен.
        a = electronic_invoice_effective(True, bool(confirmed), bool(rejected), days_since_receipt or 0) if confirmed is not None and rejected is not None else UNKNOWN
        b = electronic_invoice_effective(False, bool(confirmed), bool(rejected), days_since_receipt or 0) if rejected is not None and days_since_receipt is not None else UNKNOWN
        return a if a is not UNKNOWN and a == b else UNKNOWN
    if recipient_is_payer:
        if confirmed is None or rejected is None:
            return UNKNOWN
        return confirmed and not rejected
    if rejected is None or (rejected and days_since_receipt is None):
        return UNKNOWN
    return electronic_invoice_effective(False, False, bool(rejected), days_since_receipt or 0)


def paper_confirmation_ok(signed_by_recipient: bool = False, registered_mail_with_notice: bool = False, recipient_letter: bool = False) -> bool:
    """НК ст. 499 п. 3, ст. 500 п. 3: бумажный исправленный или дополнительный счёт-фактура требует одно из подтверждений получения."""
    return signed_by_recipient or registered_mail_with_notice or recipient_letter


def corrected_invoice_period(original_credit_period: tuple[int, int], original_turnover_period: tuple[int, int],
                             new_turnover_period: tuple[int, int]) -> tuple[int, int]:
    """НК ст. 481 п. 1 ч. 2: зачёт по исправленному счёту-фактуре в периоде зачёта по аннулированному, если даты оборота не приходятся на разные периоды;
    иначе в периоде по новой дате."""
    return original_credit_period if original_turnover_period == new_turnover_period else new_turnover_period


def successor_corrected_invoice_allowed(reorganization_kind: str) -> bool:
    """НК ст. 499 п. 5: правопреемник реорганизованного лица исправленный счёт-фактуру не выписывает, кроме реорганизации путём преобразования."""
    return reorganization_kind == 'conversion'


def order_copy_due(request_date: date) -> date:
    """НК ст. 492 п. 6: поставщик обязан представить заверенную копию приказа о назначении лица, подписывающего счета-фактуры, в день обращения получателя."""
    return request_date
