"""НДС в ЕАЭС: счета-фактуры, плательщики при импорте, комиссия (НК ст. 527-529, глава 52)."""
from datetime import date, timedelta
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)


def export_invoice_deadline(turnover_date: date, reading_64: str = 'B') -> date:
    """НК ст. 527 п. 2: при экспорте в другое государство ЕАЭС счёт-фактура выписывается не позднее двадцати календарных дней после даты оборота по реализации.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(turnover_date + timedelta(days=20), reading_64)


def tolling_invoice_date(work_document_date: date) -> date:
    """НК ст. 527 п. 3: при переработке давальческого сырья, ввезённого из ЕАЭС, с вывозом продуктов в другое государство счёт-фактура выписывается на дату подписания документа о выполнении работ."""
    return work_document_date


def invoice_required_fields_eaeu() -> list:
    """НК ст. 527 п. 4: счёт-фактура по п. 2, 3 соответствует п. 2 ст. 207 и отражает дату совершения оборота и номер, идентифицирующий покупателя как налогоплательщика в государстве ЕАЭС."""
    return ['дата оборота', 'номер покупателя в государстве ЕАЭС']


def leasing_invoice_amounts(payment_received: float, principal_per_contract: float, reward: float, reading: str = 'A', lessor_kz: bool = True,
                            lessee_eaeu: bool = True, payment_date: Optional[date] = None) -> dict:
    """НК ст. 527 п. 5: при передаче лизингодателем РК предмета лизинга лизингополучателю из ЕАЭС счёт-фактура выписывается на дату каждого лизингового платежа без вознаграждения, в размере части
    первоначальной стоимости по договору, но не больше фактически полученного платежа; вознаграждение выделяется отдельной строкой. Пример: платёж 1 000, часть стоимости по договору 900, вознаграждение 100:
    счёт-фактура на 900 и строка вознаграждения 100.
    Развилка Р2-2-38 (Б2-38): предел «суммы фактически полученного платежа»: А (по умолчанию): платёж за вычетом вознаграждения; Б: весь полученный платёж.
    Пример: по графику 1 000 (900 + 100), получено 500: А 400, Б 500.
    lessor_kz, lessee_eaeu: п. 5 только для лизингодателя - налогоплательщика РК и лизингополучателя - налогоплательщика другого государства ЕАЭС; иначе
    (лизинг внутри РК, в третью страну) правило п. 5 не применяется, сумма счёта-фактуры по общему порядку главы 20 (п. 1): 'invoice_amount' None
    (по умолчанию True, прежнее). payment_date: дата лизингового платежа; если задана, в результате 'invoice_date' (п. 5: «на дату каждого лизингового
    платежа»)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if not (lessor_kz and lessee_eaeu):
        out = {'invoice_amount': None, 'reward_line': reward}
    else:
        cap = payment_received if (reading == 'B' or not reward) else max(payment_received - reward, 0.0)
        out = {'invoice_amount': min(principal_per_contract, cap), 'reward_line': reward}
    if payment_date is not None:
        out['invoice_date'] = payment_date
    return out


