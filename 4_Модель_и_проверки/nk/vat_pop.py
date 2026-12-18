"""НДС по популяции: нагрузка на тенге добавленной стоимости и выгода дробления у порога (НК ст. 99 п. 4, 502, 503).
Закупки у поставщиков с НДС: purchases = оборот - прибыль - оплата труда (остальное). НДС в закупках 16% сверху (цены без НДС)."""
import pathlib
import pandas as pd
from nk.population.generator import subjects
from nk.nds.core import reg_threshold, vat_period
from nk.admin.vat_refund import refundable_excess, CONSTANT_SALES_SHARE
from nk.regimes.core import SIMPL_LIMIT_MRP
from nk.ipn.worker import opv, vosms
from nk.social.sn import object_employer, sn_employer, sn_ip

MRP = 4325

ROOT = pathlib.Path(__file__).resolve().parents[1]

# W1-A: два допущения о НДС экспортёров, которых нет в данных популяции (столбец export_turnover есть, признаков подтверждения экспорта и требования возврата нет).
# Используются в nk/vat_pop.py::analyse, nk/analysis/nagruzka.py::subject_row, nk/analysis/poisk.py (перебор форм).
VAT_EXPORT = 'confirmed'   # 'confirmed': экспорт подтверждён (НК ст. 467 п. 1, 2, st_0467.txt:2-13; ст. 503 п. 4 ч. 1, st_0503.txt:11): нулевая ставка;
#                            'unconfirmed': не подтверждён (ст. 503 п. 4 ч. 2, st_0503.txt:12): ставка п. 1, 16 % на весь оборот (прежний расчёт)
VAT_EXCESS = 'carry'       # превышение зачёта над начисленным: 'carry' зачитывается в счёт предстоящих платежей (ст. 510 п. 1, st_0510.txt:2), в нагрузку max(к уплате, 0);
#                            'refund' возвращается плательщику с оборотом по нулевой ставке (ст. 125 п. 2 пп. 1), st_0125.txt:4) в пределах ст. 126 п. 1 (st_0126.txt:2-4)
# I11a п. 16 (вердикт аудита по Н-20): кто несёт НДС с оборота при сравнении путей (плательщик против неплательщика: дробление, упрощёнка, форма без НДС).
# 'seller' (допущение модели): цена продажи та же, НДС с оборота платит продавец из выручки; 'buyer': НДС сверху цены, платит покупатель (продавец его только перечисляет).
# НДС в цене закупок (0,16 x закупки, сверху цены поставщика) платится поставщику во всех путях: у плательщика он возвращается зачётом (НК ст. 502 п. 1),
# поэтому денежный НДС пути: плательщик 0,16 x P + НДС к уплате (= 0,16 x (оборот - экспорт) при seller, 0 при buyer, если зачёт не больше начисленного),
# неплательщик 0,16 x P. Вывод: docs/v5/yadro/i11a.md, раздел 16.
VAT_BEARER = 'seller'
VAT_BEARERS = ('seller', 'buyer')
EXPORT_MODES = ('confirmed', 'unconfirmed')
EXCESS_MODES = ('carry', 'refund')


