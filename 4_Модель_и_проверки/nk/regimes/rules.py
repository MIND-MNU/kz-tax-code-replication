"""Специальные налоговые режимы (НК глава 76-79): условия применения, переходы, даты, состав дохода, сроки.
Расчёт налога: nk/regimes/core.py; переходы по годам: nk/regimes/transitions.py."""
from datetime import date, timedelta
from typing import Optional
from nk.ipn.params import Params
from nk.core.tri import UNKNOWN, and3, by_cases3
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

P = Params()
AD_UNIT_MRP = 5          # НК ст. 724 п. 6 пп. 2): рекламный товар до 5 МРП за единицу не доход

# --- ст. 715-716 ---
ALLOWED_TRANSITIONS = {   # НК ст. 716 п. 4: (из, в)
    ('LEGAL_GEN', 'SIMPL'), ('IP_GEN', 'SIMPL'), ('IP_GEN', 'FARM'), ('IP_SIMPL', 'FARM'), ('IP_FARM', 'SIMPL'),
}


def transition_allowed(frm: str, to: str) -> bool:
    """НК ст. 716 п. 4: ЮЛ на общем порядке на упрощёнку; ИП на общем порядке на упрощёнку и (или) КФХ; ИП на упрощёнке на КФХ;
    ИП на КФХ на упрощёнку. Прочие переходы по уведомлению этой нормой не предусмотрены."""
    return (frm, to) in ALLOWED_TRANSITIONS


def start_date(kind: str, registration: Optional[date] = None, state_registration: Optional[date] = None,
               first_receipt: Optional[date] = None, notice: Optional[date] = None,
               payment_document_period: Optional[date] = None) -> Optional[date]:
    """НК ст. 716 п. 9: дата начала применения режима: ИП при регистрации (дата постановки на учёт); новое ЮЛ (дата госрегистрации);
    самозанятый: дата первого чека в месяце, а в местах без сети телекоммуникаций общего пользования период, указанный в платёжных
    документах (payment_document_period); иначе дата подачи уведомления."""
    if kind == 'self_employed':
        return first_receipt if first_receipt is not None else payment_document_period
    return {'ip_registration': registration, 'new_legal': state_registration}.get(kind, notice)


def end_date(new_regime_start: date) -> date:
    """НК ст. 716 п. 10: датой прекращения прежнего режима является дата, предшествующая дате, в которой представлено
    уведомление о применяемом режиме (new_regime_start: дата этого уведомления, по п. 9 пп. 4) она же дата начала нового режима)."""
    return new_regime_start - timedelta(days=1)


def regime_start_after_mismatch(mismatch: date) -> date:
    """НК ст. 716 п. 11, 12: другой режим или общий порядок начинается с даты, в которой возникли условия несоответствия."""
    return mismatch


def prior_regime_end_after_mismatch(regime: str, mismatch: date) -> date:
    """НК ст. 716 п. 12: упрощёнка и КФХ прекращаются датой, предшествующей дате несоответствия; самозанятого датой несоответствия."""
    return mismatch if regime == 'SE' else mismatch - timedelta(days=1)


def notice_deadline(mismatch: date, working_days: int = 5, holidays: frozenset = frozenset(), calendar_reading: str = 'two',
                    deal_income_date: Optional[date] = None) -> date:
    """НК ст. 716 п. 11: уведомление в течение пяти рабочих дней со дня возникновения условий (праздничный календарь закона о праздниках nk/core/calendar.py; holidays добавляет другие нерабочие даты).
    calendar_reading: развилка календаря Р3.5-15 (nk/core/calendar.py: 'two' по умолчанию, каждое совпадение праздника с выходным даёт свой
    перенос; 'one' один перенос). Пример: 20.03.2026 (Наурыз 21-23.03): 'two' 01.04.2026, 'one' 31.03.2026.
    deal_income_date: п. 11 ч. 3 (sources/nk/st_0716.txt:37) «В случае совершения сделки, от которой доход превысит предельный доход ...
    налогоплательщик подает соответствующее уведомление до получения дохода по такой сделке»: последний день подачи это день, предшествующий
    дню получения дохода. Пример: сделка 10.06.2026, доход 12.06.2026: 11.06.2026."""
    if deal_income_date is not None:
        return deal_income_date - timedelta(days=1)
    from nk.core.calendar import is_workday
    d, n = mismatch, 0
    while n < working_days:
        d += timedelta(days=1)
        if is_workday(d, calendar_reading) and d not in holidays:
            n += 1
    return d


