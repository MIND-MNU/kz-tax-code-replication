"""Пункт 11.30 PLAN3.md: чувствительность. Какие параметры норм сильнее всего меняют нагрузку по децилям и видам субъектов.
Метод: параметры вынесены в словарь (явная формула вместо nk.total, совпадает с ним до 1 тг: tests/test_chuvstvitelnost.py), каждый меняется на +10% относительно (при остальных неизменных),
доходы и зарплаты фиксированы. Результат: изменение полной нагрузки в процентах (эластичность x 10), в п. п. по децилям, и в разности ставок верхнего и нижнего децилей (прогрессивность).
Блок W: работник по найму (работник и работодатель), зарплата: логнормаль, медиана 330 000, сигма 0,66 (data/calibration/params.json), децили 5%, 15%, ... 95%.
Блок I: ИП на упрощёнке, доход: децили выборки base v3_nagruzka (калибровка приблизительная).
Нормы параметров: НК ст. 363 пп. 1), 403, 556, 557, 726; Соцкодекс ст. 244, 245, 249, 251; ОСМС ст. 27, 28. Ставка ОПВР 3,5% на 2026 (ст. 251)."""
import pathlib
import numpy as np
import pandas as pd
from statistics import NormalDist

ROOT = pathlib.Path(__file__).resolve().parents[2]
Q0 = dict(mrp=4325.0, mzp=85000.0, scale_thr_mrp=8500.0, rate_low=0.10, rate_high=0.15, base_ded_month_mrp=30.0, base_ded_year_mrp=360.0,
          opv_rate=0.10, opv_cap_mzp=50.0, vosms_rate=0.02, vosms_cap_mzp=20.0, opvr_rate=0.035, opvr_cap_mzp=50.0, so_rate=0.05, so_cap_mzp=7.0,
          osms_emp_rate=0.03, osms_emp_cap_mzp=40.0, sn_rate=0.06, sn_min_mrp=14.0)
QI0 = dict(mrp=4325.0, mzp=85000.0, simpl_rate=0.04, opv_rate=0.10, opv_cap_mzp=50.0, so_rate=0.05, so_cap_mzp=7.0, osms_rate=0.05, osms_base_mzp=1.4)
QG0 = dict(mrp=4325.0, mzp=85000.0, ipn_low=0.10, ipn_high=0.15, ipn_thr_mrp=230000.0, base_ded_year_mrp=360.0, opv_rate=0.10, opv_cap_mzp=50.0,
           so_rate=0.05, so_cap_mzp=7.0, osms_rate=0.05, osms_base_mzp=1.4, sn_self_mrp=2.0)      # ИП на ОУР (НК ст. 363 пп. 4), 403, 411 п. 2, 557 п. 3)
QS0 = dict(mzp=85000.0, opv_rate=0.01, opvr_rate=0.01, so_rate=0.01, so_cap_mzp=7.0, osms_rate=0.01)      # самозанятый (Соцкодекс ст. 101-1 п. 3 ч. 3, п. 4; НК ст. 720; ОСМС ст. 28 п. 3 ч. 2)
NAMES_S = {'opv_rate': 'ставка ОПВ 1% (Соцкодекс ст. 101-1)', 'opvr_rate': 'ставка ОПВР 1% (ст. 101-1)', 'so_rate': 'ставка СО 1% (ст. 101-1)',
            'so_cap_mzp': 'потолок СО 7 МЗП (ст. 101-1 п. 3 ч. 3)', 'osms_rate': 'ставка ОСМС 1% (ОСМС ст. 28 п. 3 ч. 2)'}
