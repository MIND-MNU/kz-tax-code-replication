"""12.5: переработчик с импортным сырьём. Партия сырья (ЕАЭС или третьи страны), продукция продаётся внутри РК и на экспорт.
Налог и сроки считает ядро (nk.nds.*, nk.eaeu.vat_docs, nk.admin.vat_refund), как в nk/applied/impvat/model.py (12.2а, исполнитель 6);
здесь добавлен ввоз из ЕАЭС с экспортом готовой продукции (в 12.2а его нет) и годовой поток из 12 ежемесячных партий.
Допущения: сырьё 100% стоимости партии без НДС, выручка = стоимость x (1 + наценка), облагаемый оборот и зачёт считаются в налоговом периоде зачёта
(квартал), срок заморозки считается от дня уплаты до дня нетто-платежа или возврата (закон Литтла для ровного потока)."""
from dataclasses import dataclass, replace
from datetime import date
from nk.nds.core import vat_period
from nk.nds.payment import RATE_STD, tax_period, declaration_window, payment_due
from nk.nds.credit import credit_period_date
from nk.eaeu.vat_docs import import_vat_payment_deadline
from nk.admin.vat_refund import refundable_excess, refund_deadline, simplified_refund_allowed
from nk.core.calendar import is_workday as _cal_workday
from nk.applied.impvat.model import _add_months, _cost


def is_workday(d: date) -> bool:
    """Календарь с праздниками (nk.core.calendar), как в 12.1.1д (Г4-30 п. 4)."""
    return _cal_workday(d)


SOURCES = ('eaeu', 'third')
CONSTANT_SHARE = 0.7  # НК ст. 126 п. 2 пп. 2)


@dataclass(frozen=True)
class Proc:
    value: float = 1_000_000.0
    release: date = date(2026, 2, 10)
    rate: float = 0.16
    export_share: float = 1.0
    markup: float = 0.30
    constant: bool | None = None  # постоянная реализация по нулевой ставке (ст. 126 п. 2); None: от доли, постоянной считается при доле не менее 70% (пп. 2))
    simplified: bool = False    # хочет упрощённый порядок (ст. 127): 15 рабочих дней, иначе 55 (ст. 128 п. 5)
    monitoring: bool = False    # налоговый мониторинг (ст. 127 п. 2 пп. 1))
    confirmed_12m: bool = False # в предыдущие 12 месяцев подтверждён возврат по проверке (ст. 127 п. 3 пп. 2)); у начинающего экспортёра нет
    steady: bool = False        # устойчивое состояние упрощённого порядка: подтверждение даёт только тематическая проверка (Г4-30 п. 1), доля тематических по датам
    carry_months: float = 12.0  # срок, на который оценивается непросроченный остаток превышения, не подлежащий возврату
    processing: bool = False    # Р4.5-1 вариант А: сырьё ввезено под таможенную процедуру переработки на таможенной территории (НК ст. 479 п. 1 пп. 5)),
                                # при которой ввозной НДС не начисляется; вариант Б (по умолчанию) НДС начисляется и возвращается. Только при экспорте 100%.


