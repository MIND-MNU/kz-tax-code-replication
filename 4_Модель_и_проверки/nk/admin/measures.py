"""НК ст. 80-89: уведомления, способы обеспечения исполнения налогового обязательства: сроки и условия применения."""
from datetime import date
from typing import Callable
from nk.admin.closure import add_workdays

LIMIT_DEBT_MIN_MRP = 20       # ст. 5 пп. 4): предельный размер налоговой задолженности не менее 20 МРП
DEFAULT_EXECUTION_DAYS = 30   # ст. 82 п. 2, ст. 83 п. 2

# срок исполнения в рабочих днях после вручения (None: срока исполнения нет)
EXECUTION_DAYS = {
    'info_default': 30, 'turnover_confirmation': 10, 'vat_simplified_refund': None, 'eaeu_import_statement': None,        # ст. 82 п. 2
    'mandatory_default': 30, 'debt_repayment': 10, 'receivable_confirmation': 20, 'location_confirmation': 20,             # ст. 83 п. 2
}
# срок представления уведомления в рабочих днях (ст. 81 п. 2, ст. 82 п. 1, ст. 83 п. 1)
ISSUE_DAYS = {
    'debt_notice': 5, 'property_tax_notice': 10, 'calculated_taxes_notice': 10, 'ecology_fee_notice': 10, 'cameral_discrepancies': 30, 'turnover_confirmation': 30,
    'vat_simplified_refund': 2, 'eaeu_import_statement': 10, 'audit_results': 5, 'appeal_outcome': 5, 'violation_removal': 5, 'liquidation_sums': 5,
    'location_confirmation': 1, 'debt_repayment': 5, 'individual_debt_repayment': 20,
}


