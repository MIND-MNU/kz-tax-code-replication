"""Сравнение форм при одинаковой экономике: услуга стоимостью R за год без затрат (покупатель платит R, без НДС для режимов без НДС).
Показатель: доля R, уходящая в налоги и соцплатежи, и сколько остаётся человеку (чистый доход после налогов).
Форма «найм»: работодатель тратит на работника всего R (зарплата + платежи работодателя), подбирается бисекцией."""
import pathlib
import pandas as pd
from nk import total

ROOT = pathlib.Path(__file__).resolve().parents[1]


PAYMENTS = ('ОПВ', 'ОПВР', 'СО', 'ВОСМС', 'ООСМС')
PENSIONER = frozenset(PAYMENTS)   # Соцкодекс ст. 248 п. 3 пп. 1), п. 6 пп. 1), ст. 243 ч. 2; закон об ОСМС ст. 26 п. 1 пп. 7), ст. 27 п. 3 пп. 1), ст. 28 п. 7 пп. 1)
SN_EMPLOYER = ('general', 'agri', 'ip', 'kfh', 'none')


def _worker(g, months=12, year=2026, exempt=(), pensioner=False, born_before_1975=False, foreigner_temp=False, foreigner_opv='A',
            disability=None, disability12_indefinite=False, osms_exempt_disabled=True, osms_exempt_other=False, base_applied=True,
            hire_month=False, min_object='B', zero_reading='A', sn_employer='general', sn_429=False, ipn_429=False, p=None):
    """Годовая нагрузка найма при зарплате g в месяц (как nk.total.worker, с условиями, которых у total.worker нет; при значениях по умолчанию
    совпадает с total.worker(g) до копейки). Общий расчёт для форм найма этого модуля (пачка p05):
    year: ставка ОПВР по году (Соцкодекс ст. 251 п. 1: 3,5% в 2026, 4,5% в 2027, 5% с 2028; nk.social.contrib.opvr); МЗП и МРП 2026 года.
    exempt: платежи из PAYMENTS, от которых работник (работодатель за него) освобождён; факт задаёт вызывающий (например nk.social.rules.opv_exempt,
      opvr_exempt, so_subject с развилкой Р-28). pensioner: получатель пенсионных выплат пенсионного возраста: все пять (PENSIONER).
    born_before_1975: ОПВР нет (Соцкодекс ст. 248 п. 6 пп. 6)). foreigner_temp: иностранец без постоянного проживания: СО нет (ст. 243 ч. 3),
      ВОСМС нет (закон об ОСМС ст. 14 п. 2 ч. 2), ООСМС платится; ОПВ по развилке Р3.6-4 (docs/v3/razvilki.md): foreigner_opv 'A' платит, 'B' нет.
    disability, disability12_indefinite, osms_exempt_disabled, osms_exempt_other: как в nk.total.worker (вычет НК ст. 404 п. 1, ОСМС ст. 26 п. 1 пп. 12), 13)).
    base_applied: заявление работника о базовом вычете у этого агента (НК ст. 437 п. 2 пп. 1), п. 3); False: вычета нет.
    hire_month: первый месяц это месяц найма: СН с фактического объекта без минимума 14 МРП (НК ст. 556 п. 3 ч. 2).
    min_object: развилка Р-19 (nk.social.contrib.social_tax). zero_reading: развилка Р-36 (nk.social.contrib.employer_cost), месяц без начислений.
    sn_employer: ставка СН по работодателю: 'general' 6% (НК ст. 557 п. 1), 'agri' 1,8% (п. 2), 'ip' 1 МРП (п. 3), 'kfh' 0,3 МРП (п. 4), 'none' не плательщик
      (ст. 722 п. 4 пп. 1)); 'ip' и 'kfh' при доходе 0 СН нет (ст. 556 п. 4 пп. 3)).
    sn_429: весь доход это доход ст. 429, исключаемый из объекта СН (ст. 556 п. 2 пп. 3)). ipn_429: весь доход уменьшает доход у источника (ст. 400 п. 1 пп. 17), ст. 429)."""
    from dataclasses import replace
    from nk.ipn.worker import withhold_year
    from nk.social.contrib import opvr, social_contrib, osms_employer, social_tax
    p = p or total.P
    ex = set(exempt)
    if not ex <= set(PAYMENTS):
        raise ValueError(f'exempt: допустимы {PAYMENTS}, задано {sorted(ex)}')
    if foreigner_opv not in ('A', 'B'):
        raise ValueError(f"foreigner_opv: допустимы 'A', 'B', задано {foreigner_opv!r}")
    if zero_reading not in ('A', 'B'):
        raise ValueError(f"zero_reading: допустимы 'A', 'B', задано {zero_reading!r}")
    if min_object not in ('A', 'B'):
        raise ValueError(f"min_object: допустимы 'A', 'B', задано {min_object!r}")
    if sn_employer not in SN_EMPLOYER:
        raise ValueError(f'sn_employer: допустимы {SN_EMPLOYER}, задано {sn_employer!r}')
    if pensioner:
        ex |= PENSIONER
    if born_before_1975:
        ex.add('ОПВР')
    if disability == 'inv12' and disability12_indefinite:
        ex |= {'ОПВ', 'ОПВР'}                       # Соцкодекс ст. 248 п. 3 пп. 2), п. 6 (как nk.total.worker)
    if foreigner_temp:
        ex.add('СО')
        # закон об ОСМС ст. 14 п. 2 ч. 2 (sources/osms/st_0014.txt строка 21): «Плательщиками взносов не являются иностранцы и лица без гражданства,
        # за исключением лиц, постоянно проживающих ...»: ВОСМС нет (как nk.ipn.worker.vosms(foreigner=True)); ООСМС остаётся (ст. 27 п. 3 исключения нет)
        ex.add('ВОСМС')
        if foreigner_opv == 'B':
            ex.add('ОПВ')
    if (osms_exempt_disabled and total.osms_disability_exempt(disability)) or osms_exempt_other:
        ex |= {'ВОСМС', 'ООСМС'}
    if 'ОПВ' in ex:
        p = replace(p, opv_rate=0.0)
    if 'ВОСМС' in ex:
        p = replace(p, vosms_rate=0.0)
    group = {'inv12': 'inv12', 'inv3': 'other', 'other': 'other'}.get(disability)
    rows = withhold_year([g] * months, p, base_applied=base_applied, social_group=group, monthly_reductions=[g] * months if ipn_429 else None,
                         vosms_exempt='auto' if osms_exempt_disabled else None)     # как nk.total.worker (I11a): False не освобождает ни одну группу
    taxes = {'ИПН': sum(r.ipn_withheld for r in rows), 'ОПВ': sum(r.opv for r in rows), 'ВОСМС': sum(r.vosms for r in rows),
             'ОПВР': 0.0, 'СО': 0.0, 'ООСМС': 0.0, 'СН': 0.0}
    no_obj = g <= 0 and zero_reading == 'B'
    opvr_year = min(year, 2028)   # Соцкодекс ст. 251 п. 1: 5% «с 1 января 2028 года» и далее; nk.social.rules.opvr_rate знает только 2026-2028
    for i in range(months):
        new = hire_month and i == 0
        taxes['ОПВР'] += 0.0 if ('ОПВР' in ex or no_obj) else opvr(g, p, opvr_year)
        taxes['СО'] += 0.0 if ('СО' in ex or no_obj) else social_contrib(g, p)
        taxes['ООСМС'] += 0.0 if 'ООСМС' in ex else osms_employer(g, p)
        if sn_429 or sn_employer == 'none':
            sn = 0.0
        elif sn_employer in ('ip', 'kfh'):
            sn = (1.0 if sn_employer == 'ip' else 0.3) * p.mrp if g > 0 else 0.0
        else:
            sn = social_tax(g, p, new, min_object) * (0.3 if sn_employer == 'agri' else 1.0)   # 1,8% = 6% x 0,3
        taxes['СН'] += sn
    return {'taxes': taxes, 'total': sum(taxes.values()), 'net_to_person': sum(r.net for r in rows)}


