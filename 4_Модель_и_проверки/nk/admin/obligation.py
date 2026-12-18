"""НК глава 5: исполнение налогового обязательства: день уплаты, срок исполнения, очерёдность погашения, пени, исковая давность (ст. 62-65, 85)."""
from datetime import date, timedelta
from typing import Callable, Optional

LIMITATION_LARGE_YEARS = 5      # ст. 65 п. 2 пп. 1)
LIMITATION_OTHER_YEARS = 3      # ст. 65 п. 2 пп. 2)
PENALTY_K = 1.25                # ст. 5 пп. 2): для иных налогоплательщиков (налоговых агентов)
PENALTY_K_HORIZONTAL = 0.65     # ст. 5 пп. 2): для участника горизонтального мониторинга


def payment_day(form: str, received_by_bank: Optional[date] = None, paid: Optional[date] = None, deposited: Optional[date] = None,
                withheld: Optional[date] = None, withheld_by_agent: bool = False) -> Optional[date]:
    """НК ст. 62 п. 5, 6, 9: день уплаты (исполнения) налогового обязательства. Безналичная форма: со дня получения банком платёжного поручения ('bank_order')
    или осуществления платежа, в том числе зачётом ('other_instrument', paid); наличная: со дня внесения в банк или орган ('cash', deposited). П. 6: налог, исполняемый
    налоговым агентом путём удержания, исполнен со дня удержания (withheld_by_agent, withheld); исполнение агентом за свой счёт без удержания идёт по п. 5."""
    if withheld_by_agent and withheld is not None:
        return withheld
    if form == 'bank_order':
        return received_by_bank
    if form == 'other_instrument':
        return paid
    if form == 'cash':
        return deposited
    raise ValueError(form)


def repayment_order(payment: float, arrears: float, penalties: float, fines: float) -> dict:
    """НК ст. 62 п. 10: налоговая задолженность погашается в очерёдности: недоимка, начисленные пени, штрафы. Возвращает, сколько ушло на каждую часть и остаток платежа."""
    left = max(payment, 0.0)
    out = {}
    for k, v in (('arrears', arrears), ('penalties', penalties), ('fines', fines)):
        out[k] = min(left, max(v, 0.0))
        left -= out[k]
    out['rest'] = left
    return out


def deadline_end(last_day: date, is_workday: Callable[[date], bool], event_date: bool = False) -> date:
    """НК ст. 64: срок, начало которого определено событием или датой, течёт со дня, следующего за ним (event_date: возвращается первый день течения);
    если последний день срока нерабочий, днём окончания считается ближайший следующий рабочий день (п. 2). Бумажный носитель: до конца рабочего времени органа,
    электронный способ: до 24 часов последнего дня (время суток не моделируется)."""
    if event_date:
        return last_day + timedelta(days=1)
    d = last_day
    while not is_workday(d):
        d += timedelta(days=1)
    return d


def limitation_years(large_entrepreneur: bool = False, subsoil_contract: bool = False, chapter_33_resident: bool = False, vat_import_offset_part: bool = False) -> int:
    """НК ст. 65 п. 2: срок исковой давности пять лет для субъектов крупного предпринимательства, лиц по контракту на недропользование, резидентов, у которых есть обязательства
    по главе 33, и плательщиков НДС в части налога на импорт, уплаченного методом зачёта; для остальных три года."""
    return LIMITATION_LARGE_YEARS if (large_entrepreneur or subsoil_contract or chapter_33_resident or vat_import_offset_part) else LIMITATION_OTHER_YEARS


