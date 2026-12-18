"""12.1.4а: сочетания мер на единой модели маршрута (route.py). Меры: A ускорение возврата НДС (12.1.1д), B повышение ставки субсидии
перевозки до уровня, закрывающего разрыв цены с конкурентом, но не ниже действующей (12.1.2в), C объект за рубежом (12.1.3), D снятие уменьшения 80% по НК ст. 484 п. 5 для экспорта зерна (Н4.1.1-1; мера нормы, а не транспорта).
Сочетания считаются сложением пулов выигрыша на тонну и одним расчётом дополнительных тонн от суммарной скидки покупателю (нет двойного учёта).
Все числа по маршрутам - допущения (docs/v4/zerno/dopushcheniya*.csv): вывод «не сверен»."""
from itertools import combinations
from nk.applied.zerno.route import Measures, route_effect, SHARES
from nk.applied.zerno.transport import ROUTES, CURRENT_RATE, KZT_PER_USD, min_subsidy_tg, ELASTICITY
from nk.applied.zerno.refund_speed import refund_per_t, SPLIT, PAYER_SHARE
from nk.applied.zerno.zagranica import NODES

REFUND_NOW = 180.0       # допущение 12.1.1д (закон 80, остаток 280)
REFUND_NEW = 30.0        # сценарий 12.1.1д
CURRENT_SUBSIDY = sum(CURRENT_RATE) / 2          # 25 000 тг/т на направлениях программы
ROUTE_NODE = {"Китай, Достык и Алтынколь": "Хоргос", "Афганистан, Термез-Хайратон": "Хайратон",
              "Иран через Туркменистан, Болашак-Серхетяка": "Бейнеу", "Иран, Каспий Актау и Курык": "Бандар-Аббас"}


def avg_refund_per_t(reading: str = 'A') -> float:
    """Средняя сумма к возврату на тонну зерна по сделкам 1-3 (vat_chain, ядро), с долей закупок у плательщиков НДС."""
    r = refund_per_t(reading)
    return PAYER_SHARE * sum(r[k] * SPLIT[k] for k in r)


def node_saving_tg(route_name: str, route_base_t: float) -> float:
    """Экономия на тонну потока маршрута от своего объекта (saving - opex), доля потока = поток объекта / поток маршрута."""
    key = ROUTE_NODE.get(route_name)
    for n in NODES:
        if key and n.name.startswith(key):
            return (n.saving_usd_t - n.opex_usd_t) * KZT_PER_USD * min(1.0, n.flow_t / route_base_t)
    return 0.0


ADD_CREDIT_SHARE = 1.0   # допущение: доля продавцов-плательщиков, берущих дополнительный зачёт ст. 490 п. 4 (модельные плательщики - производители, берут все)
D_VARIANT = "full"   # А4-17: "full" снять 80% (дополнительный зачёт продавца ст. 490 п. 4 выплачен второй раз); "control" уменьшать зачёт на взятый продавцом дополнительный зачёт


def vat80_gain_per_t(variant: str | None = None) -> float:
    """Мера D: «full» снятие уменьшения 80% (НК ст. 484 п. 5 ч. 2) для экспорта зерна у трейдера (сделка 2): 12 800 тг/т (vat_chain, Н4.1.1-1);
    «control» уменьшение на фактически взятый продавцом дополнительный зачёт (ст. 490 п. 4): 3 310 тг/т. С долей плательщиков и долей сделки 2.
    Модельные продавцы-плательщики это производители ОУР с НДС, они берут дополнительный зачёт: вся мера D «full» приходится на тонны с зачётом ст. 490 п. 4."""
    from nk.applied.zerno.vat_chain import deal2_measure_d
    d = deal2_measure_d()
    g = d['выигрыш_трейдера_D'] if (variant or D_VARIANT) == "full" else d['выигрыш_трейдера_D_контроль']
    return PAYER_SHARE * SPLIT['2'] * g


D_DEDUCTIBLE = False   # Р4.1.4-1: True чтение А (вычет по ст. 257, выигрыш D облагается КПН), False чтение Б (ст. 259 исчерпывающая)


