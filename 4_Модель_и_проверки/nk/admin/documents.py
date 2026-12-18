"""НК ст. 50-51: дата представления документа налогоплательщиком в налоговый орган и дата вручения документа налоговым органом (от них зависят сроки)."""
from datetime import date
from typing import Optional

SUBMISSION_METHODS = ('in_person', 'registered_mail', 'electronic_central_node', 'electronic_portal')
DELIVERY_METHODS = ('registered_mail', 'electronic', 'state_corporation', 'personal')
NOTICE_KINDS = ('audit_result', 'liquidation_sums')     # ст. 51 п. 4: уведомление о результатах проверки, о суммах, начисленных в период ликвидации


def submission_allowed(method: str, is_vat_return: bool = False) -> bool:
    """НК ст. 50 п. 1 пп. 1): представление налоговой отчётности по НДС через Государственную корпорацию и почтой заказным письмом не допускается
    (method 'in_person' в налоговом органе допускается; через Государственную корпорацию: 'state_corporation')."""
    if method not in SUBMISSION_METHODS + ('state_corporation',):
        raise ValueError(method)
    return not (is_vat_return and method in ('registered_mail', 'state_corporation'))


def submission_date(method: str, registered: Optional[date] = None, mail_mark: Optional[date] = None, accepted_by_node: Optional[date] = None,
                    sent_via_portal: Optional[date] = None) -> Optional[date]:
    """НК ст. 50 п. 2: датой представления документа является: пп. 1) дата регистрации налоговым органом или Государственной корпорацией (явочный порядок, 'in_person');
    пп. 2) дата отметки о приёме почтой ('registered_mail'); пп. 3) дата принятия центральным узлом системы налогового органа ('electronic_central_node', налоговая отчётность);
    пп. 4) дата отправки через веб-портал или иной объект информатизации ('electronic_portal')."""
    if method == 'in_person':
        return registered
    if method == 'registered_mail':
        return mail_mark
    if method == 'electronic_central_node':
        return accepted_by_node
    if method == 'electronic_portal':
        return sent_via_portal
    raise ValueError(method)


def delivery_date(method: str, mail_receipt_mark: Optional[date] = None, electronic_delivered: Optional[date] = None, paper_received: Optional[date] = None,
                  returned_mail: bool = False, inspection_date: Optional[date] = None, return_date: Optional[date] = None,
                  notice_of_audit_result: bool = False, registered_on_system: bool = True, audit_on_inspection_act: bool = False,
                  reading_16: str = 'A', personal_signed: Optional[date] = None, portal_cabinet_sms: Optional[bool] = None,
                  notice_kind: Optional[str] = None) -> Optional[date]:
    """НК ст. 51: документ считается врученным (п. 2): пп. 1) заказным письмом: с даты отметки налогоплательщика в уведомлении ('registered_mail', mail_receipt_mark);
    пп. 2) электронным способом: с даты доставки в приложение, кабинет на веб-портале (с СМС) или иной объект информатизации ('electronic', electronic_delivered);
    пп. 3) через Государственную корпорацию: с даты получения бумажного документа в явочном порядке ('state_corporation', paper_received).
    П. 3: письмо возвращено почтой: датой вручения является дата налогового обследования (inspection_date). П. 4: возврат уведомления о результатах проверки или о суммах,
    начисленных в период ликвидации, по итогам проверки на основании акта обследования: датой вручения считается дата возврата (notice_of_audit_result, return_date).
    П. 2 пп. 2) ч. 2: электронный способ распространяется на налогоплательщика, зарегистрированного на соответствующем объекте информатизации (registered_on_system): иначе электронная
    доставка вручением не считается (None).
    Развилка Р3.9-16 (А4-53 п. 9, ст. 51 п. 4: к чему относится условие «завершенной на основании акта налогового обследования»). reading_16='A' (по умолчанию,
    прежнее поведение): условие только при уведомлении о суммах, начисленных в период ликвидации; возвращённое уведомление о результатах любой проверки
    вручено в дату возврата. reading_16='B': условие относится к обоим уведомлениям; если проверка завершена не на основании акта обследования
    (audit_on_inspection_act=False), п. 4 не действует и дата вручения им не определена (None). Пример: уведомление о результатах проверки без акта
    обследования возвращено 10.12.2026: А 10.12.2026, Б дата налогового обследования по общему п. 3 (документ, возвращённый почтой; прежде Б давал None).
    Правки по норме (sources/nk/st_0051.txt):
    - п. 1 (строка 2): вручение лично под роспись на бумажном носителе: method 'personal', дата росписи personal_signed.
    - п. 2 пп. 2) (строка 8): доставка в кабинет на веб-портале вручение только «с отправлением короткого текстового сообщения»: portal_cabinet_sms=False
      (доставлено в кабинет без СМС): None; None (по умолчанию: приложение, иной объект или не указано) и True: дата доставки.
    - п. 4 (строка 13): notice_kind 'audit_result' или 'liquidation_sums' (иное ValueError; задан - то же, что notice_of_audit_result=True). Уведомление о
      суммах периода ликвидации по обоим прочтениям Р3.9-16 под п. 4 подпадает только при проверке на основании акта обследования, иначе п. 3 (дата
      обследования). notice_of_audit_result без notice_kind: 'audit_result' (прежнее)."""
    if method not in DELIVERY_METHODS:
        raise ValueError(method)
    if reading_16 not in ('A', 'B'):
        raise ValueError(reading_16)
    if notice_kind is not None and notice_kind not in NOTICE_KINDS:
        raise ValueError(f'notice_kind: {notice_kind!r}, допустимо {NOTICE_KINDS} (НК ст. 51 п. 4)')
    if method == 'personal':
        return personal_signed                     # ст. 51 п. 1
    if method == 'registered_mail' and returned_mail:
        kind = notice_kind or ('audit_result' if notice_of_audit_result else None)
        if kind == 'liquidation_sums' or (kind == 'audit_result' and reading_16 == 'B'):
            return return_date if audit_on_inspection_act else inspection_date      # п. 4 при акте обследования, иначе п. 3
        return return_date if kind == 'audit_result' else inspection_date
    if method == 'registered_mail':
        return mail_receipt_mark
    if method == 'electronic':
        if portal_cabinet_sms is False:
            return None                            # п. 2 пп. 2): кабинет без СМС
        return electronic_delivered if registered_on_system else None
    return paper_received
