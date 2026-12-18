"""Пункт 11.7 PLAN3.md: полная нагрузка каждого из 5000 субъектов (обе волны), таблица data/results/v3_nagruzka.csv.
Единица: домохозяйство (суммы по взрослым членам) или хозяйствующий субъект; тенге в год, 2026.
Не входит в нагрузку субъектов (Е3-17, оценка порядка в reports/v3/raspredelenie.md): земельный налог субъектов (land_area_ha) и КФХ (farm_land_ha), акциз производителей (excise_good), налог на игорный бизнес (gambling_activity): в популяции нет категорий участков, объёмов в натуре, числа объектов.
Доходы домохозяйств вне налога (В3-20 п. 3): reports/v3/dohody_vne_nagruzki.md, шесть видов дохода, потолок ИПН 17 679 291 тг в год; для in_kind_year граница оценена только по ИПН, без ОПВ, ВОСМС и СН. Признаки КПН вне нагрузки (ставки по виду деятельности, перенос убытка, disability_employer): reports/v3/kpn_priznaki.md.
Допущение В3-20 п. 1: стипендии scholarship_year (183 члена, 127 202 544 тг в год) считаются государственными (НК ст. 434 пп. 1), ст. 432 пп. 9)) и налогом не облагаются; в экономический доход входят; верхняя граница недобора 10% x 127 202 544 = 12 720 254 тг (НК ст. 380, ст. 425 п. 1 пп. 9), ст. 439 п. 5) облагают стипендию налогового агента).
Состав: первая волна (nk.run.person_burden/subject_burden), вторая (nk.run2.hh_wave2/subj_wave2), плюс то, что этап 11 добавляет:
 - совмещение ИП и найма (side_*): налоги работника по total.worker к доходу по найму отдельно (допущение: вычеты не пересекаются);
 - нерезидент: ИПН у источника по ст. 692 п. 3 вместо ИПН работника. Взносы ОПВ, ВОСМС и взносы работодателя считаются как у резидента: это ДОПУЩЕНИЕ, не развилка
   (Соцкодекс возлагает ОПВ на граждан РК, кандасов и иностранцев с видом на жительство, а налоговое нерезидентство не равно гражданству; признак гражданства в популяции не задан);
 - инвалидность: социальный вычет НК ст. 404 п. 1: группа inv12 пп. 1) (5000 МРП), группы other и inv3 пп. 2), 3) (882 МРП; пп. 2) прямо называет лиц с инвалидностью третьей группы);
 - у субъектов: налоги работодателя на оплату труда (ОПВР, СО, ООСМС, СН) по среднему работнику; СН не платят применяющие упрощённую декларацию, режим для самозанятых и режим для КФХ
   (НК ст. 555 п. 2 пп. 1)); у ИП на общем порядке СН за себя в total.ip_general; с W1-B их считает nk.run.employer_payments внутри subject_burden (первая волна), здесь второй раз не считаются;
   НДС к уплате у плательщиков (ст. 99, 502, 503: покупки у плательщиков с НДС, остальное закупки без НДС: упрощение vat_pop.py); ИПН с дивидендов учредителю.
 - НДС и акцизы через потребление: ЯВНОЕ ДОПУЩЕНИЕ о переложении: НДС (16%, ст. 502) полностью ложится на потребителя; потребление = CONSUMPTION_SHARE чистого дохода,
   облагаемая доля потребления TAXABLE_CONSUMPTION_SHARE. Оба числа допущены (не из норм), калибровка приблизительная. Акцизы в потребление НЕ включены: объёмов потребления нет
   в sources (NEED_SOURCES.md), числа не придумываются; колонка excise_included = False.
Колонки итога: total_direct (без НДС потребления), vat_consumption (допущение), total_with_vat (прямые + НДС потребления). НДС к уплате субъекта и НДС потребления
домохозяйств описывают один и тот же налог с разных сторон: складывать эти два столбца между видами нельзя (двойной счёт)."""
import pathlib
import numpy as np
import pandas as pd
from nk import run as run1, run2, total
from nk.eaeu.vat import RATE_STD
from nk.ipn.other import ipn_dividends
from nk.ipn.params import Params
from nk.ipn.worker import withhold_year
from nk.vat_pop import subject_vat
from nk.nonres.individuals import source_tax_individual
from nk.population.generator import households, subjects

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = Params()
CONSUMPTION_SHARE = 0.85         # допущение: доля чистого дохода, идущая на потребление
TAXABLE_CONSUMPTION_SHARE = 0.80  # допущение: доля потребления, облагаемая НДС по основной ставке
EMPLOYER_KEYS = ('ОПВР', 'СО', 'ООСМС', 'СН')
NO_SN_TYPES = ('ip_simplified', 'too_simplified', 'farm', 'self_employed')


