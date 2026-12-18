"""Этап 11, п. 11.15: перебор законных вариантов для каждого субъекта, цель: минимум годовой нагрузки владельца и бизнеса.

Нагрузка сравнивается только по налогам, которые зависят от выбора. Удержания из дохода наёмных работников (ИПН, ОПВ, ВОСМС) одинаковы во всех вариантах
и не входят. Платежи работодателя за работников (ОПВР, СО, ООСМС, у ТОО общего режима СН 6 %) входят в каждый вариант (W1-B): их считает та же функция,
что и главный прогон, nk.run.employer_payments (СН зависит от формы: НК ст. 555 п. 2 пп. 1), ст. 557 п. 1, п. 3). Допущения (приблизительно, помечены в выводе):
 - НДС с точки зрения субъекта: плательщик несёт НДС с добавленной стоимости (как в nk/vat_pop.py), неплательщик несёт НДС в закупках
   (16% закупок у плательщиков), так сохранено соглашение первой волны;
 - ограничения по виду деятельности (запрещённые виды ст. 723 п. 2, разрешённые виды самозанятых ст. 718) по популяции не проверяются:
   вывод «доступно» значит «по размеру и числу работников»;
 - дробление: части принадлежат разным лицам (разные ИП членов семьи или разные ТОО); одно лицо не может иметь двух ИП;
 - выплата владельцу: зарплата (облагается как у работника) или дивиденды, перебор долей;
 - один год, без переходных правил.
Каждый вариант: функция (T, pbt, W, n) -> (нагрузка, нормы)."""
import math
import numpy as np
import pandas as pd
from types import SimpleNamespace
from nk import total
from nk.ipn.params import Params
from nk.nds.core import reg_threshold, vat_period
from nk.regimes.core import SIMPL_LIMIT_MRP, simplified_year, farm_regime_tax
from nk.run import employer_payments, EMPLOYER_SUFFIX
from nk.vat_pop import subject_vat
from nk import vat_pop

P = Params()
MRP, MZP = P.mrp, P.mzp
THR_VAT = reg_threshold(P)                 # НК ст. 99 п. 4 пп. 2): 10 000 МРП
SELF_LIM = 300 * MRP * 12                  # НК ст. 718 п. 2 пп. 3): доход месяца до 300 МРП (по среднему месяцу)
SIMPL_LIM = SIMPL_LIMIT_MRP * MRP          # НК ст. 723 п. 1 пп. 1)
EMPLOYER = ('ОПВР', 'СО', 'ООСМС', 'СН')
IP_BASE = 'full'    # развилка Р-7 (docs/razvilki.md): база взносов ИП за себя: 'full' весь доход или 'min' заявлен минимум 1 МЗП
VAT_MODE = 'A'      # 'A': НДС пути: неплательщик 0,16 x закупки (в цене поставщика), плательщик 0,16 x закупки + НДС к уплате (I11a п. 16, nk.vat_pop.VAT_BEARER;
#                     было: плательщик только НДС к уплате, зачёт вычитался дважды); 'none': НДС не считается
VAT_EXPORT = vat_pop.VAT_EXPORT   # W1-A: 'confirmed' экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1) или 'unconfirmed' (ст. 503 п. 4 ч. 2, 16 % на весь оборот)
VAT_EXCESS = vat_pop.VAT_EXCESS   # W1-A: превышение зачёта 'carry' (ст. 510 п. 1) или 'refund' (ст. 125 п. 2 пп. 1), ст. 126 п. 1); ставит search()
EXPORT_SHARE = 0.0  # W1-A: доля экспорта (export_turnover / turnover) текущего субъекта; ставят variants(row) и components(row)


CONTRIB = {'ОПВ', 'ОПВР', 'СО', 'ВОСМС', 'ООСМС', 'ОПВ за себя', 'СО за себя', 'ВОСМС за себя'} | {k + EMPLOYER_SUFFIX for k in ('ОПВР', 'СО', 'ООСМС')}   # взносы в фонды (не налоги бюджета)
_last = {}      # Г3-11: разложение нагрузки последнего вызванного варианта: налоги, взносы, НДС (v_* ставят его перед возвратом)


