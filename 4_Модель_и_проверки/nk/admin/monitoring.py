"""НК ст. 143-150: налоговый мониторинг: критерии включения в мониторинг крупных налогоплательщиков, сроки, горизонтальный мониторинг."""
from datetime import date, timedelta
from typing import Callable
from nk.admin.closure import add_workdays
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

TAXES_PAID_MRP = 2_000_000       # ст. 144 п. 2 пп. 3)
BANK_INSURER_INCOME_MRP = 3_000_000   # пп. 4)
FIXED_ASSETS_MRP = 325_000       # пп. 5) часть вторая
TOP_N = 300                      # пп. 5)
LIST_VALID_YEARS = 2             # п. 3
MIN_AGREEMENT_YEARS = 3          # ст. 147 п. 3
DEADLINES_WD = {'lt_requirement': 15, 'lt_recommendation_reply': 15, 'lt_reasoned_decision_issue': 2, 'lt_reasoned_decision_exec': 5, 'lt_reasoned_decision_taking': 30,
                'ht_recommendation_reply': 30, 'ht_decision_delivery': 5, 'ht_disagreement_notice': 5, 'ht_decision_execution': 15, 'ht_authority_reply': 30}


def large_taxpayer_monitoring_member(taxes_paid_last_three_years: list, mrp_year_end: float, bank_or_insurer: bool = False, gross_income: float = 0.0,
                                     fixed_assets_balance: float = 0.0, income_rank: int | None = None, psa_operator_or_oil_gas_field: bool = False,
                                     city_forming_subsoil_user: bool = False, in_liquidation_on_oct_1: bool = False) -> bool:
    """НК ст. 144 п. 2, 5: в перечень участников мониторинга крупных налогоплательщиков включаются: пп. 1) оператор или недропользователь по СРП до 2009 года и (или) на нефтегазоконденсатном
    или морском месторождении; пп. 2) недропользователь с контрактом на разведку и добычу (кроме общераспространённых ископаемых и подземных вод), относящийся к градообразующим
    юрлицам; пп. 3) уплаченные налоги каждого из трёх предшествующих лет не менее 2 000 000 МРП; пп. 4) банк второго уровня или страховая организация с совокупным годовым доходом
    (без уменьшения по ст. 255) более 3 000 000 МРП; пп. 5) первые 300 по доходу из налогоплательщиков со стоимостными балансами фиксированных активов не менее 325 000 МРП.
    Находящийся на 1 октября в стадии ликвидации не включается (п. 5)."""
    if in_liquidation_on_oct_1:
        return False
    if psa_operator_or_oil_gas_field or city_forming_subsoil_user:
        return True
    if len(taxes_paid_last_three_years) >= 3 and all(t >= TAXES_PAID_MRP * mrp_year_end for t in taxes_paid_last_three_years[-3:]):
        return True
    if bank_or_insurer and gross_income > BANK_INSURER_INCOME_MRP * mrp_year_end:
        return True
    return income_rank is not None and income_rank <= TOP_N and fixed_assets_balance >= FIXED_ASSETS_MRP * mrp_year_end


def list_period(approval_year: int) -> tuple[int, int]:
    """НК ст. 144 п. 3: перечень вводится не ранее 1 января года, следующего за годом утверждения, и действует два года. Возвращает (первый год, последний год)."""
    return approval_year + 1, approval_year + LIST_VALID_YEARS


def monitoring_deadline(kind: str, delivered: date, is_workday: Callable[[date], bool]) -> date:
    """Сроки в рабочих днях, следующих за днём вручения или получения: ст. 145 (мониторинг крупных, lt_*) и ст. 149 (горизонтальный, ht_*): требование 15; ответ на рекомендацию 15 (lt) и
    30 (ht); мотивированное решение: вынесение 30, вручение 2 (lt), 5 (ht), исполнение 5 (lt), 15 (ht); извещение о несогласии 5 (ht)."""
    return add_workdays(delivered, DEADLINES_WD[kind], is_workday)


def horizontal_start_year(agreement_year: int) -> int:
    """НК ст. 148 п. 1: горизонтальный мониторинг начинается с 1 января года, следующего за годом заключения соглашения."""
    return agreement_year + 1


def horizontal_agreement_valid(years: float) -> bool:
    """НК ст. 147 п. 3: соглашение о горизонтальном мониторинге заключается на срок не менее трёх лет."""
    return years >= MIN_AGREEMENT_YEARS


