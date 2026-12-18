"""Переходы между режимами (НК ст. 716 п. 4, 7, 11, 12). Годовая модель: состояние на конец года по доходам года.
Состояния: 'SE' (самозанятый), 'SIMPL' (упрощёнка), 'GEN' (общеустановленный), 'FARM' (КФХ), 'OFF' (режим самозанятых прекращён,
лицо не ИП: ст. 716 п. 12, 13, ст. 840 п. 1)."""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional
from nk.ipn.params import Params

P = Params()
SE_LIMIT_YEAR_MRP = 300 * 12      # ориентир: 300 МРП в месяц, помесячный контроль в модели годовой
SIMPL_LIMIT_MRP = 600000


@dataclass
class State:
    regime: str
    left_simpl_year: int = None          # год, когда ушёл с упрощёнки на общий порядок (ст. 716 п. 7)
    history: List[str] = field(default_factory=list)   # режим, применявшийся в каждом году
    last_income: float = 0.0             # доход предыдущего года
    left_simpl_date: Optional[date] = None   # дата начала общего порядка после ухода с упрощёнки (ст. 716 п. 9 пп. 4), п. 11, 12)
    notice_due: Optional[date] = None        # последний день уведомления о несоответствии в этом году (ст. 716 п. 11)


def eligible_to_return_simpl(st: State, year: int, last_year_income: float, p: Params = P, min_gap: int = 2,
                             left_on_jan1: Optional[bool] = None, conditions: Optional[dict] = None) -> bool:
    """НК ст. 716 п. 7: после ухода с упрощёнки возврат не ранее чем через один календарный год общего порядка и при
    совокупном годовом доходе за последний год не выше предельного. Развилка Р-5: min_gap = 2 (год ухода + один полный год, принято)
    или 1 (со следующего года после ухода).
    left_on_jan1: общий порядок применяется с 1 января года ухода (уведомление подано 1 января, ст. 716 п. 9 пп. 4), п. 10), тогда год ухода сам
    полный календарный год общего порядка и срок на год короче (но не меньше одного года); None (по умолчанию): из st.left_simpl_date (дата
    равна 1 января года ухода), не задана: False (прежний счёт). Пример: уход 01.01.2026, Р-5 А: возврат с 2027; уход в течение 2026: с 2028.
    conditions: ст. 716 п. 4 вводная часть «при соответствии условиям его применения» (sources/nk/st_0716.txt:11) и ст. 723 п. 1, 2: факты
    передаются в nk/regimes/rules.py::simplified_conditions (без предела дохода: он проверяется по году применения); не соблюдены: False, в том
    числе для перехода с КФХ (п. 4 пп. 4)), у которого ограничения п. 7 нет. None (по умолчанию): условия не проверяются (прежнее поведение)."""
    if conditions is not None:
        from nk.regimes.rules import simplified_conditions
        if not simplified_conditions(0.0, p=p, **conditions):
            return False
    if st.left_simpl_year is None:
        return True
    if left_on_jan1 is None:
        left_on_jan1 = st.left_simpl_date is not None and st.left_simpl_date == date(st.left_simpl_year, 1, 1)
    gap = max(min_gap - 1, 1) if left_on_jan1 else min_gap
    return year - st.left_simpl_year >= gap and last_year_income <= SIMPL_LIMIT_MRP * p.mrp


REGIMES = ('SE', 'SIMPL', 'GEN', 'FARM', 'OFF')    # 'OFF': режим самозанятых прекращён, лицо не ИП (ст. 716 п. 12, 13; ст. 840 п. 1)
SWITCHES = {('GEN', 'SIMPL'), ('GEN', 'FARM'), ('SIMPL', 'FARM'), ('FARM', 'SIMPL')}   # ст. 716 п. 4 пп. 1)-4)


