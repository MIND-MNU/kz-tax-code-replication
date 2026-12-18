"""Пункт 11.8 PLAN3.md: распределение налоговой нагрузки по децилям дохода и видам субъектов; индексы Какуани и Суитса; кривые концентрации.
Данные: data/results/v3_nagruzka.csv (11.7). Децили строятся только по исходным 2000 домохозяйствам (archetype == 'base'), потому что добавка
«неудобных» набрана по архетипам, а не по доле в населении (data/calibration/ИСТОЧНИКИ.md, раздел 8): взвешивать её нельзя.
Доход на человека = econ_income / (взрослые + дети). Домохозяйства без дохода (econ_income = 0) в децили не входят, считаются отдельно.
Знаменатель rate_direct: econ_income (начисленный доход без налогов нанимателя); rate_direct_labour: полная стоимость труда (econ_income + налоги нанимателя ОПВР, СО, ООСМС, СН).
Нагрузка двух видов: прямая (total_direct) и с НДС потребления по допущению 11.7 (total_with_vat)."""
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/results'
IMG = ROOT / 'reports/v3/img'


def gini(x, w=None):
    x = np.asarray(x, float)
    o = np.argsort(x); x = x[o]
    n = len(x); cum = np.cumsum(x)
    return float((n + 1 - 2 * np.sum(cum) / cum[-1]) / n) if cum[-1] > 0 else 0.0


def curve(income, tax):
    """Кривая: по оси x накопленная доля дохода, по y накопленная доля налога, единицы упорядочены по доходу."""
    o = np.argsort(income, kind='stable')
    xi, yt = np.cumsum(np.asarray(income, float)[o]), np.cumsum(np.asarray(tax, float)[o])
    return np.r_[0, xi / xi[-1]], np.r_[0, yt / yt[-1]]


def suits(income, tax):
    x, y = curve(income, tax)
    return float(1 - 2 * np.trapezoid(y, x))


def concentration(rank_by, v):
    """Индекс концентрации v при ранжировании по rank_by (равные веса единиц): 1 - 2 * площадь под кривой Лоренца v по рангу."""
    o = np.argsort(rank_by, kind='stable'); v = np.asarray(v, float)[o]
    n = len(v); cum = np.r_[0, np.cumsum(v) / v.sum()]
    return float(1 - 2 * np.trapezoid(cum, np.linspace(0, 1, n + 1)))


def indices(income, tax):
    return {'gini_income': gini(income), 'concentration_tax': concentration(income, tax), 'kakwani': concentration(income, tax) - gini(income),
            'suits': suits(income, tax)}


