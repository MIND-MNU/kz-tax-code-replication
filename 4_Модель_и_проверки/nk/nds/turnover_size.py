"""НДС: размер оборота и облагаемого импорта (НК ст. 461-466)."""

from nk.core.tri import UNKNOWN, or3


def sale_size(price_excl_vat: float, installment_payments_total: float | None = None, payment_for_third_party_commission: float | None = None) -> float:
    """НК ст. 461 п. 1-2: размер оборота по реализации: стоимость по ценам сторонами без НДС; при рассрочке с учётом всех платежей по договору;
    при проплате за третьих лиц комиссионное вознаграждение."""
    if payment_for_third_party_commission is not None:
        return payment_for_third_party_commission
    return installment_payments_total if installment_payments_total is not None else price_excl_vat


def excise_in_turnover(excise: float, tolling_producer_gasoline_diesel: bool = False) -> float:
    """НК ст. 461 п. 3: акциз при передаче бензина (кроме авиационного), дизтоплива из давальческого сырья не включается в оборот производителя-переработчика; в остальных случаях включается."""
    return 0.0 if tolling_producer_gasoline_diesel else excise


def remainder_goods_turnover(book_value: float, split_doc_value: float | None = None) -> float:
    """НК ст. 461 п. 4: оборот в виде остатков товаров по балансовой стоимости без переоценки и обесценения; при снятии с учёта в связи с реорганизацией: стоимость по разделительному балансу, но не ниже балансовой."""
    return max(book_value, split_doc_value) if split_doc_value is not None else book_value


def fx_to_tenge(amount_fx: float, official_rate_on_turnover_date: float) -> float:
    """НК ст. 461 п. 6, ст. 463 п. 2: пересчёт по официальному курсу на дату совершения оборота."""
    return amount_fx * official_rate_on_turnover_date


def pledge_size(kind: str, price_excl_vat: float = 0.0, assessed_value: float = 0.0) -> float:
    """НК ст. 462 п. 1: залогодатель: при реализации залога цена без НДС (пп. 1); при обращении в собственность залогодержателя текущая оценочная стоимость (пп. 2)."""
    if kind == 'sale':
        return price_excl_vat
    if kind == 'to_pledgee':
        return assessed_value
    raise ValueError(kind)


def enterprise_sale_size(book_assets_with_vat_offset: float, price: float, book_assets_total: float, book_liabilities: float) -> float:
    """НК ст. 462 п. 3: продажа предприятия как комплекса: балансовая стоимость имущества, по которому НДС был в зачёте, плюс положительная или минус отрицательная
    разница между ценой договора и чистыми активами (активы минус обязательства)."""
    return book_assets_with_vat_offset + (price - (book_assets_total - book_liabilities))


def finance_lease_size(kind: str, payment_excl_vat_and_fee: float = 0.0, total_payments: float = 0.0, taxed_part: float = 0.0, accrued_fee: float = 0.0) -> float:
    """НК ст. 462 п. 4: финансовый лизинг: 1) периодический платёж без вознаграждения и НДС; 2) сумма платежей со сроком до передачи; 3) для досрочно погашенных: общая сумма платежей
    минус уже облагаемый оборот (taxed_part); 4) начисленное вознаграждение."""
    if kind in ('periodic', 'prepaid_before_transfer'):
        return payment_excl_vat_and_fee
    if kind == 'early_repaid':
        return total_payments - taxed_part
    if kind == 'fee':
        return accrued_fee
    raise ValueError(kind)


def gratuitous_transfer_size(book_value: float) -> float:
    """НК ст. 462 п. 5: безвозмездная передача товаров: балансовая стоимость без переоценки и обесценения."""
    return book_value


def free_use_asset_size(vat_offset: float, months_of_use: float, months_in_period: float, vat_rate_pct: float) -> float:
    """НК ст. 462 п. 5: актив в безвозмездном пользовании: Са = (НДС пр / Си) х Тф / ставка, где Си срок использования в месяцах (по умолчанию 120 для прочих активов),
    Тф месяцы передачи в периоде, ставка в долях (процент / 100)."""
    return (vat_offset / months_of_use) * months_in_period / (vat_rate_pct / 100.0)


