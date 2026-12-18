"""В3-17 пп. 10, 11: признаки subjects.csv, которые расчёт КПН ТОО на общем режиме не использует (nk.run.subject_burden берёт 20% и пустую книгу убытков).
Оценка по ТОО на ОУР (too_general_*): agri_processing -> ставка 3% (НК ст. 357 п. 2 пп. 1)), gambling_activity -> 25% (пп. 4)), loss_prior_periods -> перенос убытка
(НК ст. 339 п. 1: убыток уменьшает облагаемый доход). Это верхние границы: признаки в популяции заданы случайно (nk/population/features*.py), а не по виду деятельности."""
import csv
import pathlib
from nk.analysis.nagruzka import load_population
from nk.total import too_general
from nk.kpn.core import kpn_year, LossBook
from nk.kpn.reduction_337 import disabled_workers_reduction
from nk.social.sn import sn_employer

OPV_RATE, VOSMS_RATE = 0.10, 0.02   # ОПВ 10% (Соцкодекс), ВОСМС 2% (закон об ОСМС) от дохода работника; пределы 50 и 10 МЗП в месяц не применены: число работников неизвестно
ROOT = pathlib.Path(__file__).resolve().parents[2]


def run(path=ROOT / 'data/results/v3_kpn_priznaki.csv'):
    s = load_population()[1]   # В3-18 п. 3: база и «неудобные» субъекты (awkward_subjects.csv), как в нагрузке и 11.13
    t = s[s.type.str.startswith('too_general')]
    rows = []
    for r in t.itertuples():
        pbt = float(r.profit_before_tax)
        ded = float(r.turnover) - pbt
        base = too_general(float(r.turnover), ded, distribute_dividends=False)['taxes']['КПН']
        act = 'agri' if r.agri_processing else ('casino' if r.gambling_activity else 'other')
        loss = float(r.loss_prior_periods)
        new = too_general(float(r.turnover), ded, distribute_dividends=False, activity=act, loss_prior=loss)['taxes']['КПН']
        if act != 'other' or loss > 0:
            rows.append({'subject_id': r.subject_id, 'type': r.type, 'прибыль': round(pbt), 'activity': act, 'убыток_прошлых': round(loss),
                         'КПН_20%': round(base), 'КПН_по_признакам': round(new), 'разница': round(new - base)})
    path = pathlib.Path(path)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def summary(rows):
    out = {}
    for k, sel in (('agri', lambda x: x['activity'] == 'agri'), ('casino', lambda x: x['activity'] == 'casino'), ('убыток', lambda x: x['убыток_прошлых'] > 0 and x['activity'] == 'other')):
        g = [x for x in rows if sel(x)]
        out[k] = (len(g), sum(x['разница'] for x in g))
    return out


def disability(path=ROOT / 'data/results/v3_kpn_invalidnost.csv'):
    """В3-21: уменьшение НОД по НК ст. 337 п. 1 пп. 3) у 30 ТОО на ОУР с признаком disability_employer. Верхняя граница: весь фонд оплаты труда (wage_bill)
    это оплата лиц с инвалидностью (доля в популяции не задана). Порядок НК ст. 236 п. 1, ст. 337, ст. 339: НОД = СГД - вычеты (зарплата уже в вычетах по ст. 242),
    затем уменьшение, затем убыток; КПН ниже нуля не уходит (kpn_year). Развилка Р3.2-6: вариант А (по умолчанию) 2 x расходов сверх вычета ст. 242,
    вариант Б: 2-кратный размер включает обычный вычет, сверх него 1 x расходов; в обоих СН: 50% от 6% (ст. 557) с выплат."""
    s = load_population()[1]
    t = s[s.type.str.startswith('too_general') & s.disability_employer.astype(bool)]
    rows = []
    for r in t.itertuples():
        pbt, wage, loss = float(r.profit_before_tax), float(r.wage_bill), float(r.loss_prior_periods)
        ded = float(r.turnover) - pbt
        sn = sn_employer(wage * (1 - OPV_RATE - VOSMS_RATE))   # В3-28 п. 1: НК ст. 558 п. 1 пп. 1), ст. 556 п. 2 пп. 1), 2): база без ОПВ и ВОСМС
        out = {'subject_id': r.subject_id, 'прибыль': round(pbt), 'фонд_оплаты': round(wage), 'СН': round(sn), 'убыток_прошлых': round(loss)}
        for k, mult in (('A', 2.0), ('B', 1.0)):
            book = LossBook()
            if loss > 0:
                book.add(2025, loss)
            red = disabled_workers_reduction(wage, sn) if k == 'A' else wage + 0.5 * sn   # А: функция nk.kpn.reduction_337, Б: 1 x расходов
            out['уменьшение_' + k] = round(red)
            out['КПН_' + k] = round(kpn_year(float(r.turnover), ded, red, book).kpn)
        book = LossBook()
        if loss > 0:
            book.add(2025, loss)
        out['КПН_без'] = round(kpn_year(float(r.turnover), ded, 0.0, book).kpn)
        out['КПН_без_убытка'] = round(max(pbt, 0.0) * 0.2)
        rows.append(out)
    path = pathlib.Path(path)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def disability_summary(rows):
    return {'n': len(rows), 'wage': sum(x['фонд_оплаты'] for x in rows), 'без': sum(x['КПН_без'] for x in rows),
            'без_убытка': round(0.2 * sum(max(x['прибыль'], 0) for x in rows)), 'A': sum(x['КПН_A'] for x in rows), 'B': sum(x['КПН_B'] for x in rows),
            'нулевой_A': sum(1 for x in rows if x['КПН_A'] == 0), 'нулевой_B': sum(1 for x in rows if x['КПН_B'] == 0)}


