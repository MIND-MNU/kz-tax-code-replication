"""Форма 150.12 (налог на сверхприбыль) против НК ст. 802 п. 1 (В3-68; Н3.5-32; вне волны).

Закон: налогооблагаемый доход = ВГД минус вычеты ст. 804 «с учетом уменьшения на суммы доходов и расходов, предусмотренных статьей 337»
(НК ст. 802 п. 1). Форма (файл форм 2514): 150.12.012 = 150.12.006 минус 150.12.011, строки уменьшения по ст. 337 нет."""
from nk.subsoil.excess_profit import taxable_income, net_income, tax


def nsp_law(gross: float, deds: float, art337_adjustment: float, kpn: float) -> float:
    ti = taxable_income(gross, deds, art337_adjustment)['taxable']
    return tax(net_income(ti, kpn), deds)['tax']


def nsp_form(gross: float, deds: float, kpn: float) -> float:
    """150.12.012 = 006 - 011; 150.12.018 = 014 - 016 - 017; далее 019, 020, 021 как в законе."""
    ti = taxable_income(gross, deds, 0.0)['taxable']
    return tax(net_income(ti, kpn), deds)['tax']