def worker_form(R, employer='general', pension_in_tax=True, **kw):
    """Найм: затраты работодателя R = 12 g + ОПВР + СО + ООСМС + СН, зарплата g подбирается бисекцией. kw: условия работника и месяца (_worker).
    employer: вид работодателя для ставки СН (НК ст. 557 п. 1-4; 'general' по умолчанию, 'agri', 'ip', 'kfh', 'none'; см. _worker sn_employer).
    pension_in_tax: развилка Р4.T3-1 (docs/v4/razvilki.md): ОПВ и ОПВР в налоговом клине; True (Б, по умолчанию) считаются в tax; False (А, ОЭСР) нет."""
    lo, hi = 0.0, R
    for _ in range(60):
        g = (lo + hi) / 2
        w = _worker(g, sn_employer=employer, **kw)
        employer_pay = sum(w['taxes'][k] for k in ('ОПВР', 'СО', 'ООСМС', 'СН'))
        if g * 12 + employer_pay > R:
            hi = g
        else:
            lo = g
    w = _worker(lo, sn_employer=employer, **kw)
    t = w['total'] if pension_in_tax else w['total'] - w['taxes']['ОПВ'] - w['taxes']['ОПВР']
    return {'tax': t, 'net': w['net_to_person']}


def _hire_form(R, sn_fn, **kw):
    """Найм при зарплате g в месяц и затратах работодателя R = 12 g + ОПВР + СО + ООСМС + СН (бисекция); СН заменяется функцией sn_fn(g) в год (Б3-60).
    kw: условия работника и месяца (_worker: year, exempt, pensioner, born_before_1975, disability, base_applied, hire_month, min_object, zero_reading и др.)."""
    lo, hi = 0.0, R / 12
    for _ in range(60):
        g = (lo + hi) / 2
        w = _worker(g, **kw)
        employer = sum(w['taxes'][k] for k in ('ОПВР', 'СО', 'ООСМС')) + sn_fn(g, w['taxes']['СН'])
        if g * 12 + employer > R:
            hi = g
        else:
            lo = g
    w = _worker(lo, **kw)
    t = w['total'] - w['taxes']['СН'] + sn_fn(lo, w['taxes']['СН'])
    return {'tax': t, 'net': w['net_to_person']}


def worker_form_ip(R, kfh=False, **kw):
    """Работодатель ИП на ОУР (Б3-60 п. 1): СН за работника 1 МРП в месяц (НК ст. 557 п. 3 абз. 3), вместо 6% (ст. 557 п. 1).
    kfh: ИП - КФХ по деятельности ст. 557 п. 2 (производство и переработка своей сельхозпродукции): 0,3 МРП за работника (ст. 557 п. 4, ст. 558 п. 2 пп. 1)).
    kw: условия работника (_worker)."""
    from nk.ipn.params import Params
    k = 0.3 if kfh else 1.0
    # НК ст. 556 п. 4 пп. 3) (sources/nk/st_0556.txt строка 22): работник, которому не начислялся доход, не объект СН: при g = 0 СН 0
    return _hire_form(R, lambda g, sn: 12 * k * Params().mrp if g > 0 else 0.0, **kw)


def worker_form_simpl(R, employer_income=None, regime=None, transition_no_notice=False, **kw):
    """Работодатель на упрощённой декларации (Б3-60 п. 2): не плательщик СН (НК ст. 722 п. 4 пп. 1)). kw: условия работника (_worker).
    Право работодателя на режим (НК ст. 723): employer_income (доход работодателя за год; None: не проверяется) и regime (dict признаков для
    nk.regimes.rules.simplified_conditions: forbidden_activity (перечень Правительства, вне sources), legal_share_over_25, founder_in_other_regime_entity,
    founder_uses_regime, founder_of_regime_entity, nonprofit, sez_participant, resident, farm_income, is_ip, reading_145 (Р3.9-145) и др.).
    transition_no_notice: НК ст. 840 п. 3: не подал уведомление до 01.03.2026, признаётся на общеустановленном порядке. Режим недоступен: None."""
    if transition_no_notice:
        return None
    if employer_income is not None or regime:
        from nk.regimes.rules import simplified_conditions
        if not simplified_conditions(employer_income or 0.0, **(regime or {})):
            return None
    return _hire_form(R, lambda g, sn: 0.0, **kw)


def _unified(gross, year, exempt, variant, ipn_share_reading):
    """ЕП за месяц: nk.regimes.core.unified_payment и два прочтения, которых там нет: вариант Г Р-11 (variant 'G') и вариант Б Р3.9-174 (ipn_share_reading 'B')."""
    from nk.regimes.core import unified_payment, UNIFIED_SHARES, UNIFIED_RATE
    from nk.social.rules import opvr_rate
    if variant == 'G':
        u = unified_payment(gross, year=year, exempt=exempt, variant='A')
        mzp = 85000
        caps = {'so': 7 * mzp * 0.045, 'vosms': 20 * mzp * 0.02, 'oosms': 40 * mzp * 0.03, 'opv': 50 * mzp * 0.10,
                'opvr': 50 * mzp * opvr_rate(min(max(year, 2026), 2028))}
        parts = {k: min(v, caps[k]) if k in caps else v for k, v in u['parts'].items()}
        withheld = parts['ipn'] + parts['opv'] + parts['vosms']
        tot = sum(parts.values())
        u = {'total': tot, 'ipn_part': parts['ipn'], 'parts': parts, 'withheld_from_worker': withheld, 'employer_own': tot - withheld,
             'net_to_worker': gross - withheld}
    else:
        u = unified_payment(gross, year=year, exempt=exempt, variant=variant)
    if ipn_share_reading == 'B' and exempt:
        y = min(max(year, 2026), 2028)
        sh = UNIFIED_SHARES[y]
        reduced = 1.0 - sum(sh[k] for k in set(exempt))          # ставка после снижения по ст. 822 п. 1 абз. 2, доля от номинальной
        d = u['parts']['ipn'] * (1.0 - reduced)                  # ИПН = доход x сниженная ставка x доля ИПН (вариант Б)
        u = dict(u, total=u['total'] - d, ipn_part=u['ipn_part'] - d, withheld_from_worker=u['withheld_from_worker'] - d,
                 net_to_worker=u['net_to_worker'] + d)
    return u