def agri_vat(path=ROOT / 'data/results/v3_nds490.csv', vat_export: str | None = None, vat_excess: str | None = None):
    """Б3-74: дополнительный зачёт НДС производителя сельхозпродукции, НК ст. 490 п. 1 пп. 1), п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80% (nk.nds.credit_methods.additional_credit),
    ст. 502 п. 1 (вычитается при исчислении). Плательщики НДС с признаком agri_processing после normalise_subject (режим по закону). Закупки по модели nagruzka.subject_row
    (НДСрз = 16% закупок), НДСпр = 0. Верхняя граница: признак в популяции случайный, раздельный учёт (ст. 490 п. 2) и доля сельхозоборота не заданы, весь оборот считан
    сельхозпродукцией. Предельная: шаг +1 МРП оборота и прибыли (predelnye.bump_subject), КПН и прочее как в основной нагрузке, НДС по ст. 490. Колонка с КПН 3% (ст. 357 п. 2 пп. 1)) у ТОО: оценка, 20% -> 3% на прибыль (-0,17), эффект дивидендов не пересчитан.
    I11a (замечание исполнителя E6): столбцы НДС это нагрузка года, как в основной нагрузке (nagruzka.subject_row, sanctions.vat_year): через nk.vat_pop.subject_vat
    с переключателями vat_export (None: VAT_EXPORT) и vat_excess (None: VAT_EXCESS). При 'carry' превышение зачёта переносится (ст. 510 п. 1, sources/nk/st_0510.txt:2) и в
    нагрузку года не входит: max(к уплате, 0); при 'refund' нагрузка уменьшается на возврат (ст. 125 п. 2 пп. 1), ст. 126 п. 1). Было: сырой payable со знаком минус.
    Со ст. 490: к уплате минус дополнительный зачёт, в нагрузку max(.., 0) минус тот же возврат (возврат считается по превышению без ст. 490: допущение).
    Предельная ставка у экспортёра с превышением при 'carry' НДС с прироста оборота не содержит (НДС прироста уменьшает переносимое превышение, а не нагрузку года)."""
    from nk.analysis.nagruzka import subject_row, normalise_subject
    from nk.analysis.predelnye import bump_subject
    from nk.eaeu.vat import RATE_STD
    from nk.nds.core import vat_period
    from nk.nds.credit_methods import additional_credit
    MRP = 4325.0

    from nk import vat_pop
    vat_export = vat_export or vat_pop.VAT_EXPORT
    vat_excess = vat_excess or vat_pop.VAT_EXCESS

    def vat490(r):
        purchases = max(r.turnover - r.profit_before_tax - r.wage_bill, 0.0)
        # W1-A: экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4) при vat_export='confirmed'; 'unconfirmed': весь оборот по 16 %
        xr = float(getattr(r, 'export_turnover', 0.0) or 0.0)
        x = min(max(xr, 0.0), r.turnover) if vat_export == 'confirmed' else 0.0
        v = vat_period(turnover_std=r.turnover - x, turnover_zero=x, credit=RATE_STD * purchases)
        sv = vat_pop.subject_vat(r.turnover, xr, RATE_STD * purchases, export_mode=vat_export, excess_mode=vat_excess)
        pay490 = v.payable - additional_credit(v.accrued, v.credit_allowed)
        return sv['burden'], max(pay490, 0.0) - sv['refund']           # I11a: нагрузка года (ст. 510 п. 1), не сырой payable

    s = load_population()[1]
    rows = []
    for r0 in s.itertuples():
        if not r0.agri_processing:
            continue
        r = normalise_subject(r0)
        if not r.vat_registered:
            continue
        base = subject_row(r)
        if base.get('ineligible'):
            continue
        pay, pay490 = vat490(r)
        r2 = bump_subject(r0, MRP)
        row2 = subject_row(r2)
        marg = (row2['total_direct'] - base['total_direct']) / MRP if not row2.get('ineligible') else float('nan')
        pay2, pay2_490 = vat490(r2) if r2.vat_registered else (0.0, 0.0)
        marg490 = marg - (pay2 - pay) / MRP + (pay2_490 - pay490) / MRP
        rows.append({'subject_id': r.subject_id, 'type': r.type, 'оборот': round(r.turnover), 'НДС_без_490': round(pay), 'НДС_ст490': round(pay490), 'разница': round(pay490 - pay),
                     'предельная_без_490': round(marg, 4), 'предельная_ст490': round(marg490, 4),
                     'предельная_ст490_и_КПН3': round(marg490 - (0.17 if r.type.startswith('too_general') else 0.0), 4)})
    path = pathlib.Path(path)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    r = run()
    print(len(r), summary(r))
    print(disability_summary(disability()))
    a = agri_vat()
    print(len(a), sum(x['НДС_без_490'] for x in a), sum(x['НДС_ст490'] for x in a))
