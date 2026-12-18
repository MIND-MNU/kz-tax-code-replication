"""Этап 11, п. 11.18: административная нагрузка субъекта за год: число деклараций, число дат уплаты, часы и затраты на соблюдение.
Числа форм и сроков только из норм (ссылки в OBLIGATIONS). Часы на форму и стоимость часа это допущения (приблизительно), помечены.
Первая волна (hours) и обе волны (hours_both_waves, _wave2: транспорт, земля, имущество, акциз). Не входят (отдельным шагом): ККМ и ЭСФ (nk/admin/kkm.py, esf_control.py), уведомления, камеральный контроль, проверки, пени и штрафы."""
import pathlib
import numpy as np
import pandas as pd
from nk.nds.core import reg_threshold

ROOT = pathlib.Path(__file__).resolve().parents[2]
MZP = 85000
MRP = 4325
HOUR_COST = MZP / 168          # допущение: час оплачивается по МЗП при 168 рабочих часах в месяц (нижняя оценка, тг); верхняя оценка x3 (бухгалтер)
# Соцплатежи главы КФХ за себя по минимуму: Соцкодекс ст. 243 пп. 2), 244 п. 1 (СО 5%), ст. 245 п. 2 (при доходе ниже МЗП с МЗП),
# ст. 248 п. 4 пп. 1), ст. 249 пп. 2) (ОПВ 10%); ОСМС ст. 28 п. 3 (ВОСМС 5% от 1,4 МЗП); члены хозяйства в популяции не заданы (нижняя граница поправки)
FARM_SO = 0.05 * MZP * 12                    # 51 000
FARM_VOSMS = 0.05 * 1.4 * MZP * 12           # 71 400
FARM_OPV = 0.10 * MZP * 12                   # 102 000
# После W1-D (docs/v5/yadro/w1d_kfh.md, раздел 2) poisk.v_farm сам считает ОПВ, СО и ВОСМС главы за себя (через nk.run.subject_burden, база по Р-7),
# они уже входят в baseline_without_vat из v3_poisk.csv. Прибавка FARM_SO + FARM_VOSMS (+ FARM_OPV) поверх этого числа была двойным счётом
# (R1, docs/v5/yadro/r1_peresborka.md). Константы оставлены как справочные минимумы.
# I11a (решения Д3-6, Д3-11, PLAN3.md; docs/v3/audit5.md п. 12): знаменатель «обязательная нагрузка» (denominators): взносы за себя по минимальной базе
# (ip_base='min': Соцкодекс ст. 249 п. 1 пп. 2) «но не более дохода, определяемого для целей налогообложения», полная база выбирается добровольно, развилка Р-7),
# ОПВ за себя отдельно: tax_denominator без него, tax_denominator_with_opv с ним; платежи работодателя за работников (ОПВР, СО, ООСМС, СН; НК ст. 731 п. 2)
# обязательны и входят в оба (решение Д3-6 их не касалось: у ИП они были в знаменателе); без них столбец tax_denominator_no_employer.
# Вариант с полной базой Р-7 (прежнее baseline_without_vat из v3_poisk.csv, вся нагрузка без НДС): столбец burden_without_vat_full_base (было tax_without_vat).
DENOMINATOR_IP_BASE = 'min'
FORM_KIND = {'ИП упрощёнка': 'ip_simplified', 'ИП ОУР': 'ip_general', 'КФХ': 'farm', 'ТОО ОУР': 'too_general', 'ТОО упрощёнка': 'too_simplified'}


