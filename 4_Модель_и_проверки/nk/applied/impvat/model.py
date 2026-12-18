"""12.2а: схемы уплаты, зачёта и возврата НДС импортёра на ядре nk/. Единица: партия импорта таможенной стоимостью V тг (НДС 16%, ст. 503 п. 1).
Налог считают функции ядра: nk.nds.core.vat_period, nk.nds.credit.credit_period_date, nk.nds.payment.tax_period/declaration_window/payment_due,
nk.eaeu.vat_docs.import_vat_payment_deadline, nk.admin.vat_refund.refundable_excess/refund_deadline/constant_zero_rate_sales.
Схемы:
 equip_3c_cash   оборудование из третьих стран не из перечня ст. 508 п. 1: НДС таможне при выпуске (ст. 506 пп. 2)), зачёт в периоде выпуска (ст. 481 п. 2 пп. 1));
                 покупатель-инвестор без облагаемого оборота: превышение переносится (ст. 510 п. 1) до начала реализации;
 equip_3c_offset оборудование из перечня ст. 508 п. 1 (метод зачёта, п. 3: начисление и зачёт одновременно, денег нет);
 raw_3c_domestic сырьё из третьих стран, продажа внутри РК: НДС при выпуске, зачёт в периоде выпуска, возмещение через нетто-платёж по ст. 506 пп. 1);
 raw_3c_export   то же, продажа на экспорт по нулевой ставке (ст. 467, 503 п. 4): превышение, возврат по ст. 125-128;
 eaeu_cash       ввоз из ЕАЭС не из перечня: заявление и НДС до 20 числа месяца после месяца принятия на учёт (ст. 530 п. 2, 5), зачёт по дате платежа, не ранее 20 числа (ст. 481 п. 2 пп. 2));
 eaeu_offset     ввоз из ЕАЭС из перечня ст. 509 п. 1: метод зачёта;
 reduced_sale    сырьё (субстанции) ввозится по ставке vat_import_rate, продажа готовых лекарств по сниженной ставке ст. 503 п. 2 пп. 1)
                 (5% 2026, 10% 2027); превышение входного НДС над начисленным не возвращается и копится (ст. 510 п. 1), это потеря;
 no_credit       импортёр не плательщик НДС (ст. 99, 722 п. 4 пп. 2)): зачёта нет, НДС входит в затраты (ст. 480 п. 1).
Переключатель Params.art134_days (НК ст. 134 п. 1-3): для raw_3c_domestic и raw_3c_export уплата НДС сдвигается на заданное число дней, но не дальше конца налогового периода зачёта: ст. 480 п. 7 пп. 1) берёт в зачёт не более уплаченной в бюджет суммы, при уплате позже зачёт перешёл бы в следующий период (не смоделировано, Г4-54);
по умолчанию 0, потому что срок определяет уполномоченный орган (п. 3), а перечень товаров и плательщиков (п. 2) в sources нет (NEED_SOURCES.md).
Не входит: срок уплаты по таможенному законодательству ЕАЭС (официального текста нет в sources, NEED_SOURCES.md): допущение «НДС уплачен в день выпуска» согласуется с ТК ЕАЭС ст. 136 п. 9 (до выпуска, если иной срок не установлен; проверено по двум копиям текста 07.12.2026, вторичные); в копии ст. 59 отсрочка упомянута только для ввозных пошлин; праздничные дни (только выходные)."""
from dataclasses import dataclass
from datetime import date, timedelta
from nk.nds.core import vat_period
from nk.nds.payment import RATE_STD, tax_period, period_end, declaration_window, payment_due
from nk.nds.credit import credit_period_date
from nk.eaeu.vat_docs import import_vat_payment_deadline
from nk.admin.vat_refund import refundable_excess, constant_zero_rate_sales, refund_deadline

SCHEMES = ('equip_3c_cash', 'equip_3c_offset', 'raw_3c_domestic', 'raw_3c_export', 'eaeu_cash', 'eaeu_offset', 'no_credit', 'reduced_sale')


def is_workday(d: date) -> bool:
    return d.weekday() < 5


