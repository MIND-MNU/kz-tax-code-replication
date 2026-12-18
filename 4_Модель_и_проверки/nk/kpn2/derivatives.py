"""КПН: производные финансовые инструменты (НК ст. 289-293 и ст. 342 в части признания убытка)."""
from typing import Optional

PURPOSES = ('hedging', 'delivery', 'other')
LONG_TERM_MONTHS = 12      # ст. 291 п. 1


def purpose_regime(purpose: str) -> str:
    """НК ст. 289 п. 1, 3, 4: ПФИ подразделяются на используемые в целях хеджирования, поставки базового актива и иных целей; хеджирование и поставка: налоговый учёт по ст. 292 и 293;
    иные цели: сальдо по ст. 289 п. 4. Возвращает название режима."""
    if purpose not in PURPOSES:
        raise ValueError(purpose)
    return {'hedging': 'art292', 'delivery': 'art293', 'other': 'art289_p4'}[purpose]


def is_long_term(term_months: float, is_swap: bool = False, payments_before_end_depend_on_indicator: bool = True, swap_term_condition_applies: bool = False,
                 payments_before_end: Optional[bool] = None, payment_size_depends_on_indicator: Optional[bool] = None) -> bool:
    """НК ст. 291 п. 1 (sources/nk/st_0291.txt, строка 2): «Доход по свопу, а также иному производному финансовому инструменту, срок действия которого превышает двенадцать месяцев со дня
    его заключения и исполнение которого предусматривает осуществление платежей до окончания срока действия финансового инструмента, размер которых зависит от изменения цены, курса
    валюты, показателей процентных ставок, индексов и иного установленного таким производным финансовым инструментом показателя, определяется как превышение поступлений над расходами».
    Два определения (срок свыше двенадцати месяцев и платежи до окончания срока) соединены союзом «и» и относятся к одному слову. Развилка Р2-3-5. Вариант А (по умолчанию): оба
    определения относятся только к «иному» инструменту, своп длительный без условий (при любом сроке и любом значении payments_before_end_depend_on_indicator); так читается
    государственный текст (sources/nk2025_kaz.txt, строка 5186): оба оборота стоят перед «өзге туынды қаржы құралы», своп назван до «сондай-ақ» без определений. Вариант Б
    (swap_term_condition_applies=True): оба определения относятся и к свопу: и своп, и иной инструмент длительные только при сроке свыше 12 месяцев и платежах до окончания срока.
    К-1.15 (10.12.2026): раньше в варианте А условие о платежах применялось и к свопу (своп без таких платежей считался обычным), чего ни один из двух текстов не даёт.
    Пример: is_long_term(6, is_swap=True, payments_before_end_depend_on_indicator=False): А True, Б False.
    Два признака нормы отдельно (умолчание None: берётся общий флаг payments_before_end_depend_on_indicator): payments_before_end «исполнение предусматривает осуществление
    платежей до окончания срока действия»; payment_size_depends_on_indicator «размер которых зависит от изменения цены, курса валюты, ... показателя». Заданный признак
    заменяет свою часть общего флага; нужны оба. Пример: срок 13 месяцев, размер зависит от курса, но все платежи в конце срока: не длительный (False)."""
    if is_swap and not swap_term_condition_applies:
        return True
    if payments_before_end is not None or payment_size_depends_on_indicator is not None:
        before = payments_before_end_depend_on_indicator if payments_before_end is None else payments_before_end
        size = payments_before_end_depend_on_indicator if payment_size_depends_on_indicator is None else payment_size_depends_on_indicator
        return bool(before and size) and term_months > LONG_TERM_MONTHS
    return payments_before_end_depend_on_indicator and term_months > LONG_TERM_MONTHS


def derivative_result(receipts: float, expenses: float) -> float:
    """НК ст. 290 п. 1-3, 291 п. 1-3, 342 п. 1: результат по ПФИ = поступления (платежи к получению или полученные при промежуточных расчётах и на день исполнения) минус расходы (платежи к выплате
    или выплаченные). Положительный результат доход, отрицательный убыток (ст. 342)."""
    return receipts - expenses