def _parts(taxes: dict, vat: float = 0.0, extra_tax: float = 0.0, extra_contrib: float = 0.0, vat_budget: float | None = None) -> dict:
    """Налоги (ИПН, КПН, СН, упрощёнка), взносы (ОПВ, ОПВР, СО, ВОСМС, ООСМС) и НДС по словарю total.*['taxes']."""
    c = sum(v for k, v in taxes.items() if k in CONTRIB)
    return dict(tax=sum(taxes.values()) - c + extra_tax, contrib=c + extra_contrib, vat=vat, vat_budget=vat if vat_budget is None else vat_budget)


def _vat(T, pbt, W, voluntary=False, export=None):
    """НДС для субъекта общего режима: (сумма, норма). W1-A: export (экспорт в составе оборота T) облагается по нулевой ставке при VAT_EXPORT='confirmed'
    (НК ст. 467 п. 1, ст. 503 п. 4); не задан явно: export = EXPORT_SHARE x T, то есть при дроблении и масштабировании оборота экспорт меняется пропорционально
    обороту (допущение). Превышение зачёта по VAT_EXCESS: 'carry' нагрузка max(к уплате, 0), 'refund' минус возврат (nk.vat_pop.subject_vat).
    Порог постановки (ст. 99 п. 4 пп. 1)) считается от всего оборота: экспорт в него входит (ст. 449 п. 1 пп. 1), ст. 459 п. 1 пп. 1))."""
    purchases = max(T - pbt - W, 0.0)
    if VAT_MODE == 'none':
        return 0.0, 'НДС не учтён'
    if T > THR_VAT or voluntary:
        x = EXPORT_SHARE * T if export is None else export
        v = subject_vat(T, x, 0.16 * purchases, export_mode=VAT_EXPORT, excess_mode=VAT_EXCESS)
        # I11a п. 16 (вердикт аудита по Н-20): НДС в цене закупок 0,16 x закупки платится поставщику и плательщиком (возвращается зачётом, ст. 502 п. 1),
        # как у неплательщика: путь плательщика = 0,16 x закупки + нагрузка (НДС к уплате, ст. 510 п. 1 при превышении); при VAT_BEARER 'buyer' НДС с оборота
        # (начислено) получен с покупателя и вычитается. Было: только burden, отчего сравнение с неплательщиком давало 0,16 x (T - экспорт - 2 x закупки)
        from nk import vat_pop
        bearer = vat_pop.VAT_BEARER
        if bearer not in vat_pop.VAT_BEARERS:
            raise ValueError(f'VAT_BEARER: {bearer!r}')
        return 0.16 * purchases + v['burden'] - (v['accrued'] if bearer == 'buyer' else 0.0), ('НК ст. 99 п. 4 пп. 2), ст. 101 п. 1, ст. 502' if T > THR_VAT else 'добровольная постановка, НК ст. 99 п. 1')
    return 0.16 * purchases, 'не плательщик НДС: НДС в закупках без зачёта'


def _vat_budget(T, pbt, W, voluntary=False):
    """НДС, поступающий в бюджет от деятельности субъекта (Г3-11): НДС с закупок поступает от поставщиков при любой форме (у плательщика он в зачёте), сверху у плательщика НДС к уплате.
    Нагрузка субъекта у плательщика только НДС к уплате (зачёт), поэтому бюджетный НДС = нагрузка + 0,16 x закупки у плательщика."""
    if VAT_MODE == 'none':
        return 0.0
    purchases = max(T - pbt - W, 0.0)
    if T > THR_VAT or voluntary:                     # I11a п. 16: от допущения VAT_BEARER не зависит (бюджет получает НДС к уплате и НДС поставщика)
        x = EXPORT_SHARE * T
        return 0.16 * purchases + subject_vat(T, x, 0.16 * purchases, export_mode=VAT_EXPORT, excess_mode=VAT_EXCESS)['burden']
    return 0.16 * purchases


