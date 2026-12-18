"""12.T9: CEQ (Commitment to Equity, Lustig ed., CEQ Handbook): распределение налогов и взносов по децилям, доходы по понятиям CEQ.
Данные: data/results/v3_nagruzka.csv (11.7), домохозяйства archetype == 'base' (2000, взвешивать добавку нельзя: ИСТОЧНИКИ.md, раздел 8).
Понятия на человека (доход домохозяйства / (взрослые + дети)); В4-3, CEQ Handbook гл. 1, рис. 1-1:
 - рыночный доход econ_income (начисленный доход до налогов и взносов работника);
 - дофискальный (CEQ «market income plus pensions»): в сценарии «пенсии как отложенный доход» (основной) рыночный доход МИНУС взносы на пенсию (ОПВ, ОПВ за себя: вынужденное сбережение,
   пенсий в данных нет, поэтому вычитаются только взносы); в сценарии «пенсии как трансферт» дофискальный = рыночный, ОПВ налог;
 - располагаемый = дофискальный - ИПН, ВОСМС и налоги самозанятых, ИПН упрощёнки и дивидендов (прямые налоги и взносы работника) [- ОПВ в сценарии «трансферт»] + трансферты;
 - потребляемый = располагаемый - НДС потребления (допущение 11.7, колонка vat_consumption).
Трансферты (пенсии, пособия) в данных популяции не смоделированы: располагаемый и потребляемый доходы даны БЕЗ трансфертов (ограничение, см. записку).
Единица и веса (В4-3 п. 2): CEQ ранжирует людей по доходу домохозяйства на душу, поэтому Джини, индексы концентрации и децили считаются с весом «число членов домохозяйства»
(основной расчёт, функции wgini, wconc, wdecile); расчёт по домохозяйствам с равным весом (прежний) остаётся в таблицах как чувствительность (столбцы «без весов»).
Индекс Какуани = индекс концентрации налога при ранжировании по дофискальному доходу на человека минус Джини дофискального дохода (положительный: прогрессивный)."""
import pathlib
import numpy as np
import pandas as pd
from nk.analysis.raspredelenie import gini, concentration

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'docs' / 'v4' / 'intl' / 'ceq'
# прямые налоги и взносы работника (НК ст. 363, 439-441; Соцкодекс ст. 249 (ОПВ), закон об ОСМС ст. 28 (ВОСМС))
DIRECT_EMPLOYEE = ['tax:ИПН', 'tax:ВОСМС', 'tax:ИПН имущ. доход', 'tax:ВОСМС за себя', 'tax:ИПН (упрощёнка)', 'tax:ИПН дивиденды']
PENSION = ['tax:ОПВ', 'tax:ОПВ за себя']
# имущественные прямые налоги физлица (CEQ Handbook 2022 Vol. 1, гл. 1: «other direct taxes such as property taxes»,
# строка 6673 vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_ceq_handbook_2022_vol1.txt): налог на имущество физлиц (НК ст. 600-603), земля при жилье,
# транспортный налог физлиц (НК ст. 567); колонки популяции w2:, в T9 до 12.T11б не учитывались (Н3.2-11, Т11б-2)
PROPERTY_HH = ['w2:Имущество физлица', 'w2:Земля при жилье', 'w2:Транспорт физлица']
PROP_EPS = 0.005   # В4-4 п. 3: |Какуани| меньше порога считается «пропорциональным» (одинаково в csv и тексте)


def kakwani_sign(k):
    return 'пропорциональный' if abs(k) < PROP_EPS else ('прогрессивный' if k > 0 else 'регрессивный')


def _lorenz_area(rank_by, v, w):
    o = np.argsort(np.asarray(rank_by, float), kind='stable')
    v = np.asarray(v, float)[o]
    ww = np.asarray(w, float)[o]
    P = np.r_[0.0, np.cumsum(ww) / ww.sum()]
    L = np.r_[0.0, np.cumsum(v * ww) / (v * ww).sum()]
    return float(np.sum((P[1:] - P[:-1]) * (L[1:] + L[:-1])))


def wconc(rank_by, v, w):
    """Индекс концентрации v при ранжировании по rank_by, вес единицы w (В4-3 п. 2: вес = число членов домохозяйства): 1 - сумма (P_i - P_{i-1}) (L_i + L_{i-1})."""
    return 1.0 - _lorenz_area(rank_by, v, w)


def wgini(x, w):
    """Взвешенный Джини (вес w; значения x на человека)."""
    return wconc(x, x, w)


def wdecile(x, w):
    """Номер дециля 0-9 по накопленному весу при сортировке по x (десятая часть населения в каждом)."""
    x = np.asarray(x, float)
    o = np.argsort(x, kind='stable')
    cw = np.cumsum(np.asarray(w, float)[o]) / np.sum(w)
    dec = np.empty(len(x), dtype=int)
    dec[o] = np.minimum((cw * 10 - 1e-9).astype(int), 9)
    return dec


def load(include_zero=False, include_property=True):
    """include_zero=True: правило CEQ (Handbook 2022 Vol. 1, гл. 6, разд. 1.1.3: домохозяйство с нулевым доходом включается в оценки неравенства); основной расчёт по-прежнему без них (В4-5 п. 4)."""
    d = pd.read_csv(ROOT / 'data' / 'results' / 'v3_nagruzka.csv')
    h = d[(d.kind == 'hh') & (d.archetype == 'base') & ((d.econ_income >= 0) if include_zero else (d.econ_income > 0))].copy()
    h['size'] = h.members + h.children
    h['market'] = h.econ_income / h['size']
    direct_list = DIRECT_EMPLOYEE + (PROPERTY_HH if include_property else [])
    cols = [c for c in direct_list + PENSION if c in h.columns]
    for c in cols:
        h[c] = h[c].fillna(0.0)
    return h, [c for c in direct_list if c in h.columns], [c for c in PENSION if c in h.columns]


