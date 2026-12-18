"""НК ст. 189-197: принудительное взыскание (пороги) и обжалование уведомления о результатах налоговой проверки (сроки)."""
from datetime import date
from typing import Callable
from nk.admin.closure import add_workdays

INDIVIDUAL_DEBT_MRP = 1          # ст. 190 п. 1
TRAVEL_BAN_MONTHS = 3            # ст. 189 п. 1 ч. 2
TAX_ORDER_DAYS = 5               # ст. 190 п. 2 (срок исполнения налогового приказа)
APPEAL_FILING_DAYS = 30          # ст. 192 п. 1
REVIEW_DAYS_MONITORED = 45       # ст. 195 п. 1 пп. 1)
REVIEW_DAYS_OTHER = 30           # ст. 195 п. 1 пп. 2)
EXTEND_ADD_DAYS = 15             # ст. 196 п. 3 пп. 1)
EXTEND_MAX_DAYS = 90             # ст. 196 п. 3 пп. 2)


def individual_debt_collection_applies(debt: float, mrp: float = 4325.0) -> bool:
    """НК ст. 190 п. 1: взыскание налоговой задолженности физического лица (налоговым приказом) при непогашении задолженности более 1 МРП на 1 января финансового года."""
    return debt > INDIVIDUAL_DEBT_MRP * mrp


def travel_ban_applies(debt: float, limit: float, months_unpaid: float, measures_applied: bool = True, as_of: date = date(2026, 12, 5)) -> bool:
    """НК ст. 189 п. 1 ч. 2: постановление о временном ограничении на выезд (первого руководителя) выносится, если налогоплательщик не погашает задолженность выше предельного размера
    более трёх месяцев со дня возникновения и к нему применены предусмотренные меры (приостановление операций и др.)."""
    if as_of < date(2026, 7, 1):     # ст. 189 вводится в действие с 01.07.2026 (ст. 848 п. 1 пп. 1))
        return False
    return debt > limit and months_unpaid > TRAVEL_BAN_MONTHS and measures_applied


def bank_account_collection_applies(debt: float, limit: float) -> bool:
    """НК ст. 185 п. 1: взыскание за счёт денег на банковских счетах в принудительном порядке при непогашении налоговой задолженности в сумме, превышающей предельный размер
    налоговой задолженности (limit: ст. 5 пп. 4), nk/admin/measures.py::debt_limit)."""
    return debt > limit


def debtor_collection_applies(debt: float, limit: float, bank_account_measure_applied: bool) -> bool:
    """НК ст. 186 п. 1: взыскание обращается на деньги на счетах дебиторов при непогашении задолженности сверх предельного размера после принятия меры взыскания за счёт денег
    на банковских счетах самого налогоплательщика (ст. 185)."""
    return debt > limit and bank_account_measure_applied