def limitation_extension_years(additional_report_last_year: bool = False, kpn_loss_transfer_report_last_year: bool = False,
                               intl_arbitration_done: bool = False, collector_service_done: bool = False) -> int:
    """НК ст. 65 п. 8 пп. 1), 2), 7), 8): продление срока исковой давности: на 1 год при дополнительной отчётности по периоду, срок по которому истекает менее чем через год (пп. 1));
    на 3 года по КПН при дополнительной отчётности о переносе убытков (пп. 2)); на 5 лет после завершения международного арбитража инвестора (пп. 7)) и на 3 календарных года по коллекторской
    деятельности (пп. 8)) считаются от даты завершения, а не прибавкой к обычному сроку: `limitation_expiry(arbitration_end=, collector_service_year=)`; годы ниже оставлены для
    совместимости. Каждое основание отдельное, сумма продлений складывается (одновременность оснований норма не запрещает). Пп. 3)-6): до исполнения решения или уведомления,
    в годах не выражается (см. `limitation_expiry(open_until)`)."""
    return (1 if additional_report_last_year else 0) + (3 if kpn_loss_transfer_report_last_year else 0) + (5 if intl_arbitration_done else 0) + (3 if collector_service_done else 0)


LIMITATION_START_KINDS = ('general', 'commissioning', 'export_start', 'vat_confirmed', 'overpaid')


def limitation_start_end(kind: str, period_end: date, event_period_end: Optional[date] = None, only_common_minerals_water_mud: bool = False,
                         production_purpose: bool = True, first_commissioning: bool = True, in_kazakhstan: bool = True,
                         purchased_before_export: bool = True) -> Optional[date]:
    """НК ст. 65 п. 3, 6: течение срока исковой давности начинается после окончания налогового периода; в случаях п. 6 после окончания иного периода (event_period_end): 'commissioning'
    (пп. 1): возврат превышения НДС за период строительства по пп. 2) п. 2 ст. 129: после периода ввода зданий и сооружений в эксплуатацию); 'export_start' (пп. 2): по возврату
    за период геологоразведки и обустройства месторождения (пп. 1) п. 2 ст. 129): после периода начала экспорта полезных ископаемых; 'vat_confirmed' (пп. 3): зачёт, возврат подтверждённого
    превышения НДС по ст. 122, 126: после периода, в котором подтверждена достоверность суммы; 'general': период_end. Возвращает дату, от которой считается срок (limitation_expiry period_end).
    п. 6 пп. 2): оговорка «за исключением общераспространённых полезных ископаемых, подземных вод и лечебных грязей»: если экспортируются только они
    (only_common_minerals_water_mud), начало экспорта срок не сдвигает (общее правило).
    Случаи п. 6 без события (event_period_end=None: здания не введены, экспорт не начат, сумма не подтверждена): течение ещё не началось, None (sources/nk/st_0065.txt строки 26-28:
    «после окончания налогового периода, в котором введены ...», «на который приходится начало экспорта», «в котором подтверждена»).
    п. 6 пп. 1) (строка 26) только для зданий и сооружений «производственного назначения» (ст. 129 п. 5), «впервые вводимых в эксплуатацию на территории Республики Казахстан»:
    production_purpose, first_commissioning, in_kazakhstan; любое False: общее правило п. 3 (period_end).
    п. 6 пп. 2): превышение «за период проведения геологоразведочных работ и обустройства месторождения» (ст. 129 п. 3: до даты начала экспорта): purchased_before_export=False
    (покупки после начала экспорта): общее правило.
    'overpaid' (п. 7, строка 29, со ссылкой на ст. 122 п. 5, sources/nk/st_0122.txt строки 22-24): излишне уплаченная сумма: срок считается «начиная с календарного года,
    следующего за календарным годом, в котором уплачены такие суммы»: event_period_end = дата уплаты, возвращается 31 декабря года уплаты; без даты уплаты None.
    kind вне LIMITATION_START_KINDS: ValueError."""
    if kind not in LIMITATION_START_KINDS:
        raise ValueError(f'kind {kind!r}: допустимы {LIMITATION_START_KINDS}')
    if kind == 'general':
        return period_end
    if kind == 'commissioning' and not (production_purpose and first_commissioning and in_kazakhstan):
        return period_end
    if kind == 'export_start' and (only_common_minerals_water_mud or not purchased_before_export):
        return period_end
    if event_period_end is None:
        return None
    if kind == 'overpaid':
        return date(event_period_end.year, 12, 31)
    return event_period_end


