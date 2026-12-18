"""Этап 11, А3-5 (находка Н3.5-1): упрощёнка против ТОО на ОУР на одном обороте, с СН и НДС.
Нормы: упрощёнка: ИПН/КПН 4% дохода (НК ст. 726 ч. 1; маслихат может менять ставку не более чем на 50%, ч. 2), не плательщик СН и НДС (НК ст. 722 п. 4 пп. 1), 2));
ОУР: КПН 20% (НК ст. 357), СН 6% (ст. 557 п. 1) с объекта: оплата труда минус ОПВ 10% и ВОСМС 2% (ст. 556 п. 2 пп. 1), 2)); СО в счёт СН не засчитываются (ст. 558 п. 1: зачёта нет);
НДС 16% (ст. 503 п. 1) с добавленной стоимости: оборот минус закупки у плательщиков НДС (допущение: все закупки с зачётом); оборот выше 10 000 МРП обязывает встать на учёт (ст. 99 п. 4 пп. 2)).
Допущение: ОПВ работников 10%, ВОСМС 2% (без потолков, зарплаты ниже потолков), общие для обоих режимов расходы на оплату труда W."""
SIMPL_RATE = 0.04
KPN = 0.20
SN = 0.06
VAT = 0.16
OPV, VOSMS = 0.10, 0.02


def compare(turnover: float, profit: float, wages: float, simpl_rate: float = SIMPL_RATE) -> dict:
    purchases = turnover - profit - wages
    simpl = simpl_rate * turnover
    kpn = KPN * profit
    sn = SN * wages * (1 - OPV - VOSMS)
    vat = VAT * (turnover - purchases)
    return {'simplified': simpl, 'kpn': kpn, 'sn': sn, 'vat': vat, 'oyr_own': kpn + sn, 'oyr_with_vat': kpn + sn + vat, 'purchases': purchases}


def breakeven_profit(wages: float, simpl_rate: float, turnover: float) -> float:
    """Прибыль, при которой КПН + СН равны налогу упрощёнки (без НДС)."""
    return (simpl_rate * turnover - SN * wages * (1 - OPV - VOSMS)) / KPN


if __name__ == '__main__':
    for p in (10e6, 25e6):
        print(p, compare(100e6, p, 20e6))
    for r in (0.02, 0.04, 0.06):
        print(r, breakeven_profit(20e6, r, 100e6))