def denominators(row, form: str, ip_base: str = DENOMINATOR_IP_BASE) -> dict:
    """Знаменатель «годовой налог» мерок 11.18 (решения Д3-6, Д3-11; I11a): нагрузка базовой формы form без НДС (poisk.components при VAT_MODE='none') с базой
    взносов за себя ip_base (по умолчанию 'min', обязательный минимум; 'full' вариант Р-7). Возвращает with_opv (всё обязательное), denominator (без ОПВ за себя:
    'ОПВ за себя' у ИП и КФХ, 'ОПВ' у самозанятого), employer (платежи работодателя за работников: nk.run.employer_payments и СН ИП 1 МРП за работника,
    НК ст. 557 п. 3), opv_self."""
    from nk.analysis import poisk as P
    from nk.run import employer_payments
    cap = {}
    orig, old = P._parts, (P.VAT_MODE, P.IP_BASE)

    def grab(taxes, *a, **k):
        cap.clear(); cap.update(taxes)
        return orig(taxes, *a, **k)
    try:
        P._parts, P.VAT_MODE, P.IP_BASE = grab, 'none', ip_base
        c = P.components(row, form)
    finally:
        P._parts, (P.VAT_MODE, P.IP_BASE) = orig, old
    if 'tax' not in c:          # базовая форма недоступна (в v3_poisk.csv нагрузка NaN): знаменателя нет
        return {'with_opv': np.nan, 'denominator': np.nan, 'employer': 0.0, 'opv_self': 0.0}
    with_opv = c['tax'] + c['contrib']
    opv_self = cap.get('ОПВ за себя', 0.0) + (cap.get('ОПВ', 0.0) if form == 'самозанятый' else 0.0)
    n, W = int(row.employees), float(row.wage_bill)
    emp = sum(employer_payments(FORM_KIND[form], W, n).values()) if form in FORM_KIND else 0.0
    if form == 'ИП ОУР' and n > 0 and W > 0:
        emp += n * MRP * 12                     # НК ст. 557 п. 3: СН ИП за каждого работника 1 МРП (в total.ip_general вместе с СН за себя)
    return {'with_opv': with_opv, 'denominator': with_opv - opv_self, 'employer': emp, 'opv_self': opv_self}
# Развилка Р3.4-3 (docs/v3/razvilki.md): ИП на упрощёнке и КФХ без работников: А (НК ст. 445 п. 1 абзац третий) 4 декларации ИПН и СН (форма 200.00) за себя;
# Б (свод форм, приказ МФ № 695: свои соцплатежи в формах 910.00 и 920.00) 200.00 только при работниках
SELF_SOCIAL_READING = 'A'
H_DECL = {'ИПН/СН ежеквартальная': 3.0, 'КПН годовая': 12.0, 'ИПН ИП годовая': 6.0, 'упрощённая': 3.0, 'НДС': 6.0, 'КФХ годовая': 3.0,
          'самозанятый приложение': 0.0, 'расчёт авансов после декларации': 3.0,
          # вторая волна (допущения часов на форму, в нормах чисел нет)
          'декларация 700.00': 2.0, 'приложение 700.01-700.03': 1.0, 'расчёт текущих платежей по имуществу': 2.0, 'акциз': 4.0}
PROPERTY_RATE = 0.015           # НК ст. 592 п. 1 (юридические лица)
PROPERTY_RATE_REDUCED = 0.005   # НК ст. 592 п. 2 пп. 1), 2) (ИП и юрлица на упрощённой декларации)
CURRENT_PAYMENTS_THRESHOLD = 300 * MRP   # НК ст. 596 п. 1: расчётная сумма налога свыше 300 МРП (1 297 500 тг)
ADVANCE_THRESHOLD = 600_000 * MRP   # НК ст. 348 п. 1 пп. 1): доход за период, предшествующий предыдущему, выше 600 000 МРП (2 595 000 000 тг)
H_PAYMENT = 0.25               # допущение: часов на одну дату уплаты (платёжное поручение, сверка)
H_MONTHLY_SELF = 0.25          # допущение: самозанятый в приложении, часов в месяц