def tax_order_deadline(delivered: date, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 190 п. 2: срок исполнения налогового приказа пять рабочих дней, следующих за днём вручения."""
    return add_workdays(delivered, TAX_ORDER_DAYS, is_workday)


def appeal_filing_deadline(notice_delivered: date, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 192 п. 1: жалоба на уведомление о результатах налоговой проверки подаётся в течение тридцати рабочих дней, следующих за днём вручения уведомления."""
    return add_workdays(notice_delivered, APPEAL_FILING_DAYS, is_workday)


def appeal_review_deadline(registered: date, on_monitoring: bool, is_workday: Callable[[date], bool], extension_days: int = 0, additions: int = 0,
                           study_extension_days: int = 0, suspensions: tuple = ()) -> date:
    """НК ст. 195 п. 1, ст. 196: срок рассмотрения жалобы не более 45 рабочих дней (налогоплательщики на мониторинге) и 30 рабочих дней (остальные), следующих за днём регистрации;
    в этот срок не включаются сроки продления и приостановления (ст. 195 п. 1 ч. 2).
    Продление (п. 3): пп. 1) на 15 рабочих дней за каждое дополнение к жалобе (additions x EXTEND_ADD_DAYS); пп. 2) уполномоченным органом при дополнительном изучении до 90 рабочих дней
    (study_extension_days, не более EXTEND_MAX_DAYS: читается как предел самого продления). extension_days: прочие добавленные рабочие дни (обратная совместимость).
    Приостановление (п. 1): suspensions - пары (с даты, по дату): пп. 1) тематическая проверка с даты назначения до истечения 15 рабочих дней после получения акта
    (suspension_end_thematic), пп. 2) запрос с даты направления до даты получения ответа; рабочие дни приостановления в срок не включаются (день начала включительно,
    день окончания нет)."""
    base = REVIEW_DAYS_MONITORED if on_monitoring else REVIEW_DAYS_OTHER
    study = min(max(study_extension_days, 0), EXTEND_MAX_DAYS)
    # Приостановление «с даты ... до даты» (ст. 196 п. 1 пп. 1), 2), sources/nk/st_0196.txt строки 3, 5): день начала входит
    # в период, день окончания (дата получения ответа, дата истечения 15 рабочих дней) не входит: полуоткрытый [start, end).
    paused = 0
    for start, end in suspensions:
        d = start
        while d < end:
            if is_workday(d):
                paused += 1
            d = date.fromordinal(d.toordinal() + 1)
    return add_workdays(registered, base + max(extension_days, 0) + EXTEND_ADD_DAYS * max(additions, 0) + study + paused, is_workday)


def suspension_end_thematic(act_received: date, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 196 п. 1 пп. 1): приостановление на время тематической (повторной тематической) проверки оканчивается через пятнадцать рабочих дней после получения акта проверки."""
    return add_workdays(act_received, 15, is_workday)


def appeal_filing_date(method: str, registered: date | None = None, postmark: date | None = None, portal_sent: date | None = None) -> date:
    """НК ст. 192 п. 1 ч. 3: датой подачи жалобы являются: в явочном порядке ('in_person') дата регистрации уполномоченным органом; почтой или иной организацией связи ('post') дата
    отметки о приёме; электронным способом ('portal') дата отправки через веб-портал."""
    d = {'in_person': registered, 'post': postmark, 'portal': portal_sent}[method]
    if d is None:
        raise ValueError('нет даты для способа ' + method)
    return d


def appeal_in_time(method: str, notice_delivered: date, is_workday: Callable[[date], bool], registered: date | None = None, postmark: date | None = None,
                   portal_sent: date | None = None) -> bool:
    """НК ст. 192 п. 1: жалоба подана в срок, если дата подачи по способу (appeal_filing_date) не позже appeal_filing_deadline."""
    return appeal_filing_date(method, registered, postmark, portal_sent) <= appeal_filing_deadline(notice_delivered, is_workday)


def appeal_deadline_restoration(reason: str, incapacity_end: date, appeal_filed: date, petition_filed: date, is_workday: Callable[[date], bool],
                                has_substitute_structure: bool = False) -> bool:
    """НК ст. 192 п. 2-4: пропущенный срок подачи жалобы может быть восстановлен; уважительная причина только временная нетрудоспособность физического лица, в отношении которого
    проведена проверка, руководителя и (или) главного бухгалтера (п. 3); к организациям применяется, если структура не предусматривает лиц, замещающих их (has_substitute_structure=False
    для такой организации); ходатайство удовлетворяется при условии, что жалоба и ходатайство поданы не позднее десяти рабочих дней со дня окончания нетрудоспособности (п. 4)."""
    if reason != 'temporary_incapacity' or has_substitute_structure:
        return False
    limit = add_workdays(incapacity_end, 10, is_workday)
    return appeal_filed <= limit and petition_filed <= limit


def debtor_collection_amount(tax_debt: float, debtor_receivable_confirmed: float) -> float:
    """НК ст. 186 п. 6: инкассовые распоряжения на счета дебитора выставляются на сумму налоговой задолженности налогоплательщика в пределах подтверждённой дебиторской задолженности
    (акт сверки, акт проверки или решение суда)."""
    return min(max(tax_debt, 0.0), max(debtor_receivable_confirmed, 0.0))


def property_collection_allowed(accounts_insufficient: bool, debtors_insufficient: bool) -> bool:
    """НК ст. 187 п. 1, ст. 188: взыскание обращается на ограниченное в распоряжении имущество (и принудительный выпуск акций) при непогашении задолженности за счёт денег на банковских
    счетах и со счетов дебиторов."""
    return accounts_insufficient and debtors_insufficient


def arrears_excluding_appealed(notice_total: float, appealed_amount: float, in_appeal_period: bool) -> float:
    """НК ст. 191 п. 3, ст. 5 пп. 1): подача жалобы в уполномоченный орган приостанавливает исполнение уведомления о результатах проверки в обжалуемой части до решения по жалобе, иска в суд со дня
    принятия дела к производству; суммы в обжалуемой части в период обжалования не входят в недоимку. Возвращает сумму уведомления, подлежащую исполнению сейчас."""
    return max(notice_total - (max(appealed_amount, 0.0) if in_appeal_period else 0.0), 0.0)


def appeal_refused(late: bool = False, form_defective: bool = False, not_representative: bool = False, lawsuit_filed: bool = False) -> bool:
    """НК ст. 194 п. 1: отказ в рассмотрении жалобы: пропуск срока (пп. 1)), несоответствие жалобы ст. 193 (пп. 2)), жалоба подана не представителем (пп. 3)), подан иск в суд по тем же
    вопросам (пп. 4)). Отказ по пп. 2), 3) не исключает права подать жалобу повторно (п. 3)."""
    return late or form_defective or not_representative or lawsuit_filed