def _embedded(T, pbt, W):
    if VAT_MODE == 'none':
        return 0.0
    return 0.16 * max(T - pbt - W, 0.0)


def v_ip_general(T, pbt, W, n, voluntary_vat=False):
    res = total.ip_general(max(pbt, 0.0), year_income=T, employees=n, ip_base=IP_BASE)
    emp = employer_payments('ip_general', W, n)      # W1-B: ОПВР, СО, ООСМС за работников; СН ИП по ст. 557 п. 3 уже в total.ip_general
    r = res['total'] + sum(emp.values())
    v, ref = _vat(T, pbt, W, voluntary_vat)
    _last.update(_parts({**res['taxes'], **emp}, vat=v, vat_budget=_vat_budget(T, pbt, W, voluntary_vat)))
    return r + v, f'ИП на ОУР (НК ст. 363 пп. 4), ст. 411, ст. 557 п. 3); {ref}'


def v_ip_simplified(T, pbt, W, n):
    if T > SIMPL_LIM:
        return None, 'недоступно: оборот выше 600 000 МРП (НК ст. 723 п. 1 пп. 1))'
    res = total.ip_simplified([T / 12] * 12, [W / 12] * 12, ip_base=IP_BASE)
    emp = employer_payments('ip_simplified', W, n)   # W1-B: ОПВР, СО, ООСМС за работников, СН нет (НК ст. 555 п. 2 пп. 1))
    r = res['total'] + sum(emp.values())
    _last.update(_parts({**res['taxes'], **emp}, vat=_embedded(T, pbt, W)))
    return r + _embedded(T, pbt, W), 'ИП на упрощёнке (НК ст. 722, 726, ст. 722 п. 4 пп. 1) без СН, пп. 2) не плательщик НДС)'


def v_self_employed(T, pbt, W, n):
    if n > 0 or W > 0:
        return None, 'недоступно: работники (НК ст. 718)'
    if T > SELF_LIM:
        return None, 'недоступно: доход месяца выше 300 МРП (НК ст. 718 п. 2 пп. 3))'
    res = total.self_employed(T / 12)
    r = res['total']
    _last.update(_parts(res['taxes'], vat=_embedded(T, pbt, W)))
    return r + _embedded(T, pbt, W), 'самозанятый (НК ст. 718-720; Соцкодекс ст. 101-1): нет ИПН, 4% соцплатежей; не плательщик НДС'


def v_farm(T, pbt, W, n):
    # Взносы главы КФХ за себя (Соцкодекс ст. 248 п. 4 пп. 1), ст. 249 п. 1 пп. 2), ст. 244, 245 п. 2; закон об ОСМС ст. 28 п. 3) тем же расчётом,
    # что в главном прогоне nk.run.subject_burden (ветка farm), база по развилке Р-7 (IP_BASE); СН не платится (НК ст. 731 п. 1 пп. 4))
    from nk.run import subject_burden
    sb = subject_burden(SimpleNamespace(type='farm', turnover=T), ip_base=IP_BASE)
    taxes = {'КФХ': farm_regime_tax(T), **{k: sb[f'tax:{k}'] for k in ('ОПВ за себя', 'СО за себя', 'ВОСМС за себя')}}
    taxes.update(employer_payments('farm', W, n))   # W1-B: ОПВР, СО, ООСМС за работников (НК ст. 731 п. 2), СН нет (ст. 555 п. 2 пп. 1))
    _last.update(_parts(taxes, vat=_embedded(T, pbt, W)))
    return sum(taxes.values()) + _embedded(T, pbt, W), 'КФХ на спецрежиме (НК ст. 730: 0,5%; взносы главы за себя: Соцкодекс ст. 248 п. 4 пп. 1), ст. 249 п. 1 пп. 2))'


def _too_row(T, W, n):
    return SimpleNamespace(type='too_general', employees=n, wage_bill=W)