def importer_resale_invoice_deadline(period_end: date, same_period_resale: bool, general_deadline: Optional[date] = None, reading_64: str = 'B') -> date:
    """НК ст. 527 п. 6: при реализации импортёром товаров, ввезённых из ЕАЭС в том же налоговом периоде, электронный счёт-фактура выписывается не позднее 20 числа месяца, следующего за налоговым периодом;
    иначе по срокам параграфа 1 главы 20 (nk/nds/invoice.py invoice_deadline).
    К-3.19: общий срок (general_deadline) в этом случае обязателен: раньше без него возвращался конец налогового периода, такого срока в п. 6 нет. Теперь ValueError.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if same_period_resale:
        m = period_end.month + 1
        return shift_64(date(period_end.year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 20), reading_64)
    if general_deadline is None:
        raise ValueError('нужен general_deadline: НК ст. 527 п. 6 ч. 2, сроки параграфа 1 главы 20')
    return general_deadline


def import_vat_payer(case: str) -> str:
    """НК ст. 528: плательщик НДС при импорте из ЕАЭС: п. 1 - налогоплательщик РК, на территорию которого ввезены товары (собственник, комиссионер, поверенный, оператор; собственник - лицо с правом собственности или с
    переходом права по договору); п. 2 - товары ввезены с территории третьего государства ЕАЭС: собственник; п. 3 - реализация по комиссии или поручению с третьего государства: комиссионер, поверенный;
    п. 4 - выставочно-ярмарочная торговля: собственник или комиссионер; если организатор в РК и нет договоров с нерезидентом - организатор; п. 5 - договор с лицом не из ЕАЭС и ввоз из ЕАЭС: собственник, комиссионер, поверенный.
    case: 'owner_contract', 'third_state_owner', 'commission_third_state', 'fair_with_contracts', 'fair_without_contracts', 'non_eaeu_contract'."""
    return {'owner_contract': 'собственник, комиссионер, поверенный или оператор', 'third_state_owner': 'собственник', 'commission_third_state': 'комиссионер или поверенный',
            'fair_with_contracts': 'собственник (при договорах с нерезидентом)', 'fair_without_contracts': 'организатор торговли',
            'non_eaeu_contract': 'собственник, комиссионер, поверенный или оператор'}[case]


def fair_notice_deadline(start: date, is_workday=None) -> date:
    """НК ст. 528 п. 4 часть четвёртая: организатор выставочно-ярмарочной торговли письменно уведомляет налоговый орган за десять рабочих дней до начала (с приложением списка участников из ЕАЭС). Выходные только
    суббота и воскресенье (Р2-4-9)."""
    d, k = start, 0
    wd = is_workday or (lambda x: x.weekday() < 5)
    while k < 10:
        d -= timedelta(days=1)
        if wd(d):
            k += 1
    return d


def commission_import_credit(vat_paid_by_agent: float, invoice_to_buyer: bool, import_notice_stamped: bool) -> dict:
    """НК ст. 529 п. 1, 4: НДС, уплаченный комиссионером (поверенным) при импорте, относится в зачёт покупателем по счёту-фактуре комиссионера с копией заявления о ввозе с отметкой налогового органа
    (ст. 530 п. 7); комиссионер (поверенный) НДС в зачёт не относит. Сумма НДС выделяется отдельной строкой."""
    ok = bool(invoice_to_buyer and import_notice_stamped)
    return {'buyer_credit': vat_paid_by_agent if ok else 0.0, 'agent_credit': 0.0}


def commission_turnover(commission_reward: float, conforming_terms: bool = True, sale_value: float | None = None, nonresident_works_value: float = 0.0,
                        principal_nonresident_not_payer: bool = False) -> float:
    """НК ст. 529 п. 2, 3, 6: реализация комиссионером от своего имени и за счёт комитента, поверенным от имени и за счёт доверителя - не оборот по реализации комиссионера (поверенного); при условиях договора
    комиссии (поручения) облагаемый оборот комиссионера (поверенного) определяется на основе вознаграждения.
    Б2-39, ст. 456 п. 1 пп. 1): не оборот только реализация на условиях, соответствующих условиям договора комиссии; при несоответствии оборот комиссионера - вся стоимость реализации
    (sale_value обязателен). Пример: реализация 10 000 000, вознаграждение 500 000: соответствие 500 000; несоответствие 10 000 000 (НДС 1 600 000).
    Исключения ст. 456 (sources/nk/st_0456.txt строки 5-6) через nk/nds/turnover.py::commission_turnover:
    nonresident_works_value: п. 1 пп. 3) «за исключением случаев, когда такие работы, услуги являются оборотом комиссионера по приобретению работ, услуг от
    нерезидента»: стоимость работ нерезидента для комитента прибавляется к обороту (по умолчанию 0, прежнее). Пример: 500 000 + 2 000 000 = 2 500 000.
    principal_nonresident_not_payer: п. 2: товар комитента-нерезидента, не плательщика НДС в РК и без структурного подразделения: реализация товара оборот
    комиссионера, sale_value (обязателен; по умолчанию False, прежнее). Коллизия: ст. 529 п. 2, 6 для импорта из ЕАЭС такого исключения не делает, а комитент
    по ст. 529 п. 4 обычно нерезидент; признак передаёт вызывающий."""
    from nk.nds.turnover import commission_turnover as _turnover_456
    if not conforming_terms or _turnover_456('sale_for_principal', principal_nonresident_not_payer=principal_nonresident_not_payer, is_goods=True):
        if sale_value is None:
            raise ValueError('sale_value обязателен при несоответствии условий договору комиссии (ст. 456 п. 1 пп. 1)) и для комитента-нерезидента (п. 2)')
        base = sale_value
    else:
        base = commission_reward
    if nonresident_works_value and _turnover_456('third_party_for_principal', nonresident_service_exception=True):
        base += nonresident_works_value
    return base


def commission_import_date(primary_document_date: date) -> date:
    """НК ст. 529 п. 5: датой облагаемого импорта по договору комиссии (поручения) является дата принятия на учёт комиссионером (поверенным): дата первичного документа комитента (доверителя) о передаче товаров."""
    return primary_document_date


def commission_invoice_supplier_status(kind: str) -> str:
    """НК ст. 529 п. 4: счёт-фактуру выписывает комиссионер (поверенный) с указанием статуса поставщика «комиссионер» («поверенный»); реквизиты ст. 207 п. 2, стоимость без НДС, номер и дата заявления о ввозе."""
    return 'комиссионер' if kind == 'commission' else 'поверенный'


# --- ст. 530 ---
READINGS_64 = ('A', 'B')      # развилка Р2-4-21 (docs/v2/razvilki.md): 'B' перенос срока с нерабочего дня (НК ст. 64 п. 2 ч. 2), 'A' без переноса


def _day20_next_month(d: date, reading_64: str = 'B') -> date:
    """20 число месяца, следующего за месяцем даты d. НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): «если последний день срока
    приходится на нерабочий день, то днём окончания установленного срока исполнения налогового обязательства считается ближайший следующий
    за таким днём рабочий день»: reading_64 'B' (по умолчанию, вариант Б развилки Р2-4-21) переносит срок по nk/core/calendar.py::next_workday,
    'A' без переноса. Пример: май 2026: 20.06.2026 суббота, срок 22.06.2026."""
    if reading_64 not in READINGS_64:
        raise ValueError(f'reading_64 {reading_64!r}: допустимо {READINGS_64} (Р2-4-21)')
    m = d.month + 1
    raw = date(d.year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 20)
    if reading_64 == 'A':
        return raw
    from nk.core.calendar import next_workday
    return next_workday(raw)


def import_period(accepted_on: Optional[date] = None, lease_payment_due_on: Optional[date] = None) -> tuple:
    """НК ст. 530 п. 6: налоговый период при импорте из ЕАЭС - календарный месяц, в котором товары приняты на учёт или наступил срок платежа по лизингу (допускается исполнение в течение периода).
    Возвращает (год, месяц)."""
    d = accepted_on or lease_payment_due_on
    return d.year, d.month


def import_notice_deadline(period_year: int, period_month: int, reading_64: str = 'B') -> date:
    """НК ст. 530 п. 2: заявление о ввозе товаров и уплате косвенных налогов представляется не позднее 20 числа месяца, следующего за налоговым периодом (в том числе по лизингу).
    Нерабочий последний день: перенос по ст. 64 п. 2 (reading_64, см. _day20_next_month)."""
    return _day20_next_month(date(period_year, period_month, 1), reading_64)


def import_vat_payment_deadline(period_year: int, period_month: int, price_increase_month: Optional[date] = None, reading_64: str = 'B',
                                credit_method_509: bool = False) -> Optional[date]:
    """НК ст. 530 п. 5: НДС по импортированным товарам уплачивается по месту нахождения не позднее 20 числа месяца, следующего за налоговым периодом; при увеличении цены по п. 8 ст. 518 - не позднее 20 числа месяца,
    следующего за месяцем изменения цены.
    П. 8 ст. 518 (sources/nk/st_0518.txt строка 22): увеличение цены «после истечения месяца, в котором такие товары приняты на учет»: изменение цены в месяце
    налогового периода (принятия на учёт) или раньше входит в размер импорта периода, срок по ч. 1 п. 5 (было: срок по месяцу изменения и при раннем изменении).
    Нерабочий последний день: перенос по ст. 64 п. 2 (reading_64 'B' по умолчанию, 'A' без переноса; развилка Р2-4-21).
    credit_method_509: товары ст. 509 п. 1, ввоз плательщиком НДС методом зачёта: «ввоз ... производится без фактической уплаты налога» (ст. 509 п. 4,
    sources/nk/st_0509.txt строка 22), налог в декларации в начислении и зачёте (п. 5): срока фактической уплаты нет, None."""
    if credit_method_509:
        return None
    if price_increase_month and (price_increase_month.year, price_increase_month.month) > (period_year, period_month):
        return _day20_next_month(price_increase_month, reading_64)
    return _day20_next_month(date(period_year, period_month, 1), reading_64)


def paper_notice_required(exempt_art525_p2: bool, credit_method_art509: bool, amendment_art533_p2: bool) -> bool:
    """НК ст. 530 п. 3, 4: заявление о ввозе на бумаге (четыре экземпляра) и в электронной форме представляют: лица, импортирующие товары с освобождением по п. 2 ст. 525 и (или) с уплатой методом зачёта по ст. 509;
    при внесении изменений и дополнений по п. 2 ст. 533. В остальных случаях заявление представляется только в электронной форме, и документы пп. 1)-7) п. 2 не представляются."""
    return bool(exempt_art525_p2 or credit_method_art509 or amendment_art533_p2)


def confirmation_deadline(received: date, electronic_only: bool, is_workday=None) -> date:
    """НК ст. 530 п. 7, 8: налоговый орган подтверждает факт уплаты НДС отметкой на бумажном заявлении в течение десяти рабочих дней со дня поступления, на электронное заявление (п. 4) - в течение трёх рабочих
    дней уведомлением в электронной форме; отказ (мотивированный) - в те же сроки. Выходные только суббота и воскресенье (Р2-4-9)."""
    n = 3 if electronic_only else 10
    d, k = received, 0
    wd = is_workday or (lambda x: x.weekday() < 5)
    while k < n:
        d += timedelta(days=1)
        if wd(d):
            k += 1
    return d


def refusal_fix_deadline(refusal_received: date, reading_64: str = 'B') -> date:
    """НК ст. 530 п. 9: после мотивированного отказа налогоплательщик обязан представить заявление с устранением нарушений в течение пятнадцати календарных дней с даты получения отказа.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(refusal_received + timedelta(days=15), reading_64)