def worker_form_ep(R, variant=None, year=2026, exempt=(), art26_subpoint=None, osms_reading='A', resident=True, agent=None, month_shares=None, ipn_share_reading='A', with_deadlines=False):
    """Работодатель-агент по единому платежу (Б3-60 п. 3): ст. 820 п. 1, 2, ст. 821, ст. 822 п. 1 (24,8% от дохода работника), доли ст. 822 п. 2, ст. 823 п. 3-4;
    удерживается ИПН, ОПВ, ВОСМС из дохода работника, остальное за счёт работодателя; развилка Р-11 (variant A без потолков, C с потолками).
    year: ставка и доли ЕП по году (ст. 822 п. 1, 2; nk.regimes.core.unified_payment). exempt: доли, от которых работник освобождён (ст. 822 п. 1 абз. 2):
    из ('opv', 'opvr', 'so', 'vosms', 'oosms'); пенсионер (пенсионный возраст ст. 207 Соцкодекса): все пять ('opv', 'opvr', 'so', 'vosms', 'oosms'), как PENSIONER
    в _worker: СО нет по Соцкодексу ст. 243 ч. 2 (sources/social/st_0243.txt:11) «Лица, достигшие возраста, предусмотренного статьей 207 настоящего Кодекса,
    не подлежат обязательному социальному страхованию» (было без 'so', I11a). art26_subpoint: основание закона об ОСМС ст. 26 п. 1 (государство платит
    ВОСМС): доли по nk.regimes.core.unified_osms_exempt, osms_reading развилка Р4.Б28-1. resident=False: доход нерезидента не объект ЕП (ст. 821): None.
    agent: dict признаков для nk.regimes.core.unified_agent_eligible (ст. 820 п. 2); не агент ЕП: None; None: не проверяется.
    month_shares: раскладка годового дохода по 12 месяцам (доли, сумма 1; ст. 824: период месяц, потолки варианта B, C месячные); None: равные месяцы.
    variant 'G' (вариант Г развилки Р-11, docs/razvilki.md, дополнение 10.12.2026): каждая доля не больше «потолок дохода x собственная ставка платежа» (СО 7 МЗП x 4,5%,
    Соцкодекс ст. 244 п. 3; ВОСМС 20 МЗП x 2%; ООСМС 40 МЗП x 3%; ОПВ 50 МЗП x 10%; ОПВР 50 МЗП x ставка ОПВР года); считается здесь (_unified_g), в
    nk.regimes.core.unified_payment варианта нет.
    ipn_share_reading: развилка Р3.9-174 (docs/razvilki.md): 'A' (по умолчанию) доля ИПН ст. 822 п. 2 от номинальной ставки; 'B' от ставки, сниженной по п. 1 абз. 2
    (освобождённый работник); пересчёт здесь, в unified_payment переключателя нет.
    with_deadlines=True: ключ 'deadlines', сроки перечисления по месяцам (ст. 823 п. 5, перенос с нерабочего дня ст. 64 п. 2)."""
    from nk.regimes.core import unified_agent_eligible, unified_osms_exempt, unified_remittance_date
    from nk.core.calendar import next_workday
    if not resident:
        return None
    if agent is not None and not unified_agent_eligible(**agent):
        return None
    ex = tuple(exempt)
    if art26_subpoint is not None:
        ex = tuple(dict.fromkeys(ex + tuple(unified_osms_exempt(art26_subpoint, osms_reading))))
    if variant is None:                                      # I11a: умолчание Р-11 nk.regimes.core.UNIFIED_VARIANT ('B'), было 'A'
        from nk.regimes.core import UNIFIED_VARIANT
        variant = UNIFIED_VARIANT
    if variant not in ('A', 'B', 'C', 'G'):
        raise ValueError(f"variant: допустимы 'A', 'B', 'C', 'G', задано {variant!r}")
    if ipn_share_reading not in ('A', 'B'):
        raise ValueError(f"ipn_share_reading: допустимы 'A', 'B', задано {ipn_share_reading!r}")
    shares = [1 / 12] * 12 if month_shares is None else list(month_shares)
    if len(shares) != 12 or abs(sum(shares) - 1) > 1e-9 or min(shares) < 0:
        raise ValueError('month_shares: 12 неотрицательных долей с суммой 1')

    def year_of(G):
        us = [_unified(G * s, year, ex, variant, ipn_share_reading) for s in shares]   # потолки Р-11 месячные: считаем по месяцам
        return us, sum(G * s + u['employer_own'] for s, u in zip(shares, us))
    lo, hi = 0.0, R
    for _ in range(60):
        G = (lo + hi) / 2
        if year_of(G)[1] > R:
            hi = G
        else:
            lo = G
    us = year_of(lo)[0]
    res = {'tax': sum(u['total'] for u in us), 'net': sum(u['net_to_worker'] for u in us)}
    if with_deadlines:
        res['deadlines'] = [next_workday(unified_remittance_date(year, m)) for m in range(1, 13)]
    return res


def self_form(R, conditions=None):
    """Самозанятый (НК ст. 718-720). conditions (пачка p05): признаки nk.regimes.rules.self_employed_conditions (ст. 718 п. 2: citizen (гражданин РК или кандас),
    allowed_activity (перечень Правительства, вне sources), uses_workers); не выполнены: None. Предел дохода месяца 300 МРП проверяется всегда."""
    m = R / 12
    if m > 1_297_500:
        return None
    if conditions is not None:
        from nk.regimes.rules import self_employed_conditions
        if not self_employed_conditions(month_income=m, **conditions):
            return None
    r = total.self_employed(m)
    return {'tax': r['total'], 'net': R - r['total']}


def ip_simpl(R, ip_base='full', local_rate=None, local_rate_adopted=None, late_decision='void', year=2026, regime=None):
    """ИП на упрощённой декларации без работников. Пачка p05: ip_base развилка Р-7 (nk.total.ip_simplified); ставка маслихата local_rate, local_rate_adopted,
    late_decision (НК ст. 726 ч. 2-4, развилка Р-33, как too_simpl); regime: признаки ст. 723 для nk.regimes.rules.simplified_conditions (is_ip=True; Р3.9-145
    reading_145). Режим недоступен (в том числе доход выше 600 000 МРП, ст. 723 п. 1 пп. 1)): None."""
    from nk.regimes.rules import simplified_conditions, local_rate_726_in_force
    from nk.regimes.core import simplified_year
    if not simplified_conditions(R, **dict({'is_ip': True}, **(regime or {}))):   # НК ст. 723 п. 1 пп. 1): доход за год не более 600 000 МРП (как too_simpl), п. 1, 2
        return None
    r = total.ip_simplified([R / 12] * 12, ip_base=ip_base)
    t = r['total']
    if local_rate is not None and local_rate_adopted is not None and local_rate_726_in_force(local_rate, local_rate_adopted, year, late_decision):
        t += simplified_year([R / 12] * 12, [0.0] * 12, total.P, local_rate)['tax'] - r['taxes']['ИПН (упрощёнка)']
    return {'tax': t, 'net': R - t}