def limitation_end_special(kind: str, event: date, other_termination: bool = False) -> date:
    """НК ст. 65 п. 4, 5: сроки давности особых случаев (последний день срока).
    'invest_deduction' (п. 4 пп. 1): инвестиционные налоговые преференции методом вычета до признания объекта преференций: период применения преференций и пять лет со дня
    признания объекта (event = дата признания): признание + 5 лет.
    'agreement' (п. 4 пп. 2): налоговые преференции и льготы по разделу 17: период действия соглашения (договора, контракта) и пять лет: с даты истечения срока (event = дата
    истечения): + 5 лет; при иной прекращении (other_termination=True, event = дата прекращения): с 1 января года, следующего за годом прекращения, пять лет:
    последний день 31 декабря через пять лет (год прекращения + 5).
    'subsoil_contract' (п. 5): недропользование (налог на сверхприбыль, доля РК по разделу продукции, платежи с ВНР или R-фактором): период действия и пять лет после завершения
    срока контракта (event = дата завершения срока): + 5 лет.
    Примеры: соглашение до 31.12.2030: 31.12.2035; прекращено 15.06.2028: 31.12.2033."""
    def plus5(d: date) -> date:
        try:
            return d.replace(year=d.year + 5)
        except ValueError:
            return date(d.year + 5, 2, 28)
    if kind in ('invest_deduction', 'subsoil_contract') or (kind == 'agreement' and not other_termination):
        return plus5(event)
    if kind == 'agreement':
        return date(event.year + 5, 12, 31)
    raise ValueError(kind)


def limitation_expiry(period_end: date, years: int, extension_years: int = 0, suspended_days: int = 0, open_until: Optional[date] = None,
                      arbitration_end: Optional[date] = None, collector_service_year: Optional[int] = None, extension_scope_applies: bool = True,
                      shift_nonworking: bool = True, report_date: Optional[date] = None, taxpayer_right: bool = False,
                      notice_served: Optional[date] = None, audit_start: Optional[date] = None, audit_completed: Optional[date] = None) -> date:
    """НК ст. 65 п. 3, 8, 9: срок исковой давности начинается после окончания налогового периода (со следующего дня), длится years лет, продлевается (extension_years) и
    приостанавливается (suspended_days). open_until: п. 8 пп. 3)-6): до исполнения решения или уведомления (дата исполнения): срок не истекает раньше. Возвращает последний день срока.
    п. 8 пп. 7): продлевается на пять лет после завершения арбитражного разбирательства инвестора (arbitration_end): срок = дата завершения + 5 лет (не прибавка к обычному сроку);
    пп. 8): на три календарных года начиная с года, следующего за годом завершения коллекторской услуги (collector_service_year): до 31 декабря (год + 3). Берётся поздняя из дат.
    Пример: период 2026, три года: 31.12.2029; арбитраж завершён 30.06.2032: 30.06.2037; услуга завершена в 2027 году: 31.12.2030.
    Оговорка п. 8 пп. 7), 8): продление действует только «в части начисления и (или) пересмотра ... сумм налогов и платежей в бюджет, являвшихся предметом разбирательства, за период с начала
    налогового периода, обжалуемого инвестором, и до вынесения окончательного решения» (пп. 7)) и по указанному договору (пп. 8)); к остальным суммам продление не применяется:
    extension_scope_applies=False отключает arbitration_end и collector_service_year.
    years: только 3 или 5 (п. 2 пп. 1), 2), sources/nk/st_0065.txt строки 8-14), иначе ValueError.
    shift_nonworking: перенос последнего дня, пришедшегося на нерабочий день, на ближайший рабочий (nk.core.calendar.next_workday): 30.09.2029 (вс) -> 01.10.2029.
    По умолчанию True (перенос; развилка Р3.9-К22, решение владельца 10.12.2026): ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7) переносит только «день
    окончания установленного срока исполнения налогового обязательства», а срок исковой давности ст. 65 (st_0065.txt строки 1-7) это период времени; перенос
    даёт закон «О правовых актах» ст. 14 п. 1 (sources/v4/o_pravovyh_aktah_rus.txt строка 198: «Срок, установленный законодательством») и п. 3 ч. 2 (строка 205):
    «Если последний день срока приходится на нерабочий день, днем окончания срока считается ближайший следующий за ним рабочий день»; владелец решил, что он
    к срокам Кодекса применяется. False: без переноса (прочтение I5: НК ст. 22 п. 1, 4 замыкает налоговое законодательство на Кодексе) как переключатель.
    report_date: п. 8 пп. 1), 2) (строки 31-32): продление extension_years только если дополнительная отчётность (по уведомлению, о переносе убытков) представлена, когда срок
    «истекает менее чем через один календарный год» (дата представления позже дня, отстоящего на год от истечения); None: прежнее (extension_years прибавляется всегда).
    taxpayer_right: срок для прав налогоплательщика (п. 1 пп. 2)): продления п. 8 пп. 1), 2), 7), 8) и приостановление п. 9 действуют только «в части начисления и (или)
    пересмотра» налоговым органом (строки 31, 32, 37-39) и к ним не применяются.
    notice_served: п. 8 пп. 5) (строка 35): уведомление продлевает срок, только если «направленных и врученных до истечения срока исковой давности»: вручено позже
    истечения: open_until не действует; None: прежнее.
    audit_start, audit_completed: п. 9 часть вторая (строка 42): проверка начата, когда до истечения оставалось менее тридцати календарных дней, и завершена после истечения:
    приостановление suspended_days к периоду не применяется."""
    if years not in (LIMITATION_OTHER_YEARS, LIMITATION_LARGE_YEARS):
        raise ValueError(f'years {years!r}: ст. 65 п. 2 знает только 3 и 5 лет')

    def plus_years(d: date, n: int) -> date:
        try:
            return d.replace(year=d.year + n)
        except ValueError:
            return d.replace(year=d.year + n, day=28)

    if not extension_scope_applies or taxpayer_right:
        arbitration_end = None
        collector_service_year = None
    base = plus_years(period_end, years)
    if taxpayer_right or (report_date is not None and report_date <= plus_years(base, -1)):
        extension_years = 0
    end = plus_years(period_end, years + extension_years)
    if taxpayer_right or (audit_start is not None and audit_completed is not None and (end - audit_start).days < 30 and audit_completed > end):
        suspended_days = 0
    end += timedelta(days=suspended_days)
    if arbitration_end is not None:
        try:
            end = max(end, arbitration_end.replace(year=arbitration_end.year + 5))
        except ValueError:
            end = max(end, date(arbitration_end.year + 5, 2, 28))
    if collector_service_year is not None:
        end = max(end, date(collector_service_year + 3, 12, 31))
    if shift_nonworking:
        from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
        end = next_workday(end)
    if open_until is not None and notice_served is not None and notice_served > end:
        open_until = None
    return max(end, open_until) if open_until else end