def claim_assignment_size(assignment_price: float, claim_value: float, loan_interest_in_price: float | None = None, interest_receivable: float | None = None) -> float:
    """НК ст. 462 п. 6: уступка требования по товарам, работам, услугам: положительная разница цены уступки и стоимости требования; по кредитам: положительная разница вознаграждения
    в цене уступки и вознаграждения к получению."""
    if loan_interest_in_price is not None:
        return max(0.0, loan_interest_in_price - (interest_receivable or 0.0))
    return max(0.0, assignment_price - claim_value)


def commission_size(commission_fee: float, nonresident_services_value: float = 0.0, reading_462: str = 'A', contract: str = 'commission') -> float:
    """НК ст. 462 п. 9, п. 10: размер оборота по реализации комиссионера (п. 9) и экспедитора (п. 10): вознаграждение без НДС и стоимость работ, услуг,
    являющихся оборотом по приобретению работ, услуг от нерезидента. У поверенного (п. 7 пп. 3)) оборот определяется только «в размере вознаграждения без
    включения в него налога на добавленную стоимость, предусмотренного» договором поручения: второго слагаемого в п. 7 нет, для поверенного
    nonresident_services_value не передаётся (А4-60 п. 3: прежняя докстрока относила сумму двух слагаемых и к поверенному).
    Развилка Р3.9-462-1 (находка Н3.5-71). П. 9, комиссионер: «в размере одной из следующих сумм», критерия выбора нет; п. 10, экспедитор: «в размере
    следующих сумм» (обе). reading_462 относится к комиссионеру:
    'A' (по умолчанию, прежнее поведение): обе суммы, как у экспедитора; для экспедитора (п. 10) применяется только это значение;
    'B': только вознаграждение (стоимость работ, услуг нерезидента остаётся оборотом по приобретению и в оборот по реализации не входит);
    'C': стоимость работ, услуг от нерезидента, когда такой оборот есть (больше нуля), иначе вознаграждение.
    Пример: вознаграждение 1 000 000, услуги нерезидента 10 000 000: A 11 000 000, B 1 000 000, C 10 000 000 (НДС 16%: 1 760 000, 160 000, 1 600 000).
    contract: вид договора: 'commission' (по умолчанию, п. 9, по reading_462); 'forwarding' (п. 10, sources/nk/st_0462.txt:41-43: «в размере
    следующих сумм», обе при любом reading_462); 'agency' (договор поручения, п. 7 пп. 3), st_0462.txt:34: только вознаграждение, стоимость услуг
    нерезидента не входит). Иное значение: ValueError. Пример: 1 000 000 и 10 000 000: экспедитор 11 000 000 при любом чтении, поверенный 1 000 000."""
    if contract not in ('commission', 'forwarding', 'agency'):
        raise ValueError(f"contract: допустимо 'commission', 'forwarding', 'agency', передано {contract!r}")
    if reading_462 not in ('A', 'B', 'C'):
        raise ValueError(reading_462)
    if contract == 'forwarding':      # п. 10: обе суммы
        return commission_fee + nonresident_services_value
    if contract == 'agency':          # п. 7 пп. 3): вознаграждение без НДС
        return commission_fee
    if reading_462 == 'B':
        return commission_fee
    if reading_462 == 'C':
        return nonresident_services_value if nonresident_services_value > 0 else commission_fee
    return commission_fee + nonresident_services_value


def settlement_to_employee_size(owed_to_employee: float, vat_rate_pct: float) -> float:
    """НК ст. 462 п. 12: Ор = Зр х 100 / (100 + ставка) при передаче товара, работ, услуг работнику в погашение долга."""
    return owed_to_employee * 100.0 / (100.0 + vat_rate_pct)