def subject_vat(turnover: float, export: float, credit: float, export_mode: str | None = None, excess_mode: str | None = None,
                reduced: float = 0.0, press: float = 0.0) -> dict:
    """НДС плательщика за год с выделением экспорта (W1-A). turnover: весь оборот без НДС, export: экспорт в его составе (export_turnover), credit: НДС, относимый в зачёт.
    export_mode (по умолчанию VAT_EXPORT): 'confirmed' экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1), 'unconfirmed' весь оборот по 16 % (ст. 503 п. 4 ч. 2).
    excess_mode (по умолчанию VAT_EXCESS): 'carry' превышение переносится (ст. 510 п. 1), 'refund' возвращается (ст. 125 п. 2 пп. 1)).
    Сумма возврата по ст. 126 п. 1: при постоянной реализации по нулевой ставке вся сумма превышения (пп. 1)), при непостоянной часть зачёта по товарам, работам,
    услугам для оборота по нулевой ставке (пп. 2)), не больше превышения (nk.admin.vat_refund.refundable_excess). Допущения годовой модели: доля экспорта одна во всех
    налоговых периодах года и предыдущих (постоянная реализация ст. 126 п. 2: доля не ниже 70 % в трёх последовательных периодах сводится к доле года не ниже 70 %);
    зачёт по закупкам для экспорта пропорционален доле экспорта в обороте (раздельного учёта в популяции нет). Ограничения ст. 125 п. 3 по полям популяции не проверяются.
    Возвращает: accrued (начислено), payable (начислено минус зачёт, < 0 превышение), refundable (возврат при 'refund', считается при любом excess_mode),
    refund (возврат по выбранному excess_mode), excess_carried (переносимое превышение), burden (в нагрузку года: max(payable, 0) - refund)."""
    export_mode = export_mode or VAT_EXPORT
    excess_mode = excess_mode or VAT_EXCESS
    if export_mode not in EXPORT_MODES:
        raise ValueError(f'export_mode: {export_mode!r}, допустимо {EXPORT_MODES}')
    if excess_mode not in EXCESS_MODES:
        raise ValueError(f'excess_mode: {excess_mode!r}, допустимо {EXCESS_MODES}')
    x = export if export == export else 0.0                     # NaN в строке: экспорта нет
    if reduced < 0 or press < 0 or reduced + press > turnover - min(max(x, 0.0), max(turnover, 0.0)) + 1e-6:
        raise ValueError(f'reduced + press: от 0 до оборота без экспорта, получено {reduced!r} + {press!r}')
    x = min(max(x, 0.0), max(turnover, 0.0)) if export_mode == 'confirmed' else 0.0
    r = vat_period(turnover_std=turnover - x - reduced - press, turnover_reduced=reduced, turnover_press=press, turnover_zero=x, credit=credit)
    excess = max(-r.payable, 0.0)
    refundable = 0.0
    if x > 0 and excess > 0:                                    # ст. 125 п. 2 пп. 1): возврат только плательщику с оборотом по нулевой ставке
        share = x / turnover
        refundable = refundable_excess(excess, r.credit_allowed * share, constant=share >= CONSTANT_SALES_SHARE)
    refund = refundable if excess_mode == 'refund' else 0.0
    return {'accrued': r.accrued, 'payable': r.payable, 'refundable': refundable, 'refund': refund, 'excess_carried': excess - refund,
            'burden': max(r.payable, 0.0) - refund}


SUBJECT_TYPES = ('self_employed', 'ip_simplified', 'ip_general', 'too_simplified', 'too_general_small', 'too_general_medium',
                 'too_general_large', 'farm')          # виды субъектов генератора nk/population/generator.py
FARM_REGIMES = ('special', 'general')


