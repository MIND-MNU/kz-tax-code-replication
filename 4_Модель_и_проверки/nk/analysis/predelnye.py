"""Пункт 11.9 PLAN3.md: предельные ставки и обрывы по всем модулям вместе. Для каждой из 5000 единиц прибавка дохода на 1 тг, 1 МРП, 10% и пересчёт
полной прямой нагрузки (total_direct из nk/analysis/nagruzka.py; НДС потребления отдельно не пересчитывается).
Куда идёт прибавка: домохозяйства: к месячному доходу первого члена с трудовым или предпринимательским доходом (прибавка/12 в месяц);
субъекты: к обороту и к прибыли до налога на одну и ту же сумму (расходы и оплата труда не меняются), НДС и прочие признаки пересчитываются.
Ограничения: у самозанятых выше порога 300 МРП расчёт невозможен (ineligible), такие строки помечены. «Один тенге стоит X тенге» = прирост нагрузки / прирост дохода (1 = забрать весь тенге).
Обрыв: у одного налога (колонки tax:, w2:) прирост больше прироста дохода при шаге в 1 МРП (или 1 тг). Совместный обрыв: обрыв двух и более налогов сразу."""
import pathlib
import numpy as np
import pandas as pd
from nk.analysis import nagruzka as ng
from nk.population.targeted import MRP

ROOT = pathlib.Path(__file__).resolve().parents[2]
EARN = ('worker', 'ip_simplified', 'ip_general', 'self_employed')


def _taxes(rr):
    return {k: v for k, v in rr.items() if isinstance(k, str) and k.startswith(('tax:', 'w2:')) and isinstance(v, (int, float))}


def bump_household(g: pd.DataFrame, add_year: float):
    g = g.copy()
    idx = [i for i, st in zip(g.index, g.status) if st in EARN]
    if not idx:
        return None
    g.loc[idx[0], 'income_month'] = g.loc[idx[0], 'income_month'] + add_year / 12
    return g



# Б3-53: домохозяйства без трудового дохода: прибавка к основному виду дохода (порядок: дивиденды, продажа имущества, пенсия, иное по наибольшей сумме).
NON_EARN_KINDS = ('dividends_year', 'property_gain', 'pension_year', 'scholarship_year', 'deposit_interest_year', 'insurance_payout_year',
                  'securities_result_year', 'derivatives_result_year', 'digital_gain_year', 'fx_gain_year')   # Б3-56 п. 4: foreign_account_amount (остаток на иностранном счёте) не доход и не берётся для прибавки
INCOME_NORMS = {
    'income_month': 'трудовой или предпринимательский доход первого члена: по режиму члена (НК ст. 363 пп. 1), ст. 726, ст. 720 и др.)',
    'dividends_year': 'НК ст. 363 пп. 3): 5% до 230 000 МРП, 15% с превышения; в модели nk.run.person_burden через ipn_dividends',
    'property_gain': 'НК ст. 382 п. 5 пп. 1), ст. 841-842 (облагается при владении менее срока), шкала ст. 363 пп. 1); в модели облагается только при сроке владения менее двух лет',
    'pension_year': 'НК ст. 400 п. 1 пп. 19), ст. 431 пп. 1): пенсионные выплаты ЕНПФ и ДНПФ из накоплений уменьшают доход; ст. 432 пп. 2): бюджетные (по возрасту, за выслугу лет, базовая) тоже; облагаются только иностранные пенсии (ст. 376 п. 1 пп. 4)) и бюджетные выплаты вне ст. 432 пп. 2); ноль по норме при пенсиях РК (Б3-56 п. 1)',
    'scholarship_year': 'НК ст. 400 п. 1 пп. 22), ст. 434 пп. 1)-6), ст. 432 пп. 9) (стипендии не облагаются): 0 по норме',
    'deposit_interest_year': 'НК ст. 430 пп. 1) (вознаграждения по депозитам в банках второго уровня не облагаются): 0 по норме',
    'insurance_payout_year': 'НК ст. 435 (страховые выплаты не облагаются по виду страхования и случаю): 0 по норме только для видов и случаев ст. 435 пп. 2)-3), иначе по шкале ст. 363 пп. 1); НЕ ОПРЕДЕЛЕНО: условие нормы не задано в популяции (Б3-58 п. 3); в модели person_burden не считает',
    'securities_result_year': 'НК ст. 400 п. 1 пп. 1)-6) (прирост стоимости по ценным бумагам не облагается при условиях пп. 1)-6)), иначе ст. 363 пп. 1); НЕ ОПРЕДЕЛЕНО: условия не заданы в популяции (Б3-58 п. 3); в модели person_burden не считает: граница модели',
    'derivatives_result_year': 'НК ст. 382 п. 3 пп. 6), 7), ст. 388 (доход от производных инструментов облагается), ст. 363 пп. 1) (не меньше 0,10); в модели person_burden не считает: 0 из-за модели, не по норме',
    'digital_gain_year': 'НК ст. 382 п. 3 пп. 6), 7), ст. 388 (цифровые активы облагаются, кроме майнинга ст. 400 п. 1 пп. 7)), ст. 363 пп. 1) (не меньше 0,10); в модели person_burden не считает: 0 из-за модели',
    'fx_gain_year': 'НК ст. 382 п. 3 пп. 6), 7), ст. 397 (положительная курсовая разница облагается), ст. 363 пп. 1) (не меньше 0,10); в модели person_burden не считает: 0 из-за модели',
    'foreign_account_amount': 'не доход: остаток на иностранном счёте, в совокупности превышающий 1000-кратный МРП, только декларируется (НК ст. 417 п. 1 пп. 4)); для прибавки не берётся (Б3-56 п. 4)',
}