def ip_gen(R, ip_base='full', so_deductible=False, price_includes_vat=False):
    """ИП на общем режиме без расходов. Пачка p05: ip_base (Р-7), so_deductible (Р3.4-1) передаются в nk.total.ip_general; price_includes_vat: см. _vat_in_price."""
    vat = _vat_in_price(R, price_includes_vat)
    r = total.ip_general(R - vat, ip_base=ip_base, so_deductible=so_deductible)
    t = r['total'] + vat
    return {'tax': t, 'net': R - t}


def practice_form(R):
    """Б3-71: лицо, занимающееся частной практикой (НК ст. 394 п. 1, 2: нотариус, судебный исполнитель, адвокат, медиатор): ИПН 9% облагаемой суммы (ст. 363 пп. 2), ст. 405 п. 1 пп. 3),
    ст. 411 п. 1: доход минус вычеты ст. 401 п. 1 (ОПВ, ВОСМС, базовый вычет ст. 403)); СН 2 МРП за себя (ст. 557 п. 3), ОПВ, СО, ВОСМС как у ИП на общем режиме. Без расходов."""
    from nk.ipn.other import ipn_private_practice, private_practice_taxable
    r = total.ip_general(R)
    soc = r['taxes']['ОПВ за себя'] + r['taxes']['ВОСМС за себя']
    tax = r['total'] - r['taxes']['ИПН'] + ipn_private_practice(private_practice_taxable(R, soc))
    return {'tax': tax, 'net': R - tax}


def farm_special(R, ip_base='full', opv_min_mzp=True, exempt=(), members=0, member_base=None, other_income=0.0, other_regime='simpl',
                 adjustments=0.0, land=None, vat_obligation_other=False, import_value=0.0, other_taxes=0.0, year=2026, with_deadlines=False):
    """Б3-66: КФХ на спецрежиме (НК ст. 728-731): ИПН 0,5% объекта (ст. 730), СН и НДС нет (ст. 731 п. 1 пп. 4), 6)); глава платит ОПВ, СО, ВОСМС как ИП (Соцкодекс ст. 248 п. 4 пп. 1))
    при базе 'full' (Р-7, как у ИП на упрощёнке). Без работников.
    Условия (пачка p05):
    ip_base: развилка Р-7 (база ОПВ и СО главы: 'full' весь доход, 'min' 1 МЗП; Соцкодекс ст. 249 п. 1 пп. 2)); opv_min_mzp: право платить ОПВ с 1 МЗП при доходе ниже
    (ст. 249 п. 1 пп. 2) ч. 4; True по умолчанию, прежнее). exempt: платежи главы из ('ОПВ', 'СО', 'ВОСМС'), от которых он освобождён (пенсионный возраст,
    инвалидность 1, 2 группы бессрочно: ст. 248 п. 3; ст. 243 ч. 2; закон об ОСМС ст. 28 п. 7 пп. 1)). members: число членов КФХ от 18 лет (ст. 248 п. 4 пп. 1),
    ст. 245 п. 2 «за себя и членов»), ОПВ 10% и СО 5% с базы member_base в месяц (по умолчанию 1 МЗП).
    other_income: часть R от деятельности вне режима (ст. 728 п. 3, 6; в том числе подакцизная продукция, ст. 729 п. 1): не объект ИПН 0,5%, облагается по
    other_regime: 'simpl' 4% (ст. 726) или 'general' ИПН ИП (ст. 363 пп. 4), без расходов) и СН за себя 2 МРП (ст. 557 п. 3; освобождение ст. 731 п. 1 пп. 4)
    только по деятельности в режиме). adjustments: корректировки объекта ст. 729 (субсидии, экспорт, списанные обязательства, безвозмездно полученное: плюс;
    переданное имущество, возвраты, скидки, двойной учёт: минус; при наличии первичных документов, ст. 729 п. 5); задаёт вызывающий.
    land: {зона 1-4: га} (ст. 728 п. 1, 2; nk.regimes.rules.farm_land_ok): нет участков или площадь сверх предела: режим недоступен, ValueError; None: не проверяется.
    vat_obligation_other или other_income выше порога постановки по НДС (ст. 728 п. 7): обязанность перейти на общеустановленный порядок, ValueError.
    import_value: НДС на импорт 16% платится (ст. 731 п. 1 пп. 6)). other_taxes: налоги вне освобождений ст. 731 п. 1 пп. 1)-3), 5) и п. 2 (земельный налог
    по участкам с нарушением, транспортный и имущественный сверх ст. 563 п. 3 пп. 2), ст. 588 п. 3 пп. 1), плата по деятельности вне режима, ИПН у источника с
    зарплаты): сумму считает вызывающий. with_deadlines: ключ 'deadlines': сроки ИПН (ст. 732 п. 1 пп. 1) 10 ноября, пп. 2) 10 апреля следующего года) и
    декларации (ст. 733 п. 2: 31 марта следующего года) с переносом с нерабочего дня (ст. 64 п. 2)."""
    from nk.social.contrib import ip_self_contrib
    from nk.ipn.other import ipn_ip_general
    P = total.P
    ex = set(exempt)
    if not ex <= {'ОПВ', 'СО', 'ВОСМС'}:
        raise ValueError(f"exempt: допустимы 'ОПВ', 'СО', 'ВОСМС', задано {sorted(ex)}")
    if other_regime not in ('simpl', 'general'):
        raise ValueError(f"other_regime: допустимы 'simpl', 'general', задано {other_regime!r}")
    if land is not None:
        from nk.regimes.rules import farm_land_ok
        if not farm_land_ok(land):
            raise ValueError('режим КФХ недоступен: нет земельных участков или площадь сверх предела зоны (НК ст. 728 п. 1, 2)')
    if vat_obligation_other or other_income > AGRI_VAT_THRESHOLD:
        raise ValueError('режим КФХ недоступен: обязательство по постановке на учёт по НДС по деятельности вне режима (НК ст. 728 п. 7)')
    c = ip_self_contrib(R / 12, P, ip_base, opv_min_mzp=opv_min_mzp)
    soc = sum(0.0 if n in ex else c[k] for k, n in (('opv', 'ОПВ'), ('so', 'СО'), ('osms', 'ВОСМС'))) * 12
    mb = P.mzp if member_base is None else member_base
    soc += members * 12 * (0.10 * mb + 0.05 * min(max(mb, P.mzp), 7 * P.mzp))
    t = (R - other_income + adjustments) * 0.005 + soc + 0.16 * import_value + other_taxes
    if other_income > 0:
        t += 0.04 * other_income if other_regime == 'simpl' else ipn_ip_general(other_income, P) + 2 * P.mrp * 12
    res = {'tax': t, 'net': R - t}
    if with_deadlines:
        import datetime
        from nk.core.calendar import next_workday
        res['deadlines'] = {'ИПН январь-сентябрь': next_workday(datetime.date(year, 11, 10)),
                            'ИПН октябрь-декабрь': next_workday(datetime.date(year + 1, 4, 10)),
                            'декларация': next_workday(datetime.date(year + 1, 3, 31))}
    return res