def _worker_social_delta(inc_month, group):
    base = sum(r.ipn_withheld for r in withhold_year([inc_month] * 12, P))
    cut = sum(r.ipn_withheld for r in withhold_year([inc_month] * 12, P, social_group=group))
    return cut - base


def member_burden(r, resident=True) -> dict:
    if r.status == 'self_employed' and r.income_month > 300 * 4325:   # НК ст. 718 п. 2 пп. 3): выше 300 МРП в месяц режим недоступен; как у субъектов, переход на упрощёнку ИП (без молчаливого обрезания дохода)
        r = r._replace(status='ip_simplified')
    b = run1.person_burden(r)
    taxes = {k[4:]: v for k, v in b.items() if k.startswith('tax:')}
    # Е4-23: вычет НК ст. 404 п. 1 и освобождение от ОСМС (Закон об ОСМС ст. 26 п. 1 пп. 12), ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1); В3-17 п. 9) у работника с инвалидностью
    # теперь считает run.person_burden (признак disability_group передаётся в total.worker, группа 'other' по Р3.2-9). Прежняя поправка поверх person_burden здесь снята:
    # вместе с правкой run.py она дала бы льготу дважды
    if r.status == 'worker' and not resident:
        taxes['ИПН'] = source_tax_individual(r.income_month * 12, 'art692_p3')
    side = getattr(r, 'side_income_month', 0.0)
    if getattr(r, 'side_status', '') == 'worker' and side > 0:
        for k, v in total.worker(side)['taxes'].items():
            taxes[k + ' (найм)'] = taxes.get(k + ' (найм)', 0.0) + v
        b['gross_year'] += side * 12
    econ = b['gross_year'] + float(r.pension_year) + float(r.scholarship_year)
    employer = 0.0     # налоги и взносы, которые платит наниматель сверх начисленной зарплаты (не удерживаются с работника, в econ_income не входят)
    for k, v in taxes.items():
        if r.status == 'worker' and k in EMPLOYER_KEYS:
            employer += v
        if k.endswith(' (найм)') and k[:-7] in EMPLOYER_KEYS:
            employer += v
    return {'econ': econ, 'taxes': taxes, 'employer': employer}


def household_row(hh_id, g: pd.DataFrame) -> dict:
    resident = bool(g.resident.iloc[0]) if 'resident' in g else True
    taxes, econ, employer = {}, 0.0, 0.0
    for r in g.itertuples():
        m = member_burden(r, resident)
        econ += m['econ']
        employer += m['employer']
        for k, v in m['taxes'].items():
            taxes[k] = taxes.get(k, 0.0) + v
    first = next(g.itertuples())
    w2 = run2.hh_wave2(first, hh_id in run2.lonely_pensioner_hh_ids(g))   # В3-7: льготы ст. 563 п. 3 пп. 6), ст. 597 п. 2 пп. 2), 5)
    w1 = sum(taxes.values())
    direct = w1 + sum(w2.values())
    net = max(econ - (direct - employer), 0.0)    # располагаемый доход: минус налоги и взносы самого домохозяйства, без налогов нанимателя (Е3-6)
    vat_c = net * CONSUMPTION_SHARE * TAXABLE_CONSUMPTION_SHARE * RATE_STD / (1 + RATE_STD)
    out = {'kind': 'hh', 'id': hh_id, 'unit_type': 'household', 'econ_income': econ, 'w1_total': w1, 'w2_total': sum(w2.values()),
           'employer_side': employer, 'labour_cost': econ + employer, 'total_direct': direct, 'vat_consumption': vat_c, 'total_with_vat': direct + vat_c, 'excise_included': False,
           'children': int(first.children), 'members': len(g), 'resident': resident, 'statuses': '+'.join(sorted(set(g.status)))}
    out.update({f'tax:{k}': v for k, v in taxes.items()})
    out.update({f'w2:{k}': v for k, v in w2.items()})
    return out


SIMPL_LIMIT = 600000 * 4325       # НК ст. 723 п. 1 пп. 1): предельный доход на упрощённой декларации, 600 000 МРП на 1 января 2026
SWITCH = {'ip_simplified': 'ip_general', 'too_simplified': 'too_general_small'}   # превысили предел: общеустановленный порядок
NO_VAT = ('self_employed', 'ip_simplified', 'too_simplified', 'farm')