def obligations(row, wave2: bool = True) -> dict:
    """Возвращает {'forms': {название: число в год}, 'payments': число платежей в год (платёжек; различных календарных дат меньше, так как
    многие платежи приходятся на 25 число), 'refs': {...}}.
    Авансы КПН (12 платежей и расчёт, НК ст. 348 п. 1 пп. 1), ст. 350 п. 3) только при обороте выше 600 000 МРП (допущение: оборот текущего года
    вместо дохода за период, предшествующий предыдущему: истории в популяции нет). Остальные исключения ст. 348 п. 1 (новые, НКО и др.) в популяции не различаются."""
    t, n = row.type, int(row.employees)
    vat = row.turnover > reg_threshold() and not t.startswith(('self', 'ip_simpl', 'too_simpl', 'farm'))
    f, ref = {}, {}
    pay = 0
    if t == 'self_employed':
        f['самозанятый приложение'] = 12
        pay = 12; ref['pay'] = 'НК ст. 720 п. 4 (ИПН и соцплатежи не позднее 25 числа месяца, следующего за отчётным), Соцкодекс ст. 246, 248'
        ref['forms'] = 'НК ст. 720 п. 2 (расчёт в мобильном приложении, декларации нет)'
    elif t == 'ip_simplified':
        f['упрощённая'] = 2; pay = 2 + 12
        ref['forms'] = 'НК ст. 727 п. 1 (упрощённая декларация раз в полугодие, до 15 числа второго месяца)'
        ref['pay'] = 'НК ст. 727 п. 2 (до 25 числа второго месяца); соцплатежи за себя ежемесячно (Соцкодекс ст. 246, 248)'
        # ИПН и СН декларируются и за работников, и за себя как плательщик соцплатежей в свою пользу, всегда (ст. 445 п. 1 абзац третий, ст. 722 п. 1 ч. 2)
        if n > 0 or SELF_SOCIAL_READING == 'A':
            f['ИПН/СН ежеквартальная'] = 4
        ref['workers'] = ('НК ст. 445 п. 1 абзац третий (декларация ИПН и СН агентами и плательщиками социальных платежей, в том числе в свою пользу, до 15 числа '
                          'второго месяца после квартала), ст. 722 п. 1 ч. 2; Соцкодекс ст. 248 п. 4 пп. 1), п. 9 (в свою пользу до 25 числа)')
        if n > 0:
            pay += 12
    elif t == 'ip_general':
        f['ИПН ИП годовая'] = 1
        f['ИПН/СН ежеквартальная'] = 4; pay = 1 + 12 + (12 if n > 0 else 0) + (4 if vat else 0)   # +12: ИПН и СН за работников отдельно от соцплатежей за себя (НК ст. 440 п. 4, Соцкодекс ст. 248 п. 4 пп. 1)
        ref['forms'] = 'НК ст. 420 п. 2 (31 марта), ст. 421 (уплата через 10 дней), ст. 562 п. 1 (ИПН и СН ежеквартально)'
        if vat:
            f['НДС'] = 4; ref['vat'] = 'НК ст. 505 п. 1 (за каждый налоговый период)'
    elif t == 'farm':
        f['КФХ годовая'] = 1; pay = 2 + 12 + (12 if n > 0 else 0)   # 12 за себя и членов, 12 за работников отдельно (единое правило с ИП на упрощёнке)
        if n > 0 or SELF_SOCIAL_READING == 'A':
            f['ИПН/СН ежеквартальная'] = 4
        ref['forms'] = ('НК ст. 733 п. 2 (31 марта); ст. 731 п. 2, ст. 445 п. 1 абзац третий (ИПН и СН ежеквартально, в том числе за себя); '
                        'Соцкодекс ст. 248 п. 4 пп. 1), п. 9 (соцплатежи за себя и членов хозяйства ежемесячно)')
    elif t == 'too_simplified':
        f['упрощённая'] = 2; pay = 2 + 12 * (1 if n else 0)
        ref['forms'] = 'НК ст. 727 п. 1; ст. 359 п. 3 (КПН-декларацию по доходам режима не подают)'
        if n > 0:
            f['ИПН/СН ежеквартальная'] = 4
    else:       # ТОО на ОУР
        f['КПН годовая'] = 1
        f['ИПН/СН ежеквартальная'] = 4
        adv = row.turnover > ADVANCE_THRESHOLD
        pay = 1 + 12 + (12 if adv else 0) + (4 if vat else 0)
        ref['forms'] = 'НК ст. 359 п. 1 (31 марта), ст. 562 п. 1'
        if adv:
            f['расчёт авансов после декларации'] = 1
            ref['advances'] = 'НК ст. 348 п. 1 пп. 1) (порог 600 000 МРП), ст. 349, 350 (12 авансов, расчёт после декларации до 20 апреля, ст. 350 п. 3)'
        if vat:
            f['НДС'] = 4; ref['vat'] = 'НК ст. 505 п. 1'
    if wave2 and t != 'self_employed':
        pay = _wave2(row, t, f, ref, pay)
    return {'forms': f, 'payments': pay, 'refs': ref}