def self_employed_removed(month_income: float) -> bool:
    """НК ст. 716 п. 13: самозанятый без доходов в течение месяца, за который исчислены налог и платежи, снимается с учёта как ИП."""
    return month_income <= 0


# --- глава 77: самозанятые ---
def self_employed_conditions(citizen: bool, allowed_activity: bool, uses_workers: bool, month_income: float,
                             is_ip: bool = False, p: Params = P) -> bool:
    """НК ст. 718 п. 2: гражданин РК или кандас, не ИП, разрешённый вид деятельности, без труда работников, доход месяца не более 300 МРП."""
    return citizen and allowed_activity and not uses_workers and not is_ip and month_income <= 300 * p.mrp


def _b3(x):
    """Факт для М-1: None или UNKNOWN дают UNKNOWN, иначе bool."""
    return UNKNOWN if x is None or x is UNKNOWN else bool(x)


def _not3(x):
    """Отрицание с «неизвестно»: UNKNOWN остаётся UNKNOWN."""
    x = _b3(x)
    return x if x is UNKNOWN else not x


def self_employed_conditions_3vl(citizen=UNKNOWN, allowed_activity=UNKNOWN, uses_workers=UNKNOWN, month_income=UNKNOWN,
                                 is_ip=UNKNOWN, p: Params = P):
    """Вариант self_employed_conditions с «неизвестно» (М-1, НК ст. 718 п. 2): самозанятый это физическое лицо, не ИП, гражданин РК или кандас,
    пп. 1) с разрешённым видом деятельности, пп. 2) без труда работников, пп. 3) с доходом за календарный месяц не более 300 МРП (1 297 500 тг).
    Каждый факт: True, False, None или UNKNOWN (не задан); month_income: сумма, None или UNKNOWN. Установленное несоответствие по любому условию
    даёт False, даже если другие факты неизвестны; все условия выполнены: True; иначе UNKNOWN. При заданных фактах совпадает с self_employed_conditions.
    Пример: доход 1 300 000 тг (больше 1 297 500): False при любом гражданстве; доход 500 000, работники не заданы: UNKNOWN."""
    income_ok = UNKNOWN if month_income is None or month_income is UNKNOWN else month_income <= 300 * p.mrp
    return and3(_b3(citizen), _b3(allowed_activity), _not3(uses_workers), _not3(is_ip), income_ok)