def limitation_suspension_days(audit_start: date, audit_notice_executed: date, completed_after_expiry: bool = False, days_left_at_start: int = 10 ** 6) -> int:
    """НК ст. 65 п. 9 пп. 1), часть вторая: срок приостанавливается со дня начала налоговой проверки до дня исполнения уведомления о результатах. Если проверка завершена после истечения
    срока и на день начала проверки до истечения оставалось менее 30 календарных дней, приостановление к этому налоговому периоду не применяется (0)."""
    if completed_after_expiry and days_left_at_start < 30:
        return 0
    return max((audit_notice_executed - audit_start).days, 0)


PENALTY_EXCLUDING = ('excess_profit_tax_old_period', 'property_transport_recalc_individual', 'emergency', 'missing_person', 'bankruptcy_case', 'restructuring', 'forced_share_issue', 'bank_liquidation_creditor', 'horizontal_explanation',
                     'emergency_deferral')
PENALTY_REASONS_OTHER = ('emergency_unaffected', 'appeal')   # освобождают только по варианту развилки (reading, appeal_reading)
PENALTY_DATED = ('bank_liquidation_creditor', 'forced_share_issue', 'missing_person', 'bankruptcy_case', 'restructuring')   # ст. 85 п. 3 пп. 1), 4)-7): «с даты», «со дня»
PENALTY_RESUMABLE = ('bankruptcy_case', 'restructuring', 'missing_person')   # ст. 85 п. 4 пп. 1)-3)