def v_too_general(T, pbt, W, n, voluntary_vat=False, owner_share=None):
    """ТОО на ОУР: перебор зарплаты владельца (доля от прибыли) и дивидендов остатка."""
    emp = employer_payments('too_general', W, n)     # W1-B: ОПВР, СО, ООСМС и СН 6 % за работников (раньше только СН из nk.vat_pop.social_tax_year, те же числа)
    sn_staff = emp.get('СН' + EMPLOYER_SUFFIX, 0.0)
    contrib_staff = sum(emp.values()) - sn_staff
    v, ref = _vat(T, pbt, W, voluntary_vat)
    best = None
    pbt = max(pbt, 0.0)
    for share in ((owner_share,) if owner_share is not None else (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)):
        gross_year = share * pbt
        s = gross_year / 12
        if s > 50 * MZP * 12:               # потолок ОПВ ст. 249: считать только до разумного предела перебора
            pass
        wt = {}
        if s > 0:
            w = total.worker(s)
            wt = w['taxes']
            employer = sum(w['taxes'][k] for k in EMPLOYER)
            owner = w['total']
            cost = gross_year + employer
        else:
            owner = employer = cost = 0.0
        prof = pbt - cost
        if prof < 0:
            continue
        rr = total.too_general(prof, 0.0)
        r = rr['total']
        tot = r + owner + sn_staff + contrib_staff + v
        if best is None or tot < best[0]:
            tt = {k: wt.get(k, 0.0) + rr['taxes'].get(k, 0.0) for k in set(wt) | set(rr['taxes'])}
            best = (tot, share, _parts(tt, vat=v, extra_tax=sn_staff, extra_contrib=contrib_staff, vat_budget=_vat_budget(T, pbt, W, voluntary_vat)))
    if best is None:
        best = (sn_staff + contrib_staff + v, 0.0, dict(tax=sn_staff, contrib=contrib_staff, vat=v, vat_budget=_vat_budget(T, pbt, W, voluntary_vat)))
    _last.update(best[2])
    return best[0], f'ТОО на ОУР, зарплата владельцу {best[1]:.0%} прибыли, остальное дивиденды (НК ст. 357, ст. 363 пп. 3), 1)); {ref}'


def v_too_simplified(T, pbt, W, n):
    if T > SIMPL_LIM:
        return None, 'недоступно: оборот выше 600 000 МРП (НК ст. 723 п. 1 пп. 1))'
    tax = total.ip_simplified([T / 12] * 12, [W / 12] * 12)['taxes']['ИПН (упрощёнка)']
    prof = max(max(pbt, 0.0) - tax, 0.0)
    from nk.ipn.other import ipn_dividends
    emp = employer_payments('too_simplified', W, n)  # W1-B: ОПВР, СО, ООСМС за работников, СН нет (НК ст. 555 п. 2 пп. 1))
    _last.update(_parts({'ИПН': tax + ipn_dividends(prof), **emp}, vat=_embedded(T, pbt, W)))
    return tax + ipn_dividends(prof) + sum(emp.values()) + _embedded(T, pbt, W), 'ТОО на упрощёнке, прибыль дивидендами (НК ст. 726, ст. 363 пп. 3)); условия ст. 723 п. 2 не проверены'


def split(f, k, T, pbt, W, n, **kw):
    """k одинаковых частей (разные лица): каждая со своим порогом, шкалой и фиксированными платежами."""
    nk_ = math.ceil(n / k) if n else 0
    v, ref = f(T / k, pbt / k, W / k, nk_, **kw)
    if v is not None:
        for key in ('tax', 'contrib', 'vat', 'vat_budget'):
            _last[key] = _last[key] * k
    return (None if v is None else v * k), f'{k} частей по {ref}'


def _set_export(row):
    """W1-A: доля экспорта субъекта для _vat (export_turnover / turnover; нет столбца или NaN: 0)."""
    global EXPORT_SHARE
    x = float(getattr(row, 'export_turnover', 0.0) or 0.0)
    T = float(row.turnover)
    EXPORT_SHARE = min(max(x, 0.0) / T, 1.0) if T > 0 and x == x else 0.0


