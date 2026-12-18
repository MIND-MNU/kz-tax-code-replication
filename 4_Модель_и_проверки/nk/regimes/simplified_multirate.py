"""Упрощёнка с несколькими ставками у одного плательщика (В3-35, развилка Р3.7-5).
НК ст. 726 ч. 2, 5: ставки по видам деятельности и местам объектов задаёт маслихат (4% +/- 50%: 2-6%), доходы учитываются раздельно.
НК ст. 724 п. 1 ч. 2: объект налогообложения уменьшается на расходы по оплате труда работников; к какому доходу (по какой ставке) их относить, норма не говорит.
Правило только в приказе (форма 910.01, графы I, J): пропорционально доле дохода места (графа I), сумма J = уменьшение x доля."""
from typing import List, Optional, Sequence, Tuple

from nk.regimes.core import SIMPL_WAGE_TRIGGER_MRP, P, Params


def wage_reduction_from_trigger(monthly_income: Sequence[float], monthly_wages: Sequence[float], p: Params = P) -> float:
    """НК ст. 724 п. 1 ч. 2 (В3-39 п. 2): объект уменьшается на расходы по доходам работников только «начиная с месяца, в котором такой объект
    налогообложения, определенный нарастающим итогом с начала календарного года, превысил» 24 000 МРП на 1 января (103 800 000 тг при МРП 4 325).
    Порог считается по общему доходу всех ставок и мест (объект по ч. 1 один), месяц превышения входит. Возвращает сумму расходов за месяцы
    с превышения: её и нужно передавать в simplified_multi_rate как reduction. Пример: 10 000 000 в месяц, расходы 200 000 в месяц: порог
    превышен в 11-м месяце (110 000 000), уменьшение 400 000, а не 2 400 000."""
    trig = SIMPL_WAGE_TRIGGER_MRP * p.mrp
    cum, start = 0.0, None
    for i, v in enumerate(monthly_income):
        cum += v
        if start is None and cum > trig:
            start = i
    if start is None:
        return 0.0
    return sum(max(w, 0.0) for i, w in enumerate(monthly_wages) if i >= start)


def simplified_multi_rate(parts: Sequence[Tuple[float, float]], reduction: float, variant: str = 'A',
                          wage_shares: Optional[Sequence[float]] = None) -> dict:
    """parts: список (доход, ставка) по местам или видам деятельности (ст. 726 ч. 2, 5). reduction: расходы на оплату труда, уменьшающие объект (ст. 724 п. 1 ч. 2),
    уже только за месяцы с превышением 24 000 МРП по общему доходу (условие здесь не проверяется: сумму даёт wage_reduction_from_trigger; при доходе ниже порога reduction = 0).
    Развилка Р3.7-5: вариант 'A' (по умолчанию, форма 910.01 графа I, J): уменьшение распределяется пропорционально доле дохода места в общем доходе;
    вариант 'B': уменьшение относится по месту работы работников (wage_shares: доля расходов на оплату труда по местам, сумма 1; нужна при 'B').
    Уменьшение по месту не больше дохода места. Пример: (60 000 000; 6%), (60 000 000; 2%), уменьшение 1 000 000: без уменьшения 4 800 000; 'A' 4 760 000;
    'B' всё к месту 6%: 4 740 000, всё к месту 2%: 4 780 000."""
    total = sum(i for i, _ in parts)
    if variant == 'A':
        shares = [(i / total if total > 0 else 0.0) for i, _ in parts]
    elif variant == 'B':
        if wage_shares is None or len(wage_shares) != len(parts) or abs(sum(wage_shares) - 1.0) > 1e-9:
            raise ValueError('wage_shares')
        shares = list(wage_shares)
    else:
        raise ValueError(variant)
    taxes: List[float] = []
    for (inc, rate), sh in zip(parts, shares):
        red = min(max(reduction, 0.0) * sh, inc)
        taxes.append(max(inc - red, 0.0) * rate)
    return {'taxes': taxes, 'tax': sum(taxes), 'untouched': sum(max(i, 0.0) * r for i, r in parts)}