def penalty_accrues(reasons: tuple | set = (), reading: str = 'A', unknown_circumstances: bool = False, sole_cause: bool = True, in_period: bool = True,
                    individual_payer: bool = True, after_due: bool = True, in_register_part: bool = True, disclosed_in_request: bool = False,
                    disclosed_in_explanations: bool = False, exemption_cancelled: bool = False, appeal_reading: str = 'B') -> bool:
    """НК ст. 85 п. 3, 4: пени не начисляются в периоды и по суммам: чрезвычайное положение или ситуация (emergency); физлицо признано безвестно отсутствующим (missing_person);
    производство по банкротству, реабилитации или восстановлению платёжеспособности, в части суммы в реестре требований (bankruptcy_case); реструктуризация, в части суммы в соглашении
    (restructuring); принудительный выпуск объявленных акций (forced_share_issue); кредитор ликвидируемого банка (bank_liquidation_creditor); налоги, возникшие при исполнении
    предварительного разъяснения участником горизонтального мониторинга (horizontal_explanation), кроме случая установления ранее неизвестных обстоятельств (unknown_circumstances: не доведённых до
    сведения органа в запросе и письменных пояснениях, п. 3 пп. 9) ч. 2, 3): тогда пени начисляются; налог на сверхприбыль за период, предшествующий пяти налоговым периодам до года выявления нарушения (excess_profit_tax_old_period, пп. 2));
    исчисление или пересмотр налоговым органом налога на имущество и транспорт физлиц после срока уплаты (property_transport_recalc_individual, пп. 3)). При отпадении причины (п. 4) начисление возобновляется: вызывающий не передаёт её.
    emergency_deferral: ст. 91 п. 2 (sources/nk/st_0091.txt строка 3): период отсрочки (рассрочки), предоставленной налогоплательщику в зоне ЧП (ЧС) или пострадавшему.
    Причина вне PENALTY_EXCLUDING и PENALTY_REASONS_OTHER, reading или appeal_reading вне ('A', 'B'): ValueError.
    Условия внутри причин (sources/nk/st_0085.txt строки 11-22), факты подаёт вызывающий, по умолчанию прежнее (условие выполнено):
    sole_cause: пп. 1) «единственной причиной возникновения налоговой задолженности явились ликвидация или прекращение деятельности дебитора»;
    in_period: день приходится на период освобождения: пп. 1) «с даты ... решения о лишении лицензии», пп. 4) «со дня подачи иска ... и до окончания их размещения», пп. 5) «со дня
    вступления в законную силу судебного акта», пп. 6), 7) «со дня вынесения судом (судебного акта)»; False: эти причины не освобождают;
    individual_payer, after_due: пп. 3) «с физических лиц», «после срока уплаты»;
    in_register_part: пп. 6) «в части суммы, включенной в реестр требований кредиторов», пп. 7) «в части суммы, включенной в соглашение о реструктуризации»;
    disclosed_in_request, disclosed_in_explanations: пп. 9) ч. 2 пп. 1), 2): обстоятельство, доведённое в запросе или в письменных пояснениях, ранее неизвестным не является;
    exemption_cancelled: п. 4 пп. 1)-3) (строки 24-26): отказ в банкротстве (реабилитации), незаключение соглашения о реструктуризации, отмена акта о безвестном отсутствии:
    пени начисляются со дня возбуждения (судебного акта, вступления акта в силу), то есть и за прошлый период: bankruptcy_case, restructuring, missing_person не освобождают;
    appeal ('appeal'), appeal_reading: развилка Р3.9-84-1 (ст. 84 п. 5): 'A': за время обжалования пени не начисляются; 'B' (по умолчанию, прежнее): приостановлено только применение,
    пени начисляются."""
    if reading not in ('A', 'B'):
        raise ValueError(f'reading {reading!r}: допустимы A, B')
    if appeal_reading not in ('A', 'B'):
        raise ValueError(f'appeal_reading {appeal_reading!r}: допустимы A, B')
    bad = set(reasons) - set(PENALTY_EXCLUDING) - set(PENALTY_REASONS_OTHER)
    if bad:
        raise ValueError(f'причины {sorted(bad)}: допустимы {PENALTY_EXCLUDING + PENALTY_REASONS_OTHER}')
    excl = set(PENALTY_EXCLUDING)
    if unknown_circumstances and not (disclosed_in_request or disclosed_in_explanations):
        excl.discard('horizontal_explanation')
    if reading == 'B':      # Р2.1-2: ст. 85 п. 3 пп. 8) без привязки к месту и пострадавшим
        excl.add('emergency_unaffected')
    if appeal_reading == 'A':   # Р3.9-84-1
        excl.add('appeal')
    if not sole_cause:
        excl.discard('bank_liquidation_creditor')
    if not in_period:
        excl -= set(PENALTY_DATED)
    if not (individual_payer and after_due):
        excl.discard('property_transport_recalc_individual')
    if not in_register_part:
        excl -= {'bankruptcy_case', 'restructuring'}
    if exemption_cancelled:
        excl -= set(PENALTY_RESUMABLE)
    return not (set(reasons) & excl)


