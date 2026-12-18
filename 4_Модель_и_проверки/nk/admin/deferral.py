"""НК ст. 132-135: изменение сроков исполнения налогового обязательства: отсрочка, рассрочка, пени; ст. 115, 117: автоматическая нулевая отчётность и приостановление отчётности."""

DEFERRAL_MAX_MONTHS = 6            # ст. 133 п. 1
INSTALLMENT_MAX_MONTHS = 36        # ст. 133 п. 1
HORIZONTAL_DEFERRAL_MAX_MONTHS = 12
HORIZONTAL_INSTALLMENT_MAX_MONTHS = 12
EARLY_TERMINATION_OVERDUE_WORKDAYS = 5    # ст. 133 п. 8: нарушение срока уплаты более чем на пять рабочих дней


def max_term_months(kind: str, horizontal_monitoring: bool = False, installment_reading: str = 'B') -> int:
    """НК ст. 133 п. 1: отсрочка не более 6 месяцев, рассрочка не более 36 месяцев; участнику горизонтального мониторинга отсрочка до 12 месяцев, рассрочка до 12 месяцев
    (у него рассрочка короче, чем у остальных: находка Н2.1-2). kind: 'deferral' или 'installment'.
    Расхождение рус/каз (находка Н3.9-RK133-1, docs/v3/nahodki.md): ч. 2 п. 1 русского текста (sources/nk/st_0133.txt строка 3) говорит об исключении для
    участника ГМ при рассрочке («рассрочка предоставляется на срок не более двенадцати месяцев»), государственного (sources/nk2025_kaz.txt строка 2263)
    об отсрочке («кейінге қалдыруды беретін»). installment_reading: 'B' (по умолчанию, русский текст, прежнее): рассрочка участнику ГМ 12 месяцев;
    'A' (государственный текст): для рассрочки участнику ГМ общий предел 36 месяцев. Иное значение: ValueError."""
    if installment_reading not in ('A', 'B'):
        raise ValueError(f"installment_reading: {installment_reading!r}, допустимо ('A', 'B') (Н3.9-RK133-1)")
    if kind == 'deferral':
        return HORIZONTAL_DEFERRAL_MAX_MONTHS if horizontal_monitoring else DEFERRAL_MAX_MONTHS
    if kind == 'installment':
        if horizontal_monitoring and installment_reading == 'B':
            return HORIZONTAL_INSTALLMENT_MAX_MONTHS
        return INSTALLMENT_MAX_MONTHS
    raise ValueError(kind)


def penalties_accrue_during_change(vat_import_producer_deferral_up_to_year: bool = False, restructuring: bool = False, emergency_zone_or_affected: bool = False,
                                   emergency_exception_applies: bool = True) -> bool:
    """НК ст. 132 п. 3: изменение срока уплаты не освобождает от пеней, кроме: пп. 1) отсрочка по НДС на импортируемые товары производителю собственной продукции (до одного года);
    пп. 2) отсрочка (рассрочка) в рамках реструктуризации задолженности. Ст. 91 п. 2 добавляет отсрочку (рассрочку) налогоплательщику в зоне чрезвычайного положения или пострадавшему
    (emergency_exception_applies=False отключает это третье исключение: чтение «перечень ст. 132 п. 3 закрыт», находка Н2.1-1). Возвращает True, если пени продолжают начисляться."""
    if vat_import_producer_deferral_up_to_year or restructuring:
        return False
    if emergency_zone_or_affected and emergency_exception_applies:
        return False
    return True