def price_increase_notice_deadline(price_change_month: date, reading_64: str = 'B') -> date:
    """НК ст. 530 п. 10: при увеличении цены импортированных товаров (п. 8 ст. 518) заявление в электронной форме представляется не позднее 20 числа месяца, следующего за месяцем изменения цены; в заявлении
    отражается изменённая стоимость; основания: договор об изменении цены, дополнительный счёт-фактура и (или) иной документ.
    Нерабочий последний день: перенос по ст. 64 п. 2 (reading_64, см. _day20_next_month)."""
    return _day20_next_month(price_change_month, reading_64)


def lease_documents_schedule(payment_due_before_import: bool) -> list:
    """НК ст. 530 п. 2 последние части: по лизингу в месяце принятия на учёт представляются документы пп. 1)-7) (платёжные - если срок оплаты части стоимости наступил до ввоза: пп. 1)-4)); при сроке оплаты
    после ввоза - пп. 2), 3), 4), а платёжные документы по пп. 1) - в месяц срока платежа по договору."""
    return ['пп. 1)-4)', 'платёжные пп. 1) в месяц платежа'] if payment_due_before_import else ['пп. 2), 3), 4)', 'пп. 1) в месяц платежа по договору лизинга']


# --- ст. 531-533 ---
def export_notice_confirmation_deadline(received: date, is_workday=None) -> date:
    """НК ст. 531 п. 1: налоговый орган РК направляет экспортёру уведомление о получении заявления о ввозе из государства ЕАЭС в течение десяти рабочих дней со дня поступления (суббота и воскресенье выходные: Р2-4-9)."""
    d, k = received, 0
    wd = is_workday or (lambda x: x.weekday() < 5)
    while k < 10:
        d += timedelta(days=1)
        if wd(d):
            k += 1
    return d