def concepts(h, direct, pension, pension_as='deferred'):
    """pension_as: 'deferred' (основной, CEQ рис. 1-1): дофискальный = рыночный - взносы на пенсию (ОПВ); 'transfer': ОПВ налог, дофискальный = рыночный."""
    h = h.copy()
    pen = h[pension].sum(axis=1) / h['size']
    dir_ = h[direct].sum(axis=1) / h['size']
    if pension_as == 'transfer':
        h['pre'] = h.market
        h['disposable'] = h.pre - dir_ - pen
    else:
        h['pre'] = h.market - pen
        h['disposable'] = h.pre - dir_
    h['consumable'] = h.disposable - h.vat_consumption / h['size']
    return h


def gini_table(h, direct, pension):
    rows = []
    for sc, lab in (('deferred', 'пенсии как отложенный доход (основной, CEQ)'), ('transfer', 'пенсии как трансферт (ОПВ налог)')):
        c = concepts(h, direct, pension, sc)
        for wlab, f in (('люди (вес = число членов)', lambda x: wgini(x, c['size'])), ('домохозяйства (равный вес)', lambda x: gini(x))):
            g0, g1, g2 = f(c.pre), f(c.disposable), f(c.consumable)
            rows.append([lab, wlab, round(g0, 4), round(g1, 4), round(g2, 4), round(g0 - g1, 4), round(g1 - g2, 4), round(g0 - g2, 4)])
    return rows


def kakwani_table(h, direct, pension):
    """Ранжирование по дофискальному доходу основного сценария (CEQ), веса: число членов; столбец «без весов» для чувствительности."""
    rows = []
    c = concepts(h, direct, pension, 'deferred')
    w = c['size']
    g = wgini(c.pre, w)
    g_u = gini(c.pre)
    items = [(k, h[k] / h['size']) for k in direct + pension] + [('vat_consumption (допущение 11.7)', h.vat_consumption / h['size'])]
    items.append(('прямые налоги работника без ОПВ', h[direct].sum(axis=1) / h['size']))
    items.append(('все налоги и взносы работника с ОПВ', h[direct + pension].sum(axis=1) / h['size']))
    for name, v in items:
        if v.sum() <= 0:
            continue
        ci = wconc(c.pre, v, w)
        ci_u = concentration(c.pre, v)
        rows.append([name, round(float((v * h['size']).sum()), 0), round(ci, 4), round(ci - g, 4), kakwani_sign(ci - g),
                     round(ci_u - g_u, 4)])
    return rows, g


def decile_table(h, direct, pension):
    """Децили людей (десятая часть населения) по дофискальному доходу на человека, основной сценарий; сравнение с БНС по людям."""
    c = concepts(h, direct, pension)
    w = c['size']
    c['decile'] = wdecile(c.pre, w) + 1
    g = c.assign(w=w)
    t = g.groupby('decile').apply(lambda x: pd.Series({
        'n': len(x), 'persons': x.w.sum(), 'pre': np.average(x.pre, weights=x.w), 'disposable': np.average(x.disposable, weights=x.w),
        'consumable': np.average(x.consumable, weights=x.w), 'pre_sum': (x.pre * x.w).sum()}), include_groups=False)
    t['доля дофискального дохода %'] = 100 * t.pre_sum / t.pre_sum.sum()
    t['прямая нагрузка % дофискального'] = 100 * (1 - t.disposable / t.pre)
    t['с НДС потребления % дофискального'] = 100 * (1 - t.consumable / t.pre)
    t = t.drop(columns='pre_sum')
    bns = pd.read_csv(ROOT / 'data' / 'calibration' / 'income_deciles_2026q2.csv')
    t['БНС доля дохода %'] = bns['доля_дохода_проц'].values
    return t.round(3)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    h, direct, pension = load()
    gt = gini_table(h, direct, pension)
    hz, dz, pz = load(include_zero=True)
    for sc, lab in (('deferred', 'пенсии как отложенный доход, домохозяйства с нулевым рыночным доходом включены (правило CEQ, 2 000)'),):
        c = concepts(hz, dz, pz, sc)
        g0, g1, g2 = wgini(c.pre, c['size']), wgini(c.disposable, c['size']), wgini(c.consumable, c['size'])
        gt.append([lab, 'люди (вес = число членов)', round(g0, 4), round(g1, 4), round(g2, 4), round(g0 - g1, 4), round(g1 - g2, 4), round(g0 - g2, 4)])
    pd.DataFrame(gt, columns=['сценарий', 'единица', 'Джини дофискальный', 'Джини располагаемый', 'Джини потребляемый', 'снижение: прямые', 'снижение: НДС', 'снижение всего']).to_csv(OUT / 'dzhini.csv', index=False)
    kt, g = kakwani_table(h, direct, pension)
    pd.DataFrame(kt, columns=['налог', 'сумма по 1839 домохозяйствам с доходом, тг в год', 'индекс концентрации', 'Какуани', 'знак', 'Какуани без весов (домохозяйства)']).to_csv(OUT / 'kakuani.csv', index=False)
    dt = decile_table(h, direct, pension)
    dt.to_csv(OUT / 'deciles.csv')
    return gt, kt, g, dt


if __name__ == '__main__':
    gt, kt, g, dt = run()
    print(len(dt), g)
    print(*gt, sep='\n')
    print(*kt, sep='\n')
    print(dt.to_string())