def unreturned_container_size(book_value: float, reading: str = 'A', actual_return_book_value: float | None = None) -> float:
    """НК ст. 462 п. 14: невозвращённая возвратная тара: балансовая стоимость на дату возврата без переоценки и обесценения (НК ст. 453 пп. 5)).
    Развилка Р3.9-A79 (docs/razvilki.md, ст. 462 п. 14, sources/nk/st_0462.txt строка 51: «на дату ее возврата»): reading 'A' (по умолчанию, прежнее
    поведение): дата возврата это установленный договором срок возврата, book_value балансовая стоимость на эту дату; 'B': фактическая дата возврата,
    actual_return_book_value балансовая стоимость на неё; тара не возвращена совсем (actual_return_book_value=None): оборот по букве не определён, ValueError.
    Иное значение reading: ValueError. Пример: 1 000 000 на срок возврата, 880 000 на фактическую дату: 'A' 1 000 000, 'B' 880 000."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading={reading!r}: допустимо 'A' | 'B' (Р3.9-A79)")
    if reading == 'B':
        if actual_return_book_value is None:
            raise ValueError('Р3.9-A79, вариант Б: тара не возвращена, даты возврата нет, оборот не определён (НК ст. 462 п. 14)')
        return actual_return_book_value
    return book_value


def special_margin_size(kind: str, sale_price: float, cost: float = 0.0, extra_costs: float = 0.0) -> float:
    """НК ст. 462 п. 15: оборот как положительная разница: пп. 1) автомобили, купленные у физлиц; пп. 2) туроператор выездного туризма (цена минус страхование, перевозка, проживание, вознаграждение
    агента); пп. 4) товары без НДС в зачёте; пп. 6) жилое здание без НДС. Ценные бумаги и доли по ст. 250: прирост стоимости (kind 'securities')."""
    if kind not in ('car_from_individuals', 'outbound_tour', 'securities', 'goods_without_vat_offset', 'residential_building'):
        raise ValueError(kind)
    return max(0.0, sale_price - cost - extra_costs)


def distribution_to_participant_size(book_value: float, paid_in_capital_share: float) -> float:
    """НК ст. 462 п. 15 пп. 5): передача товара участнику при ликвидации, уменьшении капитала, выкупе доли или акций: положительная разница балансовой стоимости и оплаченного уставного капитала на долю."""
    return max(0.0, book_value - paid_in_capital_share)


def nonresident_purchase_size(cost_by_act: float, tax_withheld_at_source: float) -> float:
    """НК ст. 463 п. 1: оборот по приобретению у нерезидента: стоимость по акту, включая КПН или ИПН, подлежащий удержанию у источника."""
    return cost_by_act + tax_withheld_at_source


ADJUSTMENT_CAUSES = {'return', 'terms_change', 'price_change', 'discount', 'container_return', 'other'}   # ст. 464 п. 2 пп. 1)-6)


def adjust_turnover(prior_turnover: float, delta: float, cause: str, has_documents: bool = True, is_error_fix: bool = False,
                    is_reimport: bool = False) -> float:
    """НК ст. 464: корректировка оборота. Не применяется при исправлении ошибок (п. 3), нужны документы (п. 4); уменьшение не больше ранее отражённого оборота (п. 6).
    Возвращает сумму корректировки, включаемую в оборот периода наступления случая (п. 5).
    П. 2 пп. 1): возврат товара корректирует оборот, за исключением ввоза в таможенной процедуре реимпорта (is_reimport; там ст. 462 п. 2)."""
    if cause not in ADJUSTMENT_CAUSES:
        raise ValueError(cause)
    if cause == 'return' and is_reimport:
        return 0.0
    if is_error_fix or not has_documents:
        return 0.0
    if delta < 0:
        return -min(-delta, prior_turnover)
    return delta


def adjustment_vat_rate(rate_on_event_date: float) -> float:
    """НК ст. 464 п. 7: при увеличении оборота НДС по ставке на дату наступления случая корректировки."""
    return rate_on_event_date


def doubtful_claim_reduction(claim: float, prior_turnover: float, years_since_period_start: float = 0.0, debtor_excluded_bankrupt: bool = False,
                             bankruptcy_procedure_done: bool = False, art_267_ok: bool = True) -> float:
    """НК ст. 465: право уменьшить оборот по сомнительному требованию: через 3 года с начала периода срока исполнения (пп. 1), при исключении банкрота из реестра БИН (пп. 2) или
    завершении банкротства физлица (пп. 3); условия ст. 267; в пределах ранее отражённого оборота (п. 2)."""
    if not art_267_ok:
        return 0.0
    if years_since_period_start >= 3 or debtor_excluded_bankrupt or bankruptcy_procedure_done:
        return min(claim, prior_turnover)
    return 0.0


def doubtful_claim_vat_reduction(reduction: float, rate_on_turnover_date: float) -> float:
    """НК ст. 465 п. 2: уменьшение оборота по сомнительному требованию делается с применением ставки НДС, действовавшей на дату совершения оборота
    (а не ставки на дату уменьшения). Возвращает НДС к уменьшению. Пример: 1 000 000 при ставке 12% в 2025 году: 120 000, при уменьшении в 2028 не 160 000."""
    return reduction * rate_on_turnover_date


def import_size(customs_value: float, taxes_duties: float = 0.0, vat_on_import: float = 0.0, processing_products: bool = False, processing_cost: float = 0.0) -> float:
    """НК ст. 466: размер облагаемого импорта: таможенная стоимость плюс налоги, пошлины к уплате при ввозе, кроме НДС на импорт (п. 1); продукты переработки: стоимость операций по переработке (п. 2).
    Параметр vat_on_import в размер не входит."""
    return processing_cost if processing_products else customs_value + taxes_duties


def islamic_bank_size(markup_receivable: float, buyer_refused_resale: bool = False, resale_price_excl_vat: float = 0.0) -> float:
    """НК ст. 462 п. 8: исламский банк как торговый посредник: оборот равен причитающемуся доходу (наценка по договору о коммерческом кредите); не применяется при реализации товара третьему лицу
    после отказа покупателя (тогда общие правила ст. 461: sale_size от цены продажи третьему лицу, resale_price_excl_vat)."""
    return sale_size(resale_price_excl_vat) if buyer_refused_resale else markup_receivable


def free_zone_loss_size(book_value: float) -> float:
    """НК ст. 462 п. 13: утрата товара, купленного без НДС в свободной таможенной зоне (кроме товаров ст. 474): балансовая стоимость на дату установления утраты."""
    return book_value


def reimport_size(export_turnover: float, units_exported: float, units_reimported: float) -> float:
    """НК ст. 462 п. 2: оборот при реимпорте пропорционален объёму реимпортируемого товара в единицах измерения экспорта, по стоимости, по которой
    отражён оборот по экспорту. Пример: экспорт 1 000 ед., оборот 10 000 000, реимпорт 300 ед.: 3 000 000."""
    if units_exported <= 0:
        return 0.0
    return export_turnover * min(units_reimported, units_exported) / units_exported


def gratuitous_works_size(goods_book_value: float, works_cost: float, used_for_free_works: bool = True, vat_credited: bool = True,
                          in_expenses: bool = True) -> float:
    """НК ст. 462 п. 5 ч. 2: безвозмездные работы, услуги: балансовая стоимость использованных товаров и стоимость работ, услуг при
    одновременном соблюдении трёх условий (использованы на безвозмездное выполнение; НДС был в зачёте, включая пропорциональный метод; отнесены
    к расходам). Иначе по этой части 0."""
    if used_for_free_works and vat_credited and in_expenses:
        return goods_book_value + works_cost
    return 0.0


def doubtful_claim_payment_received(payment: float, reduced_earlier: float, rate_on_turnover_date: float) -> tuple[float, float]:
    """НК ст. 465 п. 3: оплата получена после использования права на уменьшение (п. 1): облагаемый оборот увеличивается на стоимость оплаты
    в периоде получения оплаты со ставкой, действующей на дату совершения оборота. Увеличение не больше ранее уменьшенного оборота.
    Возвращает (увеличение оборота, НДС). Пример: уменьшено 1 000 000, получено 1 000 000, ставка 16%: оборот +1 000 000, НДС 160 000."""
    inc = max(min(payment, reduced_earlier), 0.0)
    return inc, inc * rate_on_turnover_date


def excise_in_turnover_3vl(excise: float, tolling_producer_gasoline_diesel=UNKNOWN):
    """НК ст. 461 п. 3: как excise_in_turnover, но признак «передача бензина (кроме авиационного), дизтоплива из давальческого сырья производителем-переработчиком»
    может быть неизвестен. Акциза нет (0): оборот 0 при любом признаке. Иначе неизвестный признак даёт UNKNOWN."""
    if excise == 0:
        return 0.0
    if tolling_producer_gasoline_diesel is UNKNOWN or tolling_producer_gasoline_diesel is None:
        return UNKNOWN
    return excise_in_turnover(excise, tolling_producer_gasoline_diesel)


def adjust_turnover_3vl(prior_turnover: float, delta: float, cause: str, has_documents=UNKNOWN, is_error_fix=UNKNOWN, is_reimport=UNKNOWN):
    """НК ст. 464 п. 2-4, 6: как adjust_turnover, но наличие документов, исправление ошибки и реимпорт могут быть неизвестны. Корректировка 0 (delta == 0): 0.
    Установленное исправление ошибки (п. 3) или отсутствие документов (п. 4): 0. Реимпорт (п. 2 пп. 1) касается только причины «return»: для других причин не нужен.
    Если результат зависит от неизвестного факта: UNKNOWN."""
    if cause not in ADJUSTMENT_CAUSES:
        raise ValueError(cause)
    unk = lambda x: x is UNKNOWN or x is None
    if delta == 0 or is_error_fix is True or has_documents is False:
        return 0.0
    if cause == 'return':
        if is_reimport is True:
            return 0.0
        if unk(is_reimport):
            return UNKNOWN
    if unk(is_error_fix) or unk(has_documents):
        return UNKNOWN
    return adjust_turnover(prior_turnover, delta, cause, has_documents, is_error_fix, is_reimport is True)


def doubtful_claim_reduction_3vl(claim: float, prior_turnover: float, years_since_period_start=UNKNOWN, debtor_excluded_bankrupt=UNKNOWN,
                                 bankruptcy_procedure_done=UNKNOWN, art_267_ok=UNKNOWN):
    """НК ст. 465 п. 1-2: как doubtful_claim_reduction, но срок, исключение банкрота, завершение банкротства физлица и условия ст. 267 могут быть неизвестны.
    Условия ст. 267 не выполнены: 0. Основание (пп. 1-3) установлено при выполненных условиях: min(требование, ранее отражённый оборот). Основания нет при всех известных: 0.
    Иначе UNKNOWN. Нулевое требование или нулевой ранее отражённый оборот: 0."""
    unk = lambda x: x is UNKNOWN or x is None
    if art_267_ok is False or min(claim, prior_turnover) <= 0:
        return 0.0
    grounds = or3(UNKNOWN if unk(years_since_period_start) else years_since_period_start >= 3, debtor_excluded_bankrupt, bankruptcy_procedure_done)
    if grounds is False:
        return 0.0
    if grounds is True and art_267_ok is True:
        return min(claim, prior_turnover)
    return UNKNOWN


# --- М-1, часть 52 (исполнитель 16): обязательный список аудитора 5, строки 91-96 ---
# Суммы и пределы: UNKNOWN значит «не задано»; None сохраняет значение исходной функции («такого основания нет»). Неизвестная сумма может быть любой неотрицательной.
def sale_size_3vl(price_excl_vat: float, installment_payments_total=UNKNOWN, payment_for_third_party_commission=UNKNOWN):
    """НК ст. 461 п. 1-2 (М-1): размер оборота по реализации: сумма или UNKNOWN. В sale_size по умолчанию это не рассрочка и не проплата за третьих лиц (оба параметра None);
    здесь оба по умолчанию UNKNOWN. installment_payments_total: сумма всех платежей по договору рассрочки (п. 1 ч. 2), None: не рассрочка, UNKNOWN: не задано.
    payment_for_third_party_commission: комиссионное вознаграждение при проплате за третьих лиц (п. 2), None: не такая услуга, UNKNOWN: не задано.
    Вознаграждение задано числом: оно и есть оборот, рассрочка не нужна. Установлено, что услуги проплаты нет: решает рассрочка. Иначе UNKNOWN."""
    if payment_for_third_party_commission is UNKNOWN:
        return UNKNOWN
    if payment_for_third_party_commission is None and installment_payments_total is UNKNOWN:
        return UNKNOWN
    return sale_size(price_excl_vat, installment_payments_total, payment_for_third_party_commission)


def remainder_goods_turnover_3vl(book_value: float, split_doc_value=UNKNOWN):
    """НК ст. 461 п. 4 (М-1): оборот в виде остатков товаров: сумма или UNKNOWN. В remainder_goods_turnover по умолчанию снятия с учёта в связи с реорганизацией нет
    (split_doc_value=None: балансовая стоимость, п. 4 ч. 2 пп. 2)); здесь по умолчанию UNKNOWN. split_doc_value: стоимость по разделительному балансу или передаточному акту
    (пп. 1): «но не ниже балансовой стоимости»), None: не реорганизация, UNKNOWN: не задано, тогда результат UNKNOWN (стоимость по акту может превысить балансовую)."""
    if split_doc_value is UNKNOWN:
        return UNKNOWN
    return remainder_goods_turnover(book_value, split_doc_value)


def claim_assignment_size_3vl(assignment_price: float, claim_value: float, loan_interest_in_price=UNKNOWN, interest_receivable=UNKNOWN):
    """НК ст. 462 п. 6 (М-1): размер оборота при уступке права требования: сумма или UNKNOWN. В claim_assignment_size по умолчанию требование не по кредиту
    (loan_interest_in_price=None: часть первая п. 6), а вознаграждение к получению None читается как 0; здесь оба по умолчанию UNKNOWN.
    loan_interest_in_price: вознаграждение в цене уступки (часть вторая п. 6), None: требование не по кредиту (займу, микрокредиту), UNKNOWN: не задано.
    interest_receivable: вознаграждение к получению от должника на дату уступки, None: как в исходной функции (0), UNKNOWN: не задано.
    Требование не по кредиту: положительная разница цены уступки и стоимости требования, вознаграждение не нужно. По кредиту с неизвестным вознаграждением к получению:
    0, если вознаграждения в цене уступки нет (не больше 0), иначе UNKNOWN. Не задано, по кредиту ли требование: UNKNOWN."""
    if loan_interest_in_price is UNKNOWN:
        return UNKNOWN
    if loan_interest_in_price is None:
        return claim_assignment_size(assignment_price, claim_value)
    if interest_receivable is UNKNOWN:
        return 0.0 if loan_interest_in_price <= 0 else UNKNOWN
    return claim_assignment_size(assignment_price, claim_value, loan_interest_in_price, interest_receivable)


def import_size_3vl(customs_value: float, taxes_duties: float = 0.0, vat_on_import: float = 0.0, processing_products=None, processing_cost: float = 0.0):
    """НК ст. 466 (М-1): размер облагаемого импорта: сумма или UNKNOWN. В import_size по умолчанию товар не продукт переработки вне таможенной территории ЕАЭС (п. 2);
    здесь признак не подставляется (None или UNKNOWN: не задан): результат известен, только если стоимость операций по переработке равна таможенной стоимости с налогами
    и пошлинами (оба порядка дают одну сумму)."""
    from nk.core.tri import by_cases3
    return by_cases3(import_size, {'processing_products': (True, False)}, customs_value=customs_value, taxes_duties=taxes_duties, vat_on_import=vat_on_import,
                     processing_products=processing_products, processing_cost=processing_cost)


def islamic_bank_size_3vl(markup_receivable: float, buyer_refused_resale=None, resale_price_excl_vat: float = 0.0):
    """НК ст. 462 п. 8 (М-1): оборот исламского банка как торгового посредника: сумма или UNKNOWN. В islamic_bank_size по умолчанию отказа покупателя от договора
    о коммерческом кредите нет (оборот равен наценке); здесь факт не подставляется (None или UNKNOWN: не задан): при отказе и реализации третьему лицу действует ст. 461
    (цена продажи третьему лицу), поэтому результат известен, только если наценка равна этой цене."""
    from nk.core.tri import by_cases3
    return by_cases3(islamic_bank_size, {'buyer_refused_resale': (True, False)}, markup_receivable=markup_receivable, buyer_refused_resale=buyer_refused_resale,
                     resale_price_excl_vat=resale_price_excl_vat)


def gratuitous_works_size_3vl(goods_book_value: float, works_cost: float, used_for_free_works=None, vat_credited=None, in_expenses=None):
    """НК ст. 462 п. 5 ч. 2 (М-1): оборот по безвозмездно выполненным работам, оказанным услугам: сумма или UNKNOWN. В gratuitous_works_size три условия («в случае
    одновременного соответствия»: использованы на безвозмездное выполнение; НДС при приобретении учтён как разрешённый к зачёту; отнесены к расходам) по умолчанию
    выполнены; здесь не подставляются (None или UNKNOWN: не задано). Установлено, что хотя бы одно условие не выполнено: 0 при любых остальных; все три выполнены: сумма
    балансовой стоимости товаров и стоимости работ, услуг; нулевая сумма: 0; иначе UNKNOWN."""
    from nk.core.tri import by_cases3
    tb = (True, False)
    return by_cases3(gratuitous_works_size, {'used_for_free_works': tb, 'vat_credited': tb, 'in_expenses': tb}, goods_book_value=goods_book_value,
                     works_cost=works_cost, used_for_free_works=used_for_free_works, vat_credited=vat_credited, in_expenses=in_expenses)