AGRI_VAT_THRESHOLD = 10_000 * 4325   # НК ст. 99 п. 4 пп. 2): обязательная постановка по НДС выше 10 000 МРП


def agri_vat_credit(R, voluntary=False, mrp_jan1=None, taxable_turnover=None, own_production=True, person='agri_producer', excise_goods=False,
                    separate_accounting=True, foreigner=False, catering=False, coop_service_listed=True, vat_purchases=0.0, mixed_vat=0.0,
                    p1_turnover_share=1.0, excess_carried=0.0, export_share=0.0, turnover_before_registration=0.0):
    """Б3-73: дополнительный зачёт НДС производителя сельхозпродукции, НК ст. 490 п. 1 пп. 1), п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80%; услуга без затрат (допущение модуля):
    НДСрз = 0, хозяйство оставляет 80% x 16% x R = 12,8% R (в доход не входит: ст. 237 п. 2, ст. 239 п. 2). Только при постановке на учёт: при R выше 10 000 МРП обязательной
    (ст. 99 п. 4 пп. 2)), ниже порога при добровольной (ст. 99 п. 1 пп. 1), voluntary=True); заказчик плательщик НДС (как во всей таблице форм).
    Условия (пачка p05): mrp_jan1: МРП на 1 января года (порог 10 000 МРП, ст. 99 п. 4 пп. 2); по умолчанию 2026). taxable_turnover: оборот для порога
    (ст. 99 п. 4 пп. 1): обороты ст. 449 п. 1 пп. 1), 2), без необлагаемого; по умолчанию R).
    Право (ст. 490 п. 1-3, nk.nds.credit_methods.additional_credit_eligible): own_production (п. 1 пп. 1): реализация товаров собственного производства; услуги и
    перепродажа: нет), person ('agri_producer', 'processor_legal_entity', 'agri_cooperative'), excise_goods, separate_accounting (п. 2), foreigner (п. 3:
    иностранец или нерезидент через постоянное учреждение), catering (п. 1 пп. 2): переработчик в общественном питании), coop_service_listed (п. 1 пп. 3):
    услуги кооператива по перечню и членам).
    Расчёт ст. 490 п. 4: НДСобл = 16% x (R x (1 - export_share) - turnover_before_registration) (экспорт по нулевой ставке ст. 503 п. 4; оборот до даты постановки в
    год первого превышения, ст. 99 п. 5, ст. 101 п. 6); НДСрз = vat_purchases + mixed_vat x p1_turnover_share (ст. 490 п. 2, additional_credit_mixed_split);
    НДСпр = excess_carried."""
    from nk.nds.credit_methods import additional_credit, additional_credit_eligible, additional_credit_mixed_split
    thr = AGRI_VAT_THRESHOLD if mrp_jan1 is None else 10_000 * mrp_jan1
    if (R if taxable_turnover is None else taxable_turnover) <= thr and not voluntary:
        return 0.0
    if not own_production or catering or (person == 'agri_cooperative' and not coop_service_listed):
        return 0.0
    if not additional_credit_eligible(person, excise_goods, separate_accounting, foreigner):
        return 0.0
    accrued = 0.16 * max(R * (1 - export_share) - turnover_before_registration, 0.0)
    allowed = vat_purchases + (additional_credit_mixed_split(mixed_vat, p1_turnover_share, 1.0)[0] if mixed_vat else 0.0)
    return additional_credit(accrued, allowed, excess_carried)


def farm_oyr(R, voluntary_vat=False, vat_credit=True, agri_share=1.0, is_farm=True, sn_agri=True, employees=0, mrp_pay=None, income_received=None, **vat_kw):
    """Б3-66: КФХ на общем порядке с доходом только от сельхозпродукции собственного производства: ИПН по ст. 363 пп. 4) с уменьшением на 70% (ст. 363, абзац после таблиц;
    nk.ipn.other.FARM_REDUCTION), СН за себя 0,6 МРП в месяц (ст. 557 п. 4); ОПВ, СО, ВОСМС как у ИП.
    Условия (пачка p05): agri_share: доля облагаемого дохода от сельхозпродукции собственного производства (переработка покупной продукции и иная деятельность
    не входят): уменьшение ИПН на 70% только на эту долю (ст. 363; nk.ipn.other.ipn_ip_general farm_agri_share). is_farm=False: не КФХ, уменьшения нет.
    sn_agri: СН по объектам, связанным с деятельностью ст. 557 п. 2: 0,6 МРП за себя и 0,3 МРП за работника (п. 4); False (иная деятельность): 2 МРП и 1 МРП (п. 3);
    не КФХ: п. 3. employees: число работников (их зарплата и платежи здесь не считаются, только СН за них). mrp_pay: МРП на дату уплаты (ст. 557 п. 3, 4;
    по умолчанию 4 325). Без дохода СН за себя 0 (ст. 556 п. 4 пп. 2)); income_received: полученный доход, если R это прибыль. vat_kw: условия дополнительного зачёта НДС (agri_vat_credit)."""
    from nk.ipn.other import FARM_REDUCTION
    P = total.P
    mrp = P.mrp if mrp_pay is None else mrp_pay
    r = total.ip_general(R)['taxes']
    k_self, k_emp = (0.6, 0.3) if (sn_agri and is_farm) else (2.0, 1.0)
    ipn = r['ИПН'] * (1 - FARM_REDUCTION * agri_share) if is_farm else r['ИПН']
    # СН за себя 0 без дохода: НК ст. 556 п. 4 пп. 2) (st_0556.txt строка 21) «не получали в налоговом периоде доход». income_received: полученный доход
    # (выручка), по умолчанию R; вызывающий, который передаёт в R прибыль (kfh_porog.jump), передаёт выручку: убыток не значит «не получал доход»
    sn = (k_self * mrp * 12 if (R if income_received is None else income_received) > 0 else 0.0) + employees * k_emp * mrp * 12
    vat = agri_vat_credit(R, voluntary_vat, **vat_kw) if vat_credit else 0.0   # Б3-73: ст. 490 п. 4; Б3-80 п. 4: vat_credit=False, если НДС считает вызывающий (kfh_porog.jump)
    t = sum(v for k, v in r.items() if k not in ('ИПН', 'СН')) + ipn + sn - vat
    return {'tax': t, 'net': R - t}