def export_vat_due_without_notice(turnover_date: date, today: date, notice_received: bool, base: float, rate: float) -> dict:
    """НК ст. 531 п. 2: если в течение 180 календарных дней с даты оборота по реализации (экспорту или переработке давальческого сырья) заявление о ввозе не поступило электронно, плательщик НДС обязан уплатить
    НДС по ставке п. 1 ст. 503 (nk/nds/payment.py RATE_STD) в срок ст. 506. Пример: оборот 1 млн, ставка 16%: 160 000. Начисление: порядок лицевых счетов."""
    overdue = (today - turnover_date).days > 180 and not notice_received
    return {'overdue': overdue, 'vat': base * rate if overdue else 0.0}


def export_vat_refund_after_late_notice(vat_paid: float, penalties_paid: float, notice_after_180: bool) -> dict:
    """НК ст. 531 п. 3, 4: при несвоевременной и неполной уплате налоговый орган применяет обеспечительные меры и принудительное взыскание; если заявление поступило после 180 дней, уплаченный НДС подлежит зачёту и
    возврату (ст. 120-122), а пени, начисленные по п. 3, не возвращаются."""
    return {'vat_refund': vat_paid if notice_after_180 else 0.0, 'penalties_refund': 0.0, 'penalties_kept': penalties_paid}