def _wave2(row, t, f, ref, pay):
    """Обязанности второй волны по признакам популяции (аудит 5, п. 10, 17, 18). Круг лиц:
    транспорт: юрлица, декларация до 31 марта (НК ст. 569 п. 1), уплата через 10 дней (ст. 567 п. 1); ИП платит как физлицо (ст. 563 п. 1): самостоятельный расчёт
    и один платёж до 1 апреля (ст. 566 п. 1, ст. 567 п. 2), декларации нет;
    земля: юрлица и ИП, до 31 марта (ст. 587 п. 1 пп. 1), 2)), уплата через 10 дней (ст. 584 п. 3);
    имущество: юрлица и ИП, до 31 марта (ст. 596 п. 3), уплата через 10 дней (ст. 593 п. 8); текущие платежи при расчётной сумме выше 300 МРП (ст. 596 п. 1;
    ставка 0,5% у ИП и ТОО на упрощёнке, ст. 592 п. 2 пп. 1), 2), у остальных юрлиц 1,5%, п. 1): расчёт до 15 февраля и 4 платежа (ст. 593 п. 6); ИП на упрощёнке без них;
    транспорт, земля и имущество подаются одной декларацией 700.00 с приложениями 700.01-700.03 (свод форм, приказ МФ № 695): 1 форма при любом наборе объектов,
    часы: 2 на форму + 1 на приложение (допущение); платежи по каждому налогу отдельно;
    акциз: 12 деклараций до 15 числа второго месяца (ст. 551 п. 1, 2), уплата до 20 числа (ст. 549 п. 1).
    Не входят: КФХ (объекты режима освобождены, ст. 731 п. 1 пп. 1)-3)), самозанятый, нерезиденты, налоги физлиц."""
    too = t.startswith('too')
    ip = t.startswith('ip')
    attach = 0
    if too and getattr(row, 'vehicles_count', 0) > 0:
        pay += 1; attach += 1
        ref['transport'] = 'НК ст. 569 п. 1 (31 марта), ст. 567 п. 1 (уплата через 10 дней)'
    elif ip and getattr(row, 'vehicles_count', 0) > 0:
        pay += 1
        ref['transport_ip'] = 'НК ст. 563 п. 1, ст. 566 п. 1 (самостоятельный расчёт), ст. 567 п. 2 (уплата до 1 апреля), декларации нет (ст. 569 п. 1 только юрлица)'
    if (too or ip) and getattr(row, 'land_area_ha', 0) > 0:
        pay += 1; attach += 1
        ref['land'] = 'НК ст. 587 п. 1 пп. 1), 2) (31 марта), ст. 584 п. 3 (уплата через 10 дней)'
    pbv = getattr(row, 'property_book_value', 0)
    if (too or ip) and pbv > 0:
        pay += 1; attach += 1
        ref['property'] = 'НК ст. 596 п. 3 (31 марта), ст. 593 п. 8 (уплата через 10 дней)'
        rate = PROPERTY_RATE_REDUCED if (ip or t == 'too_simplified') else PROPERTY_RATE
        if t != 'ip_simplified' and pbv * rate > CURRENT_PAYMENTS_THRESHOLD:
            f['расчёт текущих платежей по имуществу'] = 1; pay += 4
            ref['property_current'] = 'НК ст. 596 п. 1 (расчёт до 15 февраля; порог 300 МРП), ст. 593 п. 6 (4 платежа), ставка ст. 592 п. 1, 2'
    if attach:
        f['декларация 700.00'] = 1
        f['приложение 700.01-700.03'] = 0           # приложения не формы: часы считаются через ref['attachments']
        ref['attachments'] = attach
        ref['700'] = 'Свод форм (приказ МФ № 695): декларация 700.00 с приложениями 700.01-700.03 по транспорту, земле и имуществу'
    if getattr(row, 'excise_activity', False):
        f['акциз'] = 12; pay += 12
        ref['excise'] = 'НК ст. 551 п. 1, 2 (месячный период, декларация до 15 числа второго месяца), ст. 549 п. 1 (уплата до 20 числа)'
    return pay


