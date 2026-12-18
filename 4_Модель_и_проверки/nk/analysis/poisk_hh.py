"""Этап 11, п. 11.15б: перебор законных вариантов для домохозяйств. Считаются налоги на доходы и взносы взрослых членов
(как nk.run.person_burden, первая волна), так как выбор влияет только на них. Налоги на имущество и транспорт при выборе не меняются.

Варианты на человека: форма получения того же экономического дохода R (найм с полной стоимостью работодателя, самозанятый, ИП упрощёнка,
ИП ОУР, ТОО с дивидендами), как nk/compare.py. R у работника = зарплата за год + платежи работодателя (ОПВР, СО, ООСМС, СН).
Варианты на домохозяйство: доход от имущества (ждать два года; делить между взрослыми совладельцами), дивиденды (делить между взрослыми получателями).
Допущения: переход «найм -> самозанятый» допустим при соответствии ст. 718 п. 2 (перечень видов деятельности, пп. 1); условия об отсутствии трудовых отношений в ст. 718 п. 2 нет, запрет переквалификации вне sources, не проверен; риск проверки не
считается, нагрузка работодателя на НДС не учитывается); выбор формы без ограничений по виду деятельности; один год."""
import pathlib
import numpy as np
import pandas as pd
from nk import total, compare
from nk import run as run1
from nk.ipn.params import Params
from nk.ipn.worker import ipn_scale
from nk.ipn.other import ipn_dividends

ROOT = pathlib.Path(__file__).resolve().parents[2]
EMP = ('ОПВР', 'СО', 'ООСМС', 'СН')


def _dis(row):
    """Е4-23: признак инвалидности члена домохозяйства (disability_group: inv12, inv3, other) или None."""
    d = getattr(row, 'disability_group', None)
    return d if isinstance(d, str) and d else None


def person_R(row):
    if row.status == 'worker':
        w = total.worker(row.income_month, disability=_dis(row))   # Е4-23: как nk.run.person_burden (НК ст. 404 п. 1, Закон об ОСМС ст. 26 п. 1 пп. 12))
        return row.income_month * 12 + sum(w['taxes'][k] for k in EMP), w
    return row.income_month * 12, None


PURE = frozenset({'ИПН', 'ИПН (упрощёнка)', 'СН', 'КПН', 'ИПН с дивидендов'})   # налоги без взносов, дающих права (ОПВ, ОПВР, СО, ОСМС)


def _pure(taxes: dict) -> float:
    return sum(v for k, v in taxes.items() if k in PURE)


def forms(R, base_status, base_res, disability=None):
    """Нагрузка на тот же R по формам: {форма: (всего, чистый налог)}. Самозанятый недоступен при R/12 > 300 МРП.
    disability (Е4-23): признак инвалидности лица идёт во все формы, где ядро его читает (самозанятый: ОСМС; ИП на упрощёнке: ВОСМС за себя; ИП на ОУР: вычет ст. 404 и ОСМС),
    иначе своя нагрузка считалась бы с льготой, а варианты без неё. У ТОО с дивидендами льготы нет (ИПН с дивидендов по ст. 363 пп. 3) без вычетов)."""
    out = {}
    if base_status == 'worker':
        out['найм'] = (base_res['total'], _pure(base_res['taxes']))
    if R / 12 <= 300 * Params().mrp:
        r = total.self_employed(R / 12, disability=disability)
        out['самозанятый'] = (r['total'], _pure(r['taxes']))
    r = total.ip_simplified([R / 12] * 12, disability=disability)
    out['ИП упрощёнка'] = (r['total'], _pure(r['taxes']))
    r = total.ip_general(R, disability=disability)
    out['ИП общий'] = (r['total'], _pure(r['taxes']))
    r = total.too_general(R, 0.0)
    out['ТОО с дивидендами'] = (r['total'], _pure(r['taxes']))
    return out


BASE_FORM = {'worker': 'найм', 'self_employed': 'самозанятый', 'ip_simplified': 'ИП упрощёнка', 'ip_general': 'ИП общий'}