def withdraw_by_self(changes_affect_base: bool) -> bool:
    """НК ст. 532 п. 1, 2: заявление о ввозе отзывается налогоплательщиком самостоятельно при изменениях сведений, не влияющих на налоговую базу; иначе по налоговому заявлению об отзыве отчётности (п. 3)."""
    return not changes_affect_base


def withdrawal_method(reason: str) -> str:
    """НК ст. 532 п. 3, 4: отзыв по налоговому заявлению при: ошибочном представлении; установлении налоговым органом отсутствия импорта; изменениях, влияющих на базу (в том числе по п. 2, 3 ст. 533). Методы: удаление
    (ошибочное, возврат в полном объёме за ненадлежащие качество или комплектацию, отсутствие импорта), замена (отзыв с одновременным новым), изменение (направлено не по месту нахождения). При замене и изменении
    в лицевых счетах сторнируются суммы отзываемого заявления."""
    return {'error': 'удаление', 'no_import': 'удаление', 'full_return': 'удаление', 'base_change': 'замена', 'wrong_authority': 'изменение'}[reason]


def amendment_allowed(period_under_complex_or_vat_excise_audit: bool, period_under_appeal: bool) -> bool:
    """НК ст. 532 п. 5: не допускается вносить изменения в заявление о ввозе: проверяемого периода (комплексные и тематические проверки по НДС и акцизам по предписанию), обжалуемого периода (срок подачи и рассмотрения
    жалобы по НДС и акцизам)."""
    return not (period_under_complex_or_vat_excise_audit or period_under_appeal)


def return_of_goods_treatment(full_return: bool, same_month_as_import: bool, reason: str = 'quality') -> str:
    """НК ст. 533 п. 1-3: возврат товаров ненадлежащего качества или комплектации (частичный или полный): до истечения месяца ввоза - сведения в заявлении не отражаются; частичный после месяца ввоза - сведения отражаются в
    заявлении, представленном взамен отозванного; полный после месяца ввоза - заявление отзывается методом удаления (ссылка п. 3 на «пп. 1) п. 3 ст. 532» неточна: удаление в пп. 1) п. 4: Н2-4-45)."""
    # Б2-36: особый порядок только при возврате «по причине ненадлежащих качества и (или) комплектации» (reason='quality'); иная причина (излишне отгруженное и т. п.): общий порядок отзыва по ст. 532
    if reason != 'quality':
        return 'общий порядок отзыва (ст. 532)'
    if same_month_as_import:
        return 'не отражается'
    return 'удаление (отзыв)' if full_return else 'замена заявления'


def import_vat_not_charged(loss_within_natural_norm: bool = False, spoilage_in_emergency: bool = False) -> bool:
    """НК ст. 533 п. 5: не облагаются НДС: утрата товаров в пределах норм естественной убыли; порча товаров в результате чрезвычайных ситуаций природного и техногенного характера. Утрата - уничтожение или потеря
    товара; порча - ухудшение качеств, при котором товар нельзя использовать для облагаемого оборота."""
    return bool(loss_within_natural_norm or spoilage_in_emergency)


# --- остаток ст. 511-519 (пункт 8.4а): ст. 515 п. 4, 516 п. 3, 517 п. 3, 4, 518 п. 4-8 ---
def auxiliary_service_place(main_service_place: str) -> str:
    """НК ст. 515 п. 4: при нескольких видах работ и услуг, порядок налогообложения которых регулирует глава 52, место реализации вспомогательных работ и услуг - место реализации основных."""
    return main_service_place


