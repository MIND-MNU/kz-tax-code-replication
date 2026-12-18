"""Упрощённый порядок возврата превышения НДС (НК ст. 127). Развилка Р4.2-1 (12.2б).

Норма ст. 127 п. 2: упрощённый порядок вправе применить плательщики: 1) состоящие на налоговом мониторинге, которые
в течение календарного года совершали обороты по нулевой ставке; 2) у которых обороты по нулевой ставке составляют
не менее 50 процентов общего облагаемого оборота за налоговый период. Текст не говорит, соединены ли пункты 1) и 2)
союзом «и» (оба условия) или «или» (любое из двух). Оба чтения закодированы переключателем variant.
Условия п. 3 (одновременно): нет неисполненного уведомления на дату требования; сумма подтверждена проверкой
в течение 12 месяцев до требования. Срок п. 4: 15 рабочих дней со дня требования.
"""

WORKING_DAYS_SIMPLIFIED = 15  # НК ст. 127 п. 4
SHARE_MIN = 0.5              # НК ст. 127 п. 2 пп. 2)


def eligible(on_monitoring: bool, zero_rate_in_year: bool, zero_rate_share: float,
             no_unfulfilled_notice: bool, confirmed_in_12_months: bool, variant: str = 'B') -> dict:
    """По умолчанию вариант Б, как в ядре nk/admin/vat_refund.py::simplified_refund_allowed (Г4-51): при А условие «совершавшие обороты по нулевой ставке» из пп. 1) поглощается пп. 2).

    Право на упрощённый возврат и срок в рабочих днях.

    variant 'A': пункты 1) и 2) ст. 127 п. 2 действуют совместно (нужны мониторинг, нулевая ставка в году и доля не менее 50%).
    variant 'B': пункты 1) и 2) альтернативны (мониторинг с нулевой ставкой ИЛИ доля не менее 50%).
    """
    if variant not in ('A', 'B'):
        raise ValueError(variant)
    prong1 = on_monitoring and zero_rate_in_year
    prong2 = zero_rate_share >= SHARE_MIN
    category = (prong1 and prong2) if variant == 'A' else (prong1 or prong2)
    ok = category and no_unfulfilled_notice and confirmed_in_12_months
    return {'eligible': ok, 'working_days': WORKING_DAYS_SIMPLIFIED if ok else None, 'variant': variant}