QT0 = dict(mrp=4325.0, kpn_rate=0.20, div_low=0.05, div_high=0.15, div_thr_mrp=230000.0)            # ТОО на общем режиме, дивиденды целиком (НК ст. 357, 363 пп. 3))
NAMES = {'mrp': 'МРП 4 325', 'mzp': 'МЗП 85 000', 'scale_thr_mrp': 'порог шкалы ИПН 8 500 МРП (ст. 363 пп. 1))', 'rate_low': 'ставка ИПН 10% (ст. 363 пп. 1))',
         'rate_high': 'ставка ИПН 15% (ст. 363 пп. 1))', 'base_ded_month_mrp': 'базовый вычет 30 МРП в месяц (ст. 403)', 'base_ded_year_mrp': 'потолок базового вычета 360 МРП (ст. 403)',
         'opv_rate': 'ставка ОПВ 10% (Соцкодекс ст. 249)', 'opv_cap_mzp': 'потолок ОПВ 50 МЗП (ст. 249)', 'vosms_rate': 'ставка ВОСМС 2% (ОСМС ст. 28)',
         'vosms_cap_mzp': 'потолок ВОСМС 20 МЗП (ст. 28 п. 5-2)', 'opvr_rate': 'ставка ОПВР 3,5% (Соцкодекс ст. 251)', 'opvr_cap_mzp': 'потолок ОПВР 50 МЗП (ст. 251)',
         'so_rate': 'ставка СО 5% (Соцкодекс ст. 244)', 'so_cap_mzp': 'потолок СО 7 МЗП (ст. 245)', 'osms_emp_rate': 'ставка ООСМС 3% (ОСМС ст. 27)',
         'osms_emp_cap_mzp': 'потолок ООСМС 40 МЗП (ст. 27 п. 2-2)', 'sn_rate': 'ставка СН 6% (НК ст. 557)', 'sn_min_mrp': 'минимальный объект СН 14 МРП (ст. 556 п. 3)',
         'simpl_rate': 'ставка упрощёнки 4% (ст. 726)', 'osms_rate': 'ставка ОСМС ИП 5% (ОСМС ст. 28 п. 3)', 'osms_base_mzp': 'база ОСМС ИП 1,4 МЗП (ст. 28 п. 3)',
         'ipn_low': 'ставка ИПН ИП 10% (ст. 363 пп. 4))', 'ipn_high': 'ставка ИПН ИП 15% (ст. 363 пп. 4))', 'ipn_thr_mrp': 'порог 230 000 МРП (ст. 363 пп. 4))',
         'sn_self_mrp': 'СН ИП за себя 2 МРП (ст. 557 п. 3)', 'kpn_rate': 'ставка КПН 20% (ст. 357)', 'div_low': 'ставка ИПН с дивидендов 5% (ст. 363 пп. 3))',
         'div_high': 'ставка ИПН с дивидендов 15% (ст. 363 пп. 3))', 'div_thr_mrp': 'порог дивидендов 230 000 МРП (ст. 363 пп. 3))'}


def _clamp(x, lo, hi):
    return max(lo, min(x, hi))


def worker_total(g: float, q=Q0) -> float:
    """Годовая нагрузка работника и работодателя при зарплате g в месяц (все платежи, как nk.total.worker)."""
    mzp, mrp = q['mzp'], q['mrp']
    opv = q['opv_rate'] * min(g, q['opv_cap_mzp'] * mzp)
    vosms = q['vosms_rate'] * min(g, q['vosms_cap_mzp'] * mzp)
    ded_y = min(q['base_ded_month_mrp'] * mrp * 12, q['base_ded_year_mrp'] * mrp)
    taxable = max(12 * (g - opv - vosms) - ded_y, 0.0)
    thr = q['scale_thr_mrp'] * mrp
    ipn = min(taxable, thr) * q['rate_low'] + max(taxable - thr, 0.0) * q['rate_high']
    opvr = q['opvr_rate'] * _clamp(g, mzp, q['opvr_cap_mzp'] * mzp)
    so = q['so_rate'] * _clamp(g - opv, mzp, q['so_cap_mzp'] * mzp)
    oosms = q['osms_emp_rate'] * min(g, q['osms_emp_cap_mzp'] * mzp)
    base = g - opv - vosms
    if 0 < base <= q['sn_min_mrp'] * mrp:
        base = q['sn_min_mrp'] * mrp
    sn = q['sn_rate'] * max(base, 0.0)
    return ipn + 12 * (opv + vosms + opvr + so + oosms + sn)


def ip_simpl_total(income_year: float, q=QI0) -> float:
    """ИП на упрощёнке без работников: налог + взносы за себя (как nk.total.ip_simplified, ip_base='full')."""
    mzp = q['mzp']
    m = income_year / 12
    opv = q['opv_rate'] * _clamp(m, mzp, q['opv_cap_mzp'] * mzp)
    so = q['so_rate'] * _clamp(m, mzp, q['so_cap_mzp'] * mzp)
    osms = q['osms_rate'] * q['osms_base_mzp'] * mzp
    return q['simpl_rate'] * income_year + 12 * (opv + so + osms)


def ip_general_total(profit: float, q=QG0) -> float:
    """ИП на ОУР без работников: ИПН + ОПВ, СО, ВОСМС за себя + СН за себя (как nk.total.ip_general, ip_base='full', СО не вычитается)."""
    mzp, mrp = q['mzp'], q['mrp']
    m = profit / 12
    opv = 12 * q['opv_rate'] * _clamp(m, mzp, q['opv_cap_mzp'] * mzp)
    so = 12 * q['so_rate'] * _clamp(m, mzp, q['so_cap_mzp'] * mzp)
    osms = 12 * q['osms_rate'] * q['osms_base_mzp'] * mzp
    taxable = max(profit - opv - osms - q['base_ded_year_mrp'] * mrp, 0.0)
    thr = q['ipn_thr_mrp'] * mrp
    ipn = min(taxable, thr) * q['ipn_low'] + max(taxable - thr, 0.0) * q['ipn_high']
    return ipn + opv + so + osms + q['sn_self_mrp'] * mrp * 12