def deferral_terminated(overdue_workdays: int, paid_all_early: bool = False, term_expired: bool = False, court_act: bool = False,
                        stage_due: 'date | None' = None, paid_on: 'date | None' = None, is_workday=None) -> bool:
    """НК ст. 133 п. 8: действие отсрочки (рассрочки) прекращается: по истечении срока решения; при уплате всей суммы до истечения срока; при нарушении срока уплаты, установленного
    решением, более чем на пять рабочих дней; по вступившему в законную силу судебному акту (court_act, п. 8 пп. 2) абзац третий).
    Ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): срок этапа по решению, пришедшийся на нерабочий день, оканчивается в ближайший рабочий день. При заданных
    датах stage_due (срок этапа по решению) и paid_on (дата уплаты) просрочка считается сама: рабочие дни после перенесённого срока по дату уплаты включительно
    (is_workday по умолчанию nk.core.calendar.is_workday); overdue_workdays тогда не используется."""
    if stage_due is not None and paid_on is not None:
        from datetime import timedelta
        if is_workday is None:
            from nk.core.calendar import is_workday
        due = stage_due
        while not is_workday(due):
            due += timedelta(days=1)
        overdue_workdays = sum(1 for k in range(1, (paid_on - due).days + 1) if is_workday(due + timedelta(days=k)))
    return paid_all_early or term_expired or court_act or overdue_workdays > EARLY_TERMINATION_OVERDUE_WORKDAYS


def horizontal_refusal(early_terminated_in_last_two_years: bool) -> bool:
    """НК ст. 133 п. 7: основание отказа в отсрочке (рассрочке), в том числе участнику горизонтального мониторинга: досрочное прекращение ранее предоставленной отсрочки
    (рассрочки) из-за нарушения срока уплаты в течение двух лет, предшествующих дню подачи заявления."""
    return early_terminated_in_last_two_years


def automatic_zero_report_formed(deadline_passed: bool, report_filed: bool, individual_non_entrepreneur_activity: bool = False) -> bool:
    """НК ст. 115 п. 6: по истечении срока представления первоначальной или очередной налоговой отчётности информационная система автоматически формирует отчётность с нулевыми
    показателями, если отчётность не представлена. Ч. 2 п. 6: не распространяется на физических лиц по деятельности, не связанной с деятельностью ИП
    (individual_non_entrepreneur_activity=True: автоматическая отчётность не формируется)."""
    if individual_non_entrepreneur_activity:
        return False
    return deadline_passed and not report_filed


def suspension_within_limitation(total_suspension_days: int, limitation_days: int) -> bool:
    """НК ст. 117 п. 1: общий срок приостановления представления налоговой отчётности не должен превышать срок исковой давности."""
    return total_suspension_days <= limitation_days


REPORT_SUSPENSION_REFUSAL_GROUNDS = ('tax_or_social_debt', 'dormant_register', 'unfulfilled_notices')   # ст. 117 п. 3 пп. 1)-3)


def report_suspension_allowed(has_taxable_objects: bool, refusal_grounds: tuple = (), total_suspension_days: int = 0, limitation_days: int = 1095) -> dict:
    """НК ст. 117 п. 1, 3: право приостановить представление налоговой отчётности: при наличии объектов налогообложения отчётность не приостанавливается (п. 1 ч. 5); отказ при налоговой
    задолженности или задолженности по социальным платежам, включении в реестр бездействующих налогоплательщиков, неисполненных уведомлениях налогового органа (п. 3 пп. 1)-3));
    общий срок приостановления не больше срока исковой давности (п. 1 ч. 3). Возвращает {'allowed', 'reasons'}. Возобновление при возобновлении деятельности обязательно
    (`must_resume_reporting`)."""
    reasons = []
    if has_taxable_objects:
        reasons.append('taxable_objects')
    reasons += [g for g in refusal_grounds if g in REPORT_SUSPENSION_REFUSAL_GROUNDS]
    if total_suspension_days > limitation_days:
        reasons.append('limitation_exceeded')
    return {'allowed': not reasons, 'reasons': reasons}


def must_resume_reporting(activity_resumed: bool) -> bool:
    """НК ст. 117 п. 1 ч. 2, п. 4: налогоплательщик в обязательном порядке возобновляет представление отчётности при возобновлении деятельности (начало деятельности, приводящей к возникновению
    налогового обязательства и социального обязательства)."""
    return bool(activity_resumed)


def reporting_resumed(report_filed: bool, activity_resumed_detected: bool = False) -> bool:
    """НК ст. 117 п. 4: налоговый орган признаёт представление налоговой отчётности возобновлённым: пп. 1) с даты представления налогоплательщиком налоговой отчётности (report_filed);
    пп. 2) при обнаружении факта возобновления деятельности в период приостановления или с даты возобновления деятельности (activity_resumed_detected)."""
    return bool(report_filed or activity_resumed_detected)