def hours(o: dict) -> float:
    if 'самозанятый приложение' in o['forms']:
        return 12 * H_MONTHLY_SELF
    return (sum(H_DECL[k] * v for k, v in o['forms'].items()) + o['payments'] * H_PAYMENT
            + H_DECL['приложение 700.01-700.03'] * o['refs'].get('attachments', 0))


def run():
    from nk.population.generator import subjects
    s0 = subjects(); s0['population'] = 'исходная'
    s1 = pd.read_csv(ROOT / 'data/population/awkward_subjects.csv'); s1['population'] = 'добавка'
    s = pd.concat([s0, s1], ignore_index=True)
    s['resident'] = s['resident'].fillna(True).astype(bool) if 'resident' in s else True
    p = pd.read_csv(ROOT / 'data/results/v3_poisk.csv')[['subject_id', 'baseline_form', 'baseline_burden', 'baseline_without_vat']].set_index('subject_id')
    rows = []
    for r in s.itertuples():
        o = obligations(r)
        o1 = obligations(r, wave2=False)
        h = hours(o1)
        h2 = hours(o)
        full = p.baseline_without_vat.get(r.subject_id, np.nan)       # вся нагрузка без НДС, база Р-7 'full' (v3_poisk.csv)
        form = p.baseline_form.get(r.subject_id)
        dn = denominators(r, form) if isinstance(form, str) else {'with_opv': np.nan, 'denominator': np.nan, 'employer': 0.0}
        tax, tax0 = dn['denominator'], dn['with_opv']                  # I11a: Д3-6, Д3-11: без ОПВ за себя / с ним, минимальная база взносов за себя
        tax_ne = tax - dn['employer']
        rows.append({'subject_id': r.subject_id, 'population': r.population, 'type': r.type, 'turnover': r.turnover, 'employees': r.employees,
                     'forms_per_year': sum(o1['forms'].values()), 'payments_per_year': o1['payments'], 'hours': h,
                     'forms_both_waves': sum(o['forms'].values()), 'payments_both_waves': o['payments'], 'hours_both_waves': h2,
                     'cost_to_tax_high_both_waves': 3 * h2 * HOUR_COST / tax if tax and tax > 0 else np.nan,
                     'cost_low': h * HOUR_COST, 'cost_high': h * HOUR_COST * 3, 'burden_without_vat_full_base': full,
                     'tax_denominator': tax, 'tax_denominator_with_opv': tax0, 'tax_denominator_no_employer': tax_ne,
                     'cost_to_tax_high_with_opv': 3 * h * HOUR_COST / tax0 if tax0 and tax0 > 0 else np.nan,
                     'cost_to_tax_high_no_employer': 3 * h * HOUR_COST / tax_ne if tax_ne and tax_ne > 0 else np.nan,
                     'cost_to_tax_low': h * HOUR_COST / tax if tax and tax > 0 else np.nan,
                     'cost_to_tax_high': 3 * h * HOUR_COST / tax if tax and tax > 0 else np.nan})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    d = run()
    d.to_csv(ROOT / 'data/results/v3_admin.csv', index=False)
    g = d.groupby('type').agg(n=('hours', 'size'), forms=('forms_per_year', 'median'), payments=('payments_per_year', 'median'), hours=('hours', 'median'),
                              ratio_low=('cost_to_tax_low', 'median'), ratio_high=('cost_to_tax_high', 'median'),
                              over_tax_high=('cost_to_tax_high', lambda x: (x > 1).mean()), over10_low=('cost_to_tax_low', lambda x: (x > 0.1).mean()))
    print(g.round(3).to_string())
    g2 = d.groupby('type').agg(forms2=('forms_both_waves', 'median'), pay2=('payments_both_waves', 'median'), hours2=('hours_both_waves', 'median'),
                               ratio_high2=('cost_to_tax_high_both_waves', 'median'),
                               over10=('cost_to_tax_high_both_waves', lambda x: (x > 0.1).sum()))
    print(g2.round(3).to_string())