def self_employed_total(income_year: float, q=QS0) -> float:
    """Самозанятый (доход месяца не выше 300 МРП): ОПВ, ОПВР, СО, ОСМС по 1% дохода, СО с потолком 7 МЗП; ИПН 0 (как nk.total.self_employed)."""
    m = income_year / 12
    return 12 * (q['opv_rate'] * m + q['opvr_rate'] * m + q['so_rate'] * min(m, q['so_cap_mzp'] * q['mzp'], 300 * 4325.0) + q['osms_rate'] * m)


def too_general_total(profit: float, q=QT0) -> float:
    """ТОО на общем режиме: КПН и ИПН с дивидендов при выплате всей чистой прибыли (как nk.total.too_general без вычетов)."""
    if profit <= 0:
        return 0.0
    kpn = q['kpn_rate'] * profit
    net = profit - kpn
    thr = q['div_thr_mrp'] * q['mrp']
    return kpn + min(net, thr) * q['div_low'] + max(net - thr, 0.0) * q['div_high']


QV0 = dict(mrp=4325.0, vat_rate=0.16, vat_thr_mrp=10_000.0)      # НДС: ставка 16% (НК ст. 503 п. 1), порог постановки 10 000 МРП (ст. 99 п. 4 пп. 2))
QU0 = dict(mrp=4325.0, simpl_rate=0.04, div_low=0.05, div_high=0.15, div_thr_mrp=230000.0)       # ТОО на упрощёнке, прибыль выплачивается дивидендами (ст. 726, ст. 363 пп. 3))
QE0 = dict(mrp=4325.0, simpl_rate=0.04, trigger_mrp=24_000.0)       # упрощёнка работодателя: вычет расходов на оплату труда с месяца, когда доход с начала года превысил 24 000 МРП (ст. 724 п. 1 абз. 2)
NAMES_V = {'mrp': 'МРП 4 325 (порог НДС 10 000 МРП)', 'vat_rate': 'ставка НДС 16% (ст. 503 п. 1)', 'vat_thr_mrp': 'порог НДС 10 000 МРП (ст. 99 п. 4 пп. 2))'}
NAMES_U = {'mrp': 'МРП 4 325 (порог дивидендов 230 000 МРП)', 'simpl_rate': 'ставка упрощёнки 4% (ст. 726)', 'div_low': 'ставка ИПН с дивидендов 5% (ст. 363 пп. 3))',
           'div_high': 'ставка ИПН с дивидендов 15% (ст. 363 пп. 3))', 'div_thr_mrp': 'порог дивидендов 230 000 МРП (ст. 363 пп. 3))'}
NAMES_E = {'mrp': 'МРП 4 325 (порог вычета 24 000 МРП)', 'simpl_rate': 'ставка упрощёнки 4% (ст. 726)', 'trigger_mrp': 'порог вычета оплаты труда 24 000 МРП (ст. 724 п. 1 абз. 2)'}

QF0 = dict(mzp=85000.0, farm_rate=0.005, opv_rate=0.10, opv_cap_mzp=50.0, so_rate=0.05, so_cap_mzp=7.0, osms_rate=0.05, osms_base_mzp=1.4)    # КФХ: ИПН 0,5% оборота (НК ст. 730); глава КФХ платит взносы как ИП (Соцкодекс ст. 248 п. 4 пп. 1), 249 п. 1 пп. 2), 244, 245 п. 2; ОСМС ст. 28 п. 3); социальный налог не платит (НК ст. 731 п. 1 пп. 4))
NAMES_F = {'mzp': 'МЗП 85 000 (база и потолки взносов)', 'farm_rate': 'ставка ИПН КФХ 0,5% (ст. 730)', 'opv_rate': 'ставка ОПВ 10% (СК ст. 249 п. 1 пп. 2))',
           'opv_cap_mzp': 'потолок ОПВ 50 МЗП (СК ст. 249 п. 1 пп. 2))', 'so_rate': 'ставка СО 5% (СК ст. 244, 245 п. 2)', 'so_cap_mzp': 'потолок СО 7 МЗП (СК ст. 245 п. 2)',
           'osms_rate': 'ставка ВОСМС 5% (ОСМС ст. 28 п. 3)', 'osms_base_mzp': 'база ВОСМС 1,4 МЗП (ОСМС ст. 28 п. 3)'}


