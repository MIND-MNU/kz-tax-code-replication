"""Пункт 11.29 PLAN3.md: масштаб страны. Веса популяции из data/calibration и оценка в тенге в год для находок, где у единицы есть расчётный эффект.
Источники весов (data/calibration/ИСТОЧНИКИ.md): домохозяйства = население в домохозяйствах по размерам (population_by_household_size_2026q2.csv) / размер, для «5 и более»
размер принят 5,5 (диапазон 5-6, допущение); хозяйствующие субъекты: ИП 1 586 140 и юрлица 452 675 на 01.11.2026 (active_*_2026-11-01.csv), самозанятые 346 000 (kgd_special_regimes_2026.csv,
вторичный источник, на 01.03.2026). Каждая выборка (2000 домохозяйств base, 1000 субъектов base) представляет всю совокупность с равным весом (калибровка приблизительная).
Ошибка выборки: бутстреп 2000 повторов, 5-й и 95-й процентили; распределение с тяжёлым хвостом (16 крупных ТОО из 1000 дают 57% суммы), поэтому диапазон широкий.
Цифры Н3.6-1/2 и Н3.6-5 считаются по модели и допущению о стоимости жилья из популяции (nk.population), не по наблюдаемым сборам."""
import pathlib
import numpy as np
import pandas as pd
from nk.analysis.indexaciya import housing_paths
from nk.property.individual import PROGRESSIVE

ROOT = pathlib.Path(__file__).resolve().parents[2]
SIZES = {'1 лицо': 1, '2 лица': 2, '3 лица': 3, '4 лица': 4}
N_IP, N_LEGAL, N_SELF = 1_586_140, 452_675, 346_000
N_SMALL, N_MEDIUM, N_LARGE = 443_195, 6_904, 2_576      # юрлица по размеру, active_legal_entities_by_okved_size_form_2026-11-01.csv
GDP_BN = 4_594_705.157 / 0.025 / 1000                     # млрд тг: дефицит 4 594 705 157 тыс. тг = 2,5% ВВП (закон о бюджете 2026, ст. 1 пп. 5))
TAX_REV_BN = 18_886.019                                   # налоговые поступления республиканского бюджета 2026, млрд тг (ст. 1 пп. 1))
TYPE_COUNT = {'ip_simplified': 'ip', 'ip_general': 'ip', 'farm': 'ip', 'self_employed': 'self', 'too_simplified': 'small', 'too_general_small': 'small',
              'too_general_medium': 'medium', 'too_general_large': 'large'}
POP_COUNT = {'ip': N_IP, 'self': N_SELF, 'small': N_SMALL, 'medium': N_MEDIUM, 'large': N_LARGE}


def type_weights(types) -> np.ndarray:
    """Вес каждой единицы выборки: число единиц страны по группе / число единиц группы в выборке. Группы: ИП (с КФХ: допущение, число КФХ в sources нет),
    самозанятые, малые, средние и крупные юрлица. Ранее вес был одинаковым (число субъектов / 1000) и завышал крупных в десятки раз."""
    types = np.asarray(types)
    grp = np.array([TYPE_COUNT[t] for t in types])
    w = np.zeros(len(types))
    for g, n in POP_COUNT.items():
        m = grp == g
        w[m] = n / m.sum()
    return w
RNG = np.random.default_rng(20261205)


def n_households(size_5plus=5.5) -> float:
    d = pd.read_csv(ROOT / 'data/calibration/population_by_household_size_2026q2.csv')
    n = 0.0
    for r in d.itertuples(index=False):
        n += r[1] / SIZES.get(r[0], size_5plus)
    return n


def boot_sum(x, weight, types=None, b=2000, seed=None):
    """Взвешенная сумма и 5-95 процентили бутстрепа. weight: число или массив; types: если задан, повтор выборки внутри групп (стратифицированный)."""
    x = np.asarray(x, float)
    w = np.broadcast_to(np.asarray(weight, float), x.shape)
    if types is None:
        idx_groups = [np.arange(len(x))]
    else:
        grp = np.array([TYPE_COUNT[t] for t in types])
        idx_groups = [np.where(grp == g)[0] for g in POP_COUNT]
    rng = RNG if seed is None else np.random.default_rng(seed)   # seed: зерно на вызов, интервал не зависит от порядка вызовов
    sims = np.zeros(b)
    for k in range(b):
        tot = 0.0
        for ig in idx_groups:
            pick = rng.choice(ig, len(ig))
            tot += (x[pick] * w[ig]).sum() if len(ig) else 0.0   # вес группы постоянен
        sims[k] = tot
    return (x * w).sum(), np.percentile(sims, 5), np.percentile(sims, 95)


def invert_progressive(tax: float) -> float:
    """Стоимость одного объекта по налогу шкалы ст. 602 п. 1 (обратная функция; допущение: весь налог домохозяйства с одного объекта)."""
    if tax <= 0:
        return 0.0
    for hi, fixed, pct, lo in PROGRESSIVE:
        top = fixed + pct * (hi - lo) if hi != float('inf') else float('inf')
        if tax <= top:
            return lo + (tax - fixed) / pct
    return 0.0


