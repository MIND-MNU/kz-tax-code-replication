"""12.T3: налоговый клин по методике ОЭСР Taxing Wages для Казахстана на ядре nk (nk.total.worker).
Определения и состав типов семей: docs/v4/metodika.md, раздел 12.T3. Все суммы за год, тенге."""
import csv
import os
from dataclasses import dataclass

from nk import total

ROOT = os.path.join(os.path.dirname(__file__), '..', '..', '..')
AW_FILE = os.path.join(ROOT, 'data', 'calibration', 'wages_by_okved_2025.csv')
OECD_FILE = os.path.join(ROOT, 'docs', 'v4', 'intl', 'taxing_wages', 'oecd_tw_2025.csv')


def aw_month_bns_2025() -> float:
    """Среднемесячная номинальная зарплата по РК за 2025 год, БНС, строка «Всего»."""
    with open(AW_FILE, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['вид_деятельности'] == 'Всего':
                return float(r['среднемесячная_номинальная_зп_тг'])
    raise ValueError('нет строки «Всего»')


@dataclass(frozen=True)
class Family:
    code: str            # код типа ОЭСР: HOUSEHOLD_TYPE, INCOME_PRINCIPAL, INCOME_SPOUSE
    hh: str
    principal: float     # доля AW основного работника
    spouse: float | None  # доля AW супруга; None: супруг не работает или одинокий
    children: int
    married: bool


FAMILIES = [
    Family('S_C0_67', 'S_C0', 0.67, None, 0, False),
    Family('S_C0_100', 'S_C0', 1.00, None, 0, False),
    Family('S_C0_167', 'S_C0', 1.67, None, 0, False),
    Family('S_C2_67', 'S_C2', 0.67, None, 2, False),
    Family('C_C2_100_0', 'C_C2', 1.00, None, 2, True),
    Family('C_C2_100_67', 'C_C2', 1.00, 0.67, 2, True),
    Family('C_C2_100_100', 'C_C2', 1.00, 1.00, 2, True),
    Family('C_C0_100_67', 'C_C0', 1.00, 0.67, 0, True),
]
OECD_KEY = {'S_C0_67': ('S_C0', 'AW67', '_Z'), 'S_C0_100': ('S_C0', 'AW100', '_Z'), 'S_C0_167': ('S_C0', 'AW167', '_Z'),
            'S_C2_67': ('S_C2', 'AW67', '_Z'), 'C_C2_100_0': ('C_C2', 'AW100', 'NOEARN_UNEMP'),
            'C_C2_100_67': ('C_C2', 'AW100', 'AW67'), 'C_C2_100_100': ('C_C2', 'AW100', 'AW100'),
            'C_C0_100_67': ('C_C0', 'AW100', 'AW67')}

CHILD_CASH_PER_CHILD = 0.0
"""Денежные семейные пособия на ребёнка у семьи со средним доходом: 0. Основание: Соцкодекс ст. 90 п. 2 (пособие многодетной семье: четыре и более
несовершеннолетних детей), ст. 81 п. 2 (пособие по уходу: лицо, осуществляющее уход, не участник системы социального страхования), ст. 126 п. 1 (адресная
помощь: разница между среднедушевым доходом и чертой бедности; допущение: у семей типов 4-8 доход выше черты, значения черты нет в sources)."""

COMPONENTS = ('ИПН', 'ОПВ', 'ВОСМС', 'ОПВР', 'СО', 'ООСМС', 'СН')
EMPLOYEE = ('ИПН', 'ОПВ', 'ВОСМС')


def person(gross_year: float) -> dict:
    """Один работник: годовая зарплата gross_year, 12 равных месячных выплат (НК ст. 363, 403, 441; Соцкодекс ст. 244-251)."""
    w = total.worker(gross_year / 12.0)
    t = dict(w['taxes'])
    return {'gross': gross_year, 'taxes': t, 'net': w['net_to_person']}


def wedge(fam: Family, aw_month: float, bump: float = 0.0) -> dict:
    """Клин семьи. bump: относительная прибавка к зарплате основного работника (для предельного клина)."""
    g1 = fam.principal * aw_month * 12.0 * (1.0 + bump)
    earners = [person(g1)]
    if fam.spouse is not None:
        earners.append(person(fam.spouse * aw_month * 12.0))
    gross = sum(e['gross'] for e in earners)
    sums = {k: sum(e['taxes'].get(k, 0.0) for e in earners) for k in COMPONENTS}
    employee_ssc = sums['ОПВ'] + sums['ВОСМС']
    employer_ssc = sums['ОПВР'] + sums['СО'] + sums['ООСМС']
    payroll = sums['СН']
    cash = CHILD_CASH_PER_CHILD * fam.children
    labour = gross + employer_ssc + payroll
    net = gross - sums['ИПН'] - employee_ssc + cash
    taxes_total = sums['ИПН'] + employee_ssc + employer_ssc + payroll - cash
    return {'gross': gross, 'labour_cost': labour, 'net': net, 'cash': cash, 'ипн': sums['ИПН'], 'employee_ssc': employee_ssc,
            'employer_ssc': employer_ssc, 'payroll_tax': payroll, 'wedge_total': taxes_total, 'avg_wedge': taxes_total / labour,
            'net_rate': (gross - net) / gross, 'employer_ssc_rate': (employer_ssc + payroll) / gross, 'by_tax': sums,
            'avg_wedge_no_pension': (taxes_total - sums['ОПВ'] - sums['ОПВР']) / (labour - sums['ОПВР'])}


def marginal(fam: Family, aw_month: float, step: float = 0.01) -> float:
    """Предельный клин для основного работника: прирост (налоги и взносы - пособия) к приросту затрат на труд при росте его зарплаты на step (по умолчанию 1%)."""
    a, b = wedge(fam, aw_month), wedge(fam, aw_month, step)
    return (b['wedge_total'] - a['wedge_total']) / (b['labour_cost'] - a['labour_cost'])


def marginal_no_pension(fam: Family, aw_month: float, step: float = 0.01) -> float:
    """Предельный клин без ОПВ и ОПВР (определение ОЭСР: обязательные взносы в накопительные фонды вне сектора госуправления не клин, они NTCP)."""
    a, b = wedge(fam, aw_month), wedge(fam, aw_month, step)
    da = (b['wedge_total'] - b['by_tax']['ОПВ'] - b['by_tax']['ОПВР']) - (a['wedge_total'] - a['by_tax']['ОПВ'] - a['by_tax']['ОПВР'])
    dl = (b['labour_cost'] - b['by_tax']['ОПВР']) - (a['labour_cost'] - a['by_tax']['ОПВР'])
    return da / dl


# ---- данные ОЭСР ----
def load_oecd() -> dict:
    d = {}
    with open(OECD_FILE, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            d[(r['REF_AREA'], r['MEASURE'], r['UNIT_MEASURE'], r['HOUSEHOLD_TYPE'], r['INCOME_PRINCIPAL'], r['INCOME_SPOUSE'])] = float(r['OBS_VALUE'])
    return d


def oecd_value(d, country, measure, unit, fam_code):
    hh, ip, isp = OECD_KEY[fam_code]
    return d.get((country, measure, unit, hh, ip, isp))


def oecd_identity_wedge(d, country, fam_code):
    """Тождество: клин = 1 - NIAT / (GEBT x (1 + взносы работодателя / 100)), в процентах; по опубликованным компонентам."""
    gebt = oecd_value(d, country, 'GEBT', 'XDC', fam_code)
    niat = oecd_value(d, country, 'NIAT', 'XDC', fam_code)
    er = oecd_value(d, country, 'AV_R_EMPER_SSC', 'PT_WG_EARN_G', fam_code)
    return 100.0 * (1.0 - niat / (gebt * (1.0 + er / 100.0)))


COUNTRIES_OECD = ['AUS', 'AUT', 'BEL', 'CAN', 'CHE', 'CHL', 'COL', 'CRI', 'CZE', 'DEU', 'DNK', 'ESP', 'EST', 'FIN', 'FRA', 'GBR', 'GRC', 'HUN', 'IRL', 'ISL', 'ISR', 'ITA',
                  'JPN', 'KOR', 'LTU', 'LUX', 'LVA', 'MEX', 'NLD', 'NOR', 'NZL', 'POL', 'PRT', 'SVK', 'SVN', 'SWE', 'TUR', 'USA']
