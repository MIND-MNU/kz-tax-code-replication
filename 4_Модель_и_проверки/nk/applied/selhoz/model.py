"""12.4: сельхозпроизводитель. КФХ на спецрежиме (гл. 79), КФХ на общем порядке, ТОО на общем порядке (КПН 3%), сельхозкооператив (КПН 3% со своей продукции, ст. 357 п. 2 пп. 1); 6% по пп. 2) только иная деятельность),
ТОО на упрощённой декларации. Налоги считает ядро nk/, здесь сборка по схемам. Допущения: docs/v4/selhoz/dopushcheniya.csv.
Вход Farm: годовая выручка R без НДС (реализация по ставке 16%, НК ст. 503 п. 1), закупки у плательщиков НДС с НДС (vat_costs_gross),
прочие затраты без НДС (other_costs), n_workers работников с месячной зарплатой wage_month, площадь и бонитет для земельного налога.
Выход: налоги по видам, невозмещаемый входной НДС (скрытый налог), чистый остаток, нагрузка к выручке и на единицу продукции."""
from dataclasses import dataclass
from nk.ipn.params import Params
from nk.ipn.other import ipn_dividends, FARM_REDUCTION
from nk.nds.core import RATE_STD, must_register
from nk.nds.credit_methods import additional_credit, additional_credit_eligible
from nk.regimes.core import simplified_eligible, simplified_year, farm_regime_tax
from nk.regimes.rules import farm_land_ok
from nk.social.contrib import ip_self_contrib
from nk.social.sn import sn_ip
from nk.land.tax import Parcel, annual_tax
from nk import total

P = Params()
FORMS = ('kfh_spec', 'kfh_oyr', 'too_oyr', 'coop', 'too_simpl')


@dataclass
class Farm:
    R: float
    vat_costs_gross: float = 0.0
    other_costs: float = 0.0
    n_workers: int = 0
    wage_month: float = 0.0
    area_ha: float = 0.0
    bonitet: float = 30.0
    zone_kfh: int = 2                # территориальная зона ст. 728 п. 2 (1-4)
    voluntary_vat: bool = False      # встать на учёт по НДС ниже порога (ст. 99 п. 1 пп. 1))
    agri_vat_credit: bool = True     # дополнительный зачёт ст. 490 (при постановке на учёт)
    price_basis: str = 'ex_vat'      # Г4-6: 'ex_vat' (а) покупатель плательщик НДС, цена R без НДС у всех форм; 'incl_vat' (б) покупатель конечный, неплательщик получает R x 1,16
    coop_own_production: bool = True  # Г4-7: кооператив производит своё зерно, скот, молоко: КПН 3% (ст. 357 п. 2 пп. 1)); False: иная деятельность кооператива, 6% (пп. 2))


def _payroll(f: Farm, form: str) -> dict:
    """Налоги на зарплату за год. СН: КФХ-режим и упрощёнка не платят (НК ст. 731 п. 1 пп. 4), ст. 722 п. 4 пп. 1)); ТОО и кооператив 1,8% (ст. 557 п. 2);
    КФХ на общем порядке: СН по ст. 557 п. 4 (0,3 МРП за работника), считается отдельно."""
    if not f.n_workers or not f.wage_month:
        return {'gross': 0.0, 'employee': 0.0, 'employer': 0.0, 'sn': 0.0}
    w = total.worker(f.wage_month)['taxes']
    n = f.n_workers
    employee = (w['ИПН'] + w['ОПВ'] + w['ВОСМС']) * n
    employer = (w['ОПВР'] + w['СО'] + w['ООСМС']) * n
    sn = 0.0
    if form in ('too_oyr', 'coop'):
        sn = w['СН'] * n * 0.018 / 0.06      # та же база, ставка 1,8% вместо 6% (НК ст. 557 п. 2)
    return {'gross': f.wage_month * 12 * n, 'employee': employee, 'employer': employer, 'sn': sn}


def _vat(f: Farm, registered: bool, person: str) -> tuple[float, float]:
    """(НДС в нагрузке, невозмещаемый входной НДС). Не зарегистрирован: входной НДС затрата.
    Зарегистрирован, исчисленный 16% с реализации минус зачёт с закупок минус дополнительный зачёт 80% разницы (НК ст. 490 п. 4):
    а) 'ex_vat': покупатель плательщик, 16% он платит сверху и зачитывает, поэтому нагрузка плательщика от НДС = минус дополнительный зачёт (как compare.farm_oyr);
    б) 'incl_vat': покупатель конечный, цена с НДС одна, 16% входит в цену. Нагрузка плательщика: НДС к уплате (исчисленный минус зачёт минус дополнительный зачёт)
    плюс входной НДС с закупок, который он уплатил поставщикам (у плательщика он возмещается зачётом, у неплательщика остаётся затратой): в сумме исчисленный минус дополнительный зачёт (Г4-9)."""
    inp = f.vat_costs_gross * RATE_STD / (1 + RATE_STD)
    if not registered:
        return 0.0, inp
    out = f.R * RATE_STD
    add = additional_credit(out, inp) if f.agri_vat_credit and additional_credit_eligible(person) else 0.0
    if f.price_basis == 'ex_vat':
        return -add, 0.0
    return out - add, 0.0      # (out - inp - add) к уплате + inp входной НДС, уплаченный поставщикам: денежный остаток сходится (Г4-9)


