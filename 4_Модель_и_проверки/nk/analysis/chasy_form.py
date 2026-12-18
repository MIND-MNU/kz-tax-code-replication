"""Этап 11, п. 11.18 (Д3-11 п. 2): обоснование часов на форму через состав форм (свод форм, приказ МФ № 695, sources/forms/formy_nalogovoy_otchetnosti_rus.txt) и чувствительность выводов.
Число показателей формы = число различных кодов вида NNN.NN.NNN(.N) этой формы (основная форма и приложения), счёт регулярным выражением по тексту свода.
Модель S1: часы на форму = BASE_H (подготовка данных и сдача) + MIN_PER_IND / 60 x число показателей (верхняя граница: заполняются все показатели; минуты на показатель допущены).
S0: часы из admin_load.H_DECL (допущение первого прохода). S2: S0 x 2 (бухгалтерское сопровождение). Выводы проверяются на трёх вариантах."""
import pathlib
import re
import numpy as np
import pandas as pd
from nk.analysis import admin_load as A

ROOT = pathlib.Path(__file__).resolve().parents[2]
FORMS = ROOT / 'sources/forms/formy_nalogovoy_otchetnosti_rus.txt'
FORM_OF = {'КПН годовая': '100', 'ИПН ИП годовая': '220', 'ИПН/СН ежеквартальная': '200', 'упрощённая': '910', 'НДС': '300', 'КФХ годовая': '920'}
BASE_H = 1.0           # допущение: час на подготовку данных и сдачу формы
MIN_PER_IND = 2.0      # допущение: минут на показатель


def indicators(text: str | None = None) -> dict:
    t = text if text is not None else FORMS.read_text(encoding='utf-8')
    return {f: len(set(re.findall(rf'\b{f}\.(\d\d)\.(\d{{3}}(?:\.\d+)?)\b', t))) for f in set(FORM_OF.values())}


def h_decl_s1(ind: dict) -> dict:
    h = dict(A.H_DECL)
    for name, f in FORM_OF.items():
        h[name] = BASE_H + MIN_PER_IND / 60 * ind[f]
    return h


def hours_with(o: dict, table: dict) -> float:
    if 'самозанятый приложение' in o['forms']:
        return 12 * A.H_MONTHLY_SELF
    return sum(table[k] * v for k, v in o['forms'].items()) + o['payments'] * A.H_PAYMENT


def share(x, q):
    """Доля субъектов с отношением выше q среди субъектов с налогом больше 0 (знаменатель определён); Д3-12."""
    x = x.dropna()
    return float((x > q).mean())


def run():
    from nk.population.generator import subjects
    s0 = subjects()
    s1 = pd.read_csv(ROOT / 'data/population/awkward_subjects.csv')
    s = pd.concat([s0, s1], ignore_index=True)
    adm = pd.read_csv(ROOT / 'data/results/v3_admin.csv').set_index('subject_id')
    ind = indicators()
    tabs = {'S0': A.H_DECL, 'S1': h_decl_s1(ind), 'S2': {k: 2 * v for k, v in A.H_DECL.items()}}
    rows = []
    for r in s.itertuples():
        o = A.obligations(r, wave2=False)
        den = adm.tax_denominator.get(r.subject_id, np.nan)
        den_ne = adm.tax_denominator_no_employer.get(r.subject_id, np.nan)     # I11a: без платежей работодателя
        for k, tab in tabs.items():
            h = hours_with(o, tab)
            rows.append({'subject_id': r.subject_id, 'type': r.type, 'scenario': k, 'hours': h,
                         'ratio_low': h * A.HOUR_COST / den if den and den > 0 else np.nan,
                         'ratio_low_no_employer': h * A.HOUR_COST / den_ne if den_ne and den_ne > 0 else np.nan})
    return pd.DataFrame(rows), ind, tabs


if __name__ == '__main__':
    d, ind, tabs = run()
    d.to_csv(ROOT / 'data/results/v3_chasy_form.csv', index=False)
    print(ind)
    g = d.groupby(['type', 'scenario']).agg(hours=('hours', 'median'), ratio=('ratio_low', 'median'), over10=('ratio_low', lambda x: share(x, 0.1)), over10_high=('ratio_low', lambda x: share(3 * x, 0.1))).round(3)
    print(g.unstack().to_string())