def farm_total(turnover: float, q=QF0, wage_bill: float = 0.0, employees: int = 0) -> float:
    """КФХ в режиме НК гл. 75 (ст. 730 ИПН 0,5% оборота) плюс ОПВ, СО, ВОСМС за себя главы КФХ (как nk/run.py::subject_burden, ip_base='full'); земельный налог, транспортный и имущественный по
    производственным объектам, СН, НДС и плата за окружающую среду не платятся (НК ст. 731 п. 1 пп. 1)-6)).
    I7: плюс платежи работодателя с фонда оплаты труда wage_bill за employees работников (ОПВР, СО, ООСМС; СН нет, ст. 731 п. 1 пп. 4)): социальные платежи КФХ
    «в общеустановленном порядке» (НК ст. 731 п. 2, sources/nk/st_0731.txt:9), ОПВР уплачивается агентами за работников (Соцкодекс ст. 248 п. 6,
    sources/social/st_0248.txt:24). Расчёт не дублируется: nk.run.employer_payments('farm', ...) с МЗП из q (пределы баз ОПВР, СО). Без работников (умолчание) прежний итог."""
    mzp = q['mzp']
    m = turnover / 12
    opv = q['opv_rate'] * _clamp(m, mzp, q['opv_cap_mzp'] * mzp)
    so = q['so_rate'] * _clamp(m, mzp, q['so_cap_mzp'] * mzp)
    osms = q['osms_rate'] * q['osms_base_mzp'] * mzp
    emp = 0.0
    if employees and wage_bill:
        from dataclasses import replace
        from nk.run import employer_payments, P
        emp = sum(employer_payments('farm', wage_bill, employees, replace(P, mzp=mzp) if mzp != P.mzp else P).values())
    return q['farm_rate'] * turnover + 12 * (opv + so + osms) + emp


def _vat_modes(vat_export=None, vat_excess=None):
    """I7: переключатели W1-A (как nk/analysis/nagruzka.py::subject_row, poisk.search): None = константа модуля nk.vat_pop (VAT_EXPORT, VAT_EXCESS); вне перечня ValueError."""
    from nk import vat_pop
    vat_export, vat_excess = vat_export or vat_pop.VAT_EXPORT, vat_excess or vat_pop.VAT_EXCESS
    if vat_export not in vat_pop.EXPORT_MODES or vat_excess not in vat_pop.EXCESS_MODES:
        raise ValueError(f'vat_export={vat_export!r}, vat_excess={vat_excess!r}')
    return vat_export, vat_excess


def _export_x(r, vat_export: str | None = None) -> float:
    """W1-A: экспорт строки, облагаемый по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1) при допущении vat_export='confirmed' (None: nk.vat_pop.VAT_EXPORT);
    'unconfirmed' (ст. 503 п. 4 ч. 2): 0."""
    vat_export = _vat_modes(vat_export)[0]
    x = float(getattr(r, 'export_turnover', 0.0) or 0.0)
    return min(max(x, 0.0), float(r.turnover)) if vat_export == 'confirmed' and x == x else 0.0


def _vat_refund(T: float, X: float, P: float, rate: float, vat_excess: str | None = None) -> float:
    """I7: возврат превышения при vat_excess='refund' (None: nk.vat_pop.VAT_EXCESS): плательщику с оборотом по нулевой ставке (НК ст. 125 п. 2 пп. 1),
    sources/nk/st_0125.txt:4) в пределах ст. 126 п. 1 (sources/nk/st_0126.txt:2-4): при постоянной реализации (доля нулевой ставки не ниже 70 %, ст. 126 п. 2)
    всё превышение, иначе зачёт x доля экспорта, не больше превышения (nk.admin.vat_refund.refundable_excess; допущения годовой модели как nk.vat_pop.subject_vat).
    'carry' (ст. 510 п. 1): 0."""
    from nk.admin.vat_refund import refundable_excess, CONSTANT_SALES_SHARE
    excess = max(rate * (P - (T - X)), 0.0)
    if _vat_modes(None, vat_excess)[1] != 'refund' or X <= 0 or excess <= 0 or T <= 0:
        return 0.0
    share = X / T
    return refundable_excess(excess, rate * P * share, constant=share >= CONSTANT_SALES_SHARE)


def vat_burden(i: float, q, data, vat_excess: str | None = None) -> float:
    """НДС с точки зрения субъекта (соглашение nk/analysis/poisk.py): выше порога плательщик несёт НДС к уплате 16% x (оборот минус экспорт минус закупки); ниже порога неплательщик несёт НДС в закупках 16% x закупки без зачёта.
    data: (оборот, закупки) или (оборот, закупки, экспорт) по индексу i. W1-A: экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4); превышение зачёта
    по vat_excess (I7; None: nk.vat_pop.VAT_EXCESS): 'carry' переносится (ст. 510 п. 1), в нагрузку max(.., 0); 'refund' минус возврат (_vat_refund, ст. 125 п. 2 пп. 1), ст. 126 п. 1).
    Без экспорта при закупках не больше оборота результат прежний."""
    T, P, *rest = data[int(i)]
    X = rest[0] if rest else 0.0
    if T > q['vat_thr_mrp'] * q['mrp']:
        return max(q['vat_rate'] * (T - X - P), 0.0) - _vat_refund(T, X, P, q['vat_rate'], vat_excess)
    return q['vat_rate'] * P