def lease_import_date(payment_due_date: date, accepted_on: date, payment_due_before_import: bool = False, early_final_settlement: Optional[date] = None,
                      lease_terms_violated_or_terminated_after_3y: bool = False, first: bool = True) -> date:
    """НК ст. 516 п. 3: дата облагаемого импорта при лизинге с переходом права собственности: дата оплаты части стоимости по договору (без вознаграждения), независимо от фактического размера и даты платежа;
    если срок оплаты по договору до даты ввоза - первая дата: дата принятия на учёт; досрочное погашение после трёх лет: последняя дата - дата окончательного расчёта; при нарушении п. 2 ст. 511 и при
    расторжении после трёх лет - дата принятия на учёт."""
    if lease_terms_violated_or_terminated_after_3y:
        return accepted_on
    if early_final_settlement and not first:
        return early_final_settlement
    if payment_due_before_import and first:
        return accepted_on
    return payment_due_date


def loan_in_kind_export_value(contract_value: Optional[float], documents_value: Optional[float], accounting_value: float) -> float:
    """НК ст. 517 п. 3: облагаемый оборот при экспорте по займу вещами: стоимость по договору; при её отсутствии - по товаросопроводительным документам; при отсутствии - по бухгалтерскому учёту."""
    return contract_value if contract_value else (documents_value if documents_value else accounting_value)


def export_turnover_correction_period(agreement_year: int, agreement_month: int) -> tuple:
    """НК ст. 517 п. 4: при изменении цены реализованных товаров (в сторону увеличения или уменьшения) либо уменьшении количества из-за возврата ненадлежащего качества или комплектации облагаемый оборот при экспорте
    корректируется в налоговом периоде, в котором участники изменили цену (согласовали возврат): (год, месяц)."""
    return agreement_year, agreement_month


def barter_import_value(contract_price: Optional[float], documents_price: Optional[float], accounting_price: float) -> float:
    """НК ст. 518 п. 4: облагаемый импорт по бартеру и займу вещами: по цене договора; при её отсутствии - по товаросопроводительным документам; иначе - по бухгалтерскому учёту (с учётом принципа цены в налоговых
    целях, п. 2 ст. 518)."""
    return contract_price if contract_price else (documents_price if documents_price else accounting_price)


def tolling_import_value(processing_works_cost: float, excise_on_products: float) -> float:
    """НК ст. 518 п. 5: облагаемый импорт продуктов переработки давальческого сырья - стоимость работ по переработке, включая акцизы по подакцизным продуктам переработки. Пример: работы 10 000 000, акциз 2 000 000: 12 000 000."""
    return processing_works_cost + excise_on_products