def burden(form: str, f: Farm) -> dict:
    land = f.area_ha > 0 and form != 'kfh_spec'      # НК ст. 731 п. 1 пп. 1): КФХ-режим не платит земельный налог по используемым участкам
    land_tax = annual_tax(Parcel('agri', f.area_ha, f.bonitet)) if land else 0.0
    pay = _payroll(f, form)
    registered = False
    t = {}
    if f.price_basis not in ('ex_vat', 'incl_vat'):
        raise ValueError(f.price_basis)
    R = f.R                                                   # налоговая выручка (база налогов); в варианте б у неплательщика НДС R x 1,16
    if form == 'kfh_spec':
        ok = farm_land_ok({f.zone_kfh: f.area_ha}) if f.area_ha else True
        if not ok:
            raise ValueError('площадь выше предела ст. 728 п. 2: режим недоступен')
        R = f.R * (1 + RATE_STD) if f.price_basis == 'incl_vat' else f.R
        c = ip_self_contrib(R / 12, P, 'full')
        t['ИПН 0,5%'] = farm_regime_tax(R)
        t['соцплатежи главы'] = (c['opv'] + c['so'] + c['osms']) * 12
        vat, hidden = _vat(f, False, 'agri_producer')      # НК ст. 731 п. 1 пп. 6): НДС не платят и не зачитывают
    else:
        turnover = f.R * (1 + RATE_STD) if f.price_basis == 'incl_vat' else f.R     # Г4-9 п. 2: оборот неплательщика по НК ст. 99 п. 4 пп. 1), ст. 449 п. 1 пп. 1), 2) это вся сумма реализации
        registered = must_register(turnover, P) or f.voluntary_vat
        vat, hidden = _vat(f, registered, 'agri_cooperative' if form == 'coop' else 'agri_producer')
        costs = f.other_costs + (f.vat_costs_gross / (1 + RATE_STD) if registered else f.vat_costs_gross)
        if f.price_basis == 'incl_vat' and not registered:
            R = f.R * (1 + RATE_STD)
        if form == 'kfh_oyr':
            profit = R - costs - pay['gross'] - pay['employer'] - land_tax
            sn = (sn_ip(f.n_workers, True, True, p=P)) * 12     # НК ст. 557 п. 4
            profit -= sn
            r = total.ip_general(max(profit, 0.0), year_income=R)['taxes']
            t['ИПН (с уменьшением на 70%)'] = r['ИПН'] * (1 - FARM_REDUCTION)
            t['соцплатежи главы'] = r['ОПВ за себя'] + r['СО за себя'] + r['ВОСМС за себя']
            t['СН КФХ'] = sn
        elif form == 'too_simpl':
            if f.price_basis == 'incl_vat':
                R = f.R * (1 + RATE_STD)
            if not simplified_eligible(R, P):
                raise ValueError('доход выше 600 000 МРП (НК ст. 723 п. 1 пп. 1))')
            wages = [pay['gross'] / 12] * 12
            tax = simplified_year([R / 12] * 12, wages, P)['tax']
            vat = 0.0
            registered = False      # Г4-8: упрощённая декларация, не плательщик НДС (НК ст. 722 п. 4 пп. 2)); учёт определяется после выбора формы
            hidden = f.vat_costs_gross * RATE_STD / (1 + RATE_STD)
            costs = f.other_costs + f.vat_costs_gross
            profit = R - costs - pay['gross'] - pay['employer'] - land_tax - tax
            t['налог упрощёнки 4%'] = tax
            t['дивиденды ИПН 5%'] = ipn_dividends(max(profit, 0.0))
        else:                       # too_oyr, coop
            act = 'agri_coop' if form == 'coop' and not f.coop_own_production else 'agri'     # Г4-7: пп. 2) «кроме соответствующих подпункту 1)»
            if f.price_basis == 'incl_vat' and not registered:
                R = f.R * (1 + RATE_STD)
            profit_before = R - costs - pay['gross'] - pay['employer'] - pay['sn'] - land_tax
            r = total.too_general(R, R - max(profit_before, 0.0), activity=act)['taxes']
            t['КПН'] = r.get('КПН', 0.0)
            t['дивиденды ИПН 5%'] = r.get('ИПН с дивидендов', 0.0)
    t['НДС к уплате'] = vat
    t['земельный налог'] = land_tax
    t['СН за работников'] = pay['sn']
    t['налоги на зарплату (работник и работодатель)'] = pay['employee'] + pay['employer']
    t['невозмещаемый входной НДС'] = hidden
    all_ = sum(t.values())
    base = f.R * (1 + RATE_STD) if f.price_basis == 'incl_vat' else f.R      # цена, которую платит покупатель
    return {'form': form, 'taxes': t, 'vat_registered': registered, 'total': all_, 'share': all_ / base if base else 0.0,
            'payroll_part': pay['employee'] + pay['employer'] + pay['sn']}
