"""12.9: золотодобытчик средней величины на общеустановленном режиме. НДПИ (старая лицензия) или роялти (лицензия после 31.12.2026), КПН.
НДС, соцплатежи, имущественные налоги, плата за недра и экологические платежи НЕ считаются (вне постановки 12.9, см. reports/v4/zoloto.md).
Все цены, затраты, курс и объёмы: допущения (docs/v4/zoloto/dopushcheniya.csv), не сверены с источниками."""
from dataclasses import dataclass
from nk.subsoil import ndpi_min, royalty as roy
from nk.kpn.rates import RATE_OTHER

PRODUCTS = ('metal', 'concentrate', 'ore')   # сплав Доре/металл, концентрат, дроблёная руда: ст. 794 строки 3, 2, 1
ROY_KEY = {'metal': 'metals_alloys_chemmet', 'concentrate': 'concentrates_primary', 'ore': 'crushed_ore_waste'}


@dataclass
class Miner:
    oz: float                  # тройских унций золота в реализованном продукте за год
    price_usd: float           # среднебиржевая цена за унцию за налоговый период (ст. 780 п. 3 пп. 1))
    fx: float = 500.0          # среднеарифметический официальный курс тг за доллар (допущение)
    cost_usd: float = 1600.0   # денежные затраты без налогов на недра, долларов за унцию (допущение)
    licence: str = 'old'       # 'old': лицензия до 2027 или территория уже предоставлялась: НДПИ; 'new': ст. 791 п. 1: роялти
    product: str = 'metal'     # что реализуется (для роялти)
    payable: float = 1.0       # доля стоимости золота, которую покупатель платит за концентрат или руду (допущение)
    coef_gold_royalty_base: str = 'exchange'   # 'exchange': ст. 793 п. 2 (котировка LBMA x содержание золота, без payable); 'sale': ст. 793 п. 1 (цена сделки, не ниже себестоимости x 1,2)
    sale_discount: float = 0.0  # скидка цены сделки к котировке при 'sale'


def gold_value(m):
    """База НДПИ: объём x средняя биржевая цена (НК ст. 780 п. 3 пп. 1), ст. 781 п. 1 пп. 3))."""
    return m.oz * m.price_usd * m.fx


def revenue(m):
    return gold_value(m) * (m.payable if m.product != 'metal' else 1.0)


def mineral_tax(m):
    """Налог на недра: НДПИ по ставке от цены золота (старая лицензия) или роялти (новая). Н2-4-24: налоги не складываются, лицензия определяет один из двух."""
    if m.licence == 'old':
        return gold_value(m) * ndpi_min.gold_rate(m.price_usd), 'НДПИ ст. 781 п. 1 пп. 3)'
    cost_unit = m.cost_usd * m.fx
    if m.coef_gold_royalty_base == 'exchange':
        base = gold_value(m)   # НК ст. 793 п. 2, ст. 792 ч. 2: котировка применяется к содержанию золота, доля оплаты покупателем (payable) в базу не входит
    else:
        base = m.oz * max(m.price_usd * m.fx * (1 - m.sale_discount) * (m.payable if m.product != 'metal' else 1.0), cost_unit * roy.COST_UPLIFT)
    return roy.royalty(ROY_KEY[m.product], base, 2027), 'роялти ст. 794'


def burden(m):
    rev = revenue(m)
    cost = m.oz * m.cost_usd * m.fx
    mt, name = mineral_tax(m)
    kpn_base = rev - cost - mt          # НК ст. 272 п. 1: налоги и платежи в бюджет вычитаются
    kpn = max(kpn_base, 0.0) * RATE_OTHER   # убыток переносится (ст. 300 и далее), здесь один год: КПН 0, перенос не моделируется
    total = mt + kpn
    return {'выручка': rev, 'затраты': cost, 'налог на недра': mt, 'вид': name, 'база КПН': kpn_base, 'КПН': kpn, 'всего': total,
            'доля_выручки': total / rev if rev else 0.0, 'чистая прибыль': rev - cost - total,
            'доля_налога_в_маржe': total / (rev - cost) if rev > cost else float('inf')}
