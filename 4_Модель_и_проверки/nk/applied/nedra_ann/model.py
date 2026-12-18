"""12.17 (подраздел 9.10): альтернативный налог на недропользование (АНН, НК глава 92) против общего порядка
(НДПИ, налог на сверхприбыль, рентный налог на экспорт, КПН) на одном месторождении нефти; раздельный учёт
(НК ст. 757) и распределение общих и косвенных расходов.

Ставки, пороги и формулы берутся из ядра (nk/subsoil/ant.py, ndpi_hc.py, excess_profit.py, rent_export.py,
accounting.py; nk/kpn2/subsoil_balances.py; nk/kpn/core.py). Здесь только сборка годового потока и сравнение.
Допущения: docs/v4/nedra_ann/dopushcheniya.csv (коды 17-1 ...). Ядро не меняется.
"""
from dataclasses import dataclass, replace
from typing import Optional

from nk.kpn.core import LossBook
from nk.kpn.rates import RATE_OTHER
from nk.kpn2.subsoil_balances import contract_end_deduction
from nk.subsoil import accounting, ant, excess_profit as ep, ndpi_hc, rent_export

BBL_PER_T = 7.3          # 17-3: баррелей в тонне (как F-17 подраздела 9.5)
CHANNELS = ('export', 'domestic')
ROUTES = ('general', 'ann')


@dataclass(frozen=True)
class Field:
    tonnes: float = 1_000_000      # 17-2: годовая добыча, т (F-14)
    price: float = 60.0            # мировая цена нефти, долл./барр. (НК ст. 776 п. 3)
    cost: float = 25.0             # 17-4: денежные затраты без налогов на недра, долл./барр. (F-15)
    capex_per_t: float = 1200.0    # 17-5: капвложения, долл. на т годовой мощности (F-18)
    channel: str = 'export'        # 'export' или 'domestic' (реализация на НПЗ РК, НК ст. 774 п. 2 пп. 1))
    domestic_ratio: float = 1.0    # 17-6: цена НПЗ РК к мировой цене (только channel='domestic')
    rules: int = 2027              # год норм: 2026 (ст. 778 п. 1 пп. 1), ст. 835) или 2027 и позже (ст. 778 п. 1 пп. 2), ст. 746)
    equalizing_coef: float = 1.0   # 17-7: выравнивающий коэффициент НДПИ с 2027 (ст. 778 п. 1 пп. 2) ч. 2), порядок вне sources
    fx: float = 500.0              # 17-1: тенге за доллар (F-1)
    years: int = 17                # 17-8: лет добычи
    build: int = 2                 # 17-8: лет строительства, капвложения поровну
    dep_years: int = 5             # 17-8: амортизация капвложений линейно (F-4)
    discount: float = 0.08         # 17-9: ставка дисконтирования (F-2)
    interest: float = 0.0          # вознаграждение по займам за год, тг (НК ст. 813 п. 4: в вычеты АНН не входит)

    def __post_init__(self):
        if self.channel not in CHANNELS:
            raise ValueError(f'channel: допустимо {CHANNELS}, получено {self.channel!r}')
        if self.rules not in (2026, 2027):
            raise ValueError(f'rules: 2026 или 2027, получено {self.rules!r}')


def revenue(f: Field) -> float:
    """Выручка, тг: экспорт по мировой цене, внутренний рынок по цене НПЗ (domestic_ratio x мировая цена)."""
    p = f.price * (f.domestic_ratio if f.channel == 'domestic' else 1.0)
    return f.tonnes * BBL_PER_T * p * f.fx


def opex(f: Field) -> float:
    return f.tonnes * BBL_PER_T * f.cost * f.fx


def capex(f: Field) -> float:
    return f.tonnes * f.capex_per_t * f.fx


def ndpi(f: Field) -> float:
    """НК ст. 777 п. 1, ст. 778 п. 1 (ядро nk/subsoil/ndpi_hc.py::ndpi_oil): экспорт - стоимость по мировой цене (ст. 776 п. 2) x ставка;
    НПЗ РК - стоимость по фактической покупной цене НПЗ (ст. 776 п. 1 пп. 1)) x ставка x понижающий коэффициент 0,5 (2026) или
    выравнивающий (с 2027). Ставка 2026 по годовой добыче, с 2027 по добыче и мировой цене (столбец «до N», Р2-4-11 вариант ceil)."""
    v = revenue(f)
    values = {'commodity': v if f.channel == 'export' else 0.0, 'refinery_sale': v if f.channel == 'domestic' else 0.0,
              'tolling': 0.0, 'own_needs': 0.0, 'in_kind': 0.0}
    return ndpi_hc.ndpi_oil(values, f.tonnes, f.rules, f.price, equalizing_coef=f.equalizing_coef)