def ip_general_agri(R, voluntary_vat=False):
    """Б3-79 п. 2: ИП на общем режиме, производитель сельхозпродукции (не КФХ): те же налоги, что у ИП ОУР (ip_gen), без уменьшения ИПН на 70% (оно только у КФХ, ст. 363
    абзац после таблиц), с дополнительным зачётом НДС ст. 490 п. 1 пп. 1), п. 4 (agri_vat_credit)."""
    r = ip_gen(R)
    t = r['tax'] - agri_vat_credit(R, voluntary_vat)
    return {'tax': t, 'net': R - t}


def too_agri(R, voluntary_vat=False):
    """Б3-66: ТОО, производитель сельхозпродукции, на общем режиме: КПН 3% (НК ст. 357 п. 2 пп. 1)), дивиденды 5% (ст. 363 пп. 3)); без работников СН 1,8% (ст. 557 п. 2) не возникает."""
    r = total.too_general(R, 0.0, activity='agri')
    t = r['total'] - agri_vat_credit(R, voluntary_vat)   # Б3-73: дополнительный зачёт НДС ст. 490 п. 4 при постановке на учёт
    return {'tax': t, 'net': R - t}


SHAREHOLDERS = ('resident', 'nonresident', 'nonresident_25', 'tax_haven')


def _div_tax(amount, shareholder='resident', other_dividends=0.0, owner_disability=None, owner_deduction=0.0):
    """Налог с дивидендов участнику (общий расчёт форм ТОО, пачка p05). shareholder: 'resident' (по умолчанию): ИПН ст. 363 пп. 3) (5% до 230 000 МРП, 15% сверх);
    'nonresident_25' (нерезидент с долей не менее 25%): та же шкала (ст. 682 п. 1 пп. 6)); 'nonresident' (доля меньше 25%): 15% (ст. 682 п. 1 пп. 5));
    'tax_haven' (зарегистрирован в государстве с льготным налогообложением): 20% (ст. 682 п. 2). Вне перечня: ValueError.
    other_dividends: другие дивиденды резидента за тот же год: порог 230 000 МРП считается по всем (ст. 363 пп. 3)); налог здесь только с прироста.
    owner_disability ('inv12', 'inv3', 'other') и owner_deduction (тенге): социальные вычеты ст. 404 п. 1 уменьшают облагаемый дивиденд у источника (ст. 439 п. 5)."""
    from nk.ipn.other import ipn_dividends
    from nk.ipn.worker import social_deduction
    if shareholder not in SHAREHOLDERS:
        raise ValueError(f'shareholder: допустимы {SHAREHOLDERS}, задано {shareholder!r}')
    a = max(amount, 0.0)
    if shareholder == 'nonresident':
        return 0.15 * a
    if shareholder == 'tax_haven':
        return 0.20 * a
    if shareholder == 'nonresident_25':
        return ipn_dividends(a)
    group = {'inv12': 'inv12', 'inv3': 'other', 'other': 'other', None: None}
    if owner_disability not in group:
        raise ValueError(f"owner_disability: допустимы 'inv12', 'inv3', 'other', None, задано {owner_disability!r}")
    ded = social_deduction(group[owner_disability], total.P) + owner_deduction
    base = max(a - ded, 0.0)
    return ipn_dividends(other_dividends + base) - ipn_dividends(other_dividends)


def _vat_in_price(R, price_includes_vat):
    """НДС, если покупатель платит R вместе с НДС (покупатель не плательщик НДС): при обороте выше порога постановки (НК ст. 101 п. 1, ст. 99 п. 4 пп. 2):
    10 000 МРП) НДС 16/116 R (ст. 503 п. 1) уходит в бюджет. По умолчанию (False) R без НДС, покупатель плательщик, НДС нейтрален (прежнее допущение модуля)."""
    from nk.nds.core import must_register
    return R * 16 / 116 if price_includes_vat and must_register(R) else 0.0


def too_hub(R, year=2026, conforms=True, registered=True, priority_income=None, ip_income=0.0, k=1.0, literal=False,
           info_income=None, info_conditions=None, shareholder='resident', other_dividends=0.0):
    """Б3-81: ТОО, участник «Астана Хаб» (НК ст. 17 п. 1: доля доходов от приоритетных видов ИКТ не менее 90%; перечень видов и условия не в sources), доход R без затрат: КПН уменьшается
    на 100% (ст. 739 п. 1: услуги информатизации пп. 2) с условиями ст. 741 п. 2, объекты ИС пп. 1) на долю K по ст. 740 п. 2, прочие доходы пп. 3); здесь K = 1 и условия выполнены, nk.prefs.hub.hub_kpn), НДС освобождён (ст. 738 п. 1 пп. 3), ст. 474 пп. 34)), прибыль выплачена дивидендами, ИПН 5% (ст. 363 пп. 3):
    у дивидендов освобождения участнику в sources нет). Глава действует до 01.01.2029 (ст. 848 п. 2 пп. 3)); упрощёнка закрыта (ст. 723 п. 2 пп. 6)).
    Условия (пачка p05): участник по ст. 17 п. 1 (nk.kpn.status.astana_hub_participant): registered (пп. 1)), priority_income (доход от приоритетных видов ИКТ;
    None: весь R; доля ниже 90% СГД: не участник, пп. 2)); не участник или conforms=False (ст. 739 п. 4): общий порядок, КПН 20%.
    ip_income, k, literal: доход от ИС, коэффициент взаимосвязи ст. 740 п. 2 и развилка Р2-4-2 (literal True вариант А) в nk.prefs.hub.hub_kpn.
    info_income: {вид услуги ст. 741 п. 1: доход} и info_conditions: {условие ст. 741 п. 2: bool} (nk.prefs.hub.INFO_SERVICES, CONDITIONS); без всех условий
    уменьшения по услугам информатизации нет. Остаток R прочий доход пп. 3). shareholder, other_dividends: см. _div_tax."""
    from nk.prefs.hub import hub_kpn
    from nk.kpn.status import astana_hub_participant
    info = dict(info_income or {})
    participant = astana_hub_participant(registered, R, R if priority_income is None else priority_income, year=year)
    rest = R - ip_income - sum(info.values())
    kpn = hub_kpn(ip_income, k, info, dict(info_conditions or {}), rest, year, conforms=conforms and participant, literal=literal)['to_pay']
    t = kpn + _div_tax(R - kpn, shareholder, other_dividends)
    return {'tax': t, 'net': R - t}


