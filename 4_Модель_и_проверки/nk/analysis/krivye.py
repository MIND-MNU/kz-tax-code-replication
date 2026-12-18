"""Пункт 11.46 PLAN3.md: кривые эффективной и предельной ставки от дохода по видам субъектов и карта обрывов.
Для каждого вида берётся образец (базовая единица, ближайшая к медиане оборота или дохода своего вида), доход масштабируется множителем k
на логарифмической сетке 0,25-40 (ИПН, ОПВ и прочее пересчитываются полностью: ng.household_row, ng.subject_row; режим по закону, ст. 723 п. 1 пп. 1), ст. 99 п. 4 пп. 2)).
Эффективная ставка = total_direct / econ_income; предельная = прирост нагрузки / прирост дохода между соседними точками (значение выше 1 означает обрыв).
Виды домохозяйств: работник; пенсионер; семья с двумя и более детьми при одном работнике. Виды субъектов: ИП упрощёнка, ИП ОУР, самозанятый, КФХ, ТОО (упрощёнка и ОУР).
Образцы заданы по строкам популяции, а не придуманы: числа налогов берутся из модели. Налоги на имущество, транспорт и землю образца не масштабируются
(они от дохода не зависят), поэтому у малых доходов эффективная ставка выше предельной; сетка начинается с четверти дохода образца."""
import pathlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from nk.analysis import nagruzka as ng
from nk.population.targeted import MRP

ROOT = pathlib.Path(__file__).resolve().parents[2]
IMG = ROOT / 'reports/v3/img'
GRID = np.geomspace(0.25, 40, 100)
EARN = ('worker', 'ip_simplified', 'ip_general', 'self_employed')
SUBJ_TYPES = ['ip_simplified', 'ip_general', 'self_employed', 'farm', 'too_simplified', 'too_general_small', 'too_general_medium', 'too_general_large']   # 11.46: средние и крупные ТОО добавлены 06.12.2026


def _scale_hh(g, k):
    g = g.copy()
    m = g.status.isin(EARN)
    g.loc[m, 'income_month'] = g.loc[m, 'income_month'] * k
    return g


SCALE_FLOWS = True     # Е3-24: закупки из ЕАЭС и выплаты нерезидентам растут вместе с деятельностью (False: прежний ряд, постоянные суммы)


def _scale_subj(r, k, scale_flows=None):
    if SCALE_FLOWS if scale_flows is None else scale_flows:
        r = r._replace(eaeu_import_purchases=r.eaeu_import_purchases * k, payments_to_nonresidents=r.payments_to_nonresidents * k)
    # добровольная регистрация по НДС не переносится: плательщик по закону (ст. 99 п. 4 пп. 2)) определяется в normalise_subject по обороту
    if hasattr(r, 'export_turnover'):
        r = r._replace(export_turnover=r.export_turnover * k)     # W1-A: допущение: доля экспорта в обороте при масштабировании не меняется
    return ng.normalise_subject(r._replace(turnover=r.turnover * k, profit_before_tax=r.profit_before_tax * k, wage_bill=r.wage_bill * k, vat_registered=False))