def penalty_amount(unpaid: float, daily_base_rates: list, horizontal_monitoring: bool = False, days_in_year: int = 365, excluded_days: int = 0,
                   excluded_mask: Optional[list] = None, due: Optional[date] = None, paid: Optional[date] = None,
                   daily_unpaid: Optional[list] = None) -> float:
    """НК ст. 5 пп. 2) (пени), ст. 85: пени на неуплаченную сумму за каждый день просрочки (со дня, следующего за сроком, включая день уплаты) в размере, кратном базовой ставке
    Нацбанка на каждый день: кратность 1,25 (0,65 для участника горизонтального мониторинга). daily_base_rates: годовая базовая ставка на каждый день просрочки, доли (0,15 = 15%).
    Развилка Р2.1-1: норма не говорит, как годовая ставка превращается в дневную; принято делить на число дней года (days_in_year). excluded_days: дни без начисления (ст. 85 п. 3),
    отрезаются с конца списка (допущение о месте периода: при постоянной ставке место не важно).
    excluded_mask: дни без начисления по ст. 85 п. 3, ст. 91 п. 2 по месту (True на день освобождения, длина как у daily_base_rates): период ЧП в начале или середине просрочки
    при меняющейся ставке (ст. 85 п. 3 пп. 4), 8), sources/nk/st_0085.txt строки 14, 18). Вместе с excluded_days: ValueError.
    due, paid: ст. 5 пп. 2) абз. 2 (sources/nk/st_0005.txt строка 5): «начиная со дня, следующего за днем срока ..., включая день уплаты»: если даны, число дней в списке должно
    равняться (paid - due) дней (срок 24.04, уплата 30.04: 6 дней), иначе ValueError.
    daily_unpaid: неуплаченный остаток на каждый день (вместо unpaid): ст. 171 п. 6 ч. 2 (sources/nk/st_0171.txt строка 24): при продлении срока пени «за каждый день продления»,
    сумма уплачивается «равными долями через каждые пятнадцать рабочих дней»: пени идут на уменьшающийся остаток (график строит вызывающий)."""
    k = PENALTY_K_HORIZONTAL if horizontal_monitoring else PENALTY_K
    n = len(daily_base_rates)
    if due is not None and paid is not None and n != (paid - due).days:
        raise ValueError(f'дней в списке {n}, а со дня после срока {due} по день уплаты {paid} включительно {(paid - due).days} (ст. 5 пп. 2))')
    if excluded_mask is not None:
        if excluded_days:
            raise ValueError('excluded_days и excluded_mask вместе')
        if len(excluded_mask) != n:
            raise ValueError('excluded_mask: длина не равна числу дней')
        keep = [not x for x in excluded_mask]
    else:
        keep = [i < n - excluded_days for i in range(n)] if excluded_days else [True] * n
    if daily_unpaid is not None:
        if len(daily_unpaid) != n:
            raise ValueError('daily_unpaid: длина не равна числу дней')
        return k * sum(max(u, 0.0) * r for u, r, f in zip(daily_unpaid, daily_base_rates, keep) if f) / days_in_year
    return max(unpaid, 0.0) * k * sum(r for r, f in zip(daily_base_rates, keep) if f) / days_in_year