def self_employed_deadlines(month_end: date, platform_agent: bool = False, reading_64: str = 'B') -> date:
    """НК ст. 720 п. 4: ИПН не позднее 25 числа следующего месяца; ст. 721 п. 4: платформа-агент перечисляет не позднее 15 числа.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    y, m = month_end.year + (month_end.month == 12), month_end.month % 12 + 1
    return shift_64(date(y, m, 15 if platform_agent else 25), reading_64)


def self_employed_deadlines_3vl(month_end: date, platform_agent=UNKNOWN):
    """Вариант self_employed_deadlines с «неизвестно» (М-1 часть 32, Е4-16 п. 5): НК ст. 720 п. 4 (самозанятый платит сам: не позднее 25 числа
    следующего месяца) и ст. 721 п. 4 (налог и платежи перечисляет оператор интернет-платформы как агент: не позднее 15 числа). Кто перечисляет,
    по умолчанию больше не «сам»: platform_agent True, False, None или UNKNOWN. Не задан: UNKNOWN (сроки 15 и 25 числа различаются всегда).
    Пример: доход за июнь 2026, агент не задан: UNKNOWN; агент платформа: 15.07.2026; сам: 25.07.2026."""
    return by_cases3(lambda **kw: self_employed_deadlines(month_end, **kw), {'platform_agent': (True, False)}, platform_agent=_b3(platform_agent))


def self_employed_object(income: float, withheld_by_agent_base: float = 0.0) -> float:
    """НК ст. 719 п. 2, ст. 720 п. 2: объект обложения самозанятого доход за месяц по дате расчётов; уменьшается на сумму, с которой агент
    платформы уже удержал налог и платежи."""
    return max(income - withheld_by_agent_base, 0.0)


# --- глава 78: упрощёнка ---
def simplified_conditions(income_year: float, forbidden_activity: bool = False, legal_share_over_25: bool = False,
                          founder_in_other_regime_entity: bool = False, founder_uses_regime: bool = False,
                          founder_of_regime_entity: bool = False, nonprofit: bool = False, sez_participant: bool = False,
                          joint_activity: bool = False, resident: bool = True, farm_income: float = 0.0,
                          p: Params = P, joint_activity_income: float = 0.0, is_ip: bool = False,
                          reading_145: str = 'A', farm_separate_accounting: bool = True, farm_no_separation: str = 'include',
                          left_simpl_year: Optional[int] = None, year: Optional[int] = None,
                          last_year_income_general: Optional[float] = None, min_gap: int = 2,
                          left_on_jan1: bool = False) -> bool:
    """НК ст. 723: предельный доход за год 600 000 МРП (доходы КФХ-режима не учитываются), вид деятельности не запрещён;
    не вправе: доля других ЮЛ более 25%, учредитель участвует в другом ЮЛ на спецрежиме или сам на спецрежиме, НКО, участники СЭЗ и
    «Астана Хаб». Запреты п. 2 пп. 1)-3), 5) действуют только для юридического лица (is_ip=False), пп. 4) (founder_of_regime_entity) только для ИП
    (is_ip=True), пп. 6) для всех: признак чужого запрета результата не меняет (Е4-15). Пример: юрлицо, доход 100 млн тг, founder_of_regime_entity=True:
    True; ИП с тем же признаком: False; ИП с legal_share_over_25=True: True. Резидент РК. Ст. 723 п. 2 пп. 7): режим не применяется к деятельности по договорам о совместной деятельности, но права на режим по остальной деятельности
    это не лишает (ст. 724 п. 2 последняя часть): joint_activity на право не влияет, доходы по договору (joint_activity_income) в предел не входят и облагаются в общем порядке.
    reading_145 только 'A' или 'B', иначе ValueError.
    Раздельный учёт КФХ (ст. 728 п. 6, sources/nk/st_0728.txt:18): farm_income вычитается из дохода для предела при раздельном учёте
    (farm_separate_accounting=True, по умолчанию). Последствие отсутствия раздельного учёта норма не называет (допущение, переключатель
    farm_no_separation): 'include' (по умолчанию) доходы КФХ отделить нельзя, они входят в доход для предела; 'deny' упрощёнка по прочей
    деятельности не применяется (False).
    Возврат после ухода с упрощёнки (ст. 716 п. 7, sources/nk/st_0716.txt:21-23): left_simpl_year (год перехода с упрощёнки на общий порядок)
    задан: нужны year (год, с которого лицо хочет вернуться) и last_year_income_general (доход за последний календарный год на общем
    порядке); счёт срока и предела в nk/regimes/transitions.py::eligible_to_return_simpl (развилка Р-5 min_gap=2 | 1, left_on_jan1: уход с 1 января,
    год ухода целиком на общем порядке). Пример: уход в 2026, возврат в 2027: False (Р-5 А), True (Р-5 Б); возврат в 2028: True."""
    if reading_145 not in ('A', 'B'):
        raise ValueError(f"reading_145 {reading_145!r}: допустимы 'A', 'B'")
    if farm_no_separation not in ('include', 'deny'):
        raise ValueError(f"farm_no_separation {farm_no_separation!r}: допустимы 'include', 'deny'")
    if farm_income > 0 and not farm_separate_accounting:
        # НК ст. 728 п. 6: без раздельного учёта доходы КФХ-режима не отделены
        if farm_no_separation == 'deny':
            return False
        farm_income = 0.0
    if left_simpl_year is not None:
        # НК ст. 716 п. 7: условия возврата на упрощёнку после перехода (перевода) на общий порядок
        if year is None or last_year_income_general is None:
            raise ValueError('left_simpl_year задан: нужны year и last_year_income_general (НК ст. 716 п. 7)')
        from nk.regimes.transitions import State, eligible_to_return_simpl
        if not eligible_to_return_simpl(State('GEN', left_simpl_year), year, last_year_income_general, p, min_gap,
                                        left_on_jan1=left_on_jan1):
            return False
    # НК ст. 723 п. 1 вводная часть, Р3.9-145: А (русский текст) резидентство нужно и ИП, и юрлицу;
    # Б (государственный текст «дара кәсіпкерлер және ... резидент-заңды тұлғалары») резидентство нужно только юрлицу, ИП-нерезидент проходит.
    resident_ok = resident or (reading_145 == 'B' and is_ip)
    if not resident_ok or forbidden_activity:
        return False
    # НК ст. 723 п. 2 (Е4-15): пп. 1)-3) «юридические лица, ...», пп. 5) «некоммерческие организации» относятся только к юридическому лицу;
    # пп. 4) «налогоплательщики (физические лица, индивидуальные предприниматели), являющиеся учредителями или участниками юридического лица,
    # применяющего специальный налоговый режим» только к ИП; пп. 6) (СЭЗ, индустриальные зоны, «Астана Хаб») ко всем.
    # Признак запрета, не относящегося к форме лица (is_ip), результата не меняет.
    if is_ip:
        banned = founder_of_regime_entity or sez_participant
    else:
        banned = legal_share_over_25 or founder_in_other_regime_entity or founder_uses_regime or nonprofit or sez_participant
    if banned:
        return False
    return (income_year - farm_income - joint_activity_income) <= 600000 * p.mrp


def simplified_conditions_3vl(income_year=UNKNOWN, forbidden_activity=UNKNOWN, legal_share_over_25=UNKNOWN,
                              founder_in_other_regime_entity=UNKNOWN, founder_uses_regime=UNKNOWN, founder_of_regime_entity=UNKNOWN,
                              nonprofit=UNKNOWN, sez_participant=UNKNOWN, resident=UNKNOWN, farm_income=0.0, p: Params = P,
                              joint_activity_income=0.0, is_ip=UNKNOWN, reading_145: str = 'A'):
    """Вариант simplified_conditions с «неизвестно» (М-1, НК ст. 723 п. 1, 2): в отличие от старой функции резидентство и запреты не считаются
    выполненными по умолчанию. Каждый факт: True, False, None или UNKNOWN; income_year: сумма, None или UNKNOWN; farm_income и joint_activity_income:
    суммы (по умолчанию 0) или UNKNOWN.
    - Резидентство (п. 1 вводная часть, Р3.9-145): вариант А нужно всем; вариант Б только юрлицу, поэтому установленный ИП проходит при любом резидентстве.
    - Запреты п. 2: пп. 1)-3) и пп. 5) (НКО) касаются юридических лиц, пп. 4) физических лиц и ИП, пп. 6) всех. Запрет, который к установленной
      форме лица не относится, результата не меняет ни установленным «да», ни неизвестным (Е4-15); форма лица не задана: установленное «да» по
      запрету одной формы даёт UNKNOWN (для другой формы он не действует), по пп. 6) False.
    - Пп. 7) (совместная деятельность) права на режим не лишает (ст. 724 п. 2), признак не нужен.
    - Предел п. 1 пп. 1) 600 000 МРП (2 595 000 000 тг) без доходов КФХ-режима и доходов по договору о совместной деятельности: если доход не выше
      предела, неизвестные вычитаемые суммы не нужны (они не отрицательны); если выше и вычитаемые неизвестны: UNKNOWN.
    Исход известен, только если он один при всех доопределениях неизвестных фактов в simplified_conditions (полный перебор, by_cases3); при
    заданных фактах совпадает с simplified_conditions.
    Пример: юрлицо-резидент без запретов пп. 1)-3), 5), 6), признак пп. 4) не задан или «да»: True. ИП, доход 100 млн тг, разрешённый вид, не участник СЭЗ и не учредитель юрлица на спецрежиме, резидентство не задано:
    вариант А UNKNOWN, вариант Б True."""
    limit = 600000 * p.mrp
    if income_year is None or income_year is UNKNOWN:
        income_ok = UNKNOWN
    else:
        subtract = [x for x in (farm_income, joint_activity_income) if not (x is None or x is UNKNOWN)]
        if len(subtract) == 2:
            income_ok = (income_year - sum(subtract)) <= limit
        else:   # неизвестная вычитаемая сумма не отрицательна: при наименьшем её значении 0 предел уже соблюдён, иначе исход зависит от неё
            income_ok = True if (income_year - sum(subtract)) <= limit else UNKNOWN
    if income_ok is False:
        return False
    names = ('forbidden_activity', 'legal_share_over_25', 'founder_in_other_regime_entity', 'founder_uses_regime',
             'founder_of_regime_entity', 'nonprofit', 'sez_participant', 'resident', 'is_ip')
    vals = (forbidden_activity, legal_share_over_25, founder_in_other_regime_entity, founder_uses_regime, founder_of_regime_entity,
            nonprofit, sez_participant, resident, is_ip)
    # Е4-15: исход по фактам кроме дохода получается перебором доопределений неизвестных фактов в исходной функции (доход 0 предел проходит),
    # поэтому запрет, не относящийся к форме лица, результата не меняет ни установленным, ни неизвестным, а известный исход доопределением не опровергается.
    facts_ok = by_cases3(lambda **kw: simplified_conditions(0.0, p=p, reading_145=reading_145, **kw),
                         {n: (True, False) for n in names}, **{n: _b3(v) for n, v in zip(names, vals)})
    return and3(facts_ok, income_ok)


def simplified_income(sales: float = 0.0, debt_writeoff: float = 0.0, claim_assignment: float = 0.0, penalties: float = 0.0,
                      budget_funds: float = 0.0, inventory_surplus: float = 0.0, free_property_business: float = 0.0,
                      rent_reimbursed: float = 0.0, rent_offset: float = 0.0, adjustments: float = 0.0,
                      ad_goods_items: tuple = (), penalties_written_off: float = 0.0, p: Params = P, joint_activity_part: float = 0.0) -> float:
    """НК ст. 724 п. 2, 6, 7: доход = сумма видов пп. 1)-9) п. 2 +(-) корректировки (п. 7). Исключения п. 6 не вычитаются из всего дохода, а не
    включаются в соответствующий вид: пп. 1) стоимость переданного безвозмездно имущества у передающего вообще не входит в доход (параметров нет);
    пп. 2) рекламный товар (ad_goods_items: пары (стоимость единицы, штук)) с единицей не более 5 МРП не включается в free_property_business, при
    большей стоимости включается; пп. 4) списанные по налоговому законодательству пени и штрафы не включаются в доход от списания обязательств."""
    ad_taxable = sum(price * n for price, n in ad_goods_items if price > AD_UNIT_MRP * p.mrp)
    wo = max(debt_writeoff - penalties_written_off, 0.0)
    inc = (sales + wo + claim_assignment + penalties + budget_funds + inventory_surplus + free_property_business + ad_taxable
           + rent_reimbursed + rent_offset)
    # ст. 724 п. 2 последняя часть: доходы от совместной деятельности не включаются (облагаются в общем порядке)
    return max(inc + adjustments - joint_activity_part, 0.0)


def barter_income_725(received_value: float, cost_of_transferred: float) -> float:
    """НК ст. 725 п. 8: доход ИП от обмена товаров, работ, услуг на товары, работы, услуги другого лица (по акту приёма-передачи) = положительная разница между стоимостью
    полученного по акту и себестоимостью переданного. Пример: получено на 1 000 000, себестоимость переданного 600 000: доход 400 000, налог 4% = 16 000 (при продаже за деньги 1 000 000: 40 000)."""
    return max(received_value - cost_of_transferred, 0.0)


def claim_acquirer_income_725(due_from_debtor: float, acquisition_cost: float) -> float:
    """НК ст. 725 п. 10 пп. 1): доход ИП, приобретающего право требования = положительная разница между суммой к получению от должника (основной долг и сверх него на дату уступки)
    и стоимостью приобретения; доход периода, в котором требование погашено должником (recognition_date_725 kind 'claim_acquirer')."""
    return max(due_from_debtor - acquisition_cost, 0.0)


def simplified_income_with_carryback(income_before_adjustment: float, adjustments: float) -> tuple[float, float]:
    """НК ст. 724 п. 7, последняя часть: при отсутствии дохода или недостаточности его размера корректировка в сторону уменьшения производится в
    налоговом периоде, в котором ранее был признан корректируемый доход. Возвращает (доход текущего периода после корректировки, часть уменьшения,
    относимая на прежний период). Пример: полугодие без дохода, возврат на 1 000 000: (0, 1 000 000), налог прежнего периода меньше на 40 000 (4%)."""
    after = income_before_adjustment + adjustments
    if after >= 0:
        return after, 0.0
    return 0.0, -after


def simplified_rate(base_rate: float = 0.04, local_change: float = 0.0) -> float:
    """НК ст. 726: ставка 4%; местный представительный орган может понизить или повысить не более чем на 50% (local_change от -0,5 до 0,5)
    по виду деятельности и месту, но не для отдельных налогоплательщиков."""
    if abs(local_change) > 0.5:
        raise ValueError(local_change)
    return base_rate * (1 + local_change)


def simplified_deadlines(period_end: date, reading_64: str = 'B') -> dict:
    """НК ст. 727: полугодие; декларация не позднее 15 числа второго месяца, налог не позднее 25 числа второго месяца.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    y, m = period_end.year, period_end.month + 2
    if m > 12:
        y, m = y + 1, m - 12
    return {'declaration': shift_64(date(y, m, 15), reading_64), 'payment': shift_64(date(y, m, 25), reading_64)}


