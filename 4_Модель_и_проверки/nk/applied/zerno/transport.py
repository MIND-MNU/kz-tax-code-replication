"""12.1.2в: маршруты экспорта зерна, минимальная ставка субсидии перевозки, дополнительные тонны и затраты бюджета.

Все цены по маршрутам - допущения (docs/v4/zerno/dopushcheniya.csv): тарифов КТЖ и транзитных тарифов в sources нет.
Источников для фрахта нет: число 40-50 долл./т до Хоргоса/Алашанькоу не подтверждено (docs/v4/istochniki.csv, Г4-25 п. 2); все входы допущения, у Китая в источнике разрыв 10 долл. (240 против 250 DAP Достык), в ROUTES 0 (допущение названо в dopushcheniya.csv).
Налоги здесь не считаются (НДС, КПН и т.д. берутся ядром nk/ в route.py, 12.1.4а).
"""
from dataclasses import dataclass, replace

KZT_PER_USD = 456.93         # официальный курс НБРК, итог ноября 2026 (docs/v4/istochniki.csv, последняя строка); диапазон 450-500, dopushcheniya.csv
ELEVATOR_USD_RANGE = (160.0, 190.0, 201.3, 252.0)   # цена у элеватора: низ, база, закупочная Продкорпорации 92 тыс. тг/т, 115 тыс. тг/т при 456,93 (Г4-52 п. 2)
ELASTICITY = 1.5             # допущение: эластичность объёма по цене доставки у покупателя
CURRENT_RATE = (20000.0, 30000.0)   # тг/т, Минсельхоз РК 28.09.2025 (istochniki.csv)


@dataclass(frozen=True)
class Route:
    name: str
    elevator_usd: float      # цена у элеватора РК
    freight_usd: float       # перевозка и перевалка до покупателя
    competitor_cif: float    # цена сопоставимой продукции конкурента у покупателя
    base_t: float            # существующий поток, т в год
    capacity_t: float        # предел пропускной способности или спроса, т в год
    subsidised: bool         # входит в 8 направлений действующей программы
    note: str = ""

    @property
    def kz_landed(self):
        return self.elevator_usd + self.freight_usd

    @property
    def gap_usd(self):
        return self.kz_landed - self.competitor_cif


ROUTES = [
    Route("Китай, Достык и Алтынколь", 190, 50, 240, 700e3, 3.0e6, False, "доставка 50 долл. допущение (40-50 не подтверждено), остальное допущение; на Китай действующая программа не распространена, кроме транзита в ЮВА"),
    Route("Узбекистан, Сарыагаш", 190, 25, 215, 3.3e6, 4.917e6, False, "предел = база x 1,49 (рост экспорта в Узбекистан на 49% за сентябрь 2025 - январь 2026, istochniki.csv строка 18); допущение"),
    Route("Афганистан, Термез-Хайратон", 190, 70, 250, 1.3e6, 2.0e6, False, "поток зерна и муки (допущение 1,3 млн т); в перечне субсидируемых направлений Афганистан только транзитом через Туркменистан (gov.kz, Минсельхоз, 28.09.2025), через Узбекистан (Термез) не субсидируется"),
    Route("Иран через Туркменистан, Болашак-Серхетяка", 190, 75, 245, 0.6e6, 1.5e6, True, "допущение"),
    Route("Иран, Каспий Актау и Курык", 190, 55, 245, 0.4e6, 1.2e6, False, "предел пропускной способности портов, допущение; морской путь Актау и Курык в перечне субсидируемых направлений нет (Иран только транзитом через Туркменистан, gov.kz, 28.09.2025)"),
    Route("Чёрное море через Россию", 190, 90, 255, 0.5e6, 2.0e6, True, "транзит по России, допущение"),
]


def at_elevator_price(price_usd: float, routes=None):
    """Те же маршруты при другой цене у элеватора РК (Г4-52 п. 2): цена конкурента у покупателя не меняется, меняется разрыв."""
    return [replace(r, elevator_usd=price_usd) for r in (routes or ROUTES)]


def min_subsidy_tg(r: Route, pass_through: float = 1.0) -> float:
    """Минимальная ставка, при которой цена РК у покупателя не выше цены конкурента, тг/т. pass_through: доля ставки, которая доходит до цены покупателя
    (Г4-26: 1,0 если вся ставка уходит в цену; доля мер A-D = доля покупателя в пуле x (1 - КПН получателя) = 0,2): минимальная ставка = разрыв / доля переноса."""
    return max(0.0, r.gap_usd) * KZT_PER_USD / pass_through


def evaluate(r: Route, s_tg: float, elasticity: float = ELASTICITY, incremental_only: bool = False, pass_through: float = 1.0) -> dict:
    """Ставка s_tg тг за фактически перевезённую тонну.
    Дополнительные тонны = база x эластичность x (ставка / цена РК у покупателя), не больше пропускной способности.
    incremental_only: платить только за тонны сверх базового потока (вариант схемы против «подарка» на существующие)."""
    s_usd = s_tg * pass_through / KZT_PER_USD          # скидка покупателю: доля переноса от ставки
    extra = min(r.base_t * elasticity * s_usd / r.kz_landed, max(0.0, r.capacity_t - r.base_t))
    paid_t = extra if incremental_only else r.base_t + extra
    cost = s_tg * paid_t
    return {
        "маршрут": r.name, "ставка_тг_т": s_tg, "база_т": r.base_t, "доп_т": extra,
        "затраты_бюджета_тг": cost,
        "тг_на_доп_тонну": cost / extra if extra else float("inf"),
        "доля_на_существующие": (s_tg * r.base_t / cost) if (cost and not incremental_only) else 0.0,
    }


def table(rates=(10000, 20000, 25000, 30000), **kw):
    rows = []
    for r in ROUTES:
        for s in (min_subsidy_tg(r),) + tuple(rates):
            rows.append(dict(evaluate(r, s, **kw), мин_ставка_тг_т=min_subsidy_tg(r, kw.get("pass_through", 1.0))))
    return rows