def rent_tax(f: Field, route: str) -> float:
    """НК ст. 746, 748, 749, 835: рентный налог на экспорт. В 2026 году от него освобождены только объёмы плательщиков АНН (ст. 835),
    с 2027 года и плательщиков НДПИ по углеводородам (ст. 746 ч. 1 абз. 3). Реализация на НПЗ РК не экспорт (ст. 747)."""
    if f.channel != 'export':
        return 0.0
    vol = rent_export.taxable_volume(f.tonnes, ndpi_or_ant_own_volume=f.tonnes, year=f.rules,
                                     ndpi_hydrocarbons_payer=(route == 'general'), ant_payer=(route == 'ann'))
    if vol <= 0:
        return 0.0
    return rent_export.tax(revenue(f) * vol / f.tonnes, f.price)


def year_flows(f: Field, route: str, rev: float, opx: float, cap: float, dep: float, kpn_book: LossBook, t: int,
               ep_carry: float, end_deduction: float = 0.0) -> dict:
    """Один год по одному маршруту. route='general': НДПИ + рентный налог (2026) + налог на сверхприбыль + КПН;
    route='ann': АНН + КПН. Платёж по возмещению исторических затрат принят нулём (17-10)."""
    if route not in ROUTES:
        raise ValueError(route)
    producing = rev > 0
    mt = ndpi(f) if (route == 'general' and producing) else 0.0
    rt = rent_tax(f, route) if producing else 0.0
    # КПН: НДПИ и рентный налог вычитаются (НК ст. 272 п. 1), АНН и налог на сверхприбыль нет (ст. 272 п. 2 пп. 4), 5));
    # вознаграждение вычитается (ст. 263, допущение: без ограничений п. 4-5); убыток переносится 10 лет (ст. 339, LossBook)
    before = rev - opx - mt - rt - dep - f.interest - end_deduction
    if before < 0:
        kpn_book.add(t, -before)
        taxable = 0.0
    else:
        taxable, _ = kpn_book.apply(t, before)
    kpn = taxable * RATE_OTHER                              # ст. 357 п. 2 пп. 5): 20%
    out = {'НДПИ': mt, 'рентный налог': rt, 'КПН': kpn, 'АНН': 0.0, 'НСП': 0.0, 'перенос НСП': ep_carry}
    if route == 'ann':
        # НК ст. 813 п. 2-4: СГД и вычеты по правилам КПН, без вознаграждений и без КПН; перенос только по сложным морским (Н2-4-30)
        base = ant.tax_base(rev, opx + dep + f.interest + end_deduction, interest_in_deductions=f.interest)
        out['база АНН'] = base
        out['АНН'] = ant.ant(base, f.price)                 # ст. 813 п. 6, ставка ст. 814 по мировой цене
    else:
        # НК ст. 802-808: вычеты ст. 804 = расходы КПН (без амортизации) + капвложения года; перенос превышения без срока (ст. 802 п. 2)
        deds = opx + mt + rt + f.interest + cap + end_deduction
        ti = ep.taxable_income(rev, deds, carry_in=ep_carry)
        net = ep.net_income(ti['taxable'], kpn)             # ст. 801 (КПН по контракту ст. 805 = КПН: один контракт, 17-11)
        out['НСП'] = ep.tax(net, deds)['tax'] if ti['taxable'] > 0 else 0.0
        out['перенос НСП'] = ti['carry_out']
    out['государство'] = out['НДПИ'] + out['рентный налог'] + out['КПН'] + out['АНН'] + out['НСП']
    return out


def lifecycle(f: Field, route: str) -> dict:
    """Денежный поток за весь срок (как 12.T7 FARI): капвложения в годы 0..build-1, добыча build..build+years-1."""
    T = f.build + f.years
    cap_total = capex(f)
    book = LossBook()
    carry = 0.0
    base_aetr, gov, after = [], [], []
    rows = []
    for t in range(T):
        prod = f.build <= t < f.build + f.years
        rev = revenue(f) if prod else 0.0
        opx = opex(f) if prod else 0.0
        cap = cap_total / f.build if t < f.build else 0.0
        dep = cap_total / f.dep_years if f.build <= t < f.build + f.dep_years else 0.0
        y = year_flows(f, route, rev, opx, cap, dep, book, t, carry)
        carry = y['перенос НСП']
        b = rev - opx - cap
        base_aetr.append(b); gov.append(y['государство']); after.append(b - y['государство'] - f.interest)
        rows.append(y)
    return {'база': base_aetr, 'государство': gov, 'после налогов': after, 'годы': rows}