@dataclass(frozen=True)
class Params:
    value: float = 1_000_000.0       # таможенная стоимость партии без НДС
    release: date = date(2026, 2, 10)  # дата выпуска (третьи страны) или принятия на учёт (ЕАЭС)
    rate: float = 0.16               # цена денег: базовая ставка НБРК 15,75%, округление (dopushcheniya_nds.csv)
    export_share: float = 1.0        # доля продукции на экспорт (raw_3c_export)
    markup: float = 0.30             # наценка выручки над стоимостью сырья (допущение): выручка = value * (1 + markup)
    constant: bool = True            # постоянная реализация по нулевой ставке (ст. 126 п. 2): иначе возврат части
    ramp_months: float = 12.0        # equip_3c_cash: через сколько месяцев после выпуска начинается облагаемая реализация (допущение)
    simplified: bool = False         # упрощённый порядок возврата (ст. 127): 15 рабочих дней; иначе 55 рабочих дней (ст. 128 п. 5)
    art134_days: int = 0             # НК ст. 134: отсрочка уплаты ввозного НДС по сырью из третьих стран для плательщиков из перечня; срок в НК не задан (п. 3), 0 = нет (по умолчанию)
    vat_import_rate: float = RATE_STD  # ставка ввозного НДС: 16% (ст. 503 п. 1) или 5%/10% для ввоза лекарств (ст. 503 п. 2 пп. 1)


def _days(a: date, b: date) -> int:
    return (b - a).days


def run(scheme: str, p: Params = Params()) -> dict:
    """Одна партия: даты, суммы, срок заморозки НДС и цена денег. Ключи: НДС_импорта, уплачено, дата_уплаты, дата_возврата_или_нетто, дни, цена_денег_тг, потеря_тг (невозвращаемое)."""
    vat = p.value * p.vat_import_rate
    if scheme in ('equip_3c_offset', 'eaeu_offset'):
        return _res(scheme, vat, 0.0, p.release, p.release, 0.0, 0.0, 'метод зачёта: начисление и зачёт одновременно (ст. 508 п. 3, ст. 509 п. 5)')
    if scheme == 'no_credit':
        return _res(scheme, vat, vat, p.release, None, vat, vat, 'зачёта нет: НДС в затратах импортёра')
    if scheme.startswith('eaeu'):
        pay = import_vat_payment_deadline(p.release.year, p.release.month)
        base_credit = credit_period_date('import_eaeu', payment=pay, import_period_end=date(p.release.year, p.release.month, 1))
    else:
        pay = p.release
        base_credit = credit_period_date('import_non_eaeu', release=p.release)
    per = tax_period(base_credit)
    if scheme == 'equip_3c_cash':
        # зачёт сразу, но начислять нечего до начала продаж: превышение переносится, возврата нет (ст. 125 п. 2, ст. 510 п. 1)
        back = _add_months(p.release, p.ramp_months)
        r = vat_period(credit=vat)
        return _res(scheme, vat, vat, pay, back, _cost(vat, p.rate, pay, back), 0.0, f'превышение {round(-r.payable)} переносится до начала реализации (ступень {p.ramp_months} мес.), возврата нет')
    if scheme == 'reduced_sale':
        # Г4-35: ввоз по vat_import_rate, продажа по сниженной ставке ст. 503 п. 2 пп. 1) (ядро: vat_period со ставкой 5% или 10%).
        # Превышение зачёта над начисленным (-payable > 0) не возвращается при постоянной реализации по сниженной ставке: это потеря.
        # Цена денег только на часть зачёта, которая реально погашена начисленным (иначе двойной учёт с потерей).
        net_date = payment_due(tax_period(credit_period_date('import_non_eaeu', release=p.release)), 'period')
        r = vat_period(turnover_reduced=p.value * (1 + p.markup), credit=vat, year=p.release.year)
        excess = max(-r.payable, 0.0)
        netted = min(r.credit_allowed, r.accrued)
        return _res(scheme, vat, vat, p.release, net_date, _cost(netted, p.rate, p.release, net_date), excess,
                    f'ввоз {round(vat)} по {p.vat_import_rate:.0%}, начислено {round(r.accrued)} по сниженной ставке {p.release.year}, зачтено {round(r.credit_allowed)}, превышение {round(excess)} не возвращается')
    sale = p.value * (1 + p.markup)
    if scheme == 'raw_3c_domestic' and p.art134_days:
        # ст. 134: уплата сдвигается, но не позже нетто-платежа (тогда денег нет, заморозка 0)
        pay = min(p.release + timedelta(days=p.art134_days), period_end(per))
    if scheme in ('raw_3c_domestic', 'eaeu_cash'):
        net_date = payment_due(per, 'period')
        r = vat_period(turnover_std=sale, credit=vat)
        return _res(scheme, vat, vat, pay, net_date, _cost(vat, p.rate, pay, net_date), 0.0, f'зачёт в периоде {per[0]}-К{per[1]}, нетто-платёж {net_date}; к уплате {round(r.payable)}')
    if scheme == 'raw_3c_export':
        s = p.export_share
        r = vat_period(turnover_std=sale * (1 - s), turnover_zero=sale * s, credit=vat)
        excess = max(-r.payable, 0.0)
        refund = refundable_excess(excess, vat * s, p.constant)
        decl = declaration_window(per)[1]
        back = refund_deadline('simplified', decl, is_workday) if p.simplified else refund_deadline('thematic', decl, is_workday)
        if p.art134_days:
            pay = min(p.release + timedelta(days=p.art134_days), period_end(per))       # ст. 134: сдвиг не дальше конца периода зачёта
        carried = excess - refund
        # Г4-53: часть НДС, зачтённая против начисленного, заморожена до нетто-платежа периода (ст. 125 п. 1), возврат до срока возврата (ст. 127-128),
        # перенос до 12 месяцев с даты выпуска; «дни» = средневзвешенный срок по сумме НДС партии
        net_date = payment_due(per, 'period')
        netted = max(vat - excess, 0.0)
        carry_date = _add_months(p.release, 12)
        days = (netted * _days(pay, net_date) + refund * _days(pay, back) + carried * _days(pay, carry_date)) / vat if vat else 0.0
        cost = _cost(netted, p.rate, pay, net_date) + _cost(refund, p.rate, pay, back) + _cost(carried, p.rate, pay, carry_date)
        return _res(scheme, vat, vat, pay, back, cost, 0.0,
                    f'зачтено {round(netted)} до нетто-платежа {net_date}, превышение {round(excess)}, возврат {round(refund)} к {back}, переносится {round(carried)}',
                    refund=refund, carried=carried, days=days)
    raise ValueError(scheme)


