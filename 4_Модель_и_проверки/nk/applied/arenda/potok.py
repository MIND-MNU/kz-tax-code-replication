"""12.8б: денежный поток арендодателя по датам. Аренда поступает равными частями в конце каждого месяца года Y; налоги платятся в сроки, по которым
платёж за год Y уходит в бюджет. Сроки (2026 год аренды, платёж в 2026-2027), без переноса на рабочий день и праздников:
- физлицо: ИПН по декларации до 15 сентября следующего года (НК ст. 418 п. 1), уплата через 10 дней, 25 сентября (ст. 419 п. 1); налог на имущество физлиц до 1 октября (ст. 603 п. 7);
- ИП упрощёнка: ИПН по полугодиям 25 августа и 25 февраля (ст. 727, как в nk/analysis/sroki.py), соцплатежи за себя 25 числа месяца, следующего за отчётным
  (Соцкодекс ст. 246, 248; ОСМС ст. 30 п. 6 пп. 2)), налог на имущество физлиц 1 октября (ст. 603 п. 7);
- ИП общий режим: ИПН по декларации до 31 марта (ст. 420 п. 2), уплата не позднее 10 апреля (ст. 421 п. 1); соцплатежи как выше; НДС за квартал 25 числа второго месяца (ст. 506 пп. 1));
  имущество 1 октября;
- ТОО общий режим: КПН по итогам года 10 апреля (ст. 347 п. 2), НДС за квартал 25 числа второго месяца, имущество 10 апреля (ст. 593 п. 8); авансы КПН не учтены (допущение: малое ТОО, ст. 348 п. 1 пп. 1));
- ТОО упрощённая декларация: налог по полугодиям 25 августа и 25 февраля (ст. 727), имущество 10 апреля (ст. 593 п. 8).
А4-3 п. 1: юридические лица (и ИП на общем режиме по объектам в предпринимательской деятельности, вариант ip_property='B') с расчётной суммой налога на имущество
выше 300 МРП (ст. 596 п. 1; 1 297 500 тг) платят текущие платежи равными долями 25 февраля, 25 мая, 25 августа и 25 ноября налогового периода (ст. 593 п. 6) вместо 10 апреля
(допущение: расчётная сумма равна налогу, доплаты по декларации нет). ИП на упрощённой декларации плательщиком текущих платежей не является (ст. 596 п. 1 исключение).
Вариант B (глава 66) у ИП: декларация 700 до 31 марта (ст. 596 п. 3 пп. 2)), налог не позднее 10 апреля (ст. 593 п. 8); вариант A (глава 65): 1 октября (ст. 603 п. 7).
Запуск: python3 -m nk.applied.arenda.potok"""
import csv, datetime as dt, pathlib
from nk.total import ip_self_contrib
from nk.analysis.admin_load import CURRENT_PAYMENTS_THRESHOLD, SELF_SOCIAL_READING
from .model import FORMS, burden, P

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/arenda"
Y = 2026