def npv(xs, r: float) -> float:
    return sum(x / (1 + r) ** t for t, x in enumerate(xs))


def aetr(f: Field, route: str) -> Optional[float]:
    """Доля государства по FARI: NPV платежей / NPV потока до налогов, %. None, если NPV потока до налогов не положителен."""
    lc = lifecycle(f, route)
    nb = npv(lc['база'], f.discount)
    return 100.0 * npv(lc['государство'], f.discount) / nb if nb > 0 else None


def steady_year(f: Field, route: str) -> dict:
    """Годовой срез зрелой добычи: амортизация закончилась, переносов нет. Налоги в тенге и в долларах на баррель."""
    y = year_flows(f, route, revenue(f), opex(f), 0.0, 0.0, LossBook(), 100, 0.0)
    bbl = f.tonnes * BBL_PER_T
    y['выручка'] = revenue(f)
    y['прибыль до налогов'] = revenue(f) - opex(f)
    y['на баррель'] = y['государство'] / bbl / f.fx
    y['после налогов'] = y['прибыль до налогов'] - y['государство']
    return y


def compare(f: Field) -> dict:
    g, a = steady_year(f, 'general'), steady_year(f, 'ann')
    return {'общий': g['государство'], 'АНН': a['государство'], 'разница': g['государство'] - a['государство'],
            'общий долл/барр': g['на баррель'], 'АНН долл/барр': a['на баррель'],
            'прибыль долл/барр': f.price * (f.domestic_ratio if f.channel == 'domestic' else 1.0) - f.cost,
            'выгоднее': 'АНН' if a['государство'] < g['государство'] else ('общий' if a['государство'] > g['государство'] else 'равно')}


# ---------- обрыв у порогов ставки АНН (продолжение Н2-4-29) ----------
ANN_THRESHOLDS = [ub for ub, _, _ in ant.TABLE if ub is not None]


def ann_after_tax_per_bbl(price: float, margin_at_price: float) -> float:
    """Прибыль после АНН и КПН на баррель зрелой добычи при прибыли до налогов margin (долл./барр.): (1 - 0,20 - ставка) x margin
    (АНН и КПН с одной базы, АНН не вычитается из базы КПН: НК ст. 272 п. 2 пп. 5)."""
    return (1.0 - RATE_OTHER - ant.rate(price)) * margin_at_price


def dead_zone(threshold: float, cost: float) -> float:
    """Ширина «мёртвой зоны» над порогом ст. 814, долл./барр.: насколько должна вырасти цена сверх порога, чтобы прибыль после налогов
    вернулась к уровню при цене ровно на пороге. Аналитически: (порог - затраты) x (t1 - t0) / (1 - 0,20 - t1)."""
    t0 = ant.rate(threshold)
    t1 = ant.rate(threshold + 1e-6)
    m = threshold - cost
    if m <= 0:
        return 0.0
    return m * (t1 - t0) / (1.0 - RATE_OTHER - t1)


# ---------- раздельный учёт (НК ст. 757) ----------
@dataclass(frozen=True)
class Undertaking:
    """Недропользователь с контрактом на АНН и внеконтрактной деятельностью (17-12, условные числа). Суммы в тг."""
    contract_direct_income: float = 100e9
    contract_direct_expense: float = 60e9
    non_contract_direct_income: float = 20e9
    non_contract_direct_expense: float = 18e9
    contract_headcount: float = 600
    non_contract_headcount: float = 400
    contract_payroll: float = 6e9
    non_contract_payroll: float = 5e9
    general_expense: float = 10e9
    price: float = 90.0


METHOD_INPUTS = {
    1: ('contract_direct_income', 'non_contract_direct_income'),       # ст. 757 п. 12 пп. 1)
    3: ('contract_direct_expense', 'non_contract_direct_expense'),     # пп. 3)
    4: ('contract_payroll', 'non_contract_payroll'),                   # пп. 4) (фонд оплаты труда)
    5: ('contract_headcount', 'non_contract_headcount'),               # пп. 5)
}