def measure_set(route, combo: str, reading='A', extra_only=False, d_variant=None, d_deductible=None) -> Measures:
    cur = CURRENT_SUBSIDY if route.subsidised else 0.0
    # B: распространить действующую ставку на направления вне программы (на программных прирост 0: ставка уже выше разрыва цены)
    sub = max(0.0, CURRENT_SUBSIDY - cur) if "B" in combo else 0.0
    return Measures(refund_days_now=REFUND_NOW, refund_days_new=REFUND_NEW if "A" in combo else REFUND_NOW,
                    freight_subsidy_tg=sub, vat_gain_tg_t=vat80_gain_per_t(d_variant) if "D" in combo else 0.0, terminal_saving_tg=node_saving_tg(route.name, route.base_t) if "C" in combo else 0.0,
                    vat_refund_tg_t=avg_refund_per_t(reading), subsidy_extra_only=extra_only,
                    vat_gain_deductible=D_DEDUCTIBLE if d_deductible is None else d_deductible)


COMBOS = ["", "A", "B", "C", "D", "AD", "BD", "CD", "ABC", "ACD", "ABCD"]


def run(elasticity=ELASTICITY, reading='A', kpn_recipient='exporter_profit', extra_only=False, cost_of_money=0.16, shares=None, d_variant=None, d_deductible=None, routes=None):
    rows = []
    for r in (routes or ROUTES):
        for c in COMBOS:
            e = route_effect(r, measure_set(r, c, reading, extra_only, d_variant, d_deductible), elasticity=elasticity, kpn_recipient=kpn_recipient,
                             cost_of_money=cost_of_money, shares=shares)
            rows.append({"маршрут": r.name, "меры": c or "текущая практика", "база_т": r.base_t, **e})
    return rows


def totals(rows):
    out = {}
    for row in rows:
        t = out.setdefault(row["меры"], {"доп_т": 0.0, "бюджет_брутто_тг": 0.0, "бюджет_нетто_тг": 0.0, "капитал_тг": 0.0,
                                         "бюджет_ндс_тг": 0.0, "бюджет_ндс_нетто_тг": 0.0, "хозяйство_тг": 0.0, "переток_сущ_тг": 0.0, "переток_доп_тг": 0.0})
        t["доп_т"] += row["доп_т"]; t["бюджет_брутто_тг"] += row["затраты_бюджета_субсидия_тг"]
        t["бюджет_нетто_тг"] += row["затраты_бюджета_нетто_тг"]; t["бюджет_ндс_тг"] += row["затраты_бюджета_ндс_тг"]; t["бюджет_ндс_нетто_тг"] += row["затраты_бюджета_ндс_нетто_тг"]; t["капитал_тг"] += row["оборотный_капитал_высвобожден_тг"]
        t["хозяйство_тг"] += row["тг_т_хозяйство"] * (row["база_т"] + row["доп_т"])
        t["переток_сущ_тг"] += row["переток_на_существующие_тонны_тг"]; t["переток_доп_тг"] += row["переток_на_доп_тонны_тг"]
    return out


def buyer_pass_through(shares=None, kpn_recipient: str = "exporter_profit") -> float:
    """Г4-26: единая доля ставки субсидии, доходящая до цены покупателя в мерах A-D (route_effect): доля покупателя в пуле после КПН получателя субсидии.
    По умолчанию 0,25 x (1 - 0,20) = 0,2. Вариант «вся ставка в цену» это 1,0."""
    from nk.applied.zerno.route import KPN_RECIPIENT
    return (shares or SHARES)["покупатель"] * (1 - KPN_RECIPIENT[kpn_recipient])