def pick_kind(g: pd.DataFrame):
    """Вид дохода для прибавки: трудовой (EARN) или по порядку NON_EARN_KINDS; None, если у домохозяйства нет ни одного дохода."""
    if any(st in EARN for st in g.status):
        return 'income_month'
    for k in NON_EARN_KINDS[:3]:
        if g[k].fillna(0).sum() > 0:
            return k
    rest = {k: float(g[k].fillna(0).sum()) for k in NON_EARN_KINDS[3:]}
    k = max(rest, key=rest.get)
    return k if rest[k] > 0 else None


def household_amount(g: pd.DataFrame, kind):
    if kind == 'income_month':
        return float(sum(r.income_month for r in g.itertuples() if r.status in EARN) * 12)
    return float(g[kind].fillna(0).sum()) if kind else 0.0


def bump_kind(g: pd.DataFrame, kind, add_year: float):
    if kind == 'income_month':
        return bump_household(g, add_year)
    g = g.copy()
    idx = g.index[g[kind].fillna(0) > 0][0]
    g.loc[idx, kind] = g.loc[idx, kind] + add_year
    return g


def bump_subject(r, add):
    """Прибавка к обороту и прибыли; регистрация по НДС (ст. 99 п. 4 пп. 2), 10 000 МРП) и обязательный выход с упрощёнки (ст. 723 п. 1 пп. 1)) пересчитываются.
    W1-A: допущение: экспорт (export_turnover) растёт пропорционально обороту, доля экспорта не меняется."""
    if hasattr(r, 'export_turnover') and r.turnover > 0:
        r = r._replace(export_turnover=r.export_turnover * (r.turnover + add) / r.turnover)
    return ng.normalise_subject(r._replace(turnover=r.turnover + add, profit_before_tax=r.profit_before_tax + add))


def steps(income):
    return {'1_tg': 1.0, '1_MRP': float(MRP), '10_pct': 0.1 * income}


def run():
    h, s = ng.load_population()
    rows = []
    for hid, g in h.groupby('hh_id', sort=True):
        base = ng.household_row(hid, g)
        kind = pick_kind(g)
        if kind is None:
            rows.append({'kind': 'hh', 'id': hid, 'archetype': g.archetype.iloc[0], 'unit_type': 'household', 'step': 'none', 'income_kind': 'нет дохода', 'add_income': 0.0})
            continue
        # шаг 10% берём от дохода выбранного вида, чтобы не считать прибавкой пенсию и стипендию работающих
        amount = household_amount(g, kind)
        for name, d in steps(amount).items():
            if d <= 0:
                continue
            g2 = bump_kind(g, kind, d)
            rr = ng.household_row(hid, g2)
            row = _row('hh', hid, g.archetype.iloc[0], name, d, base, rr)
            row['income_kind'] = kind
            rows.append(row)
    for r in s.itertuples():
        base = ng.subject_row(r)   # режим по закону (normalise_subject)
        if base.get('ineligible'):
            continue
        for name, d in steps(r.turnover).items():
            b2 = bump_subject(r, d)
            rr = ng.subject_row(b2)
            rr['unit_type_after'] = b2.type
            if rr.get('ineligible'):
                rows.append({'kind': 'subj', 'id': r.subject_id, 'archetype': r.archetype, 'unit_type': r.type, 'step': name, 'add_income': d, 'ineligible_after': True})
                continue
            rows.append(_row('subj', r.subject_id, r.archetype, name, d, base, rr, r.type))
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / 'data/results/v3_predelnye.csv', index=False)
    return df


def run_scholar_variants():
    """Б3-65 п. 3: предельные ставки домохозяйств с активными носителями стипендии при обоих вариантах Р3.2-8 (nk.run.SCHOLAR_FULL_TIME False = Б, True = А).
    Пишет data/results/v3_predelnye_stipendiya.csv (строки шагов с колонкой variant)."""
    from nk import run as run1
    h, _ = ng.load_population()
    ids = sorted(h[(h.scholarship_year.fillna(0) > 0) & h.status.isin(['worker', 'self_employed', 'ip_simplified', 'ip_general'])].hh_id.unique())
    rows = []
    try:
        for flag, name in ((False, 'Б'), (True, 'А')):
            run1.SCHOLAR_FULL_TIME = flag
            for hid in ids:
                g = h[h.hh_id == hid]
                base = ng.household_row(hid, g)
                # Б3-70 п. 2: прибавка носителю стипендии (как run_members, член i), а не первому работающему; шаг 10% от годового дохода носителя
                i = next((j for j, st, sc in zip(g.index, g.status, g.scholarship_year.fillna(0)) if sc > 0 and st in EARN), None)
                if i is None:
                    continue
                for step, d in steps(float(g.loc[i, 'income_month']) * 12).items():
                    if d <= 0:
                        continue
                    g2 = g.copy()
                    g2.loc[i, 'income_month'] = g2.loc[i, 'income_month'] + d / 12
                    row = _row('hh', hid, g.archetype.iloc[0], step, d, base, ng.household_row(hid, g2))
                    row['income_kind'] = 'income_month'
                    row['carrier_status'] = g.loc[i, 'status']
                    row['variant'] = name
                    rows.append(row)
    finally:
        run1.SCHOLAR_FULL_TIME = False
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / 'data/results/v3_predelnye_stipendiya.csv', index=False)
    return df