def step(st: State, year: int, income: float, max_month_income: float = None, p: Params = P, prefer_simpl=True,
         min_gap: int = 2, conditions: Optional[dict] = None, mismatch_date: Optional[date] = None,
         deal_income_date: Optional[date] = None, calendar_reading: str = 'two', se_ip_notice: bool = True,
         se_allowed_activity: bool = True, se_uses_workers: bool = False, min_month_income: Optional[float] = None,
         switch_to: Optional[str] = None, transition_notice_missing: Optional[str] = None) -> State:
    """Один календарный год: режим применения в этом году и его смена по несоответствию (ст. 716 п. 11, 12) с даты возникновения.
    - st.regime None: вновь образованный плательщик режим не выбрал: общеустановленный порядок (ст. 716 п. 2); режим вне REGIMES: ValueError.
    - Переход на упрощёнку с ОУР (п. 4 пп. 1), 2), п. 7) от дохода прошлого года не зависит (прежнее требование last_income > 0 снято);
      conditions: факты ст. 723 для nk/regimes/rules.py::simplified_conditions (вид лица, запреты п. 2, запрещённый вид деятельности
      п. 1 пп. 2), резидентство и Р3.9-145, доходы КФХ): проверяются при входе на упрощёнку и при её применении; None: только предел дохода.
    - switch_to: переход по уведомлению с начала года по выбору (п. 4: 'SIMPL' с ОУР или КФХ, 'FARM' с ОУР или упрощёнки; п. 6: КФХ в течение
      года не меняется, поэтому только с начала года); прочие пары: ValueError; юрлицо (conditions is_ip=False) на КФХ: ValueError (п. 4 пп. 1)).
    - Самозанятый (ст. 718 п. 2): месячный доход выше 300 МРП, вид деятельности вне перечня Правительства (se_allowed_activity=False, перечня
      в sources нет) или труд работников (se_uses_workers=True): несоответствие (п. 11); se_ip_notice=False (уведомления об ИП нет): режим
      прекращается, лицо не ИП: 'OFF' (п. 12 ч. 2); без доходов (доход года 0 или min_month_income <= 0): снят с учёта в режиме, 'OFF' (п. 13).
    - mismatch_date: дата несоответствия (год year). Задана и позже 1 января: в history за год два режима (до даты и с даты, п. 11 ч. 2,
      п. 12 ч. 3-5); не задана: весь год новым режимом (прежнее). При несоответствии State.notice_due: срок уведомления
      nk/regimes/rules.py::notice_deadline (пять рабочих дней, calendar_reading Р3.5-15; deal_income_date: до получения дохода по сделке,
      п. 11 ч. 3); уход с упрощёнки: State.left_simpl_date = mismatch_date (для п. 7).
    - transition_notice_missing (только год 2026, ст. 840): 'other' применявший до 2026 спецрежим (кроме патента, СМП и КФХ) не подал
      уведомление до 01.03.2026: ОУР (п. 3); 'patent' патент или СМП без уведомления: снят с учёта как ИП, самозанятый с первого чека
      (доход года > 0: 'SE', иначе 'OFF', п. 1); None: нет."""
    from nk.regimes.rules import simplified_conditions, notice_deadline, self_employed_removed
    if transition_notice_missing not in (None, 'patent', 'other'):
        raise ValueError(f"transition_notice_missing {transition_notice_missing!r}: допустимы None, 'patent', 'other'")
    if mismatch_date is not None and mismatch_date.year != year:
        raise ValueError(f'mismatch_date {mismatch_date} вне года {year}')
    mm = max_month_income if max_month_income is not None else income / 12
    reg, left, left_date = st.regime, st.left_simpl_year, st.left_simpl_date
    if reg is None:
        reg = 'GEN'                        # ст. 716 п. 2: режим не выбран: общеустановленный порядок
    if reg not in REGIMES:
        raise ValueError(f'режим {reg!r}: допустимы {REGIMES}')
    forced_gen = False
    if transition_notice_missing is not None and year == 2026:
        if transition_notice_missing == 'other' and reg != 'FARM':
            reg, forced_gen = 'GEN', True  # ст. 840 п. 3: на 2026 год общеустановленный порядок
        elif transition_notice_missing == 'patent':
            reg = 'SE' if income > 0 else 'OFF'     # ст. 840 п. 1: снят с учёта как ИП; самозанятый с даты первого чека

    def simpl_ok(inc):
        return simplified_conditions(inc, p=p, **conditions) if conditions is not None else inc <= SIMPL_LIMIT_MRP * p.mrp

    if switch_to is not None and not forced_gen:
        if (reg, switch_to) not in SWITCHES:
            raise ValueError(f'переход {reg} -> {switch_to} по ст. 716 п. 4 не предусмотрен')
        if switch_to == 'FARM' and conditions is not None and conditions.get('is_ip') is False:
            raise ValueError('юридическое лицо на ОУР вправе перейти только на упрощёнку (ст. 716 п. 4 пп. 1))')
        if switch_to == 'FARM' or eligible_to_return_simpl(st, year, st.last_income, p, min_gap, conditions=conditions):
            reg = switch_to
    elif reg == 'GEN' and prefer_simpl and not forced_gen and eligible_to_return_simpl(st, year, st.last_income, p, min_gap, conditions=conditions):
        reg = 'SIMPL'                      # возврат с начала года по уведомлению (п. 4, 7)
    start, new, notice = reg, reg, None
    if reg == 'SE':
        if self_employed_removed(income) or (min_month_income is not None and self_employed_removed(min_month_income)):
            new = 'OFF'                                                                 # п. 13: снят с учёта в режиме
        elif mm > 300 * p.mrp or not se_allowed_activity or se_uses_workers:           # ст. 718 п. 2 пп. 1)-3)
            if se_ip_notice:
                new = 'SIMPL' if prefer_simpl and simpl_ok(income) else 'GEN'           # уведомление об ИП (п. 11)
            else:
                new = 'OFF'                                                             # п. 12 ч. 2: режим прекращён, лицо не ИП
            notice = True
    elif reg == 'SIMPL' and not simpl_ok(income):
        new, left, left_date = 'GEN', year, mismatch_date                               # п. 11, 12: с даты несоответствия
        notice = True
    if notice and (mismatch_date is not None or deal_income_date is not None):
        notice = notice_deadline(mismatch_date, calendar_reading=calendar_reading, deal_income_date=deal_income_date)
    else:
        notice = None
    split = new != start and mismatch_date is not None and mismatch_date > date(year, 1, 1)
    return State(new, left, st.history + ([start, new] if split else [new]), income, left_date, notice)


def farm_step(st: State, year: int, vat_registration_required_outside_farm: bool) -> State:
    """НК ст. 728 п. 7: возникла обязанность встать на учёт по НДС по деятельности вне режима КФХ: КФХ обязано перейти
    на общеустановленный порядок. Состояние 'FARM' переходит в 'GEN'; иначе без изменений."""
    reg = st.regime
    if reg == 'FARM' and vat_registration_required_outside_farm:
        reg = 'GEN'
    return State(reg, st.left_simpl_year, st.history + [reg], st.last_income)