def lease_import_value(part_value_without_reward: float, payments_due_before_transfer: float = 0.0, first_date: bool = True, early_repayment_total: Optional[float] = None,
                       repaid_without_reward: float = 0.0, terminated_or_violated: bool = False, goods_value: float = 0.0, payments_taxed_before: float = 0.0, reward_to_date: float = 0.0, excise: float = 0.0,
                       due_before_import: bool = True, excise_reading: str = 'A', early_repayment_after_3y: bool = True, term_years: Optional[float] = None,
                       fixed_price_transfer: bool = False, term_share_of_useful_life: float = 0.0, pv_share_of_value: float = 0.0, ownership_transfer: bool = True,
                       minimum_price_value: Optional[float] = None, gap_reading: str = 'A') -> float:
    """НК ст. 518 п. 3 ч. 2 (Е2-15: акциз по подакцизному предмету лизинга включается в облагаемый импорт на дату принятия на учёт, то есть на первую дату) и п. 6: облагаемый импорт при лизинге с переходом собственности: часть стоимости на дату по ст. 516 п. 3 без вознаграждения; если срок оплаты до ввоза - на первую дату сумма всех платежей без
    вознаграждения со сроком до передачи; досрочное погашение: на последнюю дату = сумма всех платежей без вознаграждения минус погашенные; нарушение п. 2 ст. 511 или расторжение после трёх лет: стоимость ввезённых
    товаров минус платежи без вознаграждения, по которым косвенные налоги уплачены ранее, плюс вознаграждение до наступления случая.
    Новые параметры (по умолчанию прежний результат):
    due_before_import: п. 6 ч. 2 (sources/nk/st_0518.txt строка 17) применяется, если срок оплаты части стоимости «установлен до даты ввоза»; сумма берётся по
    платежам со сроком «до даты передачи». False (сроков до ввоза нет): первая дата это первая дата оплаты (ст. 516 п. 3), база часть стоимости.
    excise_reading: п. 3 ч. 2 (строка 12) привязывает акциз к дате принятия на учёт, а датой облагаемого импорта при лизинге является дата оплаты части
    стоимости (ст. 516 п. 3, sources/nk/st_0516.txt строка 18): 'A' (по умолчанию, Е2-15) акциз в базе первой даты; 'B' по букве ни в одну дату п. 6 не
    входит (дата принятия на учёт не дата облагаемого импорта). Развилка в реестре не записана (реестры вне правки ядра).
    early_repayment_after_3y: ст. 511 п. 2 ч. 3 (sources/nk/st_0511.txt строка 16): досрочное погашение (прекращение обязательств) до истечения трёх лет:
    сделка не лизинг, база по п. 6 ч. 4 (False), как terminated_or_violated.
    term_years, fixed_price_transfer, term_share_of_useful_life, pv_share_of_value: условия ст. 511 п. 2 (срок свыше трёх лет и одно из пп. 1)-3)) через
    nk/eaeu/vat.py::is_lease; если term_years задан и условия не выполнены, сделка не лизинг, база по п. 6 ч. 4.
    ownership_transfer: п. 6 и ст. 516 п. 3 только для лизинга с переходом права собственности; False: база по п. 1, 2 (стоимость товаров goods_value
    на дату принятия на учёт, ст. 516 п. 2): на первую дату goods_value плюс акциз, на остальные 0.
    minimum_price_value, gap_reading: п. 6 ч. 1 отсылает к принципу п. 2, развилка Р3.2-13 (docs/v3/razvilki.md): часть стоимости ниже минимального уровня:
    'A' база по минимальному уровню (налог с учётом разницы, ч. 7), 'B' база не меняется (разница начисляется на лицевой счёт, ч. 8)."""
    if excise_reading not in ('A', 'B'):
        raise ValueError(f'excise_reading {excise_reading!r}: допустимо A, B')
    if gap_reading not in ('A', 'B'):
        raise ValueError(f'gap_reading {gap_reading!r}: допустимо A, B (Р3.2-13)')
    if not ownership_transfer:          # ст. 518 п. 1, 2; ст. 516 п. 2
        return goods_value + excise if first_date else 0.0
    not_lease = terminated_or_violated
    if term_years is not None:
        from nk.eaeu.vat import is_lease
        not_lease = not_lease or not is_lease(term_years, fixed_price_transfer, term_share_of_useful_life, pv_share_of_value)
    if early_repayment_total is not None and not first_date and not early_repayment_after_3y:
        not_lease = True                # ст. 511 п. 2 ч. 3: прекращение обязательств до трёх лет
    if not_lease:
        return max(goods_value - payments_taxed_before, 0.0) + reward_to_date
    add = excise if (first_date and excise_reading == 'A') else 0.0
    if early_repayment_total is not None and not first_date:
        return max(early_repayment_total - repaid_without_reward, 0.0)
    if first_date and payments_due_before_transfer and due_before_import:
        return payments_due_before_transfer + add
    part = part_value_without_reward
    if minimum_price_value is not None and gap_reading == 'A':
        part = max(part, minimum_price_value)
    return part + add


def authority_correction_allowed(by_authority_order: bool, transfer_pricing: bool) -> bool:
    """НК ст. 518 п. 7: налоговые органы при контроле вправе корректировать размер облагаемого импорта в порядке, определённом уполномоченным органом, и (или) с учётом трансфертного ценообразования; налогоплательщик
    самостоятельно корректирует размер по тому же порядку."""
    return bool(by_authority_order or transfer_pricing)


def price_increase_correction_base(original_base: float, new_price_total: float, accepted_month_ended: bool) -> float:
    """НК ст. 518 п. 8: при увеличении участниками цены импортированных товаров после истечения месяца принятия на учёт размер облагаемого импорта корректируется (увеличивается на разницу, срок: ст. 530 п. 5, 10).
    Возвращает дополнительную базу."""
    return max(new_price_total - original_base, 0.0) if accepted_month_ended else 0.0