def _add_months(d: date, m: float) -> date:
    return d + timedelta(days=round(m * 30.4375))


def _cost(amount: float, rate: float, a: date, b: date) -> float:
    return amount * rate * _days(a, b) / 365


def _res(scheme, vat, paid, pay_date, back_date, cost, loss, note, refund=None, carried=None, days=None) -> dict:
    # Средневзвешенный срок (Г4-53) считается делением и приходит float даже при целом значении; целое число дней
    # отдаём int, чтобы в CSV было «171», а не «171.0» (иначе tools/fig_v4.py падает на int(), см. К-4); дробное остаётся float.
    if isinstance(days, float) and days.is_integer():
        days = int(days)
    return {'схема': scheme, 'НДС_импорта': vat, 'уплачено_деньгами': paid, 'дата_уплаты': pay_date, 'дата_возврата_или_нетто': back_date,
            'дни': days if days is not None else (_days(pay_date, back_date) if back_date else None), 'цена_денег_тг': cost, 'потеря_тг': loss, 'пояснение': note,
            'возврат': refund, 'переносится': carried}


def frozen_stock(scheme: str, p: Params, import_vat_per_year: float) -> float:
    """Постоянно замороженный НДС при ровном потоке импорта: годовой НДС x срок заморозки / 365 (закон Литтла). Для no_credit это потеря, а не заморозка."""
    r = run(scheme, p)
    if r['дни'] is None or r['уплачено_деньгами'] == 0:
        return 0.0
    return import_vat_per_year * r['дни'] / 365