def social_tax_year(row, foreign_staff_expense: float = 0.0, exempt_429: float = 0.0, exempt_429_sub: int | None = None,
                    employee_citizen_rk: bool = False, exempt_681_12: float = 0.0, hire_or_dismiss_months=0,
                    suspended_months: int = 0, agri: bool | None = None, farm_regime: str = 'special',
                    wages_month: list | None = None) -> float:
    """Социальный налог за год. row: type, employees, wage_bill (за год), turnover (за год; нет поля: доход есть).
    ЮЛ общего режима (too_general_*): 6 % (НК ст. 557 п. 1) от объекта ст. 556 п. 1-3 (доход работника минус ОПВ и ВОСМС, от 1 тг до 14 МРП
    считается от 14 МРП) по каждому работнику в месяц; без wages_month по среднему работнику wage_bill / employees / 12.
    ИП общего режима: 2 МРП за себя и 1 МРП за работника в месяц (ст. 557 п. 3, ст. 556 п. 4).
    Не плательщики (ст. 555 п. 2 пп. 1), sources/nk/st_0555.txt:9-12): упрощённая декларация (ip_simplified, too_simplified; ст. 722 п. 4 пп. 1)),
    самозанятый: 0. Вид вне SUBJECT_TYPES: ValueError.
    Параметры-факты (по умолчанию прежний расчёт; популяция их не задаёт):
    foreign_staff_expense: расходы налогового агента за год по доходам иностранного персонала (ст. 556 п. 1 пп. 2), st_0556.txt:4), входят в объект ЮЛ;
    exempt_429, exempt_429_sub, employee_citizen_rk: доход по ст. 429 в месяц на работника и подпункт (ст. 556 п. 2 пп. 3), st_0556.txt:9-13,
      отбор подпунктов в nk.social.sn.object_employer); exempt_681_12: доход по ст. 681 пп. 12) в месяц на работника (ст. 556 п. 2 пп. 4), st_0556.txt:14);
    hire_or_dismiss_months: число работнико-месяцев найма или увольнения за год, в них минимум 14 МРП не применяется (ст. 556 п. 3 ч. 2, st_0556.txt:15);
      при wages_month список того же размера (месяцев на каждого работника);
    suspended_months: месяцы приостановления отчётности ИП (ст. 117), сам ИП в них не объект (ст. 556 п. 4 пп. 1), st_0556.txt:20);
    agri: объекты связаны с деятельностью ст. 557 п. 2 (st_0557.txt:3-5, сельхозпродукция собственного производства и её переработка):
      ЮЛ 1,8 %, КФХ 0,6 и 0,3 МРП (п. 4); None: False, у farm True;
    farm_regime (только farm): 'special' (по умолчанию, популяция: КФХ на спецрежиме) не плательщик по деятельности режима (ст. 555 п. 2 пп. 1),
      ст. 731 п. 1 пп. 4)): 0; 'general' общеустановленный порядок: ставки ИП (ст. 557 п. 3, по сельхоздеятельности п. 4);
    wages_month: начисленный доход каждого работника в месяц (распределения в популяции нет): объект, минимум 14 МРП и пределы ОПВ и ВОСМС по каждому.
    ИП: доход за год 0 (turnover = 0) сам не объект (ст. 556 п. 4 пп. 2)); фонд оплаты 0: работники не объект (пп. 3))."""
    t = row.type
    if t not in SUBJECT_TYPES:
        raise ValueError(f'type: {t!r}, допустимо {SUBJECT_TYPES}')
    if farm_regime not in FARM_REGIMES:
        raise ValueError(f'farm_regime: {farm_regime!r}, допустимо {FARM_REGIMES}')
    if t in ('self_employed', 'ip_simplified', 'too_simplified'):   # НК ст. 555 п. 2 пп. 1), ст. 722 п. 4 пп. 1)
        return 0.0
    if t == 'farm' and farm_regime == 'special':                    # НК ст. 555 п. 2 пп. 1), ст. 731 п. 1 пп. 4) (st_0731.txt:6)
        return 0.0
    agri = (t == 'farm') if agri is None else agri
    n = int(row.employees)
    if t.startswith('too'):
        def per_worker(g, months, hd):                              # hd: месяцев найма или увольнения из months
            ob = lambda h: object_employer(g, opv(g), vosms(g), exempt_429=exempt_429, exempt_681_12=exempt_681_12,
                                           hire_or_dismiss_month=h, exempt_429_sub=exempt_429_sub, employee_citizen_rk=employee_citizen_rk)
            return (months - hd) * sn_employer(ob(False), agri=agri) + hd * sn_employer(ob(True), agri=agri)
        total = sn_employer(foreign_staff_expense, agri=agri)       # НК ст. 556 п. 1 пп. 2): расходы по иностранному персоналу (годовые)
        if wages_month is not None:                                 # по каждому работнику (ст. 556 п. 3, СК ст. 249 п. 1 пп. 1))
            hd = hire_or_dismiss_months if isinstance(hire_or_dismiss_months, (list, tuple)) else [0] * len(wages_month)
            if len(hd) != len(wages_month) or (not isinstance(hire_or_dismiss_months, (list, tuple)) and hire_or_dismiss_months):
                raise ValueError('hire_or_dismiss_months при wages_month: список месяцев на каждого работника')
            return total + sum(per_worker(g, 12, h) for g, h in zip(wages_month, hd))
        if n <= 0:
            return total
        g = row.wage_bill / n / 12
        return total + per_worker(g, 12 * n, int(hire_or_dismiss_months))
    # ИП и КФХ на общеустановленном порядке: ст. 556 п. 4, ст. 557 п. 3-4
    inc = getattr(row, 'turnover', None)
    self_income = True if inc is None or inc != inc else float(inc) > 0           # пп. 2): доход за год 0
    nw = n if float(row.wage_bill) > 0 else 0                                       # пп. 3): работникам доход не начислялся
    if not 0 <= suspended_months <= 12:
        raise ValueError(f'suspended_months: от 0 до 12, получено {suspended_months!r}')
    return (suspended_months * sn_ip(employees_with_income=nw, self_has_income=self_income, farm_agri=agri, suspended=True)
            + (12 - suspended_months) * sn_ip(employees_with_income=nw, self_has_income=self_income, farm_agri=agri))