def household_search(h: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for hid, g in h.groupby('hh_id', sort=False):
        adults = list(g.itertuples())
        n_ad = len(adults)
        base_tax = 0.0
        gain_forms = gain_forms_pure = 0.0
        best_forms = []
        best_forms_pure = []
        gain_prop_wait = gain_prop_split = gain_div_split = 0.0
        incomes = 0.0
        for r in adults:
            pb = run1.person_burden(r)
            base_tax += pb['total']
            incomes += pb['gross_year']
            if r.status in BASE_FORM and r.income_month > 0:
                R, wres = person_R(r)
                fs = forms(R, r.status, wres, _dis(r))
                own = pb['total'] - (pb.get('tax:ИПН имущ. доход', 0.0) + pb.get('tax:ИПН дивиденды', 0.0))
                own_pure = sum(v for k0, v in pb.items() if k0.startswith('tax:') and k0[4:] in PURE)
                if r.status == 'worker':
                    own_pure += _pure({k0: v for k0, v in wres['taxes'].items() if k0 in EMP})   # СН работодателя уже в PURE, прочее нет
                    own_pure = _pure(wres['taxes'])
                k, v = min(fs.items(), key=lambda kv: kv[1][0])
                kp, vp = min(fs.items(), key=lambda kv: kv[1][1])
                gain_forms += max(own - v[0], 0.0)
                gain_forms_pure += max(own_pure - vp[1], 0.0)
                if own - v[0] > 0:
                    best_forms.append(f'{r.status}->{k}')
                if own_pure - vp[1] > 0:
                    best_forms_pure.append(f'{r.status}->{kp}')
            if r.property_gain > 0 and run1.property_gain_taxable(r.property_held_years):
                t0 = ipn_scale(r.property_gain)
                # ждать до конца срока: налог 0 (допущение: цена не меняется). Е4-23: снимается тот налог, который лицо платит в расчёте нагрузки
                # (у работника через совокупный годовой доход, Е3-31: nk.run.person_burden), а не шкала с одного прироста
                gain_prop_wait += pb.get('tax:ИПН имущ. доход', t0)
                if n_ad > 1:
                    gain_prop_split += t0 - n_ad * ipn_scale(r.property_gain / n_ad)
            if r.dividends_year > 0 and n_ad > 1:
                gain_div_split += ipn_dividends(r.dividends_year) - n_ad * ipn_dividends(r.dividends_year / n_ad)
        gain_prop_split = gain_prop_split if gain_prop_split > 1.0 else 0.0       # Г3-9: допуск 1 тг (разности float порядка 1e-10 не выигрыш)
        gain_div_split = gain_div_split if gain_div_split > 1.0 else 0.0
        gain_total = gain_forms + gain_prop_wait + max(gain_div_split, 0.0)
        rows.append({'hh_id': hid, 'archetype': getattr(g.iloc[0], 'archetype', ''), 'n_adults': n_ad, 'children': int(g.iloc[0].children),
                     'gross_year': incomes, 'baseline_tax': base_tax, 'gain_forms': gain_forms, 'best_forms': ';'.join(best_forms), 'gain_forms_pure_tax': gain_forms_pure, 'best_forms_pure_tax': ';'.join(best_forms_pure),
                     'gain_property_wait': gain_prop_wait, 'gain_property_split': gain_prop_split, 'gain_dividends_split': gain_div_split,
                     'gain_total': gain_total, 'gain_pct_of_baseline': gain_total / base_tax if base_tax else 0.0})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    h0 = pd.read_csv(ROOT / 'data/population/households.csv')
    h1 = pd.read_csv(ROOT / 'data/population/awkward_households.csv')
    h = pd.concat([h0, h1], ignore_index=True)
    r = household_search(h)
    r.to_csv(ROOT / 'data/results/v3_poisk_hh.csv', index=False)
    print(r.describe().round(2).T)