# --- глава 79: КФХ ---
ZONE_LIMITS_HA = {1: 5000, 2: 3500, 3: 1500, 4: 500}


def farm_land_ok(area_by_zone: dict, in_kazakhstan: bool = True, land_right: bool = True,
                 non_agricultural_by_zone: Optional[dict] = None) -> bool:
    """НК ст. 728 п. 2: площадь в каждой зоне не больше предела зоны (1: 5000, 2: 3500, 3: 1500, 4: 500 га), общая площадь участков
    в разных зонах не больше наибольшего предела из зон, где есть участки.
    area_by_zone: участки сельскохозяйственного назначения (п. 2: в предел идут только они). НК ст. 728 п. 1 (sources/nk/st_0728.txt:2):
    «при наличии на территории Республики Казахстан земельных участков на правах частной собственности и (или) землепользования (включая
    право вторичного землепользования)»: in_kazakhstan=False (участки вне РК) или land_right=False (нет права собственности или
    землепользования, например фактическое пользование): False. non_agricultural_by_zone: участки иного назначения (земли населённых
    пунктов и др.): условие наличия участка п. 1 выполняют, в предел п. 2 не входят. Пример: зона 2, 3000 га сельхозназначения и 600 га
    земель населённых пунктов: f({2: 3000}, non_agricultural_by_zone={2: 600}) True (3000 <= 3500); f({2: 3600}) False."""
    if any(z not in ZONE_LIMITS_HA for z in area_by_zone):     # НК ст. 728 п. 2 (sources/nk/st_0728.txt:3-8): зон четыре, другой зоны норма не знает
        raise ValueError(f'зона не из 1-4: {sorted(set(area_by_zone) - set(ZONE_LIMITS_HA))}')
    if not in_kazakhstan or not land_right:
        return False
    zones = [z for z, a in area_by_zone.items() if a > 0]
    if not zones:
        return any(a > 0 for a in (non_agricultural_by_zone or {}).values())
    if any(area_by_zone[z] > ZONE_LIMITS_HA[z] for z in zones):
        return False
    return sum(area_by_zone[z] for z in zones) <= max(ZONE_LIMITS_HA[z] for z in zones)