def worker_form_hub(R, year=2026, conforms=True, citizen=True, **kw):
    """Б3-81: найм гражданина РК у участника «Астана Хаб»: доход работника не облагается ИПН у источника (НК ст. 429 пп. 3), ст. 739), остальное как в worker_form: ОПВ, ВОСМС у работника,
    ОПВР, СО и СН у работодателя (ст. 556 п. 2 пп. 3) абзац третий возвращает в объект СН доходы работников-граждан РК: СН платится).
    Б3-95 [блок]: ОСМС нет: Закон об ОСМС ст. 29 п. 1 уменьшает объект отчислений и взносов работника на доходы ст. 400 п. 1 пп. 17) (доходы ст. 429), кроме пп. 2) и 4) ст. 429; пп. 3) (участник «Астана Хаб»)
    в исключение не входит, объект 0: ВОСМС (ст. 28 п. 5) и ООСМС (ст. 27 п. 2) равны 0 (nk.social.contrib.osms_object_worker, Н-31). Срок пп. 3) до 01.01.2029 (ст. 848 п. 2 пп. 3)); расчёт за 2026 год.
    Условия (пачка p05): year: ст. 429 пп. 3) и абзац третий ст. 556 п. 2 пп. 3) действуют до 01.01.2029 (ст. 848 п. 2 пп. 3), nk.core.sunset '429/3'): с 2029 года
    расчёт как worker_form того же года; year задаёт и ставку ОПВР (Соцкодекс ст. 251 п. 1). conforms=False: участник нарушил условия ст. 17, общий порядок
    с начала периода (ст. 739 п. 4): как worker_form. citizen=False: работник не гражданин РК: доход ст. 429 пп. 3) исключается из объекта СН (ст. 556 п. 2 пп. 3)
    абзац третий касается только граждан РК): СН 0. kw: условия работника и месяца (_worker: hire_month, min_object, zero_reading и др.)."""
    from nk.core.sunset import sunset_active
    if not conforms or not sunset_active('429/3', year):
        return worker_form(R, year=year, **kw)
    lo, hi = 0.0, R
    for _ in range(60):      # тот же подбор зарплаты, что в worker_form (затраты работодателя R)
        g = (lo + hi) / 2
        w = _worker(g, year=year, osms_exempt_other=True, ipn_429=True, sn_429=not citizen, **kw)
        if g * 12 + sum(w['taxes'][k] for k in ('ОПВР', 'СО', 'ООСМС', 'СН')) > R:
            hi = g
        else:
            lo = g
    w = _worker(lo, year=year, osms_exempt_other=True, ipn_429=True, sn_429=not citizen, **kw)
    return {'tax': w['total'], 'net': w['net_to_person']}


def too_social(R, year=2026, social_share=1.0, art15_p3_share=0.0, excise_income=0.0, reading='B', nonprofit=False,
               shareholder='resident', other_dividends=0.0):
    """Б3-77: ТОО, осуществляющее деятельность в социальной сфере (НК ст. 15 п. 1: доля доходов от видов п. 2 не менее 90%; п. 2 пп. 1)-9): медицина, образование, наука, спорт, культура и др.):
    КПН 5% за 2026 год (ст. 357 п. 2 пп. 3); с 2027 года 10%), вся прибыль в дивиденды 5% (ст. 363 пп. 3)); без затрат и работников. Не применяющие ст. 330 (НКО по ст. 330 вне формы:
    уменьшение КПН на 100%, дивидендов нет).
    Условия (пачка p05) через nk.kpn.rates.social_org_kpn: year (ставка 5% за 2026, 10% с 2027, ст. 357 п. 2 пп. 3)); social_share: доля СГД от видов деятельности
    ст. 15 п. 2 (с их признаками: лицензия, аккредитация, статус организации культуры и т. п., факт вызывающего); art15_p3_share: доля доходов ст. 15 п. 3,
    считаемых вместе с ними; excise_income > 0: доход от подакцизных товаров, организация не социальная (п. 4); доля ниже 90% (п. 1): ставка 20% (пп. 5)).
    reading: развилка Р3.2-11 ('B' по умолчанию, прежнее: ставка пп. 3) со всего дохода; 'A': только с социальной доли). nonprofit: НКО (ст. 330): при соответствии
    условиям социальной сферы КПН уменьшается на 100%, дивидендов нет. shareholder, other_dividends: см. _div_tax."""
    from nk.kpn.rates import social_org_kpn
    from nk.kpn.status import social_sphere_org
    sp = social_share * R
    kpn = social_org_kpn(R, sp, year, reading, gross_income=R, social_gross=sp, art15_p3_income=art15_p3_share * R, excise_income=excise_income)
    if nonprofit:
        t = 0.0 if social_sphere_org(R, sp, art15_p3_share * R, excise_income) else kpn   # ст. 330: уменьшение на 100% только при условиях социальной сферы
        return {'tax': t, 'net': R - t}
    t = kpn + _div_tax(R - kpn, shareholder, other_dividends)
    return {'tax': t, 'net': R - t}


def too(R, activity='other', distribute_dividends=True, year=2026, other_dividends=0.0, owner_disability=None, owner_deduction=0.0,
        shareholder='resident', director_no_salary=False, zero_reading='A', price_includes_vat=False):
    """ТОО на общем режиме без затрат: КПН (НК ст. 357 п. 2), вся чистая прибыль в дивиденды (ст. 363 пп. 3)).
    Условия (пачка p05): activity: ставка по виду деятельности ст. 357 п. 2 ('other' 20% по умолчанию, 'agri' 3%, 'agri_coop' 6%, 'social' 5% / 10% с 2027 по year,
    'bank', 'casino' 25%; nk.kpn.core.RATES); вне перечня ValueError. distribute_dividends: прибыль распределена (ст. 13 п. 2 пп. 3)); False: дивиденда нет.
    other_dividends, owner_disability, owner_deduction, shareholder: см. _div_tax (ст. 363 пп. 3), ст. 439 п. 5, ст. 404 п. 1, ст. 682).
    director_no_salary: владелец-директор по трудовому договору без начисленной зарплаты; ОПВР и СО с минимума по развилке Р-36 (zero_reading 'A': 12 x (2 975 + 4 250)
    = 86 700, вычитаются из базы КПН, ст. 258 п. 6; 'B': 0). price_includes_vat: см. _vat_in_price."""
    from nk.kpn.core import kpn_year, LossBook, RATES
    if activity not in set(RATES) | {'social'}:
        raise ValueError(f"activity: допустимы {sorted(set(RATES) | {'social'})}, задано {activity!r}")
    vat = _vat_in_price(R, price_includes_vat)
    pay = 0.0
    if director_no_salary:
        pay = _worker(0.0, zero_reading=zero_reading, year=year)['total']
    base = R - vat - pay
    kpn = kpn_year(base, 0.0, 0.0, LossBook(), year=year, activity=activity).kpn
    div = _div_tax(base - kpn, shareholder, other_dividends, owner_disability, owner_deduction) if distribute_dividends and base > 0 else 0.0
    t = vat + pay + kpn + div
    return {'tax': t, 'net': R - t}