RETROACTIVE_PENALTY_GROUNDS = ('bankruptcy_refused', 'restructuring_not_concluded', 'missing_person_act_cancelled')   # ст. 85 п. 4 пп. 1)-3)


def penalty_after_exemption_cancelled(unpaid: float, annual_base_rate: float, exempt_days: int, ground: str, horizontal_monitoring: bool = False, days_in_year: int = 365) -> float:
    """НК ст. 85 п. 4 пп. 1)-3): начисление пеней возобновляется со дня: вынесения судебного акта о возбуждении производства (отказ в банкротстве, реабилитации, восстановлении
    платёжеспособности); принятия судебного акта о применении реструктуризации (соглашение не заключено или не утверждено); вступления в силу акта о признании безвестно отсутствующим
    (отмена акта): то есть за весь период освобождения (exempt_days), а не только на будущее. Пример: недоимка 1 000 000, производство по реабилитации возбуждено 01.03.2026,
    в реабилитации отказано 30.06.2026 (122 дня), ставка 15,5% (допущение): 1 000 000 x 1,25 x 0,155 x 122 / 365 = 64 760."""
    if ground not in RETROACTIVE_PENALTY_GROUNDS:
        raise ValueError(ground)
    return penalty_amount(unpaid, [annual_base_rate] * max(exempt_days, 0), horizontal_monitoring, days_in_year)


def emergency_suspension_end(emergency_end: date, located_in_zone: bool, months_after: int = 1, affected: Optional[bool] = None, days_after: Optional[int] = None,
                             in_local_list: bool = True, securing_measure: bool = False, reading: str = 'A') -> Optional[date]:
    """НК ст. 91 п. 4 часть вторая, п. 6: приостановление способов обеспечения, сроков уведомлений, представления отчётности, течения срока проверки и срока исковой давности:
    для налогоплательщика, находящегося в зоне чрезвычайного положения (ситуации), на период их действия; для пострадавшего: на срок не более одного месяца со дня завершения их
    действия (months_after не более 1). Возвращает последний день приостановления или None, если приостановления нет.
    affected: пострадавший (п. 4 ч. 2 пп. 2), sources/nk/st_0091.txt строка 11); None: прежнее допущение (в зоне не пострадавший, вне зоны пострадавший). Находящийся в зоне
    и пострадавший получает и пп. 2): поздняя из дат. Вне зоны и не пострадавший: None (ч. 2 называет только два круга лиц).
    days_after: срок по пп. 2) в днях, «не более одного месяца»: берётся меньшая из дат (14 дней после 15.03.2026: 29.03.2026).
    in_local_list: п. 5 (строка 12): основание приостановления: перечень местного исполнительного органа; нет в перечне: None.
    securing_measure, reading: развилка Р3.9-41 (п. 4 пп. 1), строка 6: «применение способов обеспечения, а также сроки исполнения уведомлений, предусмотренных
    статьями 82 и 83»): 'A' (русский текст): приостанавливаются все способы обеспечения; 'B' (государственный текст: отсылка при способах обеспечения, а в ст. 82,
    83 их нет): способ обеспечения по ст. 84 не приостановлен (None). Для остальных мер варианты совпадают."""
    if reading not in ('A', 'B'):
        raise ValueError(f'reading {reading!r}: допустимы A, B')
    if not in_local_list or (securing_measure and reading == 'B'):
        return None
    if affected is None:
        affected = not located_in_zone
    if not located_in_zone and not affected:
        return None
    if not affected:
        return emergency_end
    m = min(max(months_after, 0), 1)
    month = emergency_end.month + m
    year = emergency_end.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    import calendar
    day = min(emergency_end.day, calendar.monthrange(year, month)[1])   # февраль високосного года: 31.01.2028 -> 29.02.2028
    end = date(year, month, day)
    if days_after is not None:
        end = min(end, emergency_end + timedelta(days=max(days_after, 0)))
    return max(end, emergency_end) if located_in_zone else end
