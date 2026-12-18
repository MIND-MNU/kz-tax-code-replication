"""12.1.4а: единая модель маршрута «хозяйство - экспортёр - покупатель - бюджет». Каждая мера даёт выигрыш на тонну в одном
общем пуле экспортёра; пул делится один раз (нет двойного учёта), а дополнительный экспорт считается один раз от суммарной
скидки покупателю. НДС берётся ядром (nk.nds.core.vat_period). Доли деления и ставка денег: допущения (dopushcheniya.csv)."""
from dataclasses import dataclass
from nk.nds.core import vat_period
from nk.nds.payment import rate
from nk.kpn.core import rate as kpn_rate
from nk.applied.zerno.transport import Route, ELASTICITY, KZT_PER_USD

COST_OF_MONEY = 0.16        # годовых, допущение
SHARES = {"хозяйство": 0.40, "экспортёр_переработчик": 0.30, "перевозчик": 0.05, "покупатель": 0.25}   # допущение, сумма 1


@dataclass(frozen=True)
class Measures:
    refund_days_now: float = 90.0     # фактический срок возврата сейчас: допущение, данных КГД нет в sources
    refund_days_new: float = 90.0     # 15, 30, 60 - сценарии 12.1.1
    freight_subsidy_tg: float = 0.0   # тг за перевезённую тонну (12.1.2)
    terminal_saving_tg: float = 0.0   # экономия на тонну от объекта за рубежом (12.1.3)
    vat_refund_tg_t: float | None = None   # сумма к возврату на тонну по цепочкам 12.1.1 (None: считается по цене хозяйства)
    vat_gain_tg_t: float = 0.0        # мера D: прирост возврата НДС на тонну от изменения нормы (например снятие уменьшения 80% ст. 484 п. 5), деньги бюджета экспортёру
    vat_gain_deductible: bool = False  # Р4.1.4-1 (Г4-27): чтение А: невозвращённый НДС по ст. 484 п. 5 ч. 2 вычитается по ст. 257, значит выигрыш меры D облагается КПН; чтение Б (по умолчанию): ст. 259 исчерпывающая, вычета нет
    subsidy_extra_only: bool = False  # субсидия платится только за тонны сверх базы (12.1.2г: против «подарка» на существующие)


# КПН с субсидии: НК ст. 246 п. 1 (субсидия - доход получателя), ставки ст. 357 п. 2 через nk.kpn.core.rate; А4-16
KPN_RECIPIENT = {"none": 0.0, "exporter_profit": kpn_rate("other"), "exporter_loss": 0.0, "farm_agri": kpn_rate("agri"),
                "farm_coop": kpn_rate("agri_coop")}   # ст. 357 п. 2 пп. 2); субсидия доход по ст. 357 п. 3 (Г4-23 п. 3)


# Условия возврата (Г4-23 п. 1-2): НК ст. 125 п. 2 пп. 1) (реализация по нулевой ставке), ст. 510 п. 2 пп. 2); возврата нет
# по ст. 125 п. 3 пп. 1) (счета-фактуры заготовительной организации АПК) и пп. 3) (период с дополнительным зачётом ст. 490).
REFUND_CASES = {"export_zero_rate": True, "procurement_org_apk": False, "additional_credit_period": False}


def input_vat_per_tonne(farm_price_tg: float, farm_is_vat_payer: bool, refund_case: str = "export_zero_rate") -> float:
    """Входной НДС экспортёра на тонну к возврату. Возврат только при условии ст. 125 п. 2 пп. 1) (экспорт по нулевой ставке,
    ст. 503 п. 4) и если нет исключений ст. 125 п. 3 (refund_case); ст. 509 об импорте из ЕАЭС здесь не применяется."""
    r = vat_period(turnover_zero=1.0, credit=farm_price_tg * rate('std') if farm_is_vat_payer else 0.0)
    return -r.payable if REFUND_CASES[refund_case] else 0.0


def route_effect(route: Route, m: Measures, farm_price_tg=100000.0, farm_is_vat_payer=True, elasticity=ELASTICITY, refund_case="export_zero_rate",
                 kpn_recipient: str = "none", cost_of_money: float = COST_OF_MONEY, shares: dict | None = None):
    shares = shares or SHARES
    vat = m.vat_refund_tg_t if m.vat_refund_tg_t is not None else input_vat_per_tonne(farm_price_tg, farm_is_vat_payer, refund_case)
    t_kpn = KPN_RECIPIENT[kpn_recipient]
    fin = vat * cost_of_money * (m.refund_days_now - m.refund_days_new) / 365.0
    sub_net = m.freight_subsidy_tg * (1 - t_kpn)         # КПН забирает часть субсидии: до участников доходит нетто
    vat_net = m.vat_gain_tg_t * (1 - t_kpn) if m.vat_gain_deductible else m.vat_gain_tg_t    # чтение А: КПН забирает часть выигрыша D
    pool = fin + sub_net + m.terminal_saving_tg + vat_net
    # доли «тг_т_*» считаются по пулу после КПН получателя субсидии (sub_net), НДС с субсидии нет (ст. 453 пп. 24)
    split = {k: pool * v for k, v in shares.items()}
    cut_usd = split["покупатель"] / KZT_PER_USD
    room = max(0.0, route.capacity_t - route.base_t)
    extra = min(route.base_t * elasticity * cut_usd / route.kz_landed, room)
    paid_t = extra if m.subsidy_extra_only else route.base_t + extra
    budget = m.freight_subsidy_tg * paid_t        # субсидия за оплачиваемые тонны; ускорение возврата сдвигает срок, не сумму
    kpn_back = budget * t_kpn
    kpn_back_vat = (m.vat_gain_tg_t * t_kpn * (route.base_t + extra)) if m.vat_gain_deductible else 0.0
    # распределение: доля пула на уже существующие тонны (перераспределение) и на дополнительные
    pool_base_t = 0.0 if m.subsidy_extra_only else pool
    return {"фин_экономия_тг_т": fin, "пул_тг_т": pool, **{f"тг_т_{k}": v for k, v in split.items()},
            "доп_т": extra, "упёрлось_в_предел": extra >= room - 1e-9 and room > 0,
            "затраты_бюджета_ндс_тг": m.vat_gain_tg_t * (route.base_t + extra), "кпн_с_выигрыша_ндс_тг": kpn_back_vat,
            "затраты_бюджета_ндс_нетто_тг": m.vat_gain_tg_t * (route.base_t + extra) - kpn_back_vat,
            "затраты_бюджета_субсидия_тг": budget, "кпн_с_субсидии_тг": kpn_back, "затраты_бюджета_нетто_тг": budget - kpn_back,
            "переток_на_существующие_тонны_тг": pool_base_t * route.base_t, "переток_на_доп_тонны_тг": pool * extra,
            "оборотный_капитал_высвобожден_тг": vat * (route.base_t + extra) * (m.refund_days_now - m.refund_days_new) / 365.0}
