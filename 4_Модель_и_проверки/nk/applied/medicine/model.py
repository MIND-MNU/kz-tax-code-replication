"""12.11: НДС медицинской организации: платные услуги по сниженной ставке (НК ст. 503 п. 2 пп. 2): 5% в 2026, 10% с 2027), услуги в рамках ГОБМП и ОСМС освобождены (ст. 474 пп. 28)), зачёт входного НДС
по пропорциональному методу (ст. 488 п. 1: НДСрз = НДСзач x Облагаемый / Общий; nk.nds.credit_methods.proportional_credit), входной НДС по затратам 16% (аренда, оборудование, коммунальные услуги).
P: годовая выручка по ценам, которые платят пациент или Фонд (цена с НДС по платным услугам), e: доля освобождённых услуг в выручке, c: затраты с НДС 16% в доле P (без НДС).
Допущения docs/v4/medicine/dopushcheniya.csv. Перечни лекарств, медизделий и освобождённых услуг устанавливает Правительство (в sources нет, NEED_SOURCES.md): здесь считается, что услуги и товары в перечнях."""
from nk.nds.core import RATE_STD
from nk.nds.payment import rate
from nk.nds.credit_methods import proportional_credit


def clinic(P: float = 100e6, e: float = 0.5, c: float = 0.3, year: int = 2026, refund_excess: bool = False) -> dict:
    """Клиника: платные услуги (1 - e) x P по цене с НДС по ставке r, освобождённые e x P. Превышение зачёта над начисленным НДС не возвращается, а зачитывается в счёт
    предстоящих платежей (НК ст. 510 п. 1); возврат только плательщикам ст. 125 п. 2 пп. 1)-3) (ставки ст. 503 п. 2 там нет). Поэтому нагрузка = max(к уплате, 0) + невозвратный
    входной НДС, превышение отдельным столбцом (переносится). refund_excess=True: переключатель для сравнения (превышение возвращается, нагрузка может быть отрицательной)."""
    r = rate('reduced', year)
    paid_gross = (1 - e) * P
    paid_net = paid_gross / (1 + r)
    out = paid_gross - paid_net
    exempt = e * P
    inp = c * P * RATE_STD                       # входной НДС: затраты c x P без НДС, ставка 16%
    allowed, not_allowed = proportional_credit(inp, paid_net, paid_net + exempt)
    diff = out - allowed
    payable = diff if refund_excess else max(diff, 0.0)
    carry = 0.0 if refund_excess else max(-diff, 0.0)
    return dict(rate=r, out=out, input_vat=inp, credit=allowed, not_credited=not_allowed, payable=payable, carryover=carry, burden=payable + not_allowed, revenue_net=paid_net + exempt)


def breakeven_input_share(year: int = 2026) -> float:
    """Доля затрат с НДС 16% в цене, выше которой клинике выгоднее облагаемая реализация по ставке r, чем освобождение (цена P фиксирована и включает НДС при обложении):
    освобождение: P - c' x 1,16 (входной НДС в затраты), обложение: P/(1+r) - c'. Это точка, где у облагаемой клиники возникает превышение (0,16c = r/(1+r)); выше неё превышение не возвращается (ст. 510 п. 1) и обложение не лучше освобождения."""
    r = rate('reduced', year)
    return r / (RATE_STD * (1 + r))


def exempt_vs_taxed(P: float, c: float, year: int = 2026, refund_excess: bool = False) -> dict:
    """Результат клиники до налогов (цена P, затраты с НДС c x P без НДС): полностью освобождённые услуги и полностью облагаемые.
    Без возврата превышения (НК ст. 510 п. 1) облагаемая клиника получает min(P/(1+r) - cP, P - 1,16cP): выше порога c = r/(0,16(1+r)) превышение остаётся активом и результат равен
    освобождению; освобождение не хуже обложения при любой доле затрат. refund_excess=True: прежний расчёт с возвратом превышения (для сравнения)."""
    r = rate('reduced', year)
    ex = P - c * P * (1 + RATE_STD)
    tx = P / (1 + r) - c * P
    if not refund_excess:
        tx = min(tx, ex)
    return dict(exempt=ex, taxed=tx, better='taxed' if tx > ex + 1e-6 else ('equal' if abs(tx - ex) <= 1e-6 else 'exempt'))


def excess_input(P: float, c: float, year: int = 2026) -> float:
    """Невозвратное превышение полностью облагаемой клиники по сниженной ставке: НДС входной 16% c x P минус начисленный (ст. 510 п. 1, не возвращается)."""
    r = rate('reduced', year)
    return max(RATE_STD * c * P - r * P / (1 + r), 0.0)