FIRST_YEAR_STARTS = ('month', 'day')
SPLIT_SECOND = ('legal', 'ip')


def _first_year_share(turnover: float, thr: float, start: str) -> float:
    """Доля года, в которой плательщик НДС, в год постановки при равномерном обороте. Оборот для порога нарастающим итогом с 1 января (НК ст. 101 п. 2
    пп. 4), sources/nk/st_0101.txt:7; ст. 99 п. 4 пп. 1)), заявление не позднее пяти рабочих дней со дня превышения (ст. 101 п. 3, st_0101.txt:8),
    постановка с даты заявления (ст. 99 п. 5, sources/nk/st_0099.txt:16). Дата заявления в пределах пяти рабочих дней нормой не определена:
    'day' (по умолчанию с I11a, было 'month'): со дня превышения (доля 1 - порог / оборот), начало в пределах срока ст. 101 п. 3 (позднее начало, на пятый
    рабочий день, меняет долю меньше чем на 7 / 365); 'month' (переключатель): с 1-го числа месяца, следующего за месяцем превышения: начало может уйти за
    пять рабочих дней ст. 101 п. 3, учёт по такой дате норме не соответствует (оставлен для воспроизведения прежних чисел)."""
    if start == 'day':
        return max(1.0 - thr / turnover, 0.0)
    m = int(thr // (turnover / 12)) + 1                       # месяц, в котором оборот нарастающим итогом превышает порог
    return max(12 - m, 0) / 12


def analyse(vat_export: str | None = None, vat_excess: str | None = None, vat_reduced: dict | None = None, vat_press: dict | None = None,
            vat_first_year=(), first_year_start: str = 'day', simpl_rate: float = 0.04, simpl_banned=(), split_second: str = 'legal',
            vat_bearer: str | None = None):
    """W1-A: vat_payable считается с выделением экспорта по vat_export (VAT_EXPORT, 'confirmed': экспорт по нулевой ставке, НК ст. 503 п. 4), столбцы второго варианта:
    vat_payable_unconfirmed (экспорт не подтверждён, 16 % на весь оборот, прежний расчёт), vat_refund_excess (возврат превышения при 'refund', ст. 125 п. 2 пп. 1), ст. 126 п. 1),
    vat_excess_carried (перенос по ст. 510 п. 1 при выбранном vat_excess). Нагрузка кандидатов на дробление: vat_burden = max(vat_payable, 0) минус возврат при 'refund'.
    Порог постановки (ст. 99 п. 4 пп. 1): обороты ст. 449 п. 1 пп. 1), 2)) экспорт включает: оборот по нулевой ставке облагаемый, местом реализации товара
    признаётся РК, если транспортировка начинается в РК (ст. 449 п. 1 пп. 1), ст. 450 пп. 2), ст. 459 п. 1 пп. 1)).
    Параметры-факты по субъектам (ключ: индекс субъекта; в популяции признаков нет, по умолчанию прежний расчёт):
    vat_reduced {индекс: доля}: доля оборота без экспорта по сниженной ставке ст. 503 п. 2 (5 % в 2026 году; перечень Правительства по пп. 1) в sources нет);
    vat_press {индекс: доля}: доля оборота без экспорта по печатным изданиям, 10 % (ст. 503 п. 3);
    vat_first_year (True: все плательщики, или набор индексов): год постановки (ст. 101 п. 2-3, ст. 99 п. 5): НДС только за часть года после постановки
      (_first_year_share, first_year_start 'day' по умолчанию с I11a, 'month' переключателем), в месяцы до постановки НДС в закупках без зачёта (столбец vat_embedded_before_reg);
    simpl_rate: ставка упрощённой декларации с решением маслихата (ст. 726 ч. 2, sources/nk/st_0726.txt:3: 4 % понижается или повышается не более чем на 50 %,
      от 0,02 до 0,06; вне ValueError);
    simpl_banned (набор индексов): упрощёнка запрещена (ст. 723 п. 2, sources/nk/st_0723.txt:8-15, например доля участия ЮЛ более 25 %; или вид деятельности
      из перечня Правительства ст. 723 п. 1 пп. 2), которого в sources нет);
    split_second: вид второй части при дроблении: 'legal' (по умолчанию, ЮЛ: СН один, работники те же) или 'ip' (ИП: сам объект СН, ст. 556 п. 4,
      ещё 2 МРП в месяц за себя по ст. 557 п. 3).
    vat_bearer (None: VAT_BEARER = 'seller'): кто несёт НДС с оборота (I11a п. 16). Все пути считаются с НДС в цене закупок purchase_vat = 0,16 x закупки
    (платится поставщику в любом пути; было: только в путях без НДС, а в общем режиме нет, отчего зачёт вычитался дважды: экономия 0,16 x (T - 2P)).
    Общий режим: purchase_vat + vat_burden (vat_embedded_before_reg входит в purchase_vat: до постановки зачёта нет, ст. 99 п. 5), при 'buyer' минус vat_accrued
    (НДС с оборота получен с покупателя). saving = НДС общего режима - НДС дробления = vat_burden (seller) или vat_burden - vat_accrued (buyer: -0,16 x P без экспорта)."""
    vat_bearer = vat_bearer or VAT_BEARER
    for k, v in (('first_year_start', first_year_start), ('split_second', split_second), ('vat_bearer', vat_bearer)):
        allowed = {'first_year_start': FIRST_YEAR_STARTS, 'split_second': SPLIT_SECOND, 'vat_bearer': VAT_BEARERS}[k]
        if v not in allowed:
            raise ValueError(f'{k}: {v!r}, допустимо {allowed}')
    if not 0.02 - 1e-12 <= simpl_rate <= 0.06 + 1e-12:              # НК ст. 726 ч. 2: 4 % +/- 50 %
        raise ValueError(f'simpl_rate: от 0,02 до 0,06 (НК ст. 726), получено {simpl_rate!r}')
    vat_reduced, vat_press = vat_reduced or {}, vat_press or {}
    s = subjects()
    s['purchases'] = (s.turnover - s.profit_before_tax - s.wage_bill).clip(lower=0)
    s['value_added'] = (s.turnover - s.purchases).clip(lower=0)
    thr = reg_threshold()
    reg = s.turnover > thr
    gen = ~s.type.isin(['self_employed', 'ip_simplified', 'too_simplified', 'farm'])
    s['vat_registered'] = reg & gen
    for c in ('vat_payable', 'vat_payable_unconfirmed', 'vat_refund_excess', 'vat_excess_carried', 'vat_burden', 'vat_embedded_before_reg', 'vat_accrued'):
        s[c] = 0.0
    s['vat_year_share'] = 1.0
    for i in s.index[s.vat_registered]:
        # W1-A: экспорт (export_turnover) по нулевой ставке, НК ст. 467 п. 1 (st_0467.txt:2), ст. 503 п. 4 (st_0503.txt:11); прежде весь оборот шёл по 16 %
        T, x = s.at[i, 'turnover'], s.at[i, 'export_turnover']
        k = _first_year_share(T, thr, first_year_start) if (vat_first_year is True or (vat_first_year is not False and i in vat_first_year)) else 1.0
        s.at[i, 'vat_year_share'] = k
        s.at[i, 'vat_embedded_before_reg'] = (1 - k) * 0.16 * s.at[i, 'purchases']      # до постановки зачёта нет (ст. 99 п. 5)
        a = (k * T, k * (x if x == x else 0.0), k * 0.16 * s.at[i, 'purchases'])
        dom = k * T - k * (x if x == x else 0.0)                     # оборот без экспорта: доли ст. 503 п. 2, 3 от него
        rp = dict(reduced=dom * vat_reduced.get(i, 0.0), press=dom * vat_press.get(i, 0.0))
        v = subject_vat(*a, export_mode=vat_export, excess_mode=vat_excess, **rp)
        s.at[i, 'vat_payable'] = v['payable']
        s.at[i, 'vat_payable_unconfirmed'] = subject_vat(*a, export_mode='unconfirmed', excess_mode=vat_excess, **rp)['payable']
        s.at[i, 'vat_refund_excess'] = v['refundable']
        s.at[i, 'vat_excess_carried'] = v['excess_carried']
        s.at[i, 'vat_burden'] = v['burden']
        s.at[i, 'vat_accrued'] = v['accrued']
    s['vat_per_va'] = (s.vat_payable / s.value_added).where(s.value_added > 0)
    # дробление: оборот в [порог, 2 x порог], общий режим, делится на две части ниже порога
    cand = s[gen & (s.turnover > thr) & (s.turnover <= 2 * thr)].copy()
    cand['embedded_vat_if_split'] = 0.16 * cand.purchases        # НДС в закупках без зачёта (оба юрлица ниже порога)
    cand['purchase_vat'] = 0.16 * cand.purchases                 # I11a п. 16: НДС в цене закупок, платится поставщику в любом пути
    # НДС общего режима: поставщику purchase_vat, в бюджет vat_burden (W1-A: превышение зачёта при 'carry' переносится, ст. 510 п. 1); при 'buyer' НДС с оборота
    # (vat_accrued) получен с покупателя. vat_embedded_before_reg (до постановки) уже внутри purchase_vat.
    cand['vat_general'] = cand.purchase_vat + cand.vat_burden - (cand.vat_accrued if vat_bearer == 'buyer' else 0.0)
    cand['saving'] = cand.vat_general - cand.embedded_vat_if_split    # было: vat_burden + vat_embedded_before_reg - 0,16 x P (зачёт вычитался дважды)
    # Н-20 после аудита А-21: третий путь, переход на упрощёнку (НК ст. 722 п. 4 пп. 2): не плательщик НДС; ст. 723 п. 1 пп. 1): предел 600 000 МРП)
    income_rate = cand.type.map(lambda t: 0.20 if t.startswith('too') else 0.10)           # КПН 20% (ст. 357) или ИПН 10% (ст. 363 пп. 4))
    # W1-B: убыток прошлых лет (loss_prior_periods) уменьшает базу в пределах дохода года: ТОО НК ст. 339 п. 1 (sources/nk/st_0339.txt:2),
    # ИП ст. 393 п. 1 (sources/nk/st_0393.txt:7); решение владельца: срок переноса десять лет считается соблюдённым
    cand['income_tax_general'] = income_rate * (cand.profit_before_tax - cand.loss_prior_periods.fillna(0.0).clip(lower=0)).clip(lower=0)
    cand['social_tax'] = cand.apply(social_tax_year, axis=1)   # общий режим и дробление (две части: один СН, работники те же); упрощёнка без СН
    cand['total_general'] = cand.vat_general + cand.income_tax_general + cand.social_tax     # было: vat_burden + vat_embedded_before_reg (без НДС в закупках)
    # вторая часть ИП: сам плательщик объект СН (НК ст. 556 п. 4, st_0556.txt:17), 2 МРП в месяц (ст. 557 п. 3, st_0557.txt:7)
    split_self_sn = 12 * sn_ip() if split_second == 'ip' else 0.0
    cand['total_split'] = cand.embedded_vat_if_split + cand.income_tax_general + cand.social_tax + split_self_sn
    # запреты ст. 723 п. 2 и перечень ст. 723 п. 1 пп. 2): в популяции признаков нет, передаются simpl_banned
    cand['simpl_open'] = (cand.turnover <= SIMPL_LIMIT_MRP * MRP) & ~cand.index.isin(list(simpl_banned))
    cand['total_simplified'] = (cand.embedded_vat_if_split + simpl_rate * cand.turnover).where(cand.simpl_open)   # НК ст. 726
    best = cand[['total_general', 'total_split', 'total_simplified']].idxmin(axis=1)
    cand['best_option'] = best.str.replace('total_', '')
    return s, cand


if __name__ == '__main__':
    s, c = analyse()
    out = ROOT / 'data/results'
    s.to_csv(out / 'subjects_vat.csv', index=False); c.to_csv(out / 'splitting_candidates.csv', index=False)
    print('плательщиков НДС:', int(s.vat_registered.sum()), 'из', len(s))
    r = s[s.vat_registered]
    print('НДС / оборот у плательщиков, медиана:', round((r.vat_payable / r.turnover).median(), 4), ' НДС / добавленная стоимость:', round(r.vat_per_va.median(), 4))
    print('лучший вариант у кандидатов:', c.best_option.value_counts().to_dict())
    print('кандидатов на дробление:', len(c), 'выгодно:', int((c.saving > 0).sum()), 'экономия всего, млн тг:', round(c[c.saving > 0].saving.sum() / 1e6, 1))