def household_prototypes(h):
    pool = {'worker': [], 'family_children': []}
    for hid, g in h[h.archetype == 'base'].groupby('hh_id'):
        e = g[g.status.isin(EARN)]
        if len(e) == 1 and len(g) == 1 and e.status.iloc[0] == 'worker':
            pool['worker'].append((e.income_month.iloc[0], hid, g))
        if len(e) == 1 and int(g.children.iloc[0]) >= 2:
            pool['family_children'].append((e.income_month.iloc[0], hid, g))
    res = {}
    for k, v in pool.items():
        v.sort(key=lambda t: t[0])
        res[k] = v[len(v) // 2][1:]
    return res


def pensioner_proto(h):
    """Образец добавки pensioner_worker: неработающий пенсионер (член 0) и работник (член 1), двое детей; работающего пенсионера в популяции нет (Е3-25: возраста в строках нет, ст. 248 п. 3 пп. 1) Соцкодекса не применяется)."""
    g = h[h.archetype == 'pensioner_worker']
    hid = sorted(g.hh_id.unique())[0]
    return hid, g[g.hh_id == hid]


def curve_hh(hid, g):
    rows = []
    for k in GRID:
        rr = ng.household_row(hid, _scale_hh(g, k))
        rows.append((k, rr['econ_income'], rr['total_direct']))
    return rows


def curve_working_pensioner(hid, g):
    """Б3-58 п. 4: работающий получатель пенсии (образец работника): тот же доход, что у вида «работник», но без ОПВ (Соцкодекс ст. 248 п. 3 пп. 1)), ОПВР (п. 6 пп. 1)),
    СО (ст. 243 ч. 2), ВОСМС и ООСМС (закон об ОСМС ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1) со ст. 26 п. 1 пп. 7)); расчёт gorizont.pensioner_worker_direct. Условие: пенсия получается."""
    from nk.analysis import gorizont
    rows = []
    for k in GRID:
        gg = _scale_hh(g, k)
        rr = ng.household_row(hid, gg)
        m = float(gg[gg.status.isin(EARN)].income_month.sum())
        rows.append((k, rr['econ_income'], rr['total_direct'] + gorizont.pensioner_worker_direct(m)))
    return rows


def curve_subj(r, scale_flows=None):
    rows = []
    for k in GRID:
        b = _scale_subj(r, k, scale_flows)
        rr = ng.subject_row(b)
        if rr.get('ineligible'):
            continue
        rows.append((k, rr['econ_income'], rr['total_direct'], rr['unit_type']))
    return rows


def _frame(kind, rows):
    d = pd.DataFrame(rows, columns=['k', 'income', 'tax'] + (['unit_type'] if len(rows[0]) == 4 else []))
    d['eff'] = d.tax / d.income
    di, dt = d.income.diff(), d.tax.diff()
    d['marginal'] = dt / di
    d['kind'] = kind
    return d


def run():
    h, s = ng.load_population()
    frames = []
    for name, (hid, g) in household_prototypes(h).items():
        frames.append(_frame(name, curve_hh(hid, g)))
    hid, g = household_prototypes(h)['worker']
    frames.append(_frame('worker_pensioner', curve_working_pensioner(hid, g)))
    hid, g = pensioner_proto(h)
    frames.append(_frame('pensioner_worker', curve_hh(hid, g)))
    base = s[s.archetype == 'base']
    for t in SUBJ_TYPES:
        b = base[base.type == t].sort_values('turnover')
        r = next(b.iloc[[len(b) // 2]].itertuples())
        frames.append(_frame(t, curve_subj(r)))
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(ROOT / 'data/results/v3_krivye.csv', index=False)
    # Е3-24: второй ряд с постоянными закупками ЕАЭС и выплатами нерезидентам (прежнее допущение) для КФХ и ИП ОУР
    const = []
    for t in ('farm', 'ip_general'):
        b = base[base.type == t].sort_values('turnover')
        r = next(b.iloc[[len(b) // 2]].itertuples())
        const.append(_frame(t, curve_subj(r, scale_flows=False)))
    pd.concat(const, ignore_index=True).to_csv(ROOT / 'data/results/v3_krivye_postoyannye.csv', index=False)
    return df


def cliffs(df):
    """Обрыв: предельная ставка выше 1 между соседними точками (налог растёт быстрее дохода) или скачок эффективной ставки больше 2 п.п."""
    rows = []
    for kind, g in df.groupby('kind', sort=False):
        g = g.reset_index(drop=True)
        for i in range(1, len(g)):
            m = g.marginal[i]
            if m > 1 or g.eff[i] - g.eff[i - 1] > 0.02:
                rows.append({'kind': kind, 'income_from': g.income[i - 1], 'income_to': g.income[i], 'tax_jump': g.tax[i] - g.tax[i - 1],
                             'marginal': m, 'eff_before': g.eff[i - 1], 'eff_after': g.eff[i],
                             'unit_before': g.unit_type[i - 1] if 'unit_type' in g and isinstance(g.unit_type[i - 1], str) else '',
                             'unit_after': g.unit_type[i] if 'unit_type' in g and isinstance(g.unit_type[i], str) else ''})
    c = pd.DataFrame(rows)
    return c


def nearby_units(c):
    """Число единиц населения (5000) с доходом в окне ±10% от обрыва, по виду и доходу из v3_nagruzka.csv."""
    n = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    res = []
    res_base = []
    for r in c.itertuples():
        pool = n[n.kind == ('hh' if r.kind in ('worker', 'family_children', 'pensioner_worker', 'worker_pensioner') else 'subj')]
        if r.kind not in ('worker', 'family_children', 'pensioner_worker', 'worker_pensioner'):
            pool = pool[pool.unit_type.isin([r.kind, r.unit_after or r.kind, r.unit_before or r.kind])]
        mid = (r.income_from + r.income_to) / 2
        win = (pool.econ_income > mid * 0.9) & (pool.econ_income < mid * 1.1)
        res.append(int(win.sum()))
        # Ж3-9 п. 5: только базовая популяция (archetype base) и вид до порога (единицы после порога обрыва не имеют, добавка поставлена у порога по построению)
        base_pool = pool[pool.archetype == 'base']
        if r.kind not in ('worker', 'family_children', 'pensioner_worker', 'worker_pensioner'):
            base_pool = base_pool[base_pool.unit_type == (r.unit_before or r.kind)]
        bw = (base_pool.econ_income > mid * 0.9) & (base_pool.econ_income < mid * 1.1)
        res_base.append(int(bw.sum()))
    c = c.copy()
    c['units_near'] = res
    c['units_near_base_before'] = res_base
    c.to_csv(ROOT / 'data/results/v3_krivye_obryvy.csv', index=False)
    return c


COMPONENT_NORM = {
    'tax:ОПВР (работодатель)': 'Соцкодекс ст. 251 п. 2: доход не менее 1 МЗП и не более 50 МЗП за работника в месяц (85 000 и 4 250 000 тг)',
    'tax:СО (работодатель)': 'Соцкодекс ст. 245 п. 1, 3: объект (доход минус ОПВ) не менее 1 МЗП и не более 7 МЗП (85 000 и 595 000 тг)',
    'tax:ООСМС (работодатель)': 'закон об ОСМС ст. 27 п. 2-2: доход не более 40 МЗП за работника в месяц (3 400 000 тг)',
    'tax:ИПН с дивидендов': 'НК ст. 363 пп. 3): 5% до 230 000 МРП (994 750 000 тг) и 15% свыше',
    'tax:СН (работодатель)': 'НК ст. 556, 557: 6% от объекта (доход минус ОПВ и ВОСМС)',
    'tax:КПН': 'НК ст. 357 п. 2 пп. 5): 20% от налогооблагаемого дохода',
}


def component_steps(kind: str, thr: float = 0.001):
    """Б3-35 (11.46): ступени предельной ставки средних и крупных ТОО на ОУР по составляющим total_direct. Для каждой составляющей: k, где её предельная ставка
    (прирост налога на прирост дохода) меняется больше thr; доход, зарплата на работника в месяц (зарплата растёт с k, численность в модели постоянна), норма."""
    h, s = ng.load_population()
    b = s[(s.archetype == 'base') & (s.type == kind)].sort_values('turnover')
    r = next(b.iloc[[len(b) // 2]].itertuples())
    rows = []
    for k in GRID:
        rr = ng.subject_row(_scale_subj(r, k))
        d = {'k': k, 'income': rr['econ_income']}
        d.update({a: v for a, v in rr.items() if isinstance(v, (int, float)) and a.startswith(('tax:', 'w2:'))})
        rows.append(d)
    df = pd.DataFrame(rows)
    out = []
    wage_per_worker = r.wage_bill / r.employees / 12
    for c in [c for c in df.columns if c.startswith(('tax:', 'w2:'))]:
        m = (df[c].diff() / df.income.diff()).round(5)
        for i in range(2, len(m)):
            if abs(m[i] - m[i - 1]) > thr:
                out.append(dict(kind=kind, component=c, k=round(df.k[i], 3), income=round(df.income[i]), wage_per_worker_month=round(wage_per_worker * df.k[i]),
                                marginal_before=round(m[i - 1], 4), marginal_after=round(m[i], 4), norm=COMPONENT_NORM.get(c, '')))
    return pd.DataFrame(out), wage_per_worker, r


CAP_NODES = {   # Б3-43: потолки и пороги (на работника в месяц, тг) и составляющая, у которой они меняют предельную ставку
    'ООСМС 40 МЗП': ('tax:ООСМС (работодатель)', 3_400_000),
    'ОПВР 50 МЗП': ('tax:ОПВР (работодатель)', 4_250_000),
}


def fine_steps(kind: str, kmax: float = 16.0, step: float = 0.01, thr: float = 0.0003):
    """Б3-43 (11.46): ступени предельной ставки среднего и крупного ТОО на мелкой сетке (шаг 0,01 по k вместо 4-5%): k, где предельная ставка каждой
    составляющей меняется больше thr; рядом аналитический узел (потолок / зарплата работника без масштаба), прямая ставка всех налогов."""
    h, s = ng.load_population()
    b = s[(s.archetype == 'base') & (s.type == kind)].sort_values('turnover')
    r = next(b.iloc[[len(b) // 2]].itertuples())
    ks = np.arange(0.25, kmax, step)
    rows = []
    for k in ks:
        rr = ng.subject_row(_scale_subj(r, k))
        d = {'k': k, 'income': rr['econ_income']}
        d.update({a: v for a, v in rr.items() if isinstance(v, (int, float)) and a.startswith('tax:')})
        rows.append(d)
    df = pd.DataFrame(rows)
    tax_cols = [c for c in df.columns if c.startswith('tax:')]
    df['total'] = df[tax_cols].sum(axis=1)
    wage = r.wage_bill / r.employees / 12
    out = []
    for c in tax_cols + ['total']:
        m = df[c].diff() / df.income.diff()
        for i in range(2, len(m)):
            if abs(m[i] - m[i - 1]) > thr:
                out.append(dict(kind=kind, component=c, k=round(df.k[i], 3), income=round(df.income[i]), marginal_before=round(m[i - 1], 5), marginal_after=round(m[i], 5)))
    nodes = {n: cap / wage for n, (c, cap) in CAP_NODES.items()}
    return pd.DataFrame(out), nodes, df, r


def coarse_blur(kind: str, node_k: float, comp: str):
    """Б3-43 п. 3: предельная ставка в точке крупной сетки GRID, внутри отрезка которой лежит узел node_k, равна взвешенному по доходу среднему ставки до и после узла;
    возвращает (k_нижний, k_верхний, доля отрезка выше узла, предельная суммарная до узла, после узла, расчётная на отрезке, в v3_krivye.csv)."""
    c = pd.read_csv(ROOT / 'data/results/v3_krivye.csv')
    c = c[c.kind == kind].reset_index(drop=True)
    i = int(np.searchsorted(c.k.values, node_k))
    lo, hi = c.k[i - 1], c.k[i]
    f = (hi - node_k) / (hi - lo)
    m_before = c.marginal[i - 1]
    m_after_next = c.marginal[i + 1]
    pred = m_before * (1 - f) + m_after_next * f
    return lo, hi, f, m_before, m_after_next, pred, c.marginal[i]


def plot(df):
    IMG.mkdir(parents=True, exist_ok=True)
    kinds = list(df.kind.unique())
    for what, col, fn, lab in (('eff', 'eff', 'v3_krivye_effektivnaya.png', 'эффективная ставка'), ('marg', 'marginal', 'v3_krivye_predelnaya.png', 'предельная ставка')):
        fig, axs = plt.subplots(5, 3, figsize=(14, 16), sharey=(what == 'eff'))
        for ax, kind in zip(axs.ravel(), kinds):
            g = df[df.kind == kind]
            ax.plot(g.income / 1e6, g[col].clip(upper=3 if what == 'marg' else None), lw=1.4)
            ax.set_xscale('log')
            ax.set_title(kind, fontsize=10)
            ax.set_xlabel('доход (годовой), млн тг')
            ax.grid(alpha=.3)
            if what == 'marg':
                ax.axhline(1, color='r', lw=.6)
        for ax in axs.ravel()[len(kinds):]:
            ax.axis('off')
        fig.suptitle(f'Прямая нагрузка: {lab} от дохода, по видам', fontsize=12)
        fig.tight_layout()
        fig.savefig(IMG / fn, dpi=110)
        plt.close(fig)


if __name__ == '__main__':
    df = run()
    plot(df)
    for kind in ('too_general_medium', 'too_general_large'):
        steps, _, _ = component_steps(kind)
        steps.to_csv(ROOT / f'data/results/v3_krivye_stupeni_{kind}.csv', index=False)
    for kind in ('too_general_medium', 'too_general_large'):
        fs, _, _, _ = fine_steps(kind)
        fs.to_csv(ROOT / f'data/results/v3_krivye_stupeni_tonkie_{kind}.csv', index=False)
    c = nearby_units(cliffs(df))
    pd.set_option('display.width', 220)
    print(len(df)); print(c.to_string())
