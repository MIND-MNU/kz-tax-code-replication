"""Е3-30 (11.6): дополнительные пробы у порогов, которых нет в основной «неудобной» популяции (nk/analysis/awkward.py).
Основная популяция не менялась: её числа цитируются в десятках отчётов (nagruzka, raspredelenie и др.), смена зерна или списка значений пересчитала бы их все.
Пробы считаются прямо по коду норм, как carrier_row после Е3-1, а результат записывается в data/results/v3_awkward_probes.csv и в docs/v3/populyaciya.md.
1) social_tax_floor_wage: зарплата работника такова, что ОБЪЕКТ СН (доход минус ОПВ и ВОСМС, НК ст. 556 п. 3, Р-19 Б) равен 14 МРП x f; в awkward.py брались 14 МРП x f
   как ЗАРПЛАТА, поэтому порог по объекту не пересекался (зарплата 14 МРП = 60 550 тг даёт объект 60 550 x (1 - 0,10 - 0,02) = 53 284 тг после вычета ОПВ и ВОСМС, это ниже нижней границы 14 МРП = 60 550, поэтому СН 6% x 60 550 x 12 = 43 596 в год при f 0,8-1,01 одинаков; исправлено по Г3-19).
2) property_sale_term: НК ст. 842 при регистрации до 01.01.2026 облагается срок менее одного года, двухлетний срок в 2026 году недостижим; пробы 0,5; 0,99; 1,0; 1,01."""
import csv
import pathlib
from nk.analysis.awkward import _solve
from nk.population.targeted import MRP
from nk.ipn.worker import opv as _opv, vosms as _vosms
from nk.social.contrib import social_tax, opvr
from nk.population.targeted import MZP
from nk.run import property_gain_taxable

ROOT = pathlib.Path(__file__).resolve().parents[2]
FACTORS = (0.8, 0.99, 1.0, 1.01, 1.2)
HELD = (0.5, 0.99, 1.0, 1.01, 1.99, 2.0, 2.01)


def sn_floor_probes():
    """Строки: f, зарплата в месяц w (объект после ОПВ и ВОСМС = 14 МРП x f), объект, СН в месяц по Р-19 Б и по Р-19 А."""
    rows = []
    for f in FACTORS:
        target = 14 * MRP * f
        w = _solve(lambda g: g - _opv(g) - _vosms(g), target, hi=1e8)
        rows.append(dict(f=f, wage_month=round(w, 2), object_after_opv_vosms=round(w - _opv(w) - _vosms(w), 2),
                         sn_month_B=round(social_tax(w, min_object='B'), 2), sn_month_A=round(social_tax(w, min_object='A'), 2)))
    return rows


def sale_term_probes():
    return [dict(held_years=h, taxable=bool(property_gain_taxable(h))) for h in HELD]


def opvr_floor_probes():
    """Соцкодекс ст. 251 п. 2: доход для ОПВР не менее МЗП (85 000): работник с доходом ниже МЗП платит ОПВР с МЗП (в популяции таких работников 0 из 2 224)."""
    return [dict(gross_month=g, opvr_month=round(opvr(g), 2)) for g in (MZP - MRP, MZP - 1, MZP, MZP + 1)]


def immigrant_probes():
    """НК ст. 373 п. 2, ст. 411 п. 4, ст. 412 п. 4 (11.6, хвост Е3-30 п. 5): трудовой иммигрант, доход по договору за месяц x МРП.
    Налог: 4 МРП в месяц (пп. 1)) плюс ИПН с превышения над 40 МРП и 14 МРП (пп. 2)); доход для расчёта не меньше 40 МРП.
    Строки: x (МРП в месяц), доход, налог за год (12 месяцев), эффективная ставка к max(доход, 40 МРП).
    Нижняя точка: заработок на уровне МЗП (85 000 тг, x = МЗП / МРП); ниже МЗП заработок не рассматривается (решение владельца 13.12.2026)."""
    from nk.ipn.self_declared import labor_immigrant_tax
    from nk.ipn.income_kinds import labor_immigrant_income
    rows = []
    for x in (MZP / MRP, 30, 40, 54, 54.01, 60, 100, 200):
        inc = MZP if x == MZP / MRP else x * MRP
        tax = labor_immigrant_tax([inc] * 12)
        base = labor_immigrant_income(inc * 12, 12)
        rows.append(dict(mrp_per_month=round(x, 4), income_month=round(inc, 2), tax_year=round(tax, 2), taxable_income_year=round(base, 2), eff_rate=round(tax / base, 6)))
    return rows


