"""КПН: заявление об участии (контроле) в КИК и признание резидента владеющим (НК ст. 336)."""
from datetime import date, timedelta
from typing import Optional
from nk.nonres.treaty_refund import add_working_days
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

STATEMENT_DEADLINE_MD = (3, 31)       # п. 1
NOTICE_RESPONSE_WORKING_DAYS = 30     # п. 5
APPEAL_WORKING_DAYS = 15              # п. 9


def statement_required(exempt_by_art334_p1_pp1: bool) -> bool:
    """НК ст. 336 п. 1 часть третья: заявление не представляют резиденты, отвечающие пп. 1) п. 1 ст. 334 (косвенное участие через другого резидента)."""
    return not exempt_by_art334_p1_pp1


def statement_deadline(tax_year: int, reading_64: str = 'B') -> date:
    """НК ст. 336 п. 1-2: заявление представляется по состоянию на 31 декабря отчётного периода, не позднее 31 марта года, следующего за отчётным, в налоговый орган по месту жительства или нахождения.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(tax_year + 1, *STATEMENT_DEADLINE_MD), reading_64)


def notice_response_deadline(notice_received: date) -> date:
    """НК ст. 336 п. 5: при согласии с нарушениями в уведомлении резидент представляет заявление и налоговую отчётность с налоговым обязательством по ст. 335 не позднее 30 рабочих дней, следующих за днём
    получения уведомления об устранении нарушений."""
    return add_working_days(notice_received, NOTICE_RESPONSE_WORKING_DAYS)


def recognised_as_holder(notice_sent: bool, complied_with_notice: bool, complaint_filed: bool, rebutted_by_explanations_and_documents: bool, complaint_rejected: bool = False,
                      explanations_filed: bool = False, reading: str = 'B') -> bool:
    """НК ст. 336 п. 4-8, 10: при информации налогового органа о владении или контроле (в т. ч. от иностранных органов по международному обмену) и непредставлении заявления направляется уведомление; резидент признаётся
    прямо, косвенно или конструктивно владеющим долями либо контролирующим КИК, если: исполнил уведомление (п. 5: согласие); либо жалобы нет и уведомление не исполнено (п. 8 пп. 1)); либо пояснения и документы
    не опровергают информацию (п. 8 пп. 2)); либо жалоба отклонена (суд, вышестоящий налоговый орган, уполномоченный орган) и уведомление или решение не исполнены (п. 10). Без уведомления: False.
    Развилка Р2-3-23, находка Н2.3-34 (неопределённость: термин «исполнение уведомления» для ст. 336 не определён): п. 8 пп. 1) требует двух условий сразу: «при отсутствии жалобы ... и неисполнении
    налогоплательщиком уведомления»; пояснение по п. 6 пп. 1) есть предусмотренный ответ на уведомление, для него п. 8 пп. 2) даёт отдельное правило (по итогам рассмотрения пояснений); ср. ст. 137 п. 4 пп. 2).
    B (по умолчанию): пп. 1) только если не поданы ни пояснения, ни жалоба; поданные без жалобы пояснения оцениваются по пп. 2) (не опровергают: признан). A (буквальный, лишает смысла слова «и неисполнении»
    и пп. 2)): отсутствие жалобы достаточно, пояснения (explanations_filed) на вывод не влияют. Пример: КИК с прибылью 10 000 000, пояснение с документами, жалобы нет: A признан (КПН 2 000 000), B не признан (0)."""
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    if not notice_sent:
        return False
    if complied_with_notice:
        return True
    if not complaint_filed:
        if reading == 'B' and explanations_filed:
            return not rebutted_by_explanations_and_documents
        return True
    if not rebutted_by_explanations_and_documents:
        return True
    return complaint_rejected


def appeal_deadline(decision_received: date) -> date:
    """НК ст. 336 п. 9: решение о признании резидента владеющим или контролирующим КИК можно обжаловать в уполномоченный орган не позднее 15 рабочих дней с даты получения решения."""
    return add_working_days(decision_received, APPEAL_WORKING_DAYS)


def provisions_apply_when_statement_without_cfc_info() -> bool:
    """НК ст. 336 п. 11: пункты 4-10 применяются и при своевременном представлении заявления без сведений об одной или нескольких КИК."""
    return True
