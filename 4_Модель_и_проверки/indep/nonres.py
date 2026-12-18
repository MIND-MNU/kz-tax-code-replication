"""Налог у источника выплаты с доходов нерезидента, НК ст. 682, 684 (независимая реализация, только по тексту норм).
Категории ст. 682 п. 1: other (пп. 1), insurance (пп. 2), reinsurance (пп. 3), carriage (пп. 4), gain_div_roy (пп. 5): прирост стоимости и дивиденды, royalty_interest (пп. 5): вознаграждения и роялти (В3-85 п. 7: п. 3 «Астана Хаб» 5% их не касается, он только к приросту стоимости акций, долей и дивидендам),
dividend_25 (пп. 6), debt_interest (пп. 7), art693_p3 (пп. 8), gambling (пп. 9)."""
from datetime import date, timedelta
import calendar
from indep.constants import MRP

FLAT = {"other": 0.20, "insurance": 0.15, "reinsurance": 0.05, "carriage": 0.05, "gain_div_roy": 0.15, "royalty_interest": 0.15,
        "debt_interest": 0.10, "gambling": 0.10}
TIERS = {"dividend_25": (230_000, 0.05, 0.15), "art693_p3": (8_500, 0.10, 0.15)}   # пп. 6), 8): порог в МРП, ставки до и свыше
ASTANA_HUB_UNTIL = 2029     # ст. 682 п. 3 действует до 01.01.2029 (ст. 848 п. 2 пп. 3))


def _tiered(income, limit_mrp, low, high, mrp):
    lim = limit_mrp * mrp
    if income <= lim:
        return income * low
    return lim * low + (income - lim) * high      # «сумма налога с ... лимита + 15% с суммы, превышающей его»


def tax_at_source(category: str, income: float, mrp: float = MRP, haven: bool = False, astana_art17: bool = False,
                  has_pe: bool = False, year: int = 2026, treaty_rate=None, pe_whole_article: bool = True,
                  treaty_over_haven: bool = True, astana_over_haven: bool = True) -> float:
    """ст. 682. Развилка приоритета: п. 2 (льготное государство 20%) и п. 3 (5% Астана Хаб) применяются к одному доходу:
    здесь п. 3 как специальная норма идёт первой для прироста стоимости и дивидендов; ставка договора применяется вместо ставок п. 1,
    если она ниже (ч. 2 п. 1: «вправе применить», I2) и по умолчанию (treaty_over_haven=True) ставку п. 2 тоже: НК ст. 22 п. 5, договор
    имеет приоритет перед Кодексом (Р3.3-6). При treaty_over_haven=False ставку п. 2 (20%) договор не заменяет."""
    income = max(income, 0.0)
    # Последняя фраза («Положение настоящей статьи не распространяется на нерезидента ... через постоянное учреждение») стоит
    # после п. 3: либо вся ст. 682 (pe_whole_article=True), либо только п. 3 (False). Развилка, оба варианта закодированы.
    if has_pe and pe_whole_article:
        return 0.0
    astana = astana_art17 and not has_pe and year < ASTANA_HUB_UNTIL and category in ("gain_div_roy", "dividend_25")
    if astana and not (haven and not astana_over_haven):   # Р2-3-1: приоритет п. 2 или п. 3
        return income * 0.05
    # Р3.3-6 (закрыта): договор выше п. 2 по НК ст. 22 п. 5 («Международные договоры, ратифицированные Республикой Казахстан, имеют приоритет перед настоящим Кодексом»):
    # treaty_over_haven=True по умолчанию. Прочтение «по тексту п. 2 (20%) сильнее договора» (False) оставлено для сверки.
    if haven and not (treaty_over_haven and treaty_rate is not None):
        return income * 0.20
    if haven:
        code_tax = income * 0.20
    elif category in FLAT:
        code_tax = income * FLAT[category]
    else:
        lim, lo, hi = TIERS[category]
        code_tax = _tiered(income, lim, lo, hi, mrp)
    # I2: ст. 682 п. 1 ч. 2: «Налогоплательщик вправе применить ставки, установленные международным договором» - это право,
    # а не обязанность: ставка договора выше ставки Кодекса налогоплательщиком не применяется, берётся меньший налог.
    # НК ст. 22 п. 5 («имеют приоритет перед настоящим Кодексом») этого не меняет: приоритет договора и есть право им воспользоваться.
    if treaty_rate is not None:
        return min(code_tax, income * treaty_rate)
    return code_tax


def month_end_plus_25(d: date) -> date:
    """ст. 684 п. 1 пп. 1), 3), 4): не позднее 25 календарных дней после окончания месяца."""
    last = calendar.monthrange(d.year, d.month)[1]
    return date(d.year, d.month, last) + timedelta(days=25)