def practice_probes():
    """НК ст. 363 пп. 2) (11.6, хвост Е3-30 п. 5): частная практика 9% облагаемого дохода: ставка плоская, но база уменьшена на ОПВ, ВОСМС и вычеты (ст. 411 п. 1, ст. 403), необлагаемого минимума по шкале нет.
    Сравнение с работником того же валового дохода в месяц (удержание ИПН с вычетами ст. 401-403, 12 равных месяцев)."""
    from nk.ipn.other import ipn_private_practice
    from nk.ipn.worker import withhold_year
    rows = []
    for x in (1, 14, 25, 60, 100, 300):
        g = x * MRP
        from nk.ipn.other import private_practice_taxable
        from nk.ipn.worker import opv
        from nk.social.rules import osms_ip
        # Соцкодекс ст. 248 п. 4 пп. 1), ст. 249 п. 1 пп. 2): лицо частной практики платит ОПВ само, как ИП (payer='ip'), не как работник
        social = opv(g, payer='ip') * 12 + osms_ip() * 12      # А3-41 п. 6: ОПВ 10% (не более 50 МЗП) и ВОСМС лица частной практики 5% от 1,4 МЗП (закон об ОСМС ст. 28 п. 3, п. 5 ч. 2): 71 400 в год
        practice = ipn_private_practice(private_practice_taxable(g * 12, social))
        worker = sum(m.ipn_withheld for m in withhold_year([g] * 12))
        rows.append(dict(mrp_per_month=x, gross_month=round(g, 2), practice_ipn_year=round(practice, 2), worker_ipn_year=round(worker, 2),
                         practice_minus_worker=round(practice - worker, 2)))
    return rows


def ep_probes():
    """НК ст. 821-823, Р-11 (11.6, хвост Е3-30 п. 5): единый платёж по доходу работника в МЗП в месяц, варианты потолков A, B, C (доход x 12 за год не считается:
    ставка и составляющие месячные). Строки: gross (МЗП), итог платежа, эффективная ставка, по вариантам."""
    from nk.regimes.core import unified_payment
    rows = []
    for k in (1, 7, 20, 40, 50, 100):
        g = k * MZP
        r = {v: unified_payment(g, variant=v) for v in 'ABC'}
        rows.append(dict(mzp_multiple=k, gross_month=g, total_A=round(r['A']['total'], 2), total_B=round(r['B']['total'], 2), total_C=round(r['C']['total'], 2),
                         rate_A=round(r['A']['rate'], 6), rate_B=round(r['B']['rate'], 6), rate_C=round(r['C']['rate'], 6)))
    return rows


def write():
    out = ROOT / 'data/results/v3_awkward_probes.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = [dict(probe='sn_floor', **r) for r in sn_floor_probes()] + [dict(probe='sale_term', **r) for r in sale_term_probes()] + [dict(probe='opvr_floor', **r) for r in opvr_floor_probes()]
    rows += [dict(probe='immigrant', **r) for r in immigrant_probes()] + [dict(probe='practice', **r) for r in practice_probes()] + [dict(probe='ep', **r) for r in ep_probes()]
    keys = ['probe', 'f', 'wage_month', 'object_after_opv_vosms', 'sn_month_B', 'sn_month_A', 'held_years', 'taxable', 'gross_month', 'opvr_month', 'mrp_per_month', 'income_month', 'tax_year', 'taxable_income_year', 'eff_rate', 'practice_ipn_year', 'worker_ipn_year', 'practice_minus_worker', 'mzp_multiple', 'total_A', 'total_B', 'total_C', 'rate_A', 'rate_B', 'rate_C']
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    for r in write():
        print(r)
