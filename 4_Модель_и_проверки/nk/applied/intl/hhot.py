"""12.T3б: сетка гипотетических домохозяйств в духе EUROMOD HHoT (EMTN 4.1: диапазон заработка одного члена домохозяйства
при фиксированном заработке другого, типы семей по составу). Налоги и взносы берутся из taxing_wages (ядро nk/), не пишутся заново."""
import csv
import os
from . import taxing_wages as tw

OUT = os.path.join(tw.ROOT, 'docs', 'v4', 'intl', 'hhot')

# тип домохозяйства: (код, детей, женат, доля AW второго работника или None)
TYPES = [('одинокий', 0, False, None), ('одинокий родитель, 2 ребёнка', 2, False, None),
         ('пара, один работает, 2 ребёнка', 2, True, None), ('пара, второй 67% AW, 2 ребёнка', 2, True, 0.67),
         ('пара, второй 100% AW, 2 ребёнка', 2, True, 1.00)]


def net_income(fam: tw.Family, aw: float) -> float:
    return tw.wedge(fam, aw)['net']


MRP = 4325.0
PM = 50851.0
POVERTY_LINE = 45095.0
POVERTY_RANGE = (0.7 * PM, 49347.0)
"""Черта бедности (тг на человека в месяц), СК ст. 120 п. 3, 4: значение задаёт орган, в sources его нет. Основное 45 095 (область Жетісу, III кв. 2026),
диапазон: нижняя граница 70% прожиточного минимума 50 851 (35 596) и 49 347 (Восточно-Казахстанская область, III кв. 2026); источник docs/v4/istochniki.csv."""


def asp(net_year: float, members: int, kids: int, line: float = POVERTY_LINE) -> float:
    """Адресная социальная помощь за год (СК ст. 126 п. 1: разница черты и среднедушевого дохода на каждого члена семьи; п. 2: 1,5 МРП на ребёнка
    от года до шести лет, допущение: все дети этого возраста, помощь назначается, у трудоспособных обусловленная помощь выполняется)."""
    percap = net_year / 12.0 / members
    if percap > line:
        return 0.0
    return 12.0 * ((line - percap) * members + 1.5 * MRP * kids)


ASP_BASE = 'A'
"""Развилка Р4.T3-2 (docs/v4/razvilki.md): база изъятия АСП. 'A' (по умолчанию): чистый доход после ИПН, ОПВ, ВОСМС; 'B': начисленный (валовой) доход."""


def asp_base_income(w: dict, base: str | None = None) -> float:
    """Годовой доход семьи, с которого считается среднедушевой доход (СК ст. 1 пп. 57), ст. 127 п. 1 ч. 3): чистый (А) или начисленный (Б)."""
    return w['gross'] if (base or ASP_BASE) == 'B' else w['net']


def _members(fam: tw.Family) -> int:
    return (2 if fam.married else 1) + fam.children


def grid_asp(aw: float, line: float = POVERTY_LINE, lo: int = 10, hi: int = 250, step: int = 10, base: str | None = None) -> list[dict]:
    """Сетка с АСП: чистый доход и предельный клин (налоги и взносы минус АСП к приросту затрат на труд), предельная ставка изъятия АСП."""
    rows = []
    for name, ch, married, sp in TYPES:
        for p in range(lo, hi + 1, step):
            fam = tw.Family('h', 'H', p / 100.0, sp, ch, married)
            a, b = tw.wedge(fam, aw), tw.wedge(fam, aw, 0.01)
            m = _members(fam)
            sa, sb = asp(asp_base_income(a, base), m, ch, line), asp(asp_base_income(b, base), m, ch, line)
            dl = b['labour_cost'] - a['labour_cost']
            rows.append({'тип': name, 'AW основного %': p, 'зарплата основного в месяц': round(p / 100 * aw), 'чистый доход без АСП': round(a['net']),
                         'на человека в месяц': round(a['net'] / 12 / m), 'АСП за год': round(sa), 'чистый доход с АСП': round(a['net'] + sa),
                         'предельный клин без АСП %': round(100 * (b['wedge_total'] - a['wedge_total']) / dl, 3),
                         'предельный клин с АСП %': round(100 * ((b['wedge_total'] - sb) - (a['wedge_total'] - sa)) / dl, 3)})
    return rows


