"""Пункт 11.28 PLAN3.md: семья. Нейтральность к браку и составу семьи, дети, иждивенцы, лица с инвалидностью, пенсионеры, многодетные.
Нормы: НК ст. 363 пп. 1), ст. 403, 404 п. 1 пп. 1)-3); ст. 597 п. 2 пп. 4), 5) и п. 3, ст. 598 п. 2, 3, ст. 600 п. 10, ст. 602 п. 1.
Допущения: индивидуальное налогообложение (совместной декларации в НК нет); МРП 4325, МЗП 85000 (nk.ipn.params). Деньги: тенге в год.
Варианты развилок: Р2-14 (А: предел вычитается из стоимости), Р2-12 (А: шкала к доле каждого)."""
import pathlib
import pandas as pd
from nk import total
from nk.analysis.nagruzka import _worker_social_delta
from nk.ipn.params import Params
from nk.property.individual import tax_with_exemption, progressive_tax

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = Params()


def exemption_benefit(v: float, cat='large_family_mother', reading='A') -> dict:
    """Выигрыш от освобождения в пределах 1000 МРП (ст. 597 п. 2 пп. 5)): налог без льготы минус налог с льготой, одна квартира стоимости v."""
    t0 = progressive_tax(v)
    t1 = tax_with_exemption([v], cat, reading=reading)
    return {'value': v, 'reading': reading, 'tax_no': t0, 'tax_with': t1, 'benefit': round(t0 - t1, 2), 'benefit_to_tax': round((t0 - t1) / t0, 4) if t0 else 0.0}


def one_vs_two_earners(family_year: float) -> dict:
    """Одна семья с общим начисленным доходом family_year: один работник против двух равных. Все налоги и взносы работника и работодателя (nk.total.worker)."""
    one = total.worker(family_year / 12)
    two = total.worker(family_year / 24)
    ipn_one = one['taxes']['ИПН']
    ipn_two = 2 * two['taxes']['ИПН']
    return {'family_year': family_year, 'tax_one': one['total'], 'tax_two': 2 * two['total'], 'ipn_one': ipn_one, 'ipn_two': ipn_two,
            'diff_total': one['total'] - 2 * two['total'], 'diff_ipn': ipn_one - ipn_two, 'diff_mrp': (one['total'] - 2 * two['total']) / P.mrp}


def disability_deduction_value(wage_month: float, group='other') -> float:
    """Выигрыш ИПН работника от социального вычета ст. 404 п. 1 пп. 2), 3) (882 МРП = 3 814 650) при зарплате wage_month; положительное число."""
    return -_worker_social_delta(wage_month, group)


def run():
    rows = []
    for v in (2e6, 4.325e6, 6e6, 15e6, 40e6, 100e6, 500e6):
        for rd in ('A', 'B', 'C'):      # развилка Р2-14: А шкала к остатку, Б пропорция, В нижняя часть стоимости (Е3-11)
            rows.append({'block': 'exemption_pp5', **exemption_benefit(v, reading=rd)})
    for fy in (3e6, 6e6, 12e6, 24e6, 48e6, 72e6, 150e6, 300e6):
        rows.append({'block': 'one_vs_two', **one_vs_two_earners(fy)})
    for w in (85_000, 150_000, 250_000, 400_000, 600_000, 1_500_000):
        rows.append({'block': 'disability_deduction', 'wage_month': w, 'benefit': disability_deduction_value(w)})
    # совместная и долевая собственность пенсионеров (ст. 597 п. 2 пп. 5), ст. 598 п. 2, 3)
    v = 15e6
    joint = tax_with_exemption([v], 'lonely_pensioner')
    shared = 2 * tax_with_exemption([v / 2], 'lonely_pensioner')
    rows.append({'block': 'joint_vs_shared', 'value': v, 'tax_joint': joint, 'tax_shared': shared, 'diff': joint - shared})
    df = pd.DataFrame(rows)
    out = ROOT / 'data/results/v3_semya.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return df


if __name__ == '__main__':
    pd.set_option('display.width', 250)
    d = run()
    for b, g in d.groupby('block', sort=False):
        print(b); print(g.dropna(axis=1, how='all').drop(columns='block').round(2).to_string(index=False))