def variants(row) -> dict:
    T, pbt, W, n = float(row.turnover), float(row.profit_before_tax), float(row.wage_bill), int(row.employees)
    _set_export(row)
    out = {}
    out['ИП ОУР'] = v_ip_general(T, pbt, W, n)
    out['ИП упрощёнка'] = v_ip_simplified(T, pbt, W, n)
    out['самозанятый'] = v_self_employed(T, pbt, W, n)
    if row.type == 'farm':
        out['КФХ'] = v_farm(T, pbt, W, n)
    out['ТОО ОУР'] = v_too_general(T, pbt, W, n)
    out['ТОО упрощёнка'] = v_too_simplified(T, pbt, W, n)
    out['ИП ОУР, добровольный НДС'] = v_ip_general(T, pbt, W, n, voluntary_vat=True) if T <= THR_VAT else (None, 'уже плательщик')
    out['ТОО ОУР, добровольный НДС'] = v_too_general(T, pbt, W, n, voluntary_vat=True) if T <= THR_VAT else (None, 'уже плательщик')
    if getattr(row, 'resident', True) is False or str(getattr(row, 'resident', True)) == 'False':
        # НК ст. 723 п. 1 (режим только для резидентов), ст. 718 п. 2 абзац первый (самозанятые: граждане Республики Казахстан, кандасы) недоступны
        for k in ('ИП упрощёнка', 'ТОО упрощёнка', 'самозанятый', 'КФХ'):
            if k in out:
                out[k] = (None, 'недоступно: нерезидент')
    for k in (2, 3, 4):
        # дробление только если оно меняет порог НДС или предел упрощёнки, иначе сравнивается просто шире
        out[f'дробление ИП ОУР на {k}'] = split(v_ip_general, k, T, pbt, W, n)
        out[f'дробление ТОО ОУР на {k}'] = split(v_too_general, k, T, pbt, W, n)
        out[f'дробление ИП упрощёнка на {k}'] = split(v_ip_simplified, k, T, pbt, W, n) if (T > SIMPL_LIM and out['ИП упрощёнка'][1] != 'недоступно: нерезидент') else (None, 'не нужно')
    return out


BASE = {'ip_general': 'ИП ОУР', 'ip_simplified': 'ИП упрощёнка', 'self_employed': 'самозанятый', 'farm': 'КФХ',
        'too_general_small': 'ТОО ОУР', 'too_general_medium': 'ТОО ОУР', 'too_general_large': 'ТОО ОУР', 'too_simplified': 'ТОО упрощёнка'}


def search(subjects: pd.DataFrame, vat_mode: str = 'A', ip_base: str = 'full', vat_export: str | None = None, vat_excess: str | None = None) -> pd.DataFrame:
    """vat_export, vat_excess (W1-A): допущения о НДС экспортёров, по умолчанию nk.vat_pop.VAT_EXPORT='confirmed', VAT_EXCESS='carry'."""
    global VAT_MODE, IP_BASE, VAT_EXPORT, VAT_EXCESS
    vat_export, vat_excess = vat_export or vat_pop.VAT_EXPORT, vat_excess or vat_pop.VAT_EXCESS
    if vat_export not in vat_pop.EXPORT_MODES or vat_excess not in vat_pop.EXCESS_MODES:
        raise ValueError(f'vat_export={vat_export!r}, vat_excess={vat_excess!r}')
    VAT_MODE, IP_BASE, VAT_EXPORT, VAT_EXCESS = vat_mode, ip_base, vat_export, vat_excess
    rows = []
    for row in subjects.itertuples():
        vs = variants(row)
        ok = {k: v for k, v in vs.items() if v[0] is not None}
        base_name = BASE[row.type]
        base = ok[base_name][0] if base_name in ok else np.nan      # базовая форма недоступна (выше предела режима): выигрыш не определён
        # Г3-8: при равенстве нагрузки (разница не больше 1 тг) выбирается недробленый вариант; затем (Г3-3) базовая форма, если выигрыш другого варианта не больше 1 тг
        best_name = min(ok, key=lambda k: (round(ok[k][0]), 'дробление' in k))
        # Г3-3: допуск 1 тг: вариант лучше базовой формы только при выигрыше больше 1 тг; иначе остаётся базовая форма (погрешность float давала «выигрыш» 0 тг у дробления на 3)
        if base_name in ok and ok[best_name][0] > ok[base_name][0] - 1.0:
            best_name = base_name
        best, ref = ok[best_name]
        rows.append({'subject_id': row.subject_id, 'population': getattr(row, 'population', 'исходная'), 'archetype': getattr(row, 'archetype', ''), 'type': row.type, 'turnover': row.turnover, 'profit_before_tax': row.profit_before_tax,
                     'employees': row.employees, 'baseline_form': base_name, 'baseline_burden': base, 'best_variant': best_name,
                     'best_burden': best, 'baseline_available': base_name in ok, 'gain': base - best, 'gain_pct_of_baseline': (base - best) / base if base else 0.0,
                     'gain_pct_of_profit': (base - best) / row.profit_before_tax if row.profit_before_tax > 0 else np.nan,
                     'norms': ref, **{f'v:{k}': v[0] for k, v in vs.items()}})
    return pd.DataFrame(rows)