def run():
    rows = []
    nhh = n_households()
    w_hh = nhh / 2000
    n_sub = N_IP + N_LEGAL + N_SELF
    w_sub = n_sub / 1000
    nag = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    # 1. Индексация ст. 602 (Н3.6-1, Н3.6-2): налог на жильё домохозяйств, 5 лет, МРП +9%
    base = nag[(nag.kind == 'hh') & (nag.archetype == 'base')]
    taxes = base['w2:Имущество физлица'].fillna(0).to_numpy()
    vals = np.array([invert_progressive(t) for t in taxes])
    sumA = np.zeros(6)
    sumB = np.zeros(6)
    for v in vals:
        if v <= 0:
            continue
        h = housing_paths(v, 0.09)
        sumA += h.tax_A.to_numpy()
        sumB += h.tax_B.to_numpy()
    for t in (0, 5):
        rows.append({'finding': 'Н3.6-1,2', 'what': f'налог на жильё домохозяйств, {2026 + t}, прочтение А (К изм. мрп за один год)', 'unit_count': nhh, 'value_bn': sumA[t] * w_hh / 1e9, 'lo_bn': None, 'hi_bn': None,
                     'note': 'допущение: налог домохозяйства с одного объекта; рост МРП 9%'})
        rows.append({'finding': 'Н3.6-1,2', 'what': f'то же, прочтение Б (К накапливается)', 'unit_count': nhh, 'value_bn': sumB[t] * w_hh / 1e9, 'lo_bn': None, 'hi_bn': None, 'note': f'{2026 + t}'})
    # 2. Н3.6-5: разброс 2-6% упрощёнки ИП
    s = nag[(nag.kind == 'subj') & (nag.archetype == 'base')]
    ipm = s.unit_type == 'ip_simplified'
    wip = type_weights(s.unit_type)[ipm.to_numpy()]
    ip = s[ipm]['tax:ИПН (упрощёнка)'].fillna(0).to_numpy()
    tot, lo, hi = boot_sum(ip, wip)
    rows.append({'finding': 'Н3.6-5', 'what': 'ИПН ИП на упрощёнке при ставке 4% (ИП упрощёнки страны)', 'unit_count': wip.sum(), 'value_bn': tot / 1e9, 'lo_bn': lo / 1e9, 'hi_bn': hi / 1e9,
                 'note': 'при ставках всех маслихатов 2 и 6 процентов: половина и полтора от суммы (разброс +-50 процентов = +-{:.0f} млрд)'.format(tot * 0.5 / 1e9)})
    # 3. Лазейки (11.15): выигрыш оптимального выбора, без НДС
    p = pd.read_csv(ROOT / 'data/results/v3_poisk.csv')
    p = p[p.population == 'исходная']
    wp = type_weights(p.type)
    rows.append({'finding': 'проверка масштаба', 'what': 'оборот выборки субъектов, взвешенный по видам, к ВВП 2026 (закон о бюджете, ст. 1 пп. 5))', 'unit_count': n_sub,
                 'value_bn': float((p.turnover * wp).sum() / 1e9), 'lo_bn': None, 'hi_bn': GDP_BN, 'note': 'hi_bn здесь ВВП; отношение {:.2f}'.format((p.turnover * wp).sum() / 1e9 / GDP_BN)})
    sb = nag[(nag.kind == 'subj') & (nag.archetype == 'base')]
    rows.append({'finding': 'проверка масштаба', 'what': 'налоги и взносы субъектов (total_direct), взвешенно, к налоговым поступлениям республиканского бюджета', 'unit_count': n_sub,
                 'value_bn': float((sb.total_direct * type_weights(sb.unit_type)).sum() / 1e9), 'lo_bn': None, 'hi_bn': TAX_REV_BN,
                 'note': 'hi_bn: налоговые поступления республиканского бюджета; в total_direct входят взносы ОПВ, СО, ОСМС (не бюджет), НДС к уплате; сравнение порядка величины'})
    for col, lab in (('gain_without_vat', 'выигрыш при оптимальном выборе формы и режима (без НДС)'), ('gain_ipbase_min_without_vat', 'то же при минимальной базе ОПВ ИП (вариант А Р, ст. 249)')):
        x = p[col].fillna(0).to_numpy()
        tot, lo, hi = boot_sum(x, wp, types=p.type)
        b = (p['baseline_without_vat'].fillna(0) * wp).to_numpy()
        rows.append({'finding': 'лазейки 11.15 (Н3.4-1...4)', 'what': lab, 'unit_count': n_sub, 'value_bn': tot / 1e9, 'lo_bn': lo / 1e9, 'hi_bn': hi / 1e9,
                     'note': 'доля базовой нагрузки {:.1f} процента'.format(100 * (x * wp).sum() / b.sum())})
    out = pd.DataFrame(rows)
    path = ROOT / 'data/results/v3_masshtab.csv'
    out.to_csv(path, index=False)
    return out


if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_colwidth', 80)
    print(n_households(), n_households(5), n_households(6))
    print(run().round(2).to_string())