def execution_deadline(delivered: date, kind: str, is_workday: Callable[[date], bool], reading: str = 'A',
                       emergency_suspension: tuple | None = None) -> date | None:
    """НК ст. 82 п. 2, ст. 83 п. 2: срок исполнения уведомления: рабочие дни, следующие за днём вручения. Информационно-предупредительные 30 дней (подтверждение оборота 10; уведомления
    о превышении НДС к возврату в упрощённом порядке и о заявлении о ввозе из ЕАЭС срока не имеют: None); обязательные 30 дней (погашение задолженности 10, подтверждение
    дебиторской задолженности 20, подтверждение места нахождения 20).
    reading (Р-35) вне ('A', 'B'): ValueError.
    Ст. 91 п. 4 пп. 1) (sources/nk/st_0091.txt строки 5-11): сроки исполнения уведомлений ст. 82, 83 приостанавливаются для налогоплательщика в зоне чрезвычайного
    положения (ситуации) на период их действия, для пострадавшего не более месяца после их завершения: emergency_suspension = (первый день, последний день)
    приостановления включительно (последний день: nk/admin/obligation.py::emergency_suspension_end); рабочие дни в нём в срок не засчитываются.
    Пример: вручено 01.06.2026, 30 рабочих дней, ЧС 10.06-19.06 (8 рабочих дней): 14.07 -> 24.07 (пн-пт)."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо ('A', 'B') (Р-35)")
    if kind == 'individual_debt_repayment':
        # Р-35 (docs/razvilki.md): ст. 83 п. 2 пп. 1) называет «погашении налоговой задолженности», уведомление физического лица (ст. 83 п. 1 пп. 8)) названо иначе.
        # А (по умолчанию): общий срок 30 рабочих дней (ст. 83 п. 2 абз. 1); Б: как у пп. 6), десять рабочих дней.
        kind = 'debt_repayment' if reading == 'B' else 'mandatory_default'
    if kind not in EXECUTION_DAYS:
        raise KeyError(kind)
    n = EXECUTION_DAYS[kind]
    if n is None:
        return None
    if emergency_suspension is not None:
        s0, s1 = emergency_suspension
        return add_workdays(delivered, n, lambda d: is_workday(d) and not (s0 <= d <= s1))
    return add_workdays(delivered, n, is_workday)


def issue_deadline(base_day: date, kind: str, is_workday: Callable[[date], bool]) -> date:
    """НК ст. 81 п. 2, ст. 82 п. 1, ст. 83 п. 1: срок представления налоговым органом уведомления в рабочих днях со дня основания (образования задолженности, исчисления налога,
    вручения акта и т. п.)."""
    return add_workdays(base_day, ISSUE_DAYS[kind], is_workday)


def debt_limit(authority_limit: float, mrp: float = 4325.0) -> float:
    """НК ст. 5 пп. 4): предельный размер налоговой задолженности определяется уполномоченным органом не менее 20 МРП на 1 января (отдельно для каждого способа или меры)."""
    return max(authority_limit, LIMIT_DEBT_MIN_MRP * mrp)


def expense_suspension_applies(debt: float, limit: float, account: bool = True, other_grounds: tuple | set = ()) -> bool:
    """НК ст. 86 п. 2, 3: приостановление расходных операций по банковским счетам: задолженность выше предельного размера, либо одно из оснований (неисполнение уведомления о постановке на учёт,
    недопуск к проверке, неисполнение уведомлений о расхождениях, о подтверждении дебиторской задолженности или оборота); по кассе (account=False) только задолженность выше предельного размера."""
    over = debt > limit
    return over or (account and bool(other_grounds))


def property_restriction_amount(debt: float, limit: float, appealed_amount: float = 0.0, horizontal_monitoring: bool = False, appealed: bool = False,
                                reading: str = 'A', mrp: float = 4325.0, limit_subject: bool = True, registry_amount: float = 0.0,
                                cancelled_fully: bool = False) -> float:
    """НК ст. 87 п. 1: ограничение в распоряжении имуществом: пп. 1) при задолженности выше предельного размера в пределах суммы задолженности; пп. 2) при обжаловании уведомления
    о результатах проверки (кроме участника горизонтального мониторинга) в пределах обжалуемой суммы. При одновременных основаниях развилка Р2.1-5: вариант А (по умолчанию):
    большая из двух сумм; вариант Б ('B'): сумма (основания разные: задолженность по исполнимым суммам и обжалуемые начисления, по которым способы обеспечения на время обжалования
    приостановлены, ст. 84 п. 5; обжалуемые пени и штрафы в задолженность не входят, ст. 5 пп. 3) ч. 2). Пример: задолженность 5 000 000 при пределе 86 500, обжалуется 20 000 000:
    А 20 000 000, Б 25 000 000.
    Правки по норме:
    - reading вне ('A', 'B'): ValueError (Р2.1-5).
    - ст. 5 пп. 4) ч. 2 (sources/nk/st_0005.txt строка 13): предельный размер «не менее 20-кратного месячного расчетного показателя»: limit < 20 x mrp ValueError.
    - ст. 5 пп. 4) ч. 1 (строка 12): предельный размер и ст. 87 по нему применяются к юрлицу, структурному подразделению, нерезиденту с постоянным учреждением,
      ИП, лицу частной практики; limit_subject=False (иное физическое лицо): основания п. 1 пп. 1) нет.
    - ст. 84 п. 4 (sources/nk/st_0084.txt строки 10-16): ограничение отменяется: пп. 1)-3) банкротство, реабилитация, реструктуризация - в части сумм реестра
      требований кредиторов (соглашения): registry_amount вычитается из задолженности пп. 1); пп. 4), 5) лишение лицензии филиала банка (страховой организации)
      нерезидента, принудительная ликвидация банка второго уровня, страховой организации - полностью: cancelled_fully=True даёт 0.
    Пример: задолженность 5 000 000, в реестре 3 000 000: 2 000 000."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо ('A', 'B') (Р2.1-5)")
    if limit < LIMIT_DEBT_MIN_MRP * mrp:
        raise ValueError(f'limit {limit} меньше 20 МРП ({LIMIT_DEBT_MIN_MRP * mrp}) (НК ст. 5 пп. 4))')
    if cancelled_fully:
        return 0.0
    a = max(debt - max(registry_amount, 0.0), 0.0) if (limit_subject and debt > limit) else 0.0
    b = appealed_amount if (appealed and not horizontal_monitoring) else 0.0
    return a + b if reading == 'B' else max(a, b)


def securing_suspended(appeal_level: str, working_days_since_decision: int = 0, rejected: bool = False) -> bool:
    """НК ст. 84 п. 5: применение пеней, приостановления расходных операций и выписки ЭСФ приостанавливается при обжаловании уведомления о результатах проверки: в уполномоченный орган
    (appeal_level 'authority') до решения по жалобе и 15 рабочих дней после решения об оставлении без удовлетворения (rejected, working_days_since_decision); в суд ('court') до вступления
    в силу судебного акта. Возвращает True, пока приостановлено (для суда: всегда True)."""
    if appeal_level == 'court':
        return True
    if appeal_level == 'authority':
        return (not rejected) or working_days_since_decision <= 15
    raise ValueError(appeal_level)