def components(row, name: str) -> dict:
    """Г3-11: налоги, взносы и НДС варианта name субъекта row (сумма равна нагрузке варианта в variants(row)). Режим НДС и база ИП берутся из глобальных VAT_MODE, IP_BASE."""
    T, pbt, W, n = float(row.turnover), float(row.profit_before_tax), float(row.wage_bill), int(row.employees)
    _set_export(row)
    vol = ', добровольный НДС' in name
    base = name.replace(', добровольный НДС', '')
    fn = {'ИП ОУР': v_ip_general, 'ИП упрощёнка': v_ip_simplified, 'самозанятый': v_self_employed, 'КФХ': v_farm, 'ТОО ОУР': v_too_general, 'ТОО упрощёнка': v_too_simplified}
    _last.clear()
    if name.startswith('дробление '):
        k = int(name.rsplit(' на ', 1)[1])
        f = fn[name[len('дробление '):].rsplit(' на ', 1)[0]]
        split(f, k, T, pbt, W, n)
    elif vol:
        fn[base](T, pbt, W, n, voluntary_vat=True)
    else:
        fn[base](T, pbt, W, n)
    return dict(_last)


if __name__ == '__main__':
    import pathlib
    from nk.population.generator import subjects
    root = pathlib.Path(__file__).resolve().parents[2]
    out = root / 'data/results'
    s0 = subjects()
    s0['population'] = 'исходная'
    s1 = pd.read_csv(root / 'data/population/awkward_subjects.csv')
    s1['population'] = 'добавка'
    s = pd.concat([s0, s1], ignore_index=True)
    s['resident'] = s['resident'].fillna(True).astype(bool)
    r = search(s, 'A')
    d = search(s, 'none')
    m = search(s, 'A', 'min')
    m2 = search(s, 'none', 'min')
    r['best_variant_without_vat'] = d.best_variant
    r['gain_without_vat'] = d.gain
    r['baseline_without_vat'] = d.baseline_burden
    r['best_variant_ipbase_min'] = m.best_variant
    r['gain_ipbase_min'] = m.gain
    r['best_variant_ipbase_min_without_vat'] = m2.best_variant
    r['gain_ipbase_min_without_vat'] = m2.gain
    u = search(s, 'A', 'full', vat_export='unconfirmed')     # W1-A: второй вариант допущения об экспорте (16 % на весь оборот, прежний расчёт)
    r['best_variant_export_unconfirmed'] = u.best_variant
    r['gain_export_unconfirmed'] = u.gain
    search(s, 'A', 'full')
    r.to_csv(out / 'v3_poisk.csv', index=False)
    print(r.groupby('best_variant').agg(n=('gain', 'size'), gain=('gain', 'sum')).sort_values('gain', ascending=False))
    print(r.groupby('best_variant_without_vat').agg(n=('gain_without_vat', 'size'), gain=('gain_without_vat', 'sum')).sort_values('gain', ascending=False))