def too_simpl_total(i: float, q, data) -> float:
    """ТОО на упрощёнке: 4% оборота и ИПН с дивидендов от остатка прибыли после налога (как nk/analysis/poisk.py::v_too_simplified)."""
    T, pbt = data[int(i)]
    tax = q['simpl_rate'] * T
    prof = max(max(pbt, 0.0) - tax, 0.0)
    thr = q['div_thr_mrp'] * q['mrp']
    return tax + min(prof, thr) * q['div_low'] + max(prof - thr, 0.0) * q['div_high']


def simpl_employer_tax(i: float, q, data) -> float:
    """Налог упрощёнки работодателя: ставка x (доход минус оплата труда после месяца, когда накопленный доход превысил 24 000 МРП); доход и оплата труда равномерно по месяцам, по полугодиям
    как nk/regimes/core.py::simplified_year."""
    T, W = data[int(i)]
    trig = q['trigger_mrp'] * q['mrp']
    m = T / 12
    tm = next((k for k in range(12) if (k + 1) * m > trig), None)
    tax = 0.0
    for h in (range(0, 6), range(6, 12)):
        wag = sum(W / 12 for k in h if tm is not None and k >= tm)
        tax += max(sum(m for _ in h) - wag, 0.0) * q['simpl_rate']
    return tax


def limits(factor: float = 1.10, vat_export: str | None = None, vat_excess: str | None = None) -> pd.DataFrame:
    """Е3-14: пределы режимов +10%: сколько субъектов исходной популяции меняет режим доступности. Для порога НДС (ст. 99 п. 4 пп. 2)) дополнительно изменение НДС-нагрузки этих субъектов
    (плательщик 16% x (оборот минус закупки) против неплательщика 16% x закупки): при пороге выше они остаются неплательщиками.
    vat_export, vat_excess (I7): переключатели W1-A, None = nk.vat_pop.VAT_EXPORT, VAT_EXCESS."""
    vat_export, vat_excess = _vat_modes(vat_export, vat_excess)
    sub = pd.read_csv(ROOT / 'data/population/subjects.csv')
    mrp = 4325.0
    rows = []
    for name, norm, lim, mask in (
            ('самозанятый: доход месяца до 300 МРП (оборот до 15 570 000 в год)', 'НК ст. 718 п. 2 пп. 3)', 300 * mrp * 12, sub.type.eq('self_employed') | sub.type.eq('ip_simplified')),
            ('постановка на учёт по НДС: оборот более 10 000 МРП (ИП и ТОО общего режима)', 'НК ст. 99 п. 4 пп. 2), ст. 101', 10_000 * mrp, sub.type.isin(['ip_general', 'too_general_small', 'too_general_medium', 'too_general_large'])),
            ('упрощёнка: доход до 600 000 МРП', 'НК ст. 723 п. 1 пп. 1)', 600_000 * mrp, sub.turnover > 0)):
        g = sub[mask & (sub.turnover > lim) & (sub.turnover <= lim * factor)]
        d_vat = float('nan')
        if 'НДС' in name:
            # W1-A: у плательщика экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4), _export_x; превышение зачёта: 'carry' переносится (ст. 510 п. 1): max(.., 0),
            # 'refund' минус возврат (ст. 125 п. 2 пп. 1), ст. 126 п. 1; I7)
            d_vat = float(sum(0.16 * max(r.turnover - r.profit_before_tax - r.wage_bill, 0.0)
                              - vat_burden(0, QV0, [(r.turnover, r.turnover - r.profit_before_tax - r.wage_bill, _export_x(r, vat_export))], vat_excess) for r in g.itertuples()))
        rows.append(dict(limit=name, norm=norm, limit_tg=lim, limit_plus10_tg=lim * factor, subjects_between=len(g), share_of_population_pct=100 * len(g) / len(sub),
                         delta_vat_burden_tg=d_vat))
    return pd.DataFrame(rows)


