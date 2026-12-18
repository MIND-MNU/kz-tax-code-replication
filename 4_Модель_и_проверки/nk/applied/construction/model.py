"""12.7: строительный подрядчик на госзаказе, НДС и кассовый разрыв.

Норма и допущения. Оборот по работам возникает в день подписания акта выполненных работ (НК ст. 460 п. 3), не в день аванса и не в день оплаты:
в разделе НДС (ст. 449-468) нормы об обороте по авансу для строительных работ нет, платёж заказчика на оборот не влияет. Налоговый период квартал (ст. 504),
НДС уплачивается не позднее 25 числа второго месяца после квартала (ст. 506, nk.nds.payment.payment_due). Зачёт входного НДС по субподряду и материалам по периоду
получения (ст. 481 п. 1, nk.nds.credit.credit_period_date). Неоплата заказчиком: уменьшение оборота по ст. 465 п. 1 пп. 1) не раньше чем через три года с начала квартала срока исполнения (unpaid_correction; Р4.7-1 снята).
Заказчик государственный: цена контракта с НДС, оплата через lag дней после акта, аванс долей adv в день подписания (на оборот не влияет).
Работы равными актами раз в месяц; доля затрат в цене без НДС cost_share, из них с НДС 16% доля vat_cost_share (остальное зарплата и прочее без НДС). Допущения записаны в docs/v4/construction/dopushcheniya.csv."""
from datetime import date, timedelta
import calendar
from nk.nds.payment import payment_due, tax_period
from nk.nds.credit import credit_period_date

RATE = 0.16


def add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def vat_flows(price_net: float = 100e6, months: int = 12, start: date = date(2026, 1, 31), lag_days: int = 30, adv: float = 0.0,
              cost_share: float = 0.85, vat_cost_share: float = 0.5) -> dict:
    """Потоки НДС по датам. Акты раз в месяц начиная с start (последний день месяца). НДС получен от заказчика: доля аванса adv в день start (с НДС), остальное через lag_days после акта.
    НДС в бюджет: по кварталам, нетто (начисленный минус зачёт по затратам месяца акта), срок ст. 506. Возвращает списки (дата, сумма) и показатели."""
    act = price_net / months
    got, paid = [], []
    out_q, in_q = {}, {}
    if adv:
        got.append((start, adv * price_net * RATE))
    for i in range(months):
        d = add_months(start, i)
        got.append((d + timedelta(days=lag_days), act * RATE * (1 - adv)))
        q = tax_period(d)
        out_q[q] = out_q.get(q, 0) + act * RATE
        qc = tax_period(credit_period_date('domestic', receipt=d))
        in_q[qc] = in_q.get(qc, 0) + act * cost_share * vat_cost_share * RATE
    for q in sorted(set(out_q) | set(in_q)):
        paid.append((payment_due(q), out_q.get(q, 0) - in_q.get(q, 0)))
    return dict(got=got, paid=paid, vat_out=sum(out_q.values()), vat_in=sum(in_q.values()))


def peak_gap(**kw) -> dict:
    """Пик разрыва: наибольшая за период разность между НДС, уплаченным в бюджет нарастающим итогом, и НДС, полученным от заказчика нарастающим итогом (деньги подрядчика, замороженные в НДС).
    Затраты и зачёт входного НДС учтены в сумме к уплате. Если разность отрицательна, заказчик платит НДС раньше бюджета (подрядчик пользуется деньгами бюджета)."""
    f = vat_flows(**kw)
    ev = sorted([(d, v) for d, v in f['got']] + [(d, -v) for d, v in f['paid']])
    bal, peak, peak_d, neg, neg_d = 0.0, 0.0, None, 0.0, None
    for d, v in ev:
        bal += v
        if bal < peak:
            peak, peak_d = bal, d
        if bal > neg:
            neg, neg_d = bal, d
    return dict(gap=-peak, gap_date=peak_d, float_max=neg, float_date=neg_d, vat_out=f['vat_out'], vat_in=f['vat_in'], vat_net=f['vat_out'] - f['vat_in'])


def unpaid_correction(price_net: float = 100e6, months: int = 12, start: date = date(2026, 1, 31), due_days: int = 30, annual_rate: float = 0.20) -> dict:
    """Заказчик не платит вообще. Корректировка оборота по сомнительному требованию (НК ст. 465 п. 1 пп. 1)): право уменьшить оборот по истечении трёх лет с начала налогового периода
    (квартала), на который приходится срок исполнения требования (срок = день акта + due_days). Уменьшение отражается в декларации периода, в котором право использовано, НДС к уплате этого
    квартала меньше (ст. 465 п. 2: в пределах ранее отражённого оборота по прежней ставке); условия ст. 267 приняты выполненными. Начисленный НДС по акту платится по ст. 506 в срок
    квартала акта. Стоимость кредитования бюджета = НДС x annual_rate x дни от уплаты до срока платежа квартала корректировки / 365 (простой процент; ставка допущение dopushcheniya.csv).
    Возвращает по актам: сумма НДС, дата уплаты, квартал и срок эффекта корректировки, дни, стоимость."""
    act = price_net / months
    rows, vat_total, cost = [], 0.0, 0.0
    for i in range(months):
        d = add_months(start, i)
        due = d + timedelta(days=due_days)
        y, m = tax_period(due)
        # tax_period возвращает (год, номер квартала): начало квартала
        qstart = date(y, 3 * (m - 1) + 1, 1)
        right = date(qstart.year + 3, qstart.month, 1)
        cq = tax_period(right)
        pay = payment_due(tax_period(d))
        eff = payment_due(cq)
        vat = act * RATE
        days = (eff - pay).days
        c = vat * annual_rate * days / 365
        vat_total += vat
        cost += c
        rows.append(dict(act=d, vat=vat, paid=pay, right=right, quarter=cq, effect=eff, days=days, cost=c))
    return dict(rows=rows, vat=vat_total, cost=cost, first_right=rows[0]['right'], last_effect=rows[-1]['effect'], avg_days=sum(r['days'] for r in rows) / len(rows))
