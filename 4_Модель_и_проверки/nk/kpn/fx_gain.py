"""НК ст. 250 п. 8, п. 4: пересчёт прироста стоимости в иностранной валюте в тенге. Развилка Р3.5-7 (Н3.5-25).
Норма: «по официальному курсу валюты, установленному на соответствующий день, указанный в пункте 4», а п. 4 называет налоговые
периоды (реализации, передачи вклада, ликвидационной отчётности, разделительного баланса), дня в нём нет.
Вариант 'sale_day' (А): курс на день реализации (передачи вклада и т. п.). Вариант 'period_end' (Б): курс на последний день
налогового периода, указанного в п. 4."""


def fx_gain_tenge(gain_fx: float, rate_sale_day: float, rate_period_end: float, variant: str = 'sale_day', foreign_currency: bool = True) -> float:
    """НК ст. 250 п. 8 (sources/nk/st_0250.txt:28): пересчёт только «в случае, если стоимость актива ... выражена в иностранной валюте и (или) операция
    произведена в иностранной валюте» (foreign_currency, по умолчанию да). Стоимость и операция в тенге (foreign_currency=False): прирост уже в тенге,
    пересчёта нет. Пример: прирост 100 000, курс 450: в валюте 45 000 000, в тенге 100 000."""
    if variant not in ('sale_day', 'period_end'):
        raise ValueError(f"variant={variant!r}: допустимо 'sale_day' или 'period_end' (развилка Р3.5-7)")
    if not foreign_currency:
        return gain_fx
    if variant == 'sale_day':
        return gain_fx * rate_sale_day
    if variant == 'period_end':
        return gain_fx * rate_period_end
    raise ValueError(variant)