def cut_to_min_rows(pass_through: float | None = None, label: str | None = None, routes=None):
    """Мера «Б-»: на программных направлениях ставка = минимальная, закрывающая разрыв цены: разрыв / доля переноса (transport.min_subsidy_tg).
    pass_through: None - доля мер A-D (buyer_pass_through, основной вариант Г4-26), 1.0 - вся ставка в цену покупателя. Если минимальная ставка выше
    действующей, «экономия» отрицательная: ставку пришлось бы повысить. Экономия бюджета и тонны по transport.evaluate."""
    from nk.applied.zerno.transport import evaluate
    pt = buyer_pass_through() if pass_through is None else pass_through
    rows = []
    for r in (routes or ROUTES):
        if not r.subsidised:
            continue
        mn = min_subsidy_tg(r, pt)
        a = evaluate(r, CURRENT_SUBSIDY, pass_through=pt); b = evaluate(r, mn, pass_through=pt)
        rows.append({"вариант": label or ("доля мер A-D" if pass_through is None else "вся ставка в цену"), "доля_переноса": pt,
                     "маршрут": r.name, "разрыв_цены_тг_т": max(0.0, r.gap_usd) * KZT_PER_USD, "ставка_действующая_тг_т": CURRENT_SUBSIDY, "ставка_мин_тг_т": mn,
                     "экономия_бюджета_тг": a["затраты_бюджета_тг"] - b["затраты_бюджета_тг"], "потеряно_т": a["доп_т"] - b["доп_т"],
                     "примечание": "действующая ставка ниже минимальной" if mn > CURRENT_SUBSIDY else ""})
    return rows


def d_variants_rows():
    """А4-17: мера D в двух вариантах: «full» снять 80% (бюджет возвращает 16 000 тг/т, дополнительный зачёт продавца ст. 490 п. 4 выплачен второй раз),
    «control» уменьшать зачёт на фактически взятый продавцом дополнительный зачёт. Модельные продавцы-плательщики (производители ОУР) берут зачёт ст. 490 п. 4,
    поэтому доля меры на тонны с таким зачётом: 100% (допущение: ADD_CREDIT_SHARE)."""
    rows = []
    for v in ("full", "control"):
        t = totals(run(d_variant=v))["D"]
        rows.append({"вариант": v, "выигрыш_трейдера_тг_т": vat80_gain_per_t(v) / (PAYER_SHARE * SPLIT['2']), "доп_т": t["доп_т"], "бюджет_ндс_тг": t["бюджет_ндс_тг"],
                     "бюджет_на_доп_тонну_тг": t["бюджет_ндс_тг"] / t["доп_т"] if t["доп_т"] else 0.0,
                     "следствие_допущения_на_тонны_с_зачётом_490_тг": t["бюджет_ндс_тг"] * ADD_CREDIT_SHARE})
    return rows


def elevator_price_rows(prices=None):
    """Г4-52 п. 2-3: те же меры при другой цене у элеватора РК (transport.ELEVATOR_USD_RANGE). Выводы «разрыва нет» (Китай, Узбекистан)
    зависят от цены: при 190 долл./т разрыв 0, при 201,3 и выше появляется."""
    from nk.applied.zerno.transport import at_elevator_price, ELEVATOR_USD_RANGE
    rows = []
    for price in (prices or ELEVATOR_USD_RANGE):
        rr = at_elevator_price(price)
        t = totals(run(routes=rr))
        cut = {x["маршрут"]: x for x in cut_to_min_rows(pass_through=1.0, routes=rr)}
        for c in ("B", "ABCD"):
            x = t[c]
            net = x["бюджет_нетто_тг"] + x["бюджет_ндс_нетто_тг"]
            rows.append({"цена_элеватора_usd_т": price, "курс": KZT_PER_USD, "меры": c, "доп_т": x["доп_т"], "бюджет_нетто_тг": net,
                         "бюджет_на_доп_тонну_тг": net / x["доп_т"] if x["доп_т"] else 0.0,
                         "доля_выплаты_на_существующие": x["переток_сущ_тг"] / (x["переток_сущ_тг"] + x["переток_доп_тг"]) if x["переток_сущ_тг"] + x["переток_доп_тг"] else 0.0,
                         "экономия_при_мин_ставке_программа_тг": sum(v["экономия_бюджета_тг"] for v in cut.values()) if c == "B" else ""})
    return rows