def run_members():
    """Б3-69: предельные ставки каждого работающего члена домохозяйства по очереди (run() считает только первого). Домохозяйства с двумя и более членами
    с трудовым или предпринимательским доходом (EARN); шаги 1 МРП и 1 тг; data/results/v3_predelnye_chleny.csv. Колонки: pos (порядковый номер среди работающих), status."""
    h, _ = ng.load_population()
    rows = []
    for hid, g in h.groupby('hh_id', sort=True):
        idx = [i for i, st in zip(g.index, g.status) if st in EARN]
        if len(idx) < 2:
            continue
        base = ng.household_row(hid, g)
        for pos, i in enumerate(idx):
            for name, d in (('1_MRP', float(MRP)), ('1_tg', 1.0)):
                g2 = g.copy()
                g2.loc[i, 'income_month'] = g2.loc[i, 'income_month'] + d / 12
                rr = ng.household_row(hid, g2)
                row = _row('hh', hid, g.archetype.iloc[0], name, d, base, rr)
                row.update({'pos': pos, 'member_status': g.loc[i, 'status']})
                rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / 'data/results/v3_predelnye_chleny.csv', index=False)
    return df


def members_summary(df: pd.DataFrame) -> dict:
    """Счёт к Б3-69 по шагу 1 МРП: домохозяйств, расхождение предельных ставок членов больше 1 и 5 п. п., и домохозяйства, где у второго и далее члена есть обрыв, не видный у первого."""
    m = df[df.step == '1_MRP']
    sp = m.groupby('id').marginal.agg(lambda x: x.max() - x.min())
    first = m[m.pos == 0].set_index('id').n_cliff
    later = m[(m.pos > 0) & (m.n_cliff > 0)]
    hidden = sorted(set(later.id[later.id.map(first) == 0]))
    return {'households': int(m.id.nunique()), 'gap_gt_1pp': int((sp > 0.01).sum()), 'gap_gt_5pp': int((sp > 0.05).sum()), 'hidden_cliffs': hidden}


def _row(kind, id_, arch, step, d, base, rr, unit_type=None):
    b, a = _taxes(base), _taxes(rr)
    comp = {k: a.get(k, 0.0) - b.get(k, 0.0) for k in set(a) | set(b)}
    jump = {k: v for k, v in comp.items() if v > d + 1e-6}
    top = min(comp, key=lambda k: (-round(abs(comp[k]), 6), k)) if comp else ''   # Е3-8: компонент с наибольшим модулем приращения (при падении налога не нулевой); Б3-47: при равных модулях (до 1e-6) берётся первый по алфавиту, порядок не зависит от запуска
    return {'kind': kind, 'id': id_, 'archetype': arch, 'unit_type': unit_type or base.get('unit_type'), 'unit_type_after': rr.get('unit_type_after', ''), 'step': step, 'add_income': d,
            'base_income': base['econ_income'], 'delta_tax': rr['total_direct'] - base['total_direct'],
            'marginal': (rr['total_direct'] - base['total_direct']) / d, 'top_component': top, 'top_delta': comp.get(top, 0.0),
            'cliff_components': ';'.join(sorted(jump)), 'n_cliff': len(jump), 'ineligible_after': False}


def cliff_map(df: pd.DataFrame) -> pd.DataFrame:
    c = df[(df.n_cliff > 0) & (df.step != '10_pct')]
    rows = []
    for (comp, step), g in c.assign(comp=c.cliff_components.str.split(';')).explode('comp').groupby(['comp', 'step']):
        rows.append({'component': comp, 'step': step, 'units': g.id.nunique(), 'median_add_income': g.add_income.median(),
                     'median_base_income': g.base_income.median(), 'median_marginal': g.marginal.median(), 'max_marginal': g.marginal.max(),
                     'joint_units': int((g.n_cliff >= 2).sum())})
    if not rows:
        return pd.DataFrame(columns=['units'])
    m = pd.DataFrame(rows).sort_values('units', ascending=False)
    m.to_csv(ROOT / 'data/results/v3_karta_obrywov.csv', index=False)
    return m


if __name__ == '__main__':
    df = run()
    pd.set_option('display.width', 220)
    print(len(df)); print(df.groupby('step').marginal.describe().round(3).to_string())
    print(cliff_map(df).head(25).to_string())
