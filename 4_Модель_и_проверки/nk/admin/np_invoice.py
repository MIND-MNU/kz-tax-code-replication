"""Счёт-фактура неплательщиков НДС (НК ст. 207-209, глава 20). Плательщики НДС: nk/nds/invoice.py (ст. 491-501)."""
from datetime import date, timedelta
from typing import Optional

CASES_1 = ('commission_art_495', 'forwarder_art_494', 'state_reserve', 'intl_cargo_transport', 'conformity_assessment', 'customs_actors', 'simplified_regime',
           'treaty_regulation', 'imported_goods_sale', 'virtual_warehouse_goods', 'medical_services_and_aids', 'bar_association')   # ст. 208 п. 1 пп. 1)-12)
EXEMPT_PAYMENT_KINDS_2 = ('cash_register_receipt', 'payment_terminal', 'mobile_app_receipt', 'e_money_individual', 'utilities_bank_post_individual',
                          'passenger_ticket', 'gratuitous_to_individual', 'financial_ops_art_477')   # п. 2 пп. 1)-6)
RECEIPT_KINDS = ('cash_register_receipt', 'payment_terminal', 'mobile_app_receipt', 'e_money_individual')   # пп. 1), 2)
PAPER_REASONS = {'no_telecom': None, 'technical_errors': 15, 'suspension_art_88': 15, 'emergency': 30}   # ст. 209 п. 1 пп. 1)-4): срок ввода в систему, дней
REQUEST_DAYS = 15


def invoice_required(case: str, payment_kind: str = '', buyer_art_131_p1: bool = False, personal_property_sale: bool = False, buyer_consumer: bool = False,
                     buyer_micro: bool = False) -> bool:
    """НК ст. 207 п. 1, ст. 208 п. 1-3: неплательщик НДС обязан выписывать счёт-фактуру в 12 случаях п. 1 (комиссионер, экспедитор, госрезерв, международная перевозка грузов,
    подтверждение соответствия, таможенные участники, спецрежим на упрощённой декларации, международные договоры, реализация импортных товаров, товары «Виртуальный склад», медицинские услуги
    и средства, адвокатская контора). Не применяется при реализации личного имущества физлица (в том числе ИП и частной практики). По пп. 1)-7) и 11): не нужна при оплате по п. 2 пп. 1)-6)
    (чек ККМ, терминал, мобильное приложение, электронные деньги физлицу, коммунальные услуги через банки и почту, проездной билет, безвозмездная передача физлицу, финансовые операции ст. 477),
    но пп. 1), 2) не применяются к покупателям по п. 1 ст. 131. По пп. 8)-10): не нужна при продаже товаров физлицу для конечного потребления или субъекту микропредпринимательства (п. 3).
    Пример: ИП на упрощёнке продаёт ТОО на 500 000 тг без чека: нужна; продаёт физлицу с чеком ККМ: не нужна."""
    if case not in CASES_1 or personal_property_sale:
        return False
    idx = CASES_1.index(case) + 1
    if idx in (1, 2, 3, 4, 5, 6, 7, 11):
        if payment_kind in RECEIPT_KINDS and not buyer_art_131_p1:
            return False
        if payment_kind in EXEMPT_PAYMENT_KINDS_2 and payment_kind not in RECEIPT_KINDS:
            return False
        return True
    if idx in (8, 9, 10):
        return not (buyer_consumer or buyer_micro)
    return True


CASES_OUTSIDE_1 = ('', 'other')   # поставщик вне случаев ст. 208 п. 1: права требования нет


def buyer_request_in_time(turnover_date: date, request_date: date, case: str, payment_kind: str = '', buyer_consumer: bool = False, buyer_micro: bool = False,
                          personal_property_sale: bool = False, buyer_art_131_p1: bool = False, reading: str = 'B', is_workday=None) -> bool:
    """НК ст. 208 п. 4, 5: получатель вправе в течение пятнадцати календарных дней с даты оборота потребовать счёт-фактуру в случаях п. 2 пп. 1), 2) (чек, терминал, мобильное приложение, электронные
    деньги) и п. 3 (товары пп. 8)-10) физлицу или микропредпринимателю); по п. 5 - проездной документ или счёт-фактуру на перевозку (пп. 4) п. 2). К-1.13: п. 2 действует только «в случаях, предусмотренных подпунктами 1) – 7) и 11) пункта 1», поэтому и по билету нужен такой случай.
    Срок течёт «с даты совершения поставщиком оборота» (п. 4, sources/nk/st_0208.txt строка 30): требование до даты оборота в срок не входит (False).
    personal_property_sale: п. 1 последний абзац (строка 16) «не применяются при реализации личного имущества физическим лицом»: нет случая п. 1, значит нет п. 2-5 (False).
    buyer_art_131_p1: п. 2 часть вторая (строка 26): пп. 1), 2) не применяются к лицам ст. 131 п. 1 (дипломатическое представительство и его персонал): счёт-фактура обязательна,
    случая п. 2 пп. 1), 2) для права требования нет (False); пп. 4) (билет) и п. 3 часть вторая не затрагивает.
    case: значение из CASES_1 или CASES_OUTSIDE_1 (поставщик вне п. 1), иначе ValueError.
    reading (I7, одно умолчание с nk/nds/invoice.py::buyer_request_in_time, та же норма для плательщика НДС ст. 491 п. 4): 'B' (по умолчанию) последний день
    срока нерабочий: срок до ближайшего рабочего (06.02.2026 + 15 = 21.02.2026 сб -> 23.02.2026 пн; календарь is_workday, по умолчанию nk/core/calendar.py::is_workday);
    'A' без переноса (прежнее поведение этой функции). Срок требования это срок права получателя, а не исполнения налогового обязательства: НК ст. 64 п. 2 ч. 2
    сам по себе его не переносит, перенос даёт закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205); развилка Р3.9-К22
    решена владельцем 10.12.2026: закон к срокам НК применяется, умолчание перенос (docs/v5/yadro/i9.md). Иное значение reading: ValueError."""
    if reading not in ('A', 'B'):
        raise ValueError(f'reading {reading!r}: допустимы A, B')
    if case not in CASES_1 and case not in CASES_OUTSIDE_1:
        raise ValueError(f'case {case!r}: допустимы {CASES_1 + CASES_OUTSIDE_1}')
    if personal_property_sale or request_date < turnover_date:
        return False
    idx = CASES_1.index(case) + 1 if case in CASES_1 else 0
    receipt = payment_kind in RECEIPT_KINDS and not buyer_art_131_p1
    ok = ((receipt or payment_kind == 'passenger_ticket') and idx in (1, 2, 3, 4, 5, 6, 7, 11)) or (idx in (8, 9, 10) and (buyer_consumer or buyer_micro))
    end = turnover_date + timedelta(days=REQUEST_DAYS)
    if reading == 'B':
        if is_workday is None:
            from nk.core.calendar import is_workday
        while not is_workday(end):
            end += timedelta(days=1)
    return bool(ok and request_date <= end)