def grid(aw: float, lo: int = 0, hi: int = 250, step: int = 10) -> list[dict]:
    rows = []
    for name, ch, married, sp in TYPES:
        for p in range(lo, hi + 1, step):
            fam = tw.Family('h', 'H', p / 100.0, sp, ch, married)
            if p == 0 and sp is None:
                rows.append({'тип': name, 'AW основного %': 0, 'чистый доход': 0.0, 'средний клин %': 0.0, 'предельный клин %': 0.0})
                continue
            if p == 0:
                continue
            w = tw.wedge(fam, aw)
            rows.append({'тип': name, 'AW основного %': p, 'чистый доход': round(w['net'], 2),
                         'средний клин %': round(100 * w['avg_wedge'], 3), 'предельный клин %': round(100 * tw.marginal(fam, aw), 3)})
    return rows


def participation_second_earner(aw: float, principal: float = 1.0, spouse: float = 0.67) -> dict:
    """Ставка участия второго работника: доля его валовой зарплаты, не доходящая до семьи (налоги и взносы сверх затрат на труд не считаются)."""
    one = tw.wedge(tw.Family('h', 'H', principal, None, 2, True), aw)
    two = tw.wedge(tw.Family('h', 'H', principal, spouse, 2, True), aw)
    gross = two['gross'] - one['gross']
    gain = two['net'] - one['net']
    return {'валовая зарплата второго': gross, 'прирост чистого дохода семьи': gain, 'ставка участия': 1 - gain / gross}


def participation_asp(aw: float, principal: float, spouse: float, line: float = POVERTY_LINE, base: str | None = None) -> dict:
    """Ставка участия второго работника с учётом АСП семьи с двумя детьми (допущение: все дети 1-6 лет)."""
    one, two = tw.Family('h', 'H', principal, None, 2, True), tw.Family('h', 'H', principal, spouse, 2, True)
    a, b = tw.wedge(one, aw), tw.wedge(two, aw)
    na = a['net'] + asp(asp_base_income(a, base), 4, 2, line)
    nb = b['net'] + asp(asp_base_income(b, base), 4, 2, line)
    gross = b['gross'] - a['gross']
    return {'основной, доля AW': principal, 'второй, доля AW': spouse, 'валовая зарплата второго за год': round(gross),
            'прирост без АСП': round(b['net'] - a['net']), 'прирост с АСП': round(nb - na),
            'ставка участия без АСП': round(1 - (b['net'] - a['net']) / gross, 4), 'ставка участия с АСП': round(1 - (nb - na) / gross, 4)}


def write() -> None:
    aw = tw.aw_month_bns_2025()
    os.makedirs(OUT, exist_ok=True)
    rows = grid(aw)
    with open(os.path.join(OUT, 'setka_domohozyaistv.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for nm, ln in (('', POVERTY_LINE), ('_nizhn', POVERTY_RANGE[0]), ('_verhn', POVERTY_RANGE[1])):
        rr = grid_asp(aw, ln)
        with open(os.path.join(OUT, f'setka_s_asp{nm}.csv'), 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0]))
            w.writeheader()
            w.writerows(rr)
    pa = [participation_asp(aw, pr, sp) for pr in (0.2, 0.3, 0.4, 1.0) for sp in (0.25, 0.5, 0.67)]
    with open(os.path.join(OUT, 'stavka_uchastiya_asp.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(pa[0]))
        w.writeheader()
        w.writerows(pa)
    rr = grid_asp(aw, POVERTY_LINE, base='B')
    with open(os.path.join(OUT, 'setka_s_asp_variant_b.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rr[0]))
        w.writeheader()
        w.writerows(rr)
    pb = [participation_asp(aw, pr, sp, base='B') for pr in (0.2, 0.3, 0.4, 1.0) for sp in (0.25, 0.5, 0.67)]
    with open(os.path.join(OUT, 'stavka_uchastiya_asp_variant_b.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(pb[0]))
        w.writeheader()
        w.writerows(pb)
    with open(os.path.join(OUT, 'stavka_uchastiya.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['второй работник, доля AW', 'валовая за год, тг', 'прирост чистого дохода, тг', 'ставка участия'])
        for s in (0.25, 0.5, 0.67, 1.0, 1.5):
            r = participation_second_earner(aw, 1.0, s)
            w.writerow([s, round(r['валовая зарплата второго']), round(r['прирост чистого дохода семьи']), round(r['ставка участия'], 4)])


if __name__ == '__main__':
    write()