def farm_land_ok_3vl(area_by_zone: dict, unzoned_areas: tuple = ()):
    """Вариант farm_land_ok с «неизвестно» (М-1, НК ст. 728 п. 2): площадь участка в зоне может быть не задана (значение None или UNKNOWN),
    у участка с известной площадью может быть не установлена зона (unzoned_areas: площади таких участков, зона любая из 1-4).
    Перебор всех зон для участков без зоны: все варианты дают один исход: он и возвращается, иначе UNKNOWN. Участок с неизвестной площадью
    может быть сколь угодно мал или велик: результат False, если пределы нарушены и при наименьшей его площади, иначе UNKNOWN.
    При заданных площадях и зонах совпадает с farm_land_ok.
    Пример: зона 4, 400 га, и участок 300 га без зоны: в зонах 1, 2 общая 700 <= 5000 (3500), в зоне 3 общая 700 <= 1500, в зоне 4 700 > 500:
    UNKNOWN; участок 1 200 га без зоны при 400 га в зоне 4: в зоне 3 1 600 > 1 500, в зоне 1 1 600 <= 5 000: UNKNOWN."""
    from itertools import product
    if len(unzoned_areas) > 6:
        raise ValueError('не больше 6 участков без зоны')
    unknown_zones = [z for z, a in area_by_zone.items() if a is None or a is UNKNOWN]
    unknown_area = bool(unknown_zones)
    # участок с неизвестной площадью есть: зона учитывается с наименьшей площадью; больше площадь: пределы только строже (ст. 728 п. 2)
    known = {z: (1e-9 if z in unknown_zones else a) for z, a in area_by_zone.items()}
    outcomes = set()
    for zones in product(sorted(ZONE_LIMITS_HA), repeat=len(unzoned_areas)):
        d = dict(known)
        for z, a in zip(zones, unzoned_areas):
            d[z] = d.get(z, 0) + a
        r = farm_land_ok(d)
        if unknown_area and r:
            r = UNKNOWN
        outcomes.add(r)
    return outcomes.pop() if len(outcomes) == 1 else UNKNOWN