def run(source: str, p: Proc = Proc()) -> dict:
    if p.processing:
        if source != 'third':
            # НК ст. 479 п. 1 пп. 5): освобождён ввоз «товаров, подлежащих таможенному декларированию ... с помещением под таможенную процедуру».
            # Товары из государств-членов ЕАЭС во взаимной торговле не декларируются и под процедуру переработки не помещаются (Г4-42).
            raise ValueError('процедура переработки применима только к сырью из третьих стран (Г4-42, НК ст. 479 п. 1 пп. 5))')
        # НК ст. 479 п. 1 пп. 5): импорт с помещением под процедуру, предусматривающую освобождение от налогов, не облагается НДС.
        # Процедура переработки освобождает от налогов по ТК ЕАЭС (текста в sources нет, NEED_SOURCES.md): допущение варианта А.
        # Если продукция частично уходит на внутренний рынок, НДС начисляется по выпуску для внутреннего потребления: не смоделировано.
        if p.export_share < 1.0:
            raise ValueError('переработка без вывоза всей продукции не смоделирована (Р4.5-1, вариант А)')
        return {'источник': source, 'доля_экспорта': p.export_share, 'НДС': 0.0, 'дата_уплаты': p.release, 'дата_возврата_или_нетто': p.release,
                'дни': 0, 'вид': 'не начисляется (переработка)', 'превышение': 0.0, 'возврат': 0.0, 'переносится': 0.0, 'цена_денег_тг': 0.0}
    vat = p.value * RATE_STD
    if source == 'eaeu':
        pay = import_vat_payment_deadline(p.release.year, p.release.month)
        base = credit_period_date('import_eaeu', payment=pay, import_period_end=date(p.release.year, p.release.month, 1))
    else:
        pay = p.release
        base = credit_period_date('import_non_eaeu', release=p.release)
    per = tax_period(base)
    sale = p.value * (1 + p.markup)
    s = p.export_share
    r = vat_period(turnover_std=sale * (1 - s), turnover_zero=sale * s, credit=vat)
    excess = max(-r.payable, 0.0)
    net = payment_due(per, 'period')
    if excess == 0:
        back, refund, carried, kind = net, 0.0, 0.0, 'нетто-платёж'
        cost = _cost(vat, p.rate, pay, net)
    else:
        constant = p.constant if p.constant is not None else s >= CONSTANT_SHARE
        refund = refundable_excess(excess, vat * s, constant)
        decl = declaration_window(per)[1]
        order = 'simplified' if p.simplified and simplified_refund_allowed(p.monitoring, s, False, p.confirmed_12m) else 'thematic'
        back = refund_deadline(order, decl, is_workday)
        carried = excess - refund
        kind = 'возврат'
        cost = _cost(refund, p.rate, pay, back) + _cost(carried, p.rate, pay, _add_months(p.release, p.carry_months)) + _cost(vat - excess, p.rate, pay, net)
    return {'источник': source, 'доля_экспорта': s, 'НДС': vat, 'дата_уплаты': pay, 'дата_возврата_или_нетто': back, 'дни': (back - pay).days,
            'вид': kind, 'превышение': excess, 'возврат': refund, 'переносится': carried, 'цена_денег_тг': cost}


def thematic_share(years: int = 8, start_year: int = 2026) -> float:
    """Доля требований, идущих тематической проверкой, при квартальных требованиях и жадном выборе (тематическая только когда упрощённый закрыт).
    НК ст. 127 п. 3 пп. 2): упрощённый возврат на дату требования возможен, если за 12 месяцев до неё есть сумма, подтверждённая по результатам
    налоговой проверки; подтверждает только тематическая проверка (ст. 127 п. 1: упрощённый «без налоговой проверки»). Дата подтверждения: день
    возврата по тематической проверке (ст. 128 п. 5, 55 рабочих дней), оценка сверху. Первый год (начало) не считается: берутся годы после
    первого полного цикла."""
    confirmed = []   # даты подтверждения
    orders = []
    for y in range(start_year, start_year + years):
        for q in range(1, 5):
            claim = declaration_window((y, q))[1]
            ok = any(c <= claim and (claim - c).days <= 365 for c in confirmed)
            if ok:
                orders.append('simplified')
            else:
                orders.append('thematic')
                confirmed.append(refund_deadline('thematic', claim, is_workday))
    tail = orders[4:]   # без первого года
    return tail.count('thematic') / len(tail)


def annual(source: str, p: Proc, import_per_year: float = 1_200_000_000.0) -> dict:
    """12 ровных ежемесячных партий (10 число месяца): средний срок заморозки и цена денег за год при годовом импорте сырья.
    Замороженный остаток = цена денег / ставка (сумма x дни / 365 по всем частям: возврат, нетто-платёж, перенос), средний срок = остаток x 365 / весь НДС.
    p.steady и simplified: смесь тематических (доля thematic_share) и упрощённых требований (Г4-30 п. 1)."""
    def one(q: Proc):
        res = [run(source, replace(q, release=date(2026, m, 10), value=import_per_year / 12)) for m in range(1, 13)]
        return sum(r['цена_денег_тг'] for r in res), sum(r['НДС'] for r in res)
    if p.simplified and p.steady:
        w = thematic_share()
        c_t, vat = one(replace(p, simplified=False, confirmed_12m=False))
        c_s, _ = one(replace(p, confirmed_12m=True))
        cost = w * c_t + (1 - w) * c_s
    else:
        cost, vat = one(p)
    if vat == 0:  # переработка: НДС при ввозе не начисляется, срока заморозки нет
        return {'средний_срок_дней': 0.0, 'цена_денег_год_тг': 0, 'замороженный_остаток_тг': 0}
    frozen = cost / p.rate
    return {'средний_срок_дней': round(frozen * 365 / vat, 1), 'цена_денег_год_тг': round(cost), 'замороженный_остаток_тг': round(frozen)}