def too_simpl(R, expense=0.0, local_rate=None, local_rate_adopted=None, late_decision='void', year=2026, regime=None, farm_income=0.0,
              joint_activity_income=0.0, transition_no_notice=False, shareholder='resident', other_dividends=0.0):
    """ТОО на упрощённой декларации без работников и НДС (Б3-52 п. 1): КПН 4% с дохода (НК ст. 726 ч. 1), СН нет (ст. 722 п. 4 пп. 1)),
    чистая прибыль выплачена дивидендами (ст. 363 пп. 3)). Доступна при доходе до 600 000 МРП (ст. 723 п. 1 пп. 1)); условия п. 2 и перечень Правительства (п. 1 пп. 2))
    не проверяются (не в sources).
    А4-2: expense (по умолчанию 0) это расход ТОО, не уменьшающий налог упрощёнки (КПН 4% с дохода, ст. 726 ч. 1), но уменьшающий чистую прибыль,
    которая выплачивается дивидендами: база дивидендов R - КПН - expense (не ниже 0). Например налог на имущество, ст. 592 п. 2 пп. 2).
    Возвращаемое tax: КПН и ИПН с дивидендов (expense в tax не входит: его считает вызывающий); net: R - КПН - ИПН с дивидендов - expense.
    Условия (пачка p05): local_rate и local_rate_adopted (дата решения): ставка маслихата 2-6% (ст. 726 ч. 2-4), действует по
    nk.regimes.rules.local_rate_726_in_force с развилкой Р-33 (late_decision 'void' по умолчанию: решение после 1 декабря не действует, 4%; 'valid': действует).
    regime: признаки nk.regimes.rules.simplified_conditions (ст. 723 п. 1, 2: resident, forbidden_activity (перечень Правительства, вне sources), legal_share_over_25,
    founder_in_other_regime_entity, founder_uses_regime, nonprofit, sez_participant и др.); farm_income: доход от деятельности в режиме КФХ, в предел не входит.
    joint_activity_income: часть R по договорам о совместной деятельности: режим к ней не применяется (ст. 723 п. 2 пп. 7) «по деятельности»), в предел не входит,
    КПН 20% в общеустановленном порядке (ст. 357 п. 2 пп. 5), без затрат); весь R такой: режима нет, None.
    transition_no_notice: ст. 840 п. 3 (не подал уведомление до 01.03.2026): общеустановленный порядок. Режим недоступен: None.
    shareholder, other_dividends: см. _div_tax."""
    from nk.regimes.rules import simplified_conditions, local_rate_726_in_force
    from nk.regimes.core import simplified_year, SIMPL_RATE
    if transition_no_notice or not simplified_conditions(R, farm_income=farm_income, joint_activity_income=joint_activity_income, **(regime or {})):
        return None
    if R > 0 and joint_activity_income >= R:
        return None
    rate = SIMPL_RATE
    if local_rate is not None and local_rate_adopted is not None and local_rate_726_in_force(local_rate, local_rate_adopted, year, late_decision):
        rate = local_rate
    base = R - joint_activity_income
    kpn = simplified_year([base / 12] * 12, [0.0] * 12, total.P, rate)['tax'] + 0.20 * joint_activity_income
    div = _div_tax(max(R - kpn - expense, 0.0), shareholder, other_dividends)
    return {'tax': kpn + div, 'net': R - kpn - div - expense}


def gph_form(R, months=12):
    """Физлицо по договору ГПХ с налоговым агентом, без ИП (Б3-52 п. 2): заказчик платит R за год ровными месяцами.
    У источника: ОПВ 10% (Соцкодекс ст. 248 п. 2 пп. 2), ст. 249 п. 1 пп. 1)), ВОСМС 2% от дохода месяца, не более 20 МЗП (ОСМС ст. 28 п. 1, ст. 29 п. 2),
    СО 5% от дохода минус ОПВ, до 7 МЗП (Соцкодекс ст. 245 п. 3, ст. 244; nk.social.rules.so_gph); объект ВОСМС и СО уменьшается только на доходы ст. 400 п. 1 НК (освобождённые), базового вычета 30 МРП там нет (Б3-55 п. 1);
    ИПН 10% с дохода минус ОПВ, ВОСМС, СО (ст. 402) и 30 МРП (ст. 403, ст. 437 п. 3)
    по шкале ст. 363 пп. 1). У заказчика ОПВР, ООСМС, СН не начисляются: эти нормы привязаны к «работнику» (Соцкодекс ст. 251 п. 1, ОСМС ст. 27, НК ст. 556 п. 1 пп. 1), ст. 426
    «доход работника от работодателя»), для ГПХ нормы платежа заказчика нет (пробел, Н3.2-9, допущение модели)."""
    from nk.ipn.params import Params
    from nk.ipn.worker import opv, vosms, ipn_scale
    from nk.social.rules import so_gph
    p = Params()
    g = R / months
    ded = p.base_deduction_month_mrp * p.mrp
    o = opv(g, p)
    v = p.vosms_rate * min(g, p.vosms_cap_mzp * p.mzp)
    so = so_gph(g, o, 0.0, p)
    ipn = ipn_scale(max(g - o - v - so - ded, 0.0) * months, p) / months
    t = (o + v + so + ipn) * months
    return {'tax': t, 'net': R - t}


FORMS = {'найм': worker_form, 'самозанятый': self_form, 'ИП упрощёнка': ip_simpl, 'ИП общий': ip_gen, 'ТОО с дивидендами': too}


def table(grid=(1e6, 3e6, 6e6, 12e6, 24e6, 40e6, 60e6, 100e6, 300e6, 1e9), form_kw=None):
    """Таблица форм FORMS по сетке R. form_kw (пачка p05): {название формы: dict параметров}, передаются функции формы, например
    {'найм': {'year': 2027, 'born_before_1975': True}, 'самозанятый': {'conditions': {'citizen': False, 'allowed_activity': True, 'uses_workers': False}},
    'ИП упрощёнка': {'ip_base': 'min', 'local_rate': 0.02, 'local_rate_adopted': date(2025, 11, 1), 'regime': {...}},
    'ИП общий': {'so_deductible': True, 'price_includes_vat': True}, 'ТОО с дивидендами': {'activity': 'social'}}. Название вне FORMS: ValueError."""
    kw = form_kw or {}
    if not set(kw) <= set(FORMS):
        raise ValueError(f'form_kw: формы {sorted(FORMS)}, задано {sorted(kw)}')
    rows = []
    for R in grid:
        for name, f in FORMS.items():
            r = f(R, **kw.get(name, {}))
            rows.append({'R': R, 'форма': name, 'доступна': r is not None,
                         'налоги': None if r is None else r['tax'], 'остаётся': None if r is None else r['net'],
                         'доля налогов': None if r is None else r['tax'] / R})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    t = table(); out = ROOT / 'data/results'; out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / 'forms_comparison.csv', index=False)
    print(t.pivot(index='R', columns='форма', values='доля налогов').round(3))