def allocate_general(u: Undertaking, method: int) -> dict:
    """НК ст. 757 п. 10, 12: общие расходы делятся между контрактом и внеконтрактной деятельностью по удельному весу метода (ядро accounting.allocate,
    доля до 0,01%). Возвращает контрактную долю, АНН по контракту и КПН в целом по деятельности (п. 5 пп. 2))."""
    a, b = METHOD_INPUTS[method]
    parts = accounting.allocate(u.general_expense, {'contract': getattr(u, a), 'non_contract': getattr(u, b)})
    contract_res = u.contract_direct_income - u.contract_direct_expense - parts['contract']
    non_res = u.non_contract_direct_income - u.non_contract_direct_expense - parts['non_contract']
    base = ant.tax_base(u.contract_direct_income, u.contract_direct_expense + parts['contract'])
    tax_ann = ant.ant(base, u.price)
    lost = u.general_expense - parts['contract'] - parts['non_contract']   # остаток округления (Н2-4-10)
    kpn = accounting.kpn_taxable_total({'c': contract_res}, non_res)['taxable_total'] * RATE_OTHER
    return {'метод': method, 'доля контракта, %': accounting.share_percent(getattr(u, a), getattr(u, a) + getattr(u, b)),
            'общие на контракт': parts['contract'], 'база АНН': base, 'АНН': tax_ann, 'КПН': kpn, 'не распределено': lost}


def allocate_two_contracts(indirect: float, prod: tuple, reserves: tuple, method: int, price: float, base_ann: float,
                           base_other_rev: float, base_other_ded: float) -> dict:
    """НК ст. 757 п. 12 пп. 2) (добыча) и пп. 6) (утверждённые запасы): косвенные расходы между контрактом на АНН (индекс 0) и контрактом на общем
    порядке (индекс 1). На втором контракте НДПИ от стоимости добычи распределением не меняется (ст. 777), меняются только вычеты
    налога на сверхприбыль. base_ann: база АНН до косвенных расходов."""
    w = prod if method == 2 else reserves
    parts = accounting.allocate(indirect, {'ann': w[0], 'other': w[1]})
    tax_ann = ant.ant(base_ann - parts['ann'], price)
    return {'метод': method, 'на контракт АНН': parts['ann'], 'на контракт общего порядка': parts['other'], 'АНН': tax_ann}


# ---------- завершение контракта: ст. 310 п. 3 и ст. 311 (Н2.3-19) ----------
def end_of_contract_ann(last_year_base: float, balance: float, price: float, re_registered: bool, reading_311: str = '310') -> dict:
    """Последний год контракта на АНН: вычет баланса группы по расходам до начала добычи (ст. 310 п. 3, ст. 311) входит в вычеты АНН (ст. 813 п. 4).
    reading_311='310' (как ядро contract_end_deduction): при переоформлении на лицензию вычета нет; '311': ст. 311 исключения не содержит, вычет есть.
    Переноса превышения у АНН нет (ст. 813 п. 2 ч. 2 только для сложных морских проектов): отрицательная база теряется."""
    if reading_311 not in ('310', '311'):
        raise ValueError(reading_311)
    if reading_311 == '310':
        d = contract_end_deduction(balance, re_registered)['deduction']
    else:
        d = balance
    base = last_year_base - d
    return {'вычет': d, 'база АНН': base, 'АНН': ant.ant(base, price), 'потеряно для АНН': max(-base, 0.0)}


# ---------- необратимость выбора (ст. 812 п. 1 ч. 2) ----------
def regret(f: Field, choose_price: float, real_price: float) -> dict:
    """Выбор по цене choose_price (маршрут с меньшим налогом в годовом срезе), фактическая цена real_price. Потеря от необратимости за год:
    налог по выбранному маршруту минус меньший из двух при фактической цене."""
    c0 = compare(replace(f, price=choose_price))
    chosen = 'ann' if c0['выгоднее'] in ('АНН', 'равно') else 'general'
    c1 = compare(replace(f, price=real_price))
    tax_chosen = c1['АНН'] if chosen == 'ann' else c1['общий']
    return {'выбрано': chosen, 'потеря': tax_chosen - min(c1['АНН'], c1['общий'])}


def choice_reopens(addendum_after_choice: bool, current_route: str, reading_dop: str = 'A') -> bool:
    """НК ст. 812 п. 1 ч. 2: право «применяется в период с даты заключения данных контрактов ... или дополнений к ранее заключенным контрактам
    ... и не подлежит изменению». Развилка Р4.17-1 (docs/v4/razvilki.md): 'A' дополнение даёт право только контракту, ставшему подходящим по пп. 1)-3) с этой даты;
    выбор по уже подходящему контракту не возобновляется. 'B' любое дополнение даёт новую дату права: контракт на общем порядке может перейти
    на АНН с уведомлением в 30 дней; обратного пути с АНН нет («не подлежит изменению»)."""
    if reading_dop not in ('A', 'B'):
        raise ValueError(reading_dop)
    return reading_dop == 'B' and addendum_after_choice and current_route == 'general'