def farm_payment_deadlines(year: int, reading_64: str = 'B') -> dict:
    """НК ст. 732 п. 1, ст. 733 п. 2: налог с 1 января по 30 сентября до 10 ноября текущего года, за октябрь-декабрь до 10 апреля следующего;
    декларация до 31 марта следующего года.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return {'first': shift_64(date(year, 11, 10), reading_64), 'second': shift_64(date(year + 1, 4, 10), reading_64),
            'declaration': shift_64(date(year + 1, 3, 31), reading_64)}


def farm_min_period_years() -> int:
    """НК ст. 728 п. 5: режим применяется не менее одного календарного года (изменение в течение года только при несоответствии)."""
    return 1


def commission_agent_income(goods_value: float, fee: float, fee_included: bool = True) -> float:
    """НК ст. 724 п. 3: доход комиссионера (поверенного) на упрощёнке включает стоимость реализованных товаров, работ, услуг с учётом
    его вознаграждения. Развилка Р-8: fee_included=True (стоимость уже включает вознаграждение): доход = goods_value;
    False: доход = goods_value + fee. В обоих прочтениях объект больше вознаграждения."""
    return goods_value if fee_included else goods_value + fee


def commission_agent_income_3vl(goods_value: float, fee: float, fee_included=UNKNOWN):
    """Вариант commission_agent_income с «неизвестно» (М-1 часть 32): НК ст. 724 п. 3, развилка Р-8. Включено ли вознаграждение комиссионера
    (поверенного) в стоимость реализованных товаров, работ, услуг, по умолчанию больше не «да»: fee_included True, False, None или UNKNOWN.
    Не задано и вознаграждение не нулевое: UNKNOWN; при нулевом вознаграждении доход один при любом ответе.
    Пример: товары 1 000 000, вознаграждение 100 000, не задано: UNKNOWN; вознаграждение 0: 1 000 000."""
    return by_cases3(lambda **kw: commission_agent_income(goods_value, fee, **kw), {'fee_included': (True, False)}, fee_included=_b3(fee_included))


def recognition_date_725(kind: str, act: Optional[date] = None, other: Optional[date] = None,
                         registration: Optional[date] = None, receipt: Optional[date] = None,
                         court: Optional[date] = None, debtor_recognized: Optional[date] = None,
                         inventory_act: Optional[date] = None, creditor_writeoff: Optional[date] = None,
                         liquidation_return: Optional[date] = None, limitation_expiry: Optional[date] = None,
                         verdict_in_force: Optional[date] = None, vehicle_registration: Optional[date] = None,
                         real_estate: bool = False, vehicle: bool = False, offset: Optional[date] = None,
                         claim_repaid: Optional[date] = None, assignment: Optional[date] = None,
                         inventory_end: Optional[date] = None, reading_67: str = 'B', used_in_business: bool = True,
                         charitable: bool = False) -> Optional[date]:
    """НК ст. 725 (ИП без бухучёта): дата признания дохода. 'service': дата акта, иначе иного документа (п. 4); 'writeoff_creditor',
    'writeoff_liquidation', 'writeoff_limitation', 'writeoff_court' (п. 5); 'surplus': акт инвентаризации (п. 6); 'penalty': решение
    суда или признание должником (п. 7); 'free_property': получение, для недвижимости регистрация права, для транспорта регистрация (п. 11);
    'rent_reimbursement': получение возмещения (п. 12 ч. 1); 'rent_offset': период зачёта расходов арендатора в счёт платы (п. 12 ч. 2, параметр offset);
    'claim_acquirer': период погашения требования должником (п. 10 пп. 1), claim_repaid); 'claim_assignor': период уступки (п. 10 пп. 2), assignment).
    Развилка Р3.9-A109 (п. 6 и 7, события в разных периодах): reading_67='A' берёт более раннее событие (surplus: inventory_end, день окончания
    инвентаризации, иначе акт; penalty: раньше из court и debtor_recognized); 'B' (по умолчанию) берёт более позднее (surplus: inventory_act, день
    составления акта; penalty: позже из court и debtor_recognized).
    'free_property', п. 11 (sources/nk/st_0725.txt:31): доходом является безвозмездно полученное имущество «(кроме благотворительной помощи)»,
    «если такое имущество используется индивидуальным предпринимателем для предпринимательских целей в налоговом периоде, в котором такое
    имущество получено»: used_in_business=False или charitable=True: дохода по п. 11 нет, None."""
    if reading_67 not in ('A', 'B'):
        raise ValueError(reading_67)
    if kind == 'service':
        return act or other
    if kind == 'writeoff_creditor':
        return creditor_writeoff
    if kind == 'writeoff_liquidation':
        return liquidation_return
    if kind == 'writeoff_limitation':
        return limitation_expiry
    if kind == 'writeoff_court':
        return verdict_in_force
    if kind == 'surplus':
        return (inventory_end or inventory_act) if reading_67 == 'A' else (inventory_act or inventory_end)
    if kind == 'penalty':
        events = [d for d in (court, debtor_recognized) if d is not None]
        if not events:
            return None
        return min(events) if reading_67 == 'A' else max(events)
    if kind == 'free_property':
        if charitable or not used_in_business:
            return None                           # НК ст. 725 п. 11: благотворительная помощь или имущество не для предпринимательских целей
        return registration if real_estate else (vehicle_registration if vehicle else receipt)
    if kind == 'rent_reimbursement':
        return receipt
    if kind == 'rent_offset':
        return offset
    if kind == 'claim_acquirer':
        return claim_repaid
    if kind == 'claim_assignor':
        return assignment
    raise ValueError(kind)


def local_rate_726_in_force(rate: float, adopted_on: date, year: int, late_decision: str = 'void') -> bool:
    """НК ст. 726 ч. 2, 4: решение маслихата о ставке упрощёнки: ставка в пределах 4% +/- 50% (2-6%, границы включительно), принято не позднее 1 декабря года, предшествующего году введения,
    вводится с 1 января года, следующего за годом принятия. Р-33: последствие пропуска срока норма не называет. late_decision 'void' (по умолчанию, как в модели внешнего контрольного набора):
    решение, принятое после 1 декабря, не действует ни в каком году (Е4-1; ставка 4%); 'valid': срок инструктивный, решение действует с 1 января."""
    if late_decision not in ('void', 'valid'):
        raise ValueError(late_decision)
    if not 0.02 - 1e-12 <= rate <= 0.06 + 1e-12:
        return False
    if adopted_on.year + 1 > year:
        return False                              # вводится с 1 января года, следующего за годом принятия
    if late_decision == 'void' and adopted_on > date(adopted_on.year, 12, 1):
        return False
    return True