def property_block(factor: float = 1.10) -> pd.DataFrame:
    """Е3-14: налог на жильё домохозяйств (НК ст. 600 п. 1, ст. 602 п. 1) по децилям дохода домохозяйства (исходные 2000, доход больше 0): параметры K (множитель стоимости: Сб и К изм.мрп входят
    в стоимость произведением, поэтому +10% к любому даёт одно и то же) и шкала ставок (все суммы и проценты ст. 602 п. 1 +10%). Налог считается по объектам; совокупная база ст. 604 при стоимости выше 450 млн."""
    from nk.population.generator import households
    from nk.property.individual import progressive_tax, settlement_row, statutory_value, K_MRP_2026
    hh = households().drop_duplicates('hh_id').set_index('hh_id')
    nag = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    nag = nag[(nag.kind == 'hh') & (nag.archetype == 'base') & (nag.econ_income > 0)].set_index('id')
    ids = [i for i in nag.index if i in hh.index and hh.loc[i, 'dwelling_area_m2'] > 0]

    def tax(i, kf, sf):
        r = hh.loc[i]
        row = settlement_row(int(i))
        vals = [statutory_value(r.dwelling_area_m2, row, k_mrp_=K_MRP_2026 * kf)]
        if r.second_property_value > 0 and r.dwelling_value > 0:
            vals.append(statutory_value(r.dwelling_area_m2 * r.second_property_value / r.dwelling_value, row, k_mrp_=K_MRP_2026 * kf))
        return sf * sum(progressive_tax(v) for v in vals)
    inc = nag.loc[ids, 'econ_income']
    dec = pd.qcut(inc.rank(method='first'), 10, labels=False)
    out = []
    base = {d: sum(tax(i, 1.0, 1.0) for i in dec.index[dec == d]) for d in range(10)}
    ginc = {d: float(inc[dec == d].sum()) for d in range(10)}
    for name, kf, sf in (('множитель стоимости K (Сб и К изм.мрп, ст. 600 п. 1, 7) +10%', factor, 1.0), ('шкала ставок ст. 602 п. 1 +10%', 1.0, factor)):
        t = {d: sum(tax(i, kf, sf) for i in dec.index[dec == d]) for d in range(10)}
        pp = [100 * (t[d] - base[d]) / ginc[d] for d in range(10)]
        out.append({'param': 'k_value' if kf != 1.0 else 'scale_rate', 'name': name, 'total_pct': 100 * (sum(t.values()) / sum(base.values()) - 1), 'dec1_pp': pp[0], 'dec5_pp': pp[4], 'dec10_pp': pp[9],
                    'progressivity_pp': pp[9] - pp[0], 'max_abs_pp': max(abs(x) for x in pp)})
    r = pd.DataFrame(out)
    r.insert(0, 'block', 'H')
    r.attrs['base_rate_dec1_pct'] = 100 * base[0] / ginc[0]
    r.attrs['base_rate_dec10_pct'] = 100 * base[9] / ginc[9]
    return r


def hh_transport_land_block(factor: float = 1.10) -> pd.DataFrame:
    """Е3-26 п. 3: транспортный налог домохозяйств (НК ст. 565, МРП x коэффициент по объёму двигателя, льгота ст. 563 п. 3 пп. 6) и налог на придомовую землю (ст. 602 п. 3: 0,20 тг за кв. м
    до предела площади, свыше предела 6,00 или 1,00) по децилям дохода домохозяйства (исходные, доход больше 0; строки как nk/run2.py::hh_wave2). Параметры: МРП +10% (транспорт),
    ставка свыше предела +10%, предел площади +10% (земля). Децили строятся отдельно по всем исходным домохозяйствам с доходом больше 0 (не только с объектом): ставка к доходу дециля."""
    from nk.population.generator import households
    from nk.run2 import is_disabled
    from nk.transport.tax import MRP_2026, Vehicle, person_tax
    from nk.property.individual import settlement_row
    from nk.run2 import lonely_pensioner_hh_ids
    from nk.property.individual import exempt_land
    hh_all = households()
    lonely = lonely_pensioner_hh_ids(hh_all)
    hh = hh_all.drop_duplicates('hh_id').set_index('hh_id')
    nag = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    nag = nag[(nag.kind == 'hh') & (nag.archetype == 'base') & (nag.econ_income > 0)].set_index('id')
    ids = [i for i in nag.index if i in hh.index]

    def transport(i, kf):
        r = hh.loc[i]
        vs = [Vehicle('car', engine_cc=int(getattr(r, f'car{k}_engine_cc')), year_made=2026 - int(getattr(r, f'car{k}_age_years'))) for k in (1, 2) if getattr(r, f'car{k}_engine_cc')]
        return person_tax(vs, 2026, benefit=is_disabled(r), category='6', mrp=MRP_2026 * kf) if vs else 0.0

    def land(i, rate_f, lim_f):
        r = hh.loc[i]
        cat = 'disabled' if is_disabled(r) else ('lonely_pensioner' if i in lonely else None)       # ст. 597 п. 2 пп. 2), 5): придомовой участок освобождён
        if not (r.land_area_ha > 0) or (cat and exempt_land(cat, 'yard')):
            return 0.0
        row_r = settlement_row(int(i))
        big = row_r <= 21 if r.dwelling_area_m2 else False
        lim, hi = (1000, 6.0) if big else (5000, 1.0)
        a = r.land_area_ha * 10_000
        lim = lim * lim_f
        return round(min(a, lim) * 0.20 + max(0.0, a - lim) * hi * rate_f, 2)
    inc = nag.loc[ids, 'econ_income']
    dec = pd.qcut(inc.rank(method='first'), 10, labels=False)
    ginc = {d: float(inc[dec == d].sum()) for d in range(10)}
    out = []
    for obj, fn, args in (('транспорт физлиц', transport, (('МРП 4 325 (ставки ст. 565 в МРП) +10%', 'mrp', (factor,)),)),
                          ('придомовая земля', land, (('ставка свыше предела (6,00 или 1,00 тг за кв. м, ст. 602 п. 3) +10%', 'rate_above', (factor, 1.0)),
                                                     ('предел площади (1000 или 5000 кв. м, ст. 602 п. 3) +10%', 'limit', (1.0, factor))))):
        base = {d: sum(fn(i, *((1.0,) if obj.startswith('тр') else (1.0, 1.0))) for i in dec.index[dec == d]) for d in range(10)}
        if obj.startswith('тр'):
            chk = sum(float(nag.loc[i].get('w2:Транспорт физлица', 0) or 0) for i in ids)
        else:
            chk = sum(float(nag.loc[i].get('w2:Земля при жилье', 0) or 0) for i in ids)
        assert abs(chk - sum(base.values())) < 1.0, (obj, chk, sum(base.values()))
        for name, key, a in args:
            t = {d: sum(fn(i, *a) for i in dec.index[dec == d]) for d in range(10)}
            pp = [100 * (t[d] - base[d]) / ginc[d] for d in range(10)]
            out.append({'param': key, 'name': f'{obj}: {name}', 'total_pct': 100 * (sum(t.values()) / sum(base.values()) - 1), 'dec1_pp': pp[0], 'dec5_pp': pp[4], 'dec10_pp': pp[9],
                        'progressivity_pp': pp[9] - pp[0], 'max_abs_pp': max(abs(x) for x in pp), 'base_sum_tg': sum(base.values()),
                        'base_rate_dec1_pct': 100 * base[0] / ginc[0], 'base_rate_dec5_pct': 100 * base[4] / ginc[4], 'base_rate_dec10_pct': 100 * base[9] / ginc[9]})
    r = pd.DataFrame(out)
    r.insert(0, 'block', 'H2')
    return r