def schedule(form: str, V: float, rent: float, n: int = 1, ip_property: str = 'A') -> list:
    """Список (дата, вид, сумма) платежей за аренду года Y."""
    b = burden(form, V, rent, n, ip_property)
    R = b['rent_total']
    social = 0.0
    if form in ('ip_simpl', 'ip_gen'):
        inc = R - b['vat']
        profit = max(inc - b['property'], 0.0) if form == 'ip_gen' else inc
        c = ip_self_contrib(profit / 12, P, 'full')
        social = (c['opv'] + c['so'] + c['osms']) * 12
    income_tax = b['income_tax_and_social'] - social
    ev = []
    prop = b['property']
    # А4-3 п. 1, 4: сроки налога на имущество юридического лица и ИП по главе 66 (вариант B)
    legal_prop = form in ('too_gen', 'too_simpl') or (form in ('ip_gen', 'ip_simpl') and ip_property == 'B')
    current = prop > CURRENT_PAYMENTS_THRESHOLD and (form in ('too_gen', 'too_simpl') or (form == 'ip_gen' and ip_property == 'B'))

    def add_property():
        if not prop:
            return
        if current:
            for d in (dt.date(Y, 2, 25), dt.date(Y, 5, 25), dt.date(Y, 8, 25), dt.date(Y, 11, 25)):
                ev.append((d, 'текущий платёж по налогу на имущество', prop / 4))
        elif legal_prop:
            ev.append((dt.date(Y + 1, 4, 10), 'налог на имущество', prop))
        else:
            ev.append((dt.date(Y + 1, 10, 1), 'налог на имущество', prop))

    if social:
        for m in range(1, 13):                       # за месяц m платят 25 числа месяца m+1
            d = dt.date(Y, m + 1, 25) if m < 12 else dt.date(Y + 1, 1, 25)
            ev.append((d, 'соцплатежи ИП за себя', social / 12))
    if form == 'fiz':
        ev.append((dt.date(Y + 1, 9, 25), 'ИПН', income_tax))
        add_property()
    elif form in ('ip_simpl', 'too_simpl'):
        ev.append((dt.date(Y, 8, 25), 'налог упрощёнки (1 полугодие)', income_tax / 2))
        ev.append((dt.date(Y + 1, 2, 25), 'налог упрощёнки (2 полугодие)', income_tax / 2))
        add_property()
    elif form == 'ip_gen':
        ev.append((dt.date(Y + 1, 4, 10), 'ИПН', income_tax))
        add_property()
    elif form == 'too_gen':
        ev.append((dt.date(Y + 1, 4, 10), 'КПН', income_tax))
        add_property()
    if b['vat']:
        for q, d in enumerate((dt.date(Y, 5, 25), dt.date(Y, 8, 25), dt.date(Y, 11, 25), dt.date(Y + 1, 2, 25))):
            ev.append((d, 'НДС за квартал', b['vat'] / 4))
    return sorted(ev)


def metrics(form: str, V: float, rent: float, n: int = 1, ip_property: str = 'A') -> dict:
    """Средний срок между получением аренды и уплатой налога (дней, взвешено суммой; аренда приходит равномерно, средняя дата 1 июля Y);
    доля налогов, уплаченных до 31 декабря Y; пик нагрузки в месяц (сумма платежей за месяц, тг)."""
    ev = schedule(form, V, rent, n, ip_property)
    tot = sum(a for _, _, a in ev)
    mid = dt.date(Y, 7, 1)
    lag = sum((d - mid).days * a for d, _, a in ev) / tot if tot else 0.0
    paid_in_year = sum(a for d, _, a in ev if d.year == Y) / tot if tot else 0.0
    by_month = {}
    for d, _, a in ev:
        by_month[(d.year, d.month)] = by_month.get((d.year, d.month), 0.0) + a
    return {'total': round(tot), 'avg_lag_days': round(lag), 'share_paid_in_year': round(paid_in_year, 3), 'peak_month_tenge': round(max(by_month.values()))}


# Административная нагрузка: формы за год. Часы на форму = BASE_H + MIN_PER_IND/60 x число показателей (nk/analysis/chasy_form.py, допущения там же).
# Формы: 270 (декларация физлица о доходах и имуществе, НК ст. 418 п. 1, приказ о формах п. 1 пп. 11); А4-3 п. 3: раньше стояла «240», которой в своде нет),
# 910 (упрощённая, 2 раза), 220 (ИПН ИП общий режим, 1 раз), 100 (КПН, 1 раз), 300 (НДС, 4 раза, если оборот выше порога),
# 700 (налог на имущество: юрлицо; ИП по главе 66, ст. 596 п. 3 пп. 2)), 701 (расчёт текущих платежей до 15 февраля, ст. 596 п. 1 ч. 2, приказ п. 1 пп. 21)),
# только при расчётной сумме налога выше 300 МРП), 200 (ИПН и СН ежеквартально: у ИП без работников по варианту А развилки Р3.4-3, НК ст. 445 п. 1 абзац третий,
# 4 раза в год; по варианту Б нет). Физлицу и ИП по главе 65 налог на имущество исчисляет орган (ст. 603), деклараций 700 нет.
FORMS_BASE = {'fiz': {'270': 1}, 'ip_simpl': {'910': 2}, 'ip_gen': {'220': 1}, 'too_gen': {'100': 1, '700': 1}, 'too_simpl': {'910': 2, '700': 1}}
IND_FORMS = ('100', '200', '220', '270', '300', '700', '701', '910')