def recognition_day(kind: str) -> str:
    """НК ст. 290 п. 1 часть вторая: доход по обычному ПФИ признаётся на день исполнения, досрочного или иного прекращения прав или обязательств, а также на день сделки, требования по которой
    полностью или частично компенсируют обязательства по ранее совершённой сделке. Для длительного ПФИ (ст. 291 п. 1 часть вторая): в каждом налоговом периоде, где возникает превышение поступлений
    над расходами за этот период. kind: 'ordinary' или 'long_term'."""
    return {'ordinary': 'execution_termination_or_offsetting_deal', 'long_term': 'each_tax_period'}[kind]


def long_term_period_income(receipts_in_period: float, expenses_in_period: float) -> float:
    """НК ст. 291 п. 1-3: доход по длительному ПФИ за налоговый период = превышение платежей, подлежащих получению (полученных) в периоде, над подлежащими выплате (уплаченными) в периоде; отрицательное
    превышение дохода не образует (убыток по ст. 342 п. 1 часть третья)."""
    return max(receipts_in_period - expenses_in_period, 0.0)


def long_term_period_loss(receipts_in_period: float, expenses_in_period: float) -> float:
    """НК ст. 342 п. 1 часть третья: убыток по длительному ПФИ: превышение расходов над поступлениями периода."""
    return max(expenses_in_period - receipts_in_period, 0.0)


def other_purpose_income(incomes: list, losses_current: list, losses_carried: float = 0.0) -> dict:
    """НК ст. 289 п. 4: доход по ПФИ иных целей = сумма доходов по ст. 290, 291 минус сумма убытков за период минус убытки прошлых периодов; убыток переносится (ст. 342 п. 1 последняя часть: на 10 лет
    включительно, компенсируется за счёт доходов по ПФИ иных целей). Возвращает {'income': ..., 'loss_carry': ...}."""
    net = sum(incomes) - sum(losses_current) - max(losses_carried, 0.0)
    return {'income': max(net, 0.0), 'loss_carry': max(-net, 0.0)}


def hedging_result_recognition(hedged_item_is_specific_deal: bool, hedged_result_day_period: Optional[int] = None, derivative_recognized_period: Optional[int] = None) -> Optional[int]:
    """НК ст. 292 п. 3-4: доход или убыток по ПФИ, у которого объект хеджирования конкретная сделка, учитывается по нормам объекта хеджирования на день признания результата хеджируемой сделки
    (период hedged_result_day_period); иначе включается в доход или вычеты в периоде признания по ст. 290, 291 (derivative_recognized_period)."""
    return hedged_result_day_period if hedged_item_is_specific_deal else derivative_recognized_period


def hedge_documented(recognised_as_hedge_in_accounting: bool, calculation_prepared: bool, reduces_possible_losses: bool) -> bool:
    """НК ст. 292 п. 1-2: хеджированием признаются операции, признанные инструментами хеджирования в бухгалтерском учёте (МСФО или законодательство о бухучёте), при расчёте налогоплательщика, подтверждающем,
    что операции приводят (могут привести) к снижению возможных убытков (недополучению прибыли) по сделкам с объектом хеджирования. Нет любого условия: ПФИ иных целей."""
    return recognised_as_hedge_in_accounting and calculation_prepared and reduces_possible_losses


def delivery_derivative_split(underlying_payments_and_receipts: float, derivative_receipts: float, derivative_expenses: float) -> dict:
    """НК ст. 293 п. 1-2: если ПФИ применяется для приобретения или реализации базового актива, платежи и поступления по базовому активу не включаются в расходы и поступления по ПФИ и учитываются по нормам
    для базового актива. Возвращает {'derivative_result': поступления - расходы по самому ПФИ, 'underlying': сумма по базовому активу}."""
    return {'derivative_result': derivative_receipts - derivative_expenses, 'underlying': underlying_payments_and_receipts}