def wage_deciles(median=330_000.0, sigma=0.66):
    nd = NormalDist()
    return [median * np.exp(sigma * nd.inv_cdf(p)) for p in np.arange(0.05, 1.0, 0.1)]


def sensitivity(fn, incomes, q0, factor=1.10, gross=lambda x: x, scale=1.0, names=None):
    # incomes: значения или индексы (для блоков V, U, E функции fn берут данные субъектов по индексу)
    """Строки: параметр, изменение суммарной нагрузки в процентах, по децилям в п. п., изменение разности ставок D10-D1 в п. п."""
    base = np.array([fn(x, q0) for x in incomes])
    gr = np.array([gross(x) for x in incomes])
    rate0 = base / gr
    rows = []
    for k in q0:
        q = dict(q0)
        q[k] = q0[k] * factor
        t = np.array([fn(x, q) for x in incomes])
        r = t / gr
        d = (r - rate0) * 100
        rows.append({'param': k, 'name': (names or {}).get(k) or NAMES[k], 'total_pct': 100 * (t.sum() / base.sum() - 1), 'dec1_pp': d[0], 'dec5_pp': d[len(d) // 2], 'dec10_pp': d[-1],
                     'progressivity_pp': d[-1] - d[0], 'max_abs_pp': float(np.max(np.abs(d)))})
    return pd.DataFrame(rows)


def run(vat_export: str | None = None, vat_excess: str | None = None):
    """vat_export, vat_excess (I7): переключатели W1-A для блока V и limits, None = nk.vat_pop.VAT_EXPORT, VAT_EXCESS (умолчание: прежние числа)."""
    vat_export, vat_excess = _vat_modes(vat_export, vat_excess)
    w = wage_deciles()
    sw = sensitivity(lambda g, q: worker_total(g, q), w, Q0, gross=lambda g: 12 * g)
    sw.insert(0, 'block', 'W')
    n = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    inc = n[(n.kind == 'subj') & (n.archetype == 'base') & (n.unit_type == 'ip_simplified')].econ_income.to_numpy()
    di = [float(np.quantile(inc, p)) for p in np.arange(0.05, 1.0, 0.1)]
    si = sensitivity(lambda x, q: ip_simpl_total(x, q), di, QI0, gross=lambda x: x)
    si.insert(0, 'block', 'I')
    tail = [1_500_000.0, 5_000_000.0, 12_000_000.0]       # верхний хвост: зарплаты 1,5, 5 и 12 млн в месяц (3,5% популяции и меньше; допущение, не децили логнормали)
    st = sensitivity(lambda g, q: worker_total(g, q), tail, Q0, gross=lambda g: 12 * g)
    st.insert(0, 'block', 'Wtail')
    # Е3-14: ИП на ОУР и ТОО на общем режиме: децили облагаемого дохода (прибыль до налога) исходных субъектов base
    def _profit(types):
        sub = pd.read_csv(ROOT / 'data/population/subjects.csv')
        g = sub[sub.type.isin(types) & (sub.profit_before_tax > 0)].profit_before_tax.to_numpy()
        return [float(np.quantile(g, p)) for p in np.arange(0.05, 1.0, 0.1)]
    sg = sensitivity(lambda x, q: ip_general_total(x, q), _profit(['ip_general']), QG0, gross=lambda x: x)
    sg.insert(0, 'block', 'G')
    stoo = sensitivity(lambda x, q: too_general_total(x, q), _profit(['too_general_small', 'too_general_medium', 'too_general_large']), QT0, gross=lambda x: x)
    stoo.insert(0, 'block', 'T')
    sub = pd.read_csv(ROOT / 'data/population/subjects.csv')
    inc_s = sub[sub.type == 'self_employed'].turnover.to_numpy()
    ss = sensitivity(lambda x, q: self_employed_total(x, q), [float(np.quantile(inc_s, p)) for p in np.arange(0.05, 1.0, 0.1)], QS0, gross=lambda x: x, names=NAMES_S)
    ss.insert(0, 'block', 'S')
    # Е3-14 остаток: НДС (V), ТОО на упрощёнке (U), упрощёнка работодателя (E)
    pv = sub[sub.type.isin(['ip_general', 'too_general_small', 'too_general_medium', 'too_general_large']) & (sub.turnover > 0)].copy()
    pv['P'] = (pv.turnover - pv.profit_before_tax - pv.wage_bill).clip(lower=0.0)
    pv = pv.sort_values('turnover').reset_index(drop=True)
    idx = [int(np.quantile(np.arange(len(pv)), p)) for p in np.arange(0.05, 1.0, 0.1)]
    vd = [(float(pv.turnover[k]), float(pv.P[k]), _export_x(pv.loc[k], vat_export)) for k in range(len(pv))]
    sv = sensitivity(lambda i, q: vat_burden(i, q, vd, vat_excess), idx, QV0, gross=lambda i: vd[int(i)][0], names=NAMES_V)
    sv.insert(0, 'block', 'V')
    pu = sub[(sub.type == 'too_simplified') & (sub.profit_before_tax > 0)].sort_values('turnover').reset_index(drop=True)
    ud = [(float(r.turnover), float(r.profit_before_tax)) for r in pu.itertuples()]
    iu = [int(np.quantile(np.arange(len(pu)), p)) for p in np.arange(0.05, 1.0, 0.1)]
    su = sensitivity(lambda i, q: too_simpl_total(i, q, ud), iu, QU0, gross=lambda i: ud[int(i)][0], names=NAMES_U)
    su.insert(0, 'block', 'U')
    pe = sub[(sub.type == 'ip_simplified') & (sub.employees > 0) & (sub.wage_bill > 0)].sort_values('turnover').reset_index(drop=True)
    ed = [(float(r.turnover), float(r.wage_bill)) for r in pe.itertuples()]
    ie = [int(np.quantile(np.arange(len(pe)), p)) for p in np.arange(0.05, 1.0, 0.1)]
    se = sensitivity(lambda i, q: simpl_employer_tax(i, q, ed), ie, QE0, gross=lambda i: ed[int(i)][0], names=NAMES_E)
    se.insert(0, 'block', 'E')
    sh = property_block()
    sh2 = hh_transport_land_block()
    # I7: у всех КФХ популяции есть работники; субъекты на квантилях оборота (как блоки V, U, E), с фондом оплаты труда и платежами работодателя (НК ст. 731 п. 2)
    pf = sub[(sub.type == 'farm') & (sub.turnover > 0)].sort_values('turnover').reset_index(drop=True)
    fd = [(float(r.turnover), float(r.wage_bill), int(r.employees)) for r in pf.itertuples()]
    jf = [int(np.quantile(np.arange(len(pf)), p)) for p in np.arange(0.05, 1.0, 0.1)]
    sf = sensitivity(lambda i, q: farm_total(fd[int(i)][0], q, fd[int(i)][1], fd[int(i)][2]), jf, QF0, gross=lambda i: fd[int(i)][0], names=NAMES_F)
    sf.insert(0, 'block', 'F')
    df = pd.concat([sw, si, st, sg, stoo, ss, sv, su, se, sf, sh, sh2], ignore_index=True)
    out = ROOT / 'data/results/v3_chuvstvitelnost.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    limits(vat_export=vat_export, vat_excess=vat_excess).to_csv(ROOT / 'data/results/v3_chuvstvitelnost_limits.csv', index=False)
    return df


if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_colwidth', 60)
    d = run()
    for b, g in d.groupby('block'):
        print(b); print(g.sort_values('total_pct', key=abs, ascending=False).drop(columns='block').round(3).to_string(index=False))