def run(out=OUT, img=IMG):
    """Читает data/results/v3_nagruzka.csv; пишет таблицы в out и рисунки в img (по умолчанию закоммиченные места; тесты дают временную папку, К-4)."""
    out = pathlib.Path(out)
    d = pd.read_csv(OUT / 'v3_nagruzka.csv')
    h = d[(d.kind == 'hh') & (d.archetype == 'base')].copy()
    h['size'] = h.members + h.children
    zero = h[h.econ_income <= 0]
    h = h[h.econ_income > 0].copy()
    h['pc'] = h.econ_income / h['size']
    h['decile'] = pd.qcut(h.pc.rank(method='first'), 10, labels=range(1, 11)).astype(int)
    g = h.groupby('decile').agg(n=('id', 'size'), pc_income_median=('pc', 'median'), income=('econ_income', 'sum'), direct=('total_direct', 'sum'),
                                 with_vat=('total_with_vat', 'sum'), labour=('labour_cost', 'sum'), rate_median=('rate_direct', 'median'))
    g['rate_direct'] = g.direct / g.income
    g['rate_with_vat'] = g.with_vat / g.income
    g['rate_direct_labour'] = g.direct / g.labour         # к полной стоимости труда: начисленный доход плюс налоги нанимателя (Е3-4)
    g['rate_with_vat_labour'] = g.with_vat / g.labour
    g['share_of_tax_direct'] = g.direct / g.direct.sum()
    g['share_of_income'] = g.income / g.income.sum()
    g['regress_step'] = g.rate_direct.diff().fillna(0) < 0
    g['regress_step_vat'] = g.rate_with_vat.diff().fillna(0) < 0
    g.to_csv(out / 'v3_raspredelenie_hh.csv')
    idx = {}
    idx['households_direct'] = indices(h.pc, h.total_direct / h['size'])
    idx['households_with_vat'] = indices(h.pc, h.total_with_vat / h['size'])
    idx['households_wave1_only'] = indices(h.pc, h.w1_total / h['size'])
    s = d[(d.kind == 'subj') & (d.archetype == 'base') & (d.ineligible != True)].copy()
    s = s[s.econ_income > 0]
    s['decile'] = pd.qcut(s.econ_income.rank(method='first'), 10, labels=range(1, 11)).astype(int)
    gs = s.groupby('decile').agg(n=('id', 'size'), turnover=('econ_income', 'sum'), direct=('total_direct', 'sum'))
    gs['rate_direct'] = gs.direct / gs.turnover
    gs['regress_step'] = gs.rate_direct.diff().fillna(0) < 0
    gs.to_csv(out / 'v3_raspredelenie_subj_deciles.csv')
    t = s.groupby('unit_type').agg(n=('id', 'size'), turnover=('econ_income', 'sum'), direct=('total_direct', 'sum'), rate_median=('rate_direct', 'median'),
                                   rate_p10=('rate_direct', lambda x: x.quantile(.1)), rate_p90=('rate_direct', lambda x: x.quantile(.9)))
    t['rate_direct'] = t.direct / t.turnover
    t.to_csv(out / 'v3_raspredelenie_subj_types.csv')
    idx['subjects_direct'] = indices(s.econ_income, s.total_direct)
    pd.DataFrame(idx).T.to_csv(out / 'v3_indeksy.csv')
    extra = {'hh_positive_income': len(h), 'hh_zero_income': len(zero), 'hh_zero_income_with_tax': int((zero.total_direct > 0).sum()),
             'hh_zero_income_tax_sum': float(zero.total_direct.sum())}
    plots(h, s, g, gs, img)
    return g, gs, t, idx, extra


def plots(h, s, g, gs, img=IMG):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    img = pathlib.Path(img)
    img.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(g.index, g.rate_direct * 100, 'o-', label='прямая нагрузка')
    ax[0].plot(g.index, g.rate_with_vat * 100, 's--', label='с НДС потребления (допущение)')
    ax[0].set_xlabel('дециль дохода на человека'); ax[0].set_ylabel('налоги и взносы, % дохода'); ax[0].set_title('Домохозяйства'); ax[0].legend()
    ax[1].plot(gs.index, gs.rate_direct * 100, 'o-', color='C2')
    ax[1].set_xlabel('дециль оборота'); ax[1].set_ylabel('налоги, % оборота'); ax[1].set_title('Субъекты (исходные 1000)')
    fig.tight_layout(); fig.savefig(img / 'v3_rate_by_decile.png', dpi=120); plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.2, 5))
    for lab, v in (('прямая', h.total_direct), ('с НДС', h.total_with_vat)):
        x, y = curve(h.pc, v / h['size']); ax.plot(x, y, label=lab)
    x, y = curve(h.pc, h.pc); ax.plot(x, y, 'k:', label='равное распределение')
    ax.set_xlabel('накопленная доля дохода'); ax.set_ylabel('накопленная доля налогов'); ax.set_title('Кривая Суитса, домохозяйства'); ax.legend()
    fig.tight_layout(); fig.savefig(img / 'v3_suits_curve.png', dpi=120); plt.close(fig)


if __name__ == '__main__':
    g, gs, t, idx, extra = run()
    pd.set_option('display.width', 220)
    print(g.round(4).to_string()); print(gs.round(4).to_string()); print(t.round(4).to_string()); print(pd.DataFrame(idx).T.round(4)); print(extra)
