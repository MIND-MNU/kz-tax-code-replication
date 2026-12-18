"""Этап 11, п. 11.36: поведенческие сценарии с явными допущениями. Поступления и нагрузка при разной доле субъектов, которые принимают налогово лучший вариант
(диапазон 10%, 30%, 60%, не точка). Данные: data/results/v3_poisk.csv (перебор вариантов, исходная популяция 1000 субъектов, набор 1 с НДС по соглашению первой волны
и набор без НДС) и data/results/v3_predelnye.csv (скачки налога у порогов).
Механизмы: смена режима или формы (ИП ОУР, ИП упрощёнка, ТОО, самозанятый), дробление на 2-4 лица, оптимизация зарплаты и дивидендов ТОО, уход под порог (НДС 10 000 МРП,
самозанятый 300 МРП, упрощёнка 600 000 МРП) занижением оборота. Допущение: доля принявших одинакова для всех субъектов механизма; без издержек перехода, рисков проверки и санкций
(их оценка в reports/v3/sankcii.md); оборот не меняется, кроме механизма «под порог». Это сценарии, а не прогноз: эластичности в sources нет."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHARES = (0.10, 0.30, 0.60)
THRESHOLDS = {15_570_000.0: 'самозанятый 300 МРП', 43_250_000.0: 'НДС 10 000 МРП', 2_595_000_000.0: 'упрощёнка 600 000 МРП'}


def mechanism(row_variant: str, baseline_form: str) -> str:
    if 'дробление' in row_variant:
        return 'дробление'
    if row_variant == baseline_form:
        return 'без изменения'
    if row_variant.startswith('ТОО ОУР') and baseline_form == 'ТОО ОУР':
        return 'зарплата и дивиденды ТОО'
    return 'смена режима или формы'


def split_components():
    """Г3-11 пп. 1, 3: разложение выигрыша лучшего варианта на налоги бюджета, взносы в фонды и НДС (с верным знаком для бюджета).
    Для каждого субъекта исходной популяции: компоненты базовой формы и лучшего варианта (nk.analysis.poisk.components); выигрыш = база - вариант.
    Для набора 1 (с НДС): выигрыш по НДС отрицательный у бюджета, когда субъект переходит на платящую НДС форму (поступления растут). Знак: компонента gain_vat = НДС базы - НДС варианта;
    для бюджета потеря = gain_tax + gain_vat (налоги и НДС), взносы идут в фонды."""
    from nk.analysis import poisk
    from nk.population.generator import subjects
    s0 = subjects()
    p = pd.read_csv(ROOT / 'data/results/v3_poisk.csv')
    p = p[p.population == 'исходная'].set_index('subject_id')
    poisk.VAT_MODE, poisk.IP_BASE = 'A', 'full'
    rows = []
    for row in s0.itertuples():
        r = p.loc[row.subject_id]
        if r.best_variant == r.baseline_form or not r.baseline_available:
            continue
        b, v = poisk.components(row, r.baseline_form), poisk.components(row, r.best_variant)
        rows.append(dict(subject_id=row.subject_id, mech=mechanism(r.best_variant, r.baseline_form), best=r.best_variant, gain=r.gain,
                         gain_tax=b['tax'] - v['tax'], gain_contrib=b['contrib'] - v['contrib'], gain_vat=b['vat'] - v['vat'], loss_vat_budget=b['vat_budget'] - v['vat_budget']))
    return pd.DataFrame(rows)


def dividends_mechanism(owner_share: float = 0.9):
    """Г3-11 п. 4: механизм «вывод в дивиденды» (11.36) на неоптимизированной базе: ТОО на ОУР выплачивает владельцу зарплату в доле owner_share прибыли (90%: наибольшая доля сетки перебора;
    все выплаты зарплатой невозможны, так как работодательские взносы уменьшают прибыль), остальное дивидендами. Выигрыш = нагрузка при этой доле минус лучшая нагрузка сетки (v_too_general)."""
    from nk.analysis import poisk
    from nk.population.generator import subjects
    poisk.VAT_MODE, poisk.IP_BASE = 'A', 'full'
    out = []
    for row in subjects().itertuples():
        if not str(row.type).startswith('too_general'):
            continue
        T, pbt, W, n = float(row.turnover), float(row.profit_before_tax), float(row.wage_bill), int(row.employees)
        best = poisk.v_too_general(T, pbt, W, n)[0]
        base = poisk.v_too_general(T, pbt, W, n, owner_share=owner_share)[0]
        out.append(dict(subject_id=row.subject_id, base=base, best=best, gain=max(base - best, 0.0)))
    return pd.DataFrame(out)


def build():
    n = pd.read_csv(ROOT / 'data/results/v3_poisk.csv')
    o = n[n.population == 'исходная'].copy()
    rows = []
    for label, bv, gain, base in (('набор 1 (с НДС)', 'best_variant', 'gain', 'baseline_burden'), ('без НДС', 'best_variant_without_vat', 'gain_without_vat', 'baseline_without_vat')):
        o['mech'] = [mechanism(v, b) for v, b in zip(o[bv], o.baseline_form)]
        tot = o[base].sum()
        for mech, g in o[o.mech != 'без изменения'].groupby('mech'):
            gsum = g[gain].clip(lower=0).sum()
            for sh in SHARES:
                rows.append({'набор': label, 'механизм': mech, 'субъектов': len(g), 'доля принявших': sh, 'потеря поступлений, млн тг': sh * gsum / 1e6,
                             'в % нагрузки популяции': 100 * sh * gsum / tot})
    sc = split_components()
    for mech, g in sc.groupby('mech'):
        for sh in SHARES:
            for comp, col in (('налоги бюджета (ИПН, КПН, СН, упрощёнка)', 'gain_tax'), ('взносы в фонды (ОПВ, ОПВР, СО, ОСМС)', 'gain_contrib'), ('НДС: выигрыш субъекта', 'gain_vat'), ('НДС: потеря бюджета (поступления от поставщиков сохраняются)', 'loss_vat_budget')):
                rows.append({'набор': 'разложение набора 1', 'механизм': f'{mech}: {comp}', 'субъектов': len(g), 'доля принявших': sh,
                             'потеря поступлений, млн тг': sh * g[col].sum() / 1e6, 'в % нагрузки популяции': float('nan')})
    dv = dividends_mechanism()
    g = dv[dv.gain > 1]
    for sh in SHARES:
        rows.append({'набор': 'набор 1 (с НДС), база: зарплата 90% прибыли', 'механизм': 'вывод в дивиденды', 'субъектов': len(g), 'доля принявших': sh,
                     'потеря поступлений, млн тг': sh * g.gain.sum() / 1e6, 'в % нагрузки популяции': 100 * sh * g.gain.sum() / dv.base.sum() if len(dv) else float('nan')})
    d = pd.read_csv(ROOT / 'data/results/v3_predelnye.csv')
    s = d[(d.kind == 'subj') & (d.step == '1_tg') & (d.marginal > 1)]
    for thr, name in THRESHOLDS.items():
        g = s[s.base_income == thr]
        gsum = g.delta_tax.sum()
        for sh in SHARES:
            rows.append({'набор': 'скачки у порога (добавка 11.6)', 'механизм': f'уход под порог: {name}', 'субъектов': len(g), 'доля принявших': sh,
                         'потеря поступлений, млн тг': sh * gsum / 1e6, 'в % нагрузки популяции': float('nan')})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    d = build()
    d.to_csv(ROOT / 'data/results/v3_povedenie.csv', index=False)
    pd.set_option('display.width', 220)
    print(d.round(2).to_string())