def horizontal_check_deadline(period_end_year: int, additional_report_filed: date | None = None, extension_days: int = 90, reading_64: str = 'B') -> date:
    """НК ст. 148 п. 2: горизонтальный мониторинг за отчётный период проводится не позднее 30 июня второго года, следующего за годом окончания периода. Ч. 3: если участник представил
    дополнительную налоговую отчётность за периоды, входящие в отчётный период, менее чем за три месяца до прекращения мониторинга (после 30 марта того же года), мониторинг продлевается,
    но не более чем на 90 календарных дней (extension_days, предел 90).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    base = date(period_end_year + 2, 6, 30)
    if additional_report_filed is not None and additional_report_filed > date(period_end_year + 2, 3, 30):
        return shift_64(base + timedelta(days=min(max(extension_days, 0), 90)), reading_64)
    return shift_64(base, reading_64)


LIST_EVENTS = ('reorganization', 'liquidation', 'bankruptcy', 'criteria_lost')


def list_status_after_event(event: str, horizontal_agreement_active: bool = False, reading_n2_1_7: str = 'A', court_act_in_force: bool = True,
                            liquidation_completed: bool = True, criteria_reading: str = 'A') -> str:
    """НК ст. 144 п. 5 ч. 2-3, п. 6: пребывание участника мониторинга крупных налогоплательщиков в перечне в период его действия: реорганизация ('reorganization'): правопреемник остаётся
    ('successor_remains') до введения в действие следующего перечня; ликвидация ('liquidation') и признание банкротом судебным актом ('bankruptcy') исключают ('excluded');
    иные основания утраты критериев ('criteria_lost'): участник горизонтального мониторинга на период действия соглашения не исключается ('remains', п. 6), иначе исключается.
    Н2.1-7: п. 6 («не подлежит исключению») формально шире ч. 3 п. 5; закодировано: ликвидация и банкротство исключают при любом соглашении (норма ч. 3 прямая).
    Правки по норме (sources/nk/st_0144.txt строки 18-22):
    - event вне LIST_EVENTS: ValueError.
    - Н2.1-7, reading_n2_1_7: 'A' (по умолчанию, прежнее): п. 5 ч. 3 специальная, ликвидация и банкротство исключают при любом соглашении; 'B' (буква п. 6 без
      оговорки): при действующем соглашении о горизонтальном мониторинге 'remains'. Иное: ValueError.
    - п. 5 ч. 3 «со дня вступления в законную силу судебного акта о признании его банкротом»: court_act_in_force=False (решение не вступило в силу) 'remains'.
    - п. 5 ч. 3 «В случае ликвидации участника»: liquidation_completed=False (ликвидация началась после 1 октября и не завершена; ч. 1 касается только стадии
      ликвидации на 1 октября, то есть включения) 'remains'.
    - 'criteria_lost' (п. 4 «за исключением случаев изменения условий, при которых налогоплательщики подлежат включению»), criteria_reading: 'A' (по умолчанию,
      прежнее): изменились условия самого плательщика, он исключается; 'B': «условия» это критерии п. 2, перечень пересматривается только при их изменении,
      плательщик остаётся до конца срока перечня (п. 3): 'remains'. Развилка предлагается новая (номера в docs/razvilki*.md нет). Иное: ValueError."""
    if event not in LIST_EVENTS:
        raise ValueError(f'event: {event!r}, допустимо {LIST_EVENTS} (НК ст. 144 п. 4-6)')
    if reading_n2_1_7 not in ('A', 'B'):
        raise ValueError(f"reading_n2_1_7: {reading_n2_1_7!r}, допустимо ('A', 'B') (Н2.1-7)")
    if criteria_reading not in ('A', 'B'):
        raise ValueError(f"criteria_reading: {criteria_reading!r}, допустимо ('A', 'B') (НК ст. 144 п. 4)")
    if event == 'reorganization':
        return 'successor_remains'
    if event in ('liquidation', 'bankruptcy'):
        if event == 'bankruptcy' and not court_act_in_force:
            return 'remains'
        if event == 'liquidation' and not liquidation_completed:
            return 'remains'
        if reading_n2_1_7 == 'B' and horizontal_agreement_active:
            return 'remains'
        return 'excluded'
    if horizontal_agreement_active or criteria_reading == 'B':
        return 'remains'
    return 'excluded'
