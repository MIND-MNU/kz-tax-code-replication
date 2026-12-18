"""12.T7: денежный поток типового месторождения и доля государства (AETR) по методу FARI (МВФ) в изложении
Benninger, Devlin, Camero Godinez, Vernon-Lin (2024), IMF Working Paper WP/24/89, Box 1: AETR = NPV(налоги государства) /
NPV(выручка - разведка и капвложения - опex - выбытие). Ставки и пороги налогов берутся из ядра nk/ (недропользование
nk/subsoil, КПН nk/kpn), здесь только поток по годам. Методика, допущения и отступления: docs/v4/metodika.md, раздел 12.T7;
допущения: docs/v4/dopushcheniya.csv (коды F-1...F-21).

Статус: метод НЕ ПРОВЕРЕН. В доступном тексте WP/24/89 не напечатаны профиль добычи, капвложения и параметры режимов
(Annex II), поэтому опубликованные цифры (чистая приведённая стоимость до налогов 505 млн долл., IRR до налогов 28%,
AETR 40% по режимам 1-4 из Box 3) не воспроизводятся. Расчёт Казахстана дан как иллюстрация структуры денежного потока,
вывод «не сверен»."""
from dataclasses import dataclass
from typing import Optional

from nk.kpn.core import LossBook
from nk.kpn.rates import RATE_OTHER
from nk.subsoil import ndpi_min, royalty as roy
from nk.subsoil.ndpi_tables import PRICES as OIL_PRICES, ROWS as OIL_ROWS

BBL_PER_T = 7.3          # допущение F-17: баррелей нефти в тонне (тот же порядок, что в примере nk/subsoil/rent_export.py)
ROYALTY_YEAR = 2027      # ст. 848 п. 1 пп. 2): глава о роялти действует с 1.1.2027 (nk/subsoil/royalty.py)
DEP_YEARS = 5            # допущение F-4: линейная амортизация капвложений за 5 лет (не норма НК, как в IMF Annex II)
BUILD_YEARS = 2          # допущение F-3: два года строительства, капвложения 50/50, добыча со второго года
PRODUCTS = ('gold', 'copper', 'oil')
UNIT = {'gold': 'унция', 'copper': 'т металла', 'oil': 'т нефти'}


@dataclass(frozen=True)
class Project:
    product: str                 # gold, copper, oil
    capacity: float              # годовой объём: унций (золото), т металла (медь), т нефти (нефть)
    price: float                 # USD за унцию (золото), USD за т (медь), USD за баррель (нефть)
    cost: float                  # денежные затраты без налогов на недра: USD за единицу (нефть: USD за баррель)
    capex_per_unit: float        # капвложения, USD на единицу годовой мощности
    regime: str = 'ndpi'         # 'ndpi': лицензия до 2027 (НДПИ); 'royalty': лицензия с 2027 (роялти, ст. 791 п. 1)
    years: int = 17              # лет добычи (IMF WP/24/89, Annex II, пример золота: 17 лет)
    fx: float = 500.0            # тенге за доллар (допущение F-1, как в nk/applied/zoloto)
    discount: float = 0.08       # реальная ставка дисконтирования (F-2, опорная ставка WP/24/89 Annex II §B)

    def __post_init__(self):
        if self.product not in PRODUCTS:
            raise ValueError(f'неизвестный продукт: {self.product}')
        if self.regime not in ('ndpi', 'royalty'):
            raise ValueError(f'неизвестный режим: {self.regime}')
        if self.product == 'oil' and self.regime == 'royalty':
            raise ValueError('для нефти роялти не предусмотрено (глава 90 о твёрдых ПИ)')


def oil_ndpi_rate(price: float, annual_tonnes: float) -> float:
    """НК ст. 778 п. 1 пп. 2): ставка НДПИ на нефть с 1.1.2027, таблица по годовой добыче и цене (nk/subsoil/ndpi_tables.py).
    Цена должна совпадать с одной из граней таблицы (PRICES): интерполяции нет, чтобы не придумывать ставки."""
    if price not in OIL_PRICES:
        raise ValueError(f'цена {price} не из граней таблицы ст. 778: {OIL_PRICES[0]}...{OIL_PRICES[-1]} с шагом 10')
    col = OIL_PRICES.index(price)
    for ub, rates in OIL_ROWS:
        if ub is None or annual_tonnes <= ub:
            return rates[col] / 100.0
    raise AssertionError('таблица без строки «свыше»')


def revenue_usd(p: Project) -> float:
    if p.product == 'oil':
        return p.capacity * BBL_PER_T * p.price
    return p.capacity * p.price