def forms_for(form: str, current: bool = False, reading: str = None, ip_property: str = 'A', vat_payer: bool = False) -> dict:
    """Формы за год (число подач). reading: развилка Р3.4-3 ('A' по умолчанию как в nk/analysis/admin_load.py::SELF_SOCIAL_READING, 'B')."""
    reading = reading or SELF_SOCIAL_READING
    f = dict(FORMS_BASE[form])
    if form in ('ip_simpl', 'ip_gen') and reading == 'A':
        f['200'] = 4
    if form in ('ip_simpl', 'ip_gen') and ip_property == 'B':
        f['700'] = 1
    if current:
        f['701'] = 1
    if vat_payer and form in ('ip_gen', 'too_gen'):
        f['300'] = 4
    return f


def indicators() -> dict:
    from nk.analysis import chasy_form as C
    import re
    t = C.FORMS.read_text(encoding='utf-8')
    return {f: len(set(re.findall(rf'\b{f}\.(\d\d)\.(\d{{3}}(?:\.\d+)?)\b', t))) for f in IND_FORMS}


def admin(form: str, vat_payer: bool = False, V: float = 40e6, rent: float = None, n: int = 1, reading: str = None, ip_property: str = 'A') -> dict:
    from nk.analysis import chasy_form as C
    rent = 0.06 * V if rent is None else rent
    b = burden(form, V, rent, n, ip_property)
    current = b['property'] > CURRENT_PAYMENTS_THRESHOLD and (form in ('too_gen', 'too_simpl') or (form == 'ip_gen' and ip_property == 'B'))
    ind = indicators()
    forms = forms_for(form, current, reading, ip_property, vat_payer)
    hours = sum(k * (C.BASE_H + C.MIN_PER_IND / 60 * ind.get(f, 0)) for f, k in forms.items())
    payments = len(schedule(form, V, rent, n, ip_property))
    return {'form': form, 'reading': reading or SELF_SOCIAL_READING, 'ip_property': ip_property, 'V': V, 'n': n, 'current_payments': current,
            'filings_per_year': sum(forms.values()), 'hours_per_year': round(hours, 1), 'payment_dates': payments}


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for f in FORMS:
        for V, y in ((10e6, 0.06), (40e6, 0.06), (160e6, 0.06)):
            m = metrics(f, V, y * V)
            rows.append({'form': f, 'V': V, 'rent': y * V, **m})
    with open(OUT / 'potok.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sched = []
    for f in FORMS:
        for d, k, a in schedule(f, 10e6, 600000.0):
            sched.append({'form': f, 'date': d.isoformat(), 'kind': k, 'amount': round(a)})
    with open(OUT / 'potok_grafik.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['form', 'date', 'kind', 'amount'])
        w.writeheader()
        w.writerows(sched)
    adm = []
    for reading in ('A', 'B'):
        adm += [admin(f, reading=reading) for f in FORMS] + [dict(admin(f, True, reading=reading), form=f + '_nds') for f in ('ip_gen', 'too_gen')]
    # А4-3: вариант B главы 66 у ИП и объекты выше порога текущих платежей (ТОО: 160 000 000 тг одна квартира; портфель 3 квартиры по 40 000 000 тг)
    adm += [admin(f, ip_property='B') for f in ('ip_simpl', 'ip_gen')]
    adm += [admin('too_gen', V=160e6), admin('too_simpl', V=40e6, n=7), admin('too_gen', V=40e6, n=3)]
    with open(OUT / 'administrirovanie.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(adm[0]))
        w.writeheader()
        w.writerows(adm)
    return rows


if __name__ == '__main__':
    for r in run():
        print(r)