def normalise_subject(r):
    """Режим по закону: оборот выше предела ст. 723 п. 1 пп. 1) не даёт права на упрощёнку (переход на ОУР), регистрация по НДС при обороте выше 10 000 МРП
    (ст. 99 п. 4 пп. 2)) у плательщиков общего порядка. Строки добавки у порога (11.6) заданы с исходным типом, режим выставляется здесь."""
    t = SWITCH.get(r.type, r.type) if r.turnover > SIMPL_LIMIT else r.type
    if t == 'self_employed' and r.turnover / 12 > 300 * 4325:   # ст. 718 п. 2 пп. 3): выше 300 МРП в месяц режим самозанятого недоступен, допущение: переход на упрощёнку ИП
        t = 'ip_simplified'
    vat = bool(r.vat_registered) or (r.turnover > 10000 * 4325 and t not in NO_VAT)
    if t in NO_VAT:
        vat = False
    return r._replace(type=t, vat_registered=vat)


def subject_row(r, ip_base: str = 'full', vat_export: str | None = None, vat_excess: str | None = None) -> dict:
    """ip_base: вариант развилки Р-7 (docs/razvilki.md) для взносов ИП за себя: 'full' (вариант Б: ОПВ и СО с всего дохода в пределах потолков) или
    'min' (вариант А: ИП заявляет 1 МЗП).
    vat_export, vat_excess (W1-A, допущения nk/vat_pop.py: VAT_EXPORT='confirmed', VAT_EXCESS='carry'): экспорт export_turnover по нулевой ставке (НК ст. 467 п. 1,
    ст. 503 п. 4 ч. 1) или не подтверждён (ст. 503 п. 4 ч. 2: 16 % на весь оборот); превышение зачёта переносится (ст. 510 п. 1) или возвращается (ст. 125 п. 2 пп. 1),
    ст. 126 п. 1), возврат уменьшает нагрузку (ключ tax:НДС возврат превышения со знаком минус). Ключи второго варианта (в w1_total и итоги не входят):
    vat_payable_unconfirmed (НДС к уплате, max(.., 0), при неподтверждённом экспорте) и vat_refund_excess (сумма возврата превышения при 'refund')."""
    r0 = r
    r = normalise_subject(r)
    t = r.type
    out = {'kind': 'subj', 'id': r.subject_id, 'unit_type': t, 'regime_forced': r.type != r0.type, 'econ_income': r.turnover, 'excise_included': False, 'resident': bool(getattr(r, 'resident', True))}
    try:
        b = run1.subject_burden(r)
    except ValueError:
        out.update({'ineligible': True, 'w1_total': np.nan, 'w2_total': np.nan, 'total_direct': np.nan, 'vat_consumption': 0.0, 'total_with_vat': np.nan})
        return out
    taxes = {k[4:]: v for k, v in b.items() if k.startswith('tax:')}
    if ip_base != 'full' and t in ('ip_simplified', 'ip_general', 'farm'):
        if t == 'farm':
            alt = run1.subject_burden(r, ip_base=ip_base)       # Е3-22: глава КФХ платит ОПВ, СО, ВОСМС за себя, база по Р-7
            alt = {'taxes': {k[4:]: v for k, v in alt.items() if k.startswith('tax:')}}
        elif t == 'ip_simplified':
            alt = total.ip_simplified([r.turnover / 12] * 12, [r.wage_bill / 12] * 12, ip_base=ip_base)
        else:
            alt = {'taxes': run1._income_tax_variants(r, ip_base=ip_base)[run1.PROFIT_BASIS]}     # W1-B: убыток прошлых лет, PROFIT_BASIS, как в subject_burden
        taxes = dict(alt['taxes'])
        # W1-B: платежи работодателя с фонда оплаты труда (ОПВР, СО, ООСМС, у ТОО общего режима СН) считает run.employer_payments внутри subject_burden;
        # раньше здесь был свой расчёт через total.worker по среднему работнику (те же числа), теперь платежи берутся из subject_burden и второй раз не считаются
        taxes.update({k[4:]: x for k, x in b.items() if k.startswith('tax:') and k.endswith(run1.EMPLOYER_SUFFIX)})
    div = float(getattr(r, 'dividends_to_founder', 0.0) or 0.0)
    if div > 0:
        # Е4-23: выплата учредителю задана признаком популяции (архетип too_dividends_founder: 40 % прибыли до налога, половина чистой прибыли). Тогда ИПН по
        # НК ст. 363 пп. 3) («доход в виде дивидендов, облагаемый за календарный год») берётся только с заданной выплаты, а допущение total.too_general
        # «вся чистая прибыль выплачена дивидендами» ('ИПН с дивидендов') снимается: раньше складывались оба слагаемых, и дивидендов облагалось больше, чем чистой прибыли
        taxes.pop('ИПН с дивидендов', None)
        taxes['ИПН дивиденды учредителю'] = ipn_dividends(div)
    # W1-B: подоходный налог от прибыли при обоих вариантах run.PROFIT_BASIS ('after' прибыль после платежей работодателя, 'before' до них: ст. 258 п. 6,
    # ст. 272 п. 1, ст. 393 п. 2); в w1_total идёт вариант PROFIT_BASIS, второй только колонками income_tax_*, w1_total_before
    inc = {'after': 0.0, 'before': 0.0}
    if t == 'ip_general' or t.startswith('too_general'):
        v = run1._income_tax_variants(r, ip_base=ip_base if t == 'ip_general' else 'full')
        keys = [k for k in run1.INCOME_TAX_KEYS if k in taxes]       # при выплате учредителю 'ИПН с дивидендов' снят выше
        inc = {basis: sum(v[basis].get(k, 0.0) for k in keys) for basis in inc}
    if r.vat_registered:
        purchases = max(r.turnover - r.profit_before_tax - r.wage_bill, 0.0)
        # W1-A: экспорт export_turnover по нулевой ставке (НК ст. 467 п. 1, st_0467.txt:2; ст. 503 п. 4, st_0503.txt:11), прежде весь оборот шёл по 16 %.
        # Превышение зачёта (Г3-57 п. 2): 'carry' переносится в счёт будущих платежей (ст. 510 п. 1), в нагрузку max(к уплате, 0), превышение отдельной колонкой;
        # 'refund' возвращается в пределах ст. 126 п. 1 (ст. 125 п. 2 пп. 1)) и уменьшает нагрузку года
        a = (r.turnover, float(getattr(r, 'export_turnover', 0.0) or 0.0), RATE_STD * purchases)
        v = subject_vat(*a, export_mode=vat_export, excess_mode=vat_excess)
        taxes['НДС к уплате'] = max(v['payable'], 0.0)
        if v['refund'] > 0:
            taxes['НДС возврат превышения'] = -v['refund']
        out['vat_excess_carried'] = v['excess_carried']
        out['vat_payable_unconfirmed'] = max(subject_vat(*a, export_mode='unconfirmed', excess_mode=vat_excess)['payable'], 0.0)
        out['vat_refund_excess'] = v['refundable']
    w2 = run2.subj_wave2(r)
    w1 = sum(taxes.values())
    out.update({'ineligible': False, 'w1_total': w1, 'w2_total': sum(w2.values()), 'total_direct': w1 + sum(w2.values()),
                'vat_consumption': 0.0, 'total_with_vat': w1 + sum(w2.values()),
                'income_tax_after': inc['after'], 'income_tax_before': inc['before'], 'w1_total_before': w1 - inc[run1.PROFIT_BASIS] + inc['before']})
    out.update({f'tax:{k}': v for k, v in taxes.items()})
    out.update({f'w2:{k}': v for k, v in w2.items()})
    return out