def opex_usd(p: Project) -> float:
    if p.product == 'oil':
        return p.capacity * BBL_PER_T * p.cost
    return p.capacity * p.cost


def capex_usd(p: Project) -> float:
    return p.capacity * p.capex_per_unit


def mineral_tax_kzt(p: Project) -> float:
    """Налог на недра в тенге за один год добычи. База: стоимость продукции по цене периода (ст. 780 п. 3 пп. 1) для золота;
    для меди и нефти то же допущение (F-13: оплата покупателем 100%, без вычетов)."""
    value = revenue_usd(p) * p.fx
    if p.product == 'oil':
        return value * oil_ndpi_rate(p.price, p.capacity)
    if p.regime == 'royalty':
        key = 'metals_alloys_chemmet' if p.product == 'gold' else 'concentrates_primary'   # ст. 794 строки 3 и 2
        return roy.royalty(key, value, ROYALTY_YEAR)
    if p.product == 'gold':
        return value * ndpi_min.gold_rate(p.price)            # ст. 781 п. 1 пп. 3) (шкала по цене)
    return value * ndpi_min.rate('copper')                     # ст. 781 п. 1 пп. 1): медь 8,55%


def flows(p: Project) -> dict:
    """Годовые потоки в тенге, индекс года t = 0 ... build + years - 1 (капвложения в t = 0 и 1)."""
    T = BUILD_YEARS + p.years
    fx = p.fx
    cap_kzt = capex_usd(p) * fx
    dep_each = cap_kzt / DEP_YEARS
    rev, opx, cap, base, mineral, cit, taxable_list = [], [], [], [], [], [], []
    book = LossBook()
    mt_year = mineral_tax_kzt(p)
    for t in range(T):
        producing = BUILD_YEARS <= t < BUILD_YEARS + p.years
        r = revenue_usd(p) * fx if producing else 0.0
        o = opex_usd(p) * fx if producing else 0.0
        c = cap_kzt / BUILD_YEARS if t < BUILD_YEARS else 0.0
        m = mt_year if producing else 0.0
        d = dep_each if BUILD_YEARS <= t < BUILD_YEARS + DEP_YEARS else 0.0
        before_loss = r - o - m - d                      # ст. 272 п. 1: налоги на недра вычитаются из базы КПН
        if before_loss < 0:
            book.add(t, -before_loss)
            taxable = 0.0
        else:
            after, _ = book.apply(t, before_loss)
            taxable = after
        tax = taxable * RATE_OTHER                       # ст. 357 п. 2 пп. 5) (ставка 20%, nk/kpn/rates.py)
        rev.append(r); opx.append(o); cap.append(c); mineral.append(m); cit.append(tax)
        taxable_list.append(taxable)
        base.append(r - o - c)                           # знаменатель AETR по Box 1: выручка минус капвложения минус опex
    gov = [m + x for m, x in zip(mineral, cit)]
    return {'выручка': rev, 'опex': opx, 'капвложения': cap, 'налог на недра': mineral, 'налоговая база КПН': taxable_list,
            'КПН': cit, 'амортизация_в_базе': [dep_each if BUILD_YEARS <= t < BUILD_YEARS + DEP_YEARS else 0.0 for t in range(T)],
            'база AETR': base, 'государство': gov, 'после налогов': [b - g for b, g in zip(base, gov)]}


def npv(xs, r: float) -> float:
    return sum(x / (1 + r) ** t for t, x in enumerate(xs))


def irr(xs, lo: float = -0.99, hi: float = 2.0) -> Optional[float]:
    """Внутренняя норма доходности бисекцией; None, если знак не меняется."""
    f_lo, f_hi = npv(xs, lo), npv(xs, hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(xs, mid)
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def summary(p: Project) -> dict:
    f = flows(p)
    r = p.discount
    npv_base = npv(f['база AETR'], r)
    npv_gov = npv(f['государство'], r)
    return {
        'продукт': p.product, 'режим': p.regime, 'цена': p.price, 'единица': UNIT[p.product],
        'NPV базы, млн тг': npv_base / 1e6, 'NPV государства, млн тг': npv_gov / 1e6,
        'AETR, %': (100 * npv_gov / npv_base) if npv_base > 0 else None,
        'IRR до налогов, %': _pct(irr(f['база AETR'])),
        'IRR после налогов, %': _pct(irr(f['после налогов'])),
        'доля налога на недра в госдоходе, %': (100 * npv(f['налог на недра'], r) / npv_gov) if npv_gov > 0 else None,
    }


def _pct(x):
    return None if x is None else 100 * x