def electronic_form_required(reason: Optional[str]) -> bool:
    """НК ст. 209 п. 1: счёт-фактура выписывается электронно в информационной системе ЭСФ, кроме четырёх случаев (нет сети связи; технические ошибки по данным интернет-ресурса органа; приостановление
    выписки по ст. 88; чрезвычайная ситуация или положение): бумажный."""
    return reason not in PAPER_REASONS


def paper_entry_deadline(reason: str, ended: date, is_workday=None, reading: str = 'B') -> Optional[date]:
    """НК ст. 209 п. 1: бумажный счёт-фактура вводится в систему ЭСФ в течение 15 календарных дней с устранения технических ошибок и с отмены приостановления, 30 дней с завершения ЧС или чрезвычайного
    положения; при отсутствии сети связи ввода нет (None).
    Развилка Р2-4-21 (ст. 64 п. 2 ч. 2: срок, последний день которого нерабочий, переносится на ближайший рабочий): вариант Б ('B', по умолчанию с I7: ввод счёта-фактуры
    это обязанность поставщика, одно умолчание с nk/nds/invoice.py::paper_entry_deadline, ст. 492 п. 1; относится ли она к налоговым обязательствам ст. 62 п. 2,
    спорно, docs/v5/yadro/i6.md класс Н; перенос в любом случае по закону «О правовых актах» ст. 14 п. 3 ч. 2, решение владельца 10.12.2026 по Р3.9-К22): перенос (07.02.2026 + 15 = 22.02.2026 вс -> 23.02.2026); календарь задаёт is_workday, без него берётся nk.core.calendar.is_workday
    (выходные и праздники по закону «О праздниках»), а не молчаливый отказ от переноса; вариант А ('A', прежнее умолчание) срок в календарных днях без переноса.
    reading вне ('A', 'B'): ValueError.
    Ввод в ИС ЭСФ электронный: по ст. 64 п. 2 пп. 2) (sources/nk/st_0064.txt строка 6) срок до 24 часов последнего дня; время суток не моделируется,
    возвращается дата последнего дня (пп. 1), рабочее время органа, к электронному вводу не относится)."""
    if reading not in ('A', 'B'):
        raise ValueError(f'reading {reading!r}: допустимы A, B')
    d = PAPER_REASONS[reason]
    if d is None:
        return None
    end = ended + timedelta(days=d)
    if reading == 'B':
        if is_workday is None:
            from nk.core.calendar import is_workday   # НК ст. 64 п. 2 ч. 2: нерабочий день по закону «О праздниках»
        while not is_workday(end):
            end += timedelta(days=1)
    return end


def paper_copies() -> int:
    """НК ст. 209 п. 2: бумажный счёт-фактура выписывается по форме электронного в двух экземплярах, один передаётся получателю."""
    return 2


def currency_ok(currency: str) -> bool:
    """НК ст. 209 п. 3: стоимостные и суммовые значения указываются в национальной валюте (оговорок для валюты, как для плательщиков по ст. 492 п. 3, нет: Н2-4-40)."""
    return currency == 'KZT'


def authenticated_by(form: str, biometric_risk: bool = False, legal_entity: bool = True, accountant_absent_manager_keeps_books: bool = False) -> list:
    """НК ст. 209 п. 6: электронный счёт-фактура удостоверяется ЭЦП (и биометрией при выявлении риска по СУР, ст. 93). Бумажный: юрлицо - подписи руководителя и главного бухгалтера и печать (если печать
    обязательна); ИП - печать (при наличии) и подпись. Если бухучёт ведёт лично руководитель или ИП, вместо подписи главбуха - «не предусмотрен»."""
    if form == 'electronic':
        return ['ЭЦП'] + (['биометрия'] if biometric_risk else [])
    if legal_entity:
        return ['подпись руководителя', 'не предусмотрен' if accountant_absent_manager_keeps_books else 'подпись главного бухгалтера', 'печать']
    return ['печать (при наличии)', 'подпись ИП']


def order_copy_due(request_date: date) -> date:
    """НК ст. 209 п. 6 часть пятая: заверенная копия приказа о назначении подписывающего лица представляется поставщиком в день обращения получателя."""
    return request_date