def load_population():
    h0, s0 = households(), subjects()
    h0['archetype'] = 'base'
    s0['archetype'] = 'base'
    ha = pd.read_csv(ROOT / 'data/population/awkward_households.csv')
    sa = pd.read_csv(ROOT / 'data/population/awkward_subjects.csv')
    h = pd.concat([h0, ha], ignore_index=True)
    s = pd.concat([s0, sa], ignore_index=True)
    return h, s


def build(out=ROOT / 'data/results'):
    h, s = load_population()
    rows = []
    arch = h.groupby('hh_id').archetype.first()
    for hid, g in h.groupby('hh_id', sort=True):
        rr = household_row(hid, g)
        rr['archetype'] = arch[hid]
        rows.append(rr)
    for r in s.itertuples():
        rr = subject_row(r)
        rr['archetype'] = r.archetype
        rows.append(rr)
    df = pd.DataFrame(rows)
    df['rate_direct'] = np.where(df.econ_income > 0, df.total_direct / df.econ_income.where(df.econ_income > 0, 1), np.nan)
    df['rate_with_vat'] = np.where(df.econ_income > 0, df.total_with_vat / df.econ_income.where(df.econ_income > 0, 1), np.nan)
    front = ['kind', 'id', 'archetype', 'unit_type', 'econ_income', 'w1_total', 'w2_total', 'total_direct', 'vat_consumption', 'total_with_vat',
             'rate_direct', 'rate_with_vat', 'excise_included']
    df = df[front + [c for c in df.columns if c not in front]].fillna({c: 0.0 for c in df.columns if c.startswith(('tax:', 'w2:'))} | {'vat_excess_carried': 0.0, 'vat_payable_unconfirmed': 0.0, 'vat_refund_excess': 0.0})
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(pathlib.Path(out) / 'v3_nagruzka.csv', index=False)
    return df


if __name__ == '__main__':
    d = build()
    print(len(d), d.groupby('kind').size().to_dict(), int(d.get('ineligible', pd.Series(dtype=bool)).fillna(False).sum()))
    print(d.groupby('archetype')[['econ_income', 'total_direct', 'rate_direct']].median().round(3).to_string())
