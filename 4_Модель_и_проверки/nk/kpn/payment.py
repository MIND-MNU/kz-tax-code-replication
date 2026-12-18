"""КПН: исчисление суммы налога, зачёт иностранного налога, срок уплаты и авансовые платежи (НК ст. 345-350)."""
from datetime import date, timedelta
from typing import Optional
from nk.core.tri import UNKNOWN, by_cases3
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

ADV_THRESHOLD_MRP = 600000      # ст. 348 п. 1 пп. 1): СГД за период, предшествующий предыдущему, не более 600 000 МРП предшествующего предыдущему года


def kpn_payable(taxable_by_activity: dict, rates: dict, cfc_tax: float = 0.0, foreign_credit: float = 0.0, withheld_at_source: float = 0.0,
                withheld_carried: float = 0.0) -> tuple[float, float]:
    """НК ст. 345 п. 1-2, 4: КПН к уплате = сумма (налогооблагаемый доход по виду деятельности x ставка) + налог с дохода КИК - зачёт иностранного налога (ст. 346) - удержанный у источника - перенесённый
    ранее удержанный у источника. Положительная разница удержанного и исчисленного (п. 4) переносится на следующие периоды. Возвращает (к уплате, перенос удержанного)."""
    computed = sum(taxable_by_activity[k] * rates[k] for k in taxable_by_activity) + cfc_tax
    after_credit = computed - foreign_credit
    total_withheld = withheld_at_source + withheld_carried
    if after_credit >= total_withheld:
        return after_credit - total_withheld, 0.0
    return 0.0, total_withheld - after_credit


def foreign_tax_credit(paid_abroad: float, due_abroad_by_treaty: float, kz_tax_on_foreign_income: float, has_document: bool = True,
                       exempt_income: bool = False, reduced_by_255: bool = False) -> float:
    """НК ст. 346 п. 3: зачёт по каждому иностранному государству отдельно: наименьшая из сумм: фактически уплаченный иностранный налог, налог, подлежащий уплате по законодательству
    иностранного государства (с учётом договора), налог, исчисленный в РК с этих доходов по ставке КПН или ИПН. Нужен документ (п. 1). Зачёт не предоставляется для доходов по п. 2: освобождённых (exempt_income) и уменьшаемых по ст. 255
    (reduced_by_255); по доходам, облагаемым в РК по договору, не зачитывается только излишне уплаченное: min(...) уже ограничено налогом по договору.
    Пример: доход 1 000 000, удержано за рубежом 150 000, по договору 100 000: зачёт 100 000."""
    if not has_document or exempt_income or reduced_by_255:
        return 0.0
    return max(min(paid_abroad, due_abroad_by_treaty, kz_tax_on_foreign_income), 0.0)


def foreign_tax_credit_3vl(paid_abroad: float, due_abroad_by_treaty: float, kz_tax_on_foreign_income: float, has_document=UNKNOWN,
                           exempt_income=UNKNOWN, reduced_by_255=UNKNOWN):
    """Вариант foreign_tax_credit с «неизвестно» (М-1, НК ст. 346 п. 1-3): справка иностранного налогового органа (п. 1), освобождение дохода и
    уменьшение по ст. 255 (п. 2) по умолчанию не считаются заданными. Факт: True, False, None или UNKNOWN. Исход известен, если все значения
    неизвестных фактов дают одну сумму (нет справки или установлено исключение п. 2: 0; наименьшая из трёх сумм п. 3 равна 0: 0), иначе UNKNOWN.
    Пример: уплачено 150 000, по договору 100 000, налог РК 200 000, справка есть, исключения не заданы: UNKNOWN (0 или 100 000)."""
    return by_cases3(foreign_tax_credit, {'has_document': (True, False), 'exempt_income': (True, False), 'reduced_by_255': (True, False)},
                     paid_abroad=paid_abroad, due_abroad_by_treaty=due_abroad_by_treaty, kz_tax_on_foreign_income=kz_tax_on_foreign_income,
                     has_document=has_document, exempt_income=exempt_income, reduced_by_255=reduced_by_255)


def foreign_credit_excluded(exempt_income: bool = False, reduced_by_255: bool = False, taxed_by_treaty_in_kz: bool = False) -> bool:
    """НК ст. 346 п. 2: зачёт не предоставляется по доходам, освобождённым от налогообложения, уменьшаемым по ст. 255 (целиком). По доходам, облагаемым в РК
    по международному договору, зачёт не предоставляется только в пределах излишне уплаченной суммы налога в иностранном государстве
    (`treaty_excess_not_credited`), а не целиком: taxed_by_treaty_in_kz здесь не снимает зачёт."""
    return exempt_income or reduced_by_255


def treaty_excess_not_credited(paid_abroad: float, due_abroad_by_treaty: float) -> float:
    """НК ст. 346 п. 2 абзац четвёртый: излишне уплаченная сумма иностранного налога (разница фактически уплаченного и подлежащего уплате по договору), не
    зачитываемая по доходам, облагаемым в РК по договору."""
    return max(paid_abroad - due_abroad_by_treaty, 0.0)


def source_withholding_carryover_ok(years_since_period_end: float, large: bool = False) -> bool:
    """НК ст. 345 п. 4: перенос налога, удержанного у источника, возможен в течение срока исковой давности. Срок по НК ст. 65 п. 2: пять лет для крупного
    предпринимательства, недропользователей, лиц главы 33 (large=True; категория «НДС на импорт методом зачёта» пп. 1) абз. 5 к КПН у источника не относится), иначе три года (пп. 2)); отсчёт после окончания налогового
    периода удержания (ст. 65 п. 3), поэтому years_since_period_end считается от конца налогового периода удержания, не от даты уплаты."""
    return years_since_period_end <= (5.0 if large else 3.0)


def cfc_credit_kpn(profit: float, share: float, effective_rate_pct: float, preferential_state: bool = False, passive_income_formula: bool = False,
                   has_documents: bool = True, *, profit_reference: str = '335', kz_withheld_rate_pct: float = 0.0,
                   documents: Optional[tuple] = None, other_state_rates_pct: tuple = (), additional_paths: tuple = (),
                   cfc_status: Optional[dict] = None) -> float:
    """НК ст. 346 п. 4: зачёт в счёт КПН иностранного налога с финансовой прибыли контролируемой иностранной компании: Нз = П x Д x Сэ / 100%
    (П: положительная финансовая прибыль, включённая в объект по ст. 228; Д: коэффициент участия или контроля по ст. 335, 0..1; Сэ: эффективная ставка в процентах).
    Не применяется для КИК в государствах с льготным налогообложением и при формуле с долей пассивных доходов; нужны документы. Условия «эффективная ставка менее 10%»
    (как в ИПН, ст. 413 п. 2) здесь нет: порог встроен в определение КИК (ст. 332 п. 1 пп. 3), п. 3 пп. 3)); исключение льготных
    государств есть только в КПН, см. находку Н-35.
    Пачка p20 (новые параметры только по имени, по умолчанию прежнее поведение; sources/nk/st_0346.txt:18-36):
    profit_reference: П «включенная в объект обложения резидента в соответствии со статьей 228»: '335' (по умолчанию, прежнее: прибыль КИК по ст. 335)
    или '228' (буквально: ст. 228 прибыль КИК не включает, П = 0, зачёт 0; находка Н-38).
    kz_withheld_rate_pct: Сэ «без учета подоходного налога, в том числе удержанного у источника выплаты в Республике Казахстан с доходов ... пункта 5
    статьи 335»: эта часть ставки (в процентных пунктах) вычитается из effective_rate_pct.
    documents: пять документов части восьмой п. 4 по отдельности (финансовая отчётность КИК, структура группы, уплата налога, удержание у источника,
    раскрытие включения дохода): нет любого: зачёта нет; has_documents остаётся общим флагом.
    other_state_rates_pct: Сэ в других государствах, где облагалась та же прибыль (ч. 3 п. 4, пп. 1), 2)): берётся максимальная ставка.
    additional_paths: другие пути владения или контроля ((Д, Сэ), ...): ч. 4 п. 4: зачёт отдельно по каждому прямому и косвенному владению, сумма.
    cfc_status: аргументы nk.kpn2.cfc_status.is_cfc (НК ст. 332 п. 1-2): лицо не КИК: прибыль не включается, зачёт 0.
    Пример: прямое 0,3 при Сэ 5 и косвенное 0,2 при Сэ 8, П 10 000 000: 150 000 + 160 000 = 310 000."""
    if profit_reference not in ('335', '228'):
        raise ValueError(f"profit_reference {profit_reference!r}: допустимы '335', '228'")
    if documents is not None and len(documents) != 5:
        raise ValueError('documents: нужны пять признаков (НК ст. 346 п. 4 часть восьмая)')
    if preferential_state or passive_income_formula or not has_documents or profit <= 0:
        return 0.0
    if documents is not None and not all(documents):
        return 0.0
    if profit_reference == '228':
        return 0.0
    if cfc_status is not None:
        from nk.kpn2.cfc_status import is_cfc
        if not is_cfc(**cfc_status):
            return 0.0
    rate = max((effective_rate_pct,) + tuple(other_state_rates_pct)) - kz_withheld_rate_pct
    total = profit * share * max(rate, 0.0) / 100.0
    for d, r in additional_paths:
        total += profit * d * max(r - kz_withheld_rate_pct, 0.0) / 100.0
    return total


def cfc_credit_kpn_3vl(profit: float, share: float, effective_rate_pct: float, preferential_state=UNKNOWN, passive_income_formula=UNKNOWN,
                       has_documents=UNKNOWN):
    """Вариант cfc_credit_kpn с «неизвестно» (М-1, НК ст. 346 п. 4): регистрация КИК в государстве с льготным налогообложением, формула с долей
    пассивных доходов и наличие документов части восьмой п. 4 по умолчанию не заданы. Неположительная прибыль даёт 0 при любых фактах; иначе
    исход известен, только если все значения неизвестных фактов дают одну сумму.
    Пример: прибыль 10 000 000, доля 0,5, ставка 20%: при всех фактах «нет» и документах «да» 1 000 000; документы не заданы: UNKNOWN."""
    return by_cases3(cfc_credit_kpn, {'preferential_state': (True, False), 'passive_income_formula': (True, False), 'has_documents': (True, False)},
                     profit=profit, share=share, effective_rate_pct=effective_rate_pct, preferential_state=preferential_state,
                     passive_income_formula=passive_income_formula, has_documents=has_documents)


# Виды возникновения лица для new_person_advance_payer: разделение и выделение (ст. 348 п. 1 пп. 2) ч. 2), иные формы реорганизации
# ('merge' и 'merger' слияние, 'accession' присоединение, 'transformation' преобразование) и создание без реорганизации ('new'): ч. 2 к ним не применяется.
NEW_PERSON_REORG_KINDS = ('split', 'spin_off', 'merge', 'merger', 'accession', 'transformation', 'new')


def new_person_advance_payer(reorg_kind: str, years_since_reorg: int, is_advance_payer: bool = True, text: str = 'rus',
                             digital_assets: bool = False, hub_participant: bool = False, exempt_category: bool = False,
                             year: int = 2026) -> bool:
    """НК ст. 348 п. 1 пп. 2) и ст. 350 п. 2 пп. 2): лицо, вновь возникшее при разделении или выделении (reorg_kind 'split' или 'spin_off'), являющееся плательщиком авансов,
    платит их в налоговом периоде реорганизации и в течение двух последующих (years_since_reorg 0, 1, 2); в эти периоды авансы после декларации исчисляются
    по предполагаемому КПН (`advance_after_declaration` с expected_kpn и new_person_reorg=True).
    is_advance_payer: реорганизованное лицо исчисляло авансовые платежи в периоде реорганизации (ст. 348 п. 1 пп. 2) ч. 2).
    К-1.7, развилка Р3.9-К348 (русский и государственный тексты ч. 2 пп. 2)): text='rus' (по умолчанию, прежнее поведение): условие «в случае, если
    реорганизованное ... юридическое лицо исчисляло авансовые платежи» стоит в конце фразы и относится ко всем трём периодам; text='kaz': в государственном
    тексте условие («егер ... аванстық төлемдерді есептесе») стоит после «сондай-ақ» и относится только к двум последующим периодам, в периоде
    реорганизации вновь возникшее лицо плательщик авансов без условия. Пример: выделение, реорганизованное лицо авансы не исчисляло, период
    реорганизации: рус False, каз True; два следующих периода: False в обоих текстах.
    Пачка p20: reorg_kind вне NEW_PERSON_REORG_KINDS: ValueError (раньше опечатка, например 'spinoff', молча давала False).
    НК ст. 348 п. 2 (sources/nk/st_0348.txt:14): лицо в сфере цифровых активов (digital_assets) плательщик авансов в периоде реорганизации и двух
    последующих при любом is_advance_payer (исключения пп. 1)-9) п. 1 на него не распространяются). Исключения п. 1, которые действуют и для вновь
    возникшего лица: пп. 6) участник «Астана Хаб» (hub_participant, до 01.01.2029, ст. 848 п. 2 пп. 3), год year), пп. 4), 5) НКО по ст. 329 п. 1
    и ст. 330, организация лиц с инвалидностью по ст. 331 (exempt_category, факт передаёт вызывающий): не плательщик.
    Пример: выделение, первый год, реорганизованное лицо авансы не исчисляло: False; то же в сфере цифровых активов: True."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if reorg_kind not in NEW_PERSON_REORG_KINDS:
        raise ValueError(f'reorg_kind {reorg_kind!r}: допустимы {NEW_PERSON_REORG_KINDS}')
    if reorg_kind not in ('split', 'spin_off') or not 0 <= years_since_reorg <= 2:
        return False
    if digital_assets:              # НК ст. 348 п. 2
        return True
    from nk.core.sunset import sunset_active
    if hub_participant and sunset_active('348/1/6', year):     # НК ст. 348 п. 1 пп. 6), ст. 848 п. 2 пп. 3)
        return False
    if exempt_category:             # НК ст. 348 п. 1 пп. 4), 5)
        return False
    if text == 'kaz' and years_since_reorg == 0:
        return True
    return bool(is_advance_payer)


def advance_payer(sgd_two_years_ago: float, mrp_two_years_ago: int, newly_created: bool = False, exempt_category: bool = False,
                  digital_assets: bool = False, hub_participant: bool = False, year: int = 2026, *, sgd_year: Optional[int] = None,
                  sgd_excluded_p3: float = 0.0, reorg_kind: Optional[str] = None, years_since_reorg: int = 0,
                  reorg_parent_advance_payer: bool = True, reorg_text: str = 'rus', quarter: Optional[int] = None,
                  prev_period_advance_payer: bool = True, nonprofit: Optional[dict] = None, disabled_org: Optional[dict] = None,
                  disabled_reading: str = 'all', kpn_payer: bool = True) -> bool:
    """НК ст. 348: плательщики авансовых платежей все плательщики КПН, кроме: СГД за период, предшествующий предыдущему, не более 600 000 МРП того года; вновь созданных (в год регистрации); НКО (ст. 329, 330); организаций лиц с
    инвалидностью (ст. 331); участников «Астана Хаб»; органов МФЦА; ряда недропользователей. Деятельность с цифровыми активами исключений п. 1 пп. 1)-9) не имеет (п. 2).
    Пп. 6) (участники «Астана Хаб», hub_participant) действует до 01.01.2029 (ст. 848 п. 2 пп. 3), ключ '348/1/6'): с 2029 года (year) исключения нет, действует порог СГД.
    Пример: участник «Астана Хаб» с СГД выше порога: в 2028 не плательщик авансов, в 2029 плательщик.
    Пачка p20 (новые параметры только по имени; по умолчанию прежнее поведение):
    kpn_payer=False: лицо не плательщик КПН (например, государственное учреждение, ст. 233 п. 2): авансов нет (ст. 348 п. 1, вводная часть).
    sgd_year: год, за который передан СГД; пп. 1) берёт СГД «за налоговый период, предшествующий предыдущему» (для year это year - 2), иной год: ValueError.
    sgd_excluded_p3: доходы п. 3 пп. 1)-3) (национальный фильм и морские перевозки при уменьшении по ст. 337 п. 2 пп. 15), 14); приоритетная
    деятельность с уменьшением КПН по разделу 17), не учитываемые в СГД для пп. 1); условия их применения проверяет вызывающий.
    reorg_kind, years_since_reorg, reorg_parent_advance_payer, reorg_text: вновь созданное лицо (newly_created) при разделении или выделении
    (пп. 2) ч. 2, «если иное не установлено настоящим подпунктом») решается через new_person_advance_payer.
    quarter, prev_period_advance_payer: ст. 349 п. 1: за I квартал (quarter=1) авансы платит только тот, кто был плательщиком авансов в
    предыдущем периоде; quarter вне 1-4: ValueError.
    nonprofit: словарь условий ст. 329 (public_interest, no_profit_purpose, no_distribution, form): исключение пп. 4) только у НКО, отвечающей
    ч. 1 п. 1 и не в форме АО, учреждения, потребительского кооператива (п. 3); проверка через nk.kpn.reduction_337.nonprofit_income_split.
    disabled_org: словарь условий ст. 331: аргументы nk.kpn.reduction_337.disabled_org_status (п. 1: 51 % численности и 51 % фонда оплаты за
    отчётный и предшествующий период, вновь созданная, долгосрочный контракт) и для п. 2, 3 income_share_participation, double_employment,
    income_used_for_activity, disabled_count (через disabled_org_kpn_reduction). disabled_reading (допущение: «соответствующие условиям статьи 331»
    в пп. 5) норма не раскрывает, развилка Р3.9-К348-1): 'all' (по умолчанию) условия п. 1 и п. 2 (I11b; было п. 1-3, требовалась численность от 3 по п. 3),
    'p1' только определение п. 1. disabled_count для пятого исключения не нужен.
    Пример: СГД 2 300 000 000 при пороге 2 215 200 000, из них 200 000 000 по п. 3: не плательщик."""
    if not kpn_payer:                # НК ст. 348 п. 1: плательщики авансов из числа плательщиков КПН
        return False
    if quarter is not None and quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter {quarter!r}: допустимы 1, 2, 3, 4')
    if disabled_reading not in ('all', 'p1'):
        raise ValueError(f"disabled_reading {disabled_reading!r}: допустимы 'all', 'p1'")
    if sgd_year is not None and sgd_year != year - 2:
        raise ValueError(f'НК ст. 348 п. 1 пп. 1): нужен СГД за {year - 2} год (период, предшествующий предыдущему), передан за {sgd_year}')
    if quarter == 1 and not prev_period_advance_payer:      # НК ст. 349 п. 1
        return False
    if digital_assets:
        return True
    from nk.core.sunset import sunset_active
    if hub_participant and sunset_active('348/1/6', year):
        return False
    if exempt_category:
        return False
    if nonprofit is not None:        # НК ст. 348 п. 1 пп. 4), ст. 329 п. 1, 3: условия выполнены, если исключение доходов ч. 2 п. 1 производится
        from nk.kpn.reduction_337 import nonprofit_income_split
        if nonprofit_income_split(1.0, 1.0, **nonprofit)[0] == 0.0:
            return False
    if disabled_org is not None:     # НК ст. 348 п. 1 пп. 5), ст. 331
        from nk.kpn.reduction_337 import disabled_org_status, disabled_org_kpn_reduction
        d = dict(disabled_org)
        p2 = {k: d.pop(k) for k in ('income_share_participation', 'double_employment', 'income_used_for_activity', 'disabled_count') if k in d}
        status = disabled_org_status(**d)
        if status and disabled_reading == 'all':
            # I11b (возврат аудитора, развилка Р3.9-К348-1): «условиям статьи 331» это условия п. 1 («следующим условиям», st_0331.txt:2) и п. 2
            # («при соблюдении следующих условий», строки 8-10); п. 3 задаёт размеры уменьшения (численность от 3), а не условия (было: требовалось
            # уменьшение по п. 3 больше 0, при 2 работниках с инвалидностью плательщик авансов)
            status = (p2.get('income_share_participation', 0.0) >= 0.90 and not p2.get('double_employment', False)
                      and p2.get('income_used_for_activity', True))
        if status:
            return False
    if newly_created:
        if reorg_kind is not None and new_person_advance_payer(reorg_kind, years_since_reorg, reorg_parent_advance_payer, reorg_text,
                                                               year=year):
            return True              # НК ст. 348 п. 1 пп. 2) ч. 2
        return False
    return sgd_two_years_ago - sgd_excluded_p3 > ADV_THRESHOLD_MRP * mrp_two_years_ago    # НК ст. 348 п. 1 пп. 1), п. 3


def advance_payer_3vl(sgd_two_years_ago, mrp_two_years_ago: int, newly_created=UNKNOWN, exempt_category=UNKNOWN, digital_assets=UNKNOWN,
                      hub_participant=UNKNOWN, year: int = 2026):
    """Вариант advance_payer с «неизвестно» (М-1, НК ст. 348 п. 1-2, ст. 848 п. 2 пп. 3)): исключения п. 1 пп. 2)-9) (newly_created,
    exempt_category, hub_participant), деятельность с цифровыми активами (п. 2) и СГД за период, предшествующий предыдущему (пп. 1),
    sgd_two_years_ago: сумма, None или UNKNOWN) по умолчанию не заданы. Исход известен, если все значения неизвестных фактов дают один исход:
    цифровые активы установлены: плательщик при любом остальном; установлено исключение пп. 2), 4)-9) (пп. 6) до 2029 года) и цифровые активы «нет»: не плательщик.
    Пример: СГД выше 600 000 МРП, исключения «нет», цифровые активы не заданы: True; СГД ниже порога, цифровые активы не заданы: UNKNOWN."""
    limit = ADV_THRESHOLD_MRP * mrp_two_years_ago
    sgd_cases = (0.0, limit + 1.0)            # не выше порога и выше порога: другие значения исход не меняют
    return by_cases3(advance_payer, {'sgd_two_years_ago': sgd_cases, 'newly_created': (True, False), 'exempt_category': (True, False),
                                     'digital_assets': (True, False), 'hub_participant': (True, False)},
                     sgd_two_years_ago=sgd_two_years_ago, mrp_two_years_ago=mrp_two_years_ago, newly_created=newly_created,
                     exempt_category=exempt_category, digital_assets=digital_assets, hub_participant=hub_participant, year=year)


def advance_first_quarter(prev_year_total_advances: float) -> float:
    """НК ст. 349 п. 2: за каждый месяц первого квартала одна двенадцатая от общей суммы авансовых платежей прошлого периода (с дополнительными расчётами)."""
    return prev_year_total_advances / 12.0


def advance_after_declaration(prev_year_kpn: float, expected_kpn: Optional[float] = None, corrected_expected: Optional[float] = None,
                              prev_year_cfc_kpn: float = 0.0, digital_assets: bool = False, zero_after_cfc_exclusion: bool = False,
                              new_person_reorg: bool = False, *, month: Optional[int] = None, correction_filed_on: Optional[date] = None,
                              year: int = 2026, correction_deadline_reading: str = '31dec', reorg_kind: Optional[str] = None,
                              years_since_reorg: int = 0, reorg_new_person_payer: bool = True, negative_prev_kpn: str = 'zero') -> float:
    """НК ст. 350 п. 2, 4: за каждый месяц II-IV кварталов одна двенадцатая КПН прошлого периода (п. 345 п. 1 и ст. 689); если КПН прошлого периода равен нулю, исходя из предполагаемого КПН текущего;
    можно откорректировать по предполагаемому (corrected_expected). Ст. 350 п. 4: авансы после корректировки не могут иметь отрицательное значение.
    В3-45 п. 2: НК ст. 350 п. 2 пп. 1) ч. 2: в КПН прошлого периода не включается КПН с суммарной прибыли КИК и ПУ КИК по ст. 335 (prev_year_cfc_kpn);
    НК ст. 350 п. 2 пп. 2) абз. 4: деятельность в сфере цифровых активов (digital_assets): всегда по предполагаемому КПН текущего периода.
    Развилка Р3.7-7 (КПН прошлого периода состоит только из КПН с прибыли КИК): А (zero_after_cfc_exclusion=False, буквально) пп. 2) смотрит на КПН «исчисленный по ст. 345 п. 1 и ст. 689»,
    он не равен нулю, аванс по пп. 1) равен нулю; Б (True): после исключения КИК остаток нулевой, применяется предполагаемый КПН.
    К-1.3: НК ст. 350 п. 2 пп. 2) абз. 3: вновь возникшее при разделении или выделении лицо, являющееся плательщиком авансовых платежей, в периоде реорганизации
    и двух последующих (new_person_reorg=True; признак даёт new_person_advance_payer) считает авансы по предполагаемому КПН. Пример: КПН прошлого периода
    1 200 000, предполагаемый 2 400 000: обычный плательщик 100 000 в месяц, такое лицо 200 000.
    К-1.3: в случаях пп. 2) (нулевой КПН прошлого периода, вновь возникшее лицо, цифровые активы) нужна предполагаемая сумма: без expected_kpn (и без
    корректировки по п. 4) функция не подставляет КПН прошлого периода, а отвечает ValueError (раньше: цифровые активы без expected_kpn давали одну
    двенадцатую КПН прошлого периода, нулевой КПН прошлого периода без expected_kpn давал 0).
    Пачка p20 (новые параметры только по имени):
    month (1-12, по умолчанию не задан): НК ст. 350 п. 1, 2: авансы после декларации только за месяцы II-IV кварталов; месяц I квартала: 0 (там ст. 349).
    correction_filed_on, year: НК ст. 350 п. 4 ч. 2: дополнительный расчёт с корректировкой «не позднее 31 декабря отчетного налогового периода»;
    поданный позже корректировки не даёт (corrected_expected не применяется). correction_deadline_reading, развилка Р3.9-53 (docs/razvilki.md):
    '31dec' (по умолчанию, Б2, ст. 350 п. 4) или 'last_workday' (Б1, ст. 116 п. 3 пп. 4): последний рабочий день периода, nk.core.calendar).
    reorg_kind, years_since_reorg, reorg_new_person_payer: если reorg_kind задан, признак new_person_reorg определяет new_person_advance_payer
    (пп. 2) абз. 3 только разделение и выделение, период реорганизации и два последующих, лицо плательщик авансов); иначе флаг new_person_reorg.
    negative_prev_kpn: КПН прошлого периода (за вычетом КПН КИК) отрицательный (удержанный у источника и зачёт больше налога, ст. 345 п. 1): 'zero'
    (по умолчанию: 0; авансовый платёж это сумма к уплате: ст. 350 п. 1 «уплачивают», п. 5 «подлежат уплате в бюджет», sources/nk/st_0350.txt строки 2, 12;
    отрицательную сумму аванса текст ст. 350 не предписывает, а п. 4 ч. 1, строка 10, прямо запрещает её после корректировки), 'literal' (переключатель:
    одна двенадцатая отрицательной суммы по букве пп. 1)), 'expected' (как нулевой КПН: пп. 2), по предполагаемому КПН).
    Пример: КПН прошлого периода -120 000: literal -10 000, zero 0, expected при предполагаемом 2 400 000: 200 000."""
    if month is not None and month not in range(1, 13):
        raise ValueError(f'month {month!r}: допустимы 1-12')
    if correction_deadline_reading not in ('31dec', 'last_workday'):
        raise ValueError(f"correction_deadline_reading {correction_deadline_reading!r}: допустимы '31dec', 'last_workday'")
    if negative_prev_kpn not in ('literal', 'zero', 'expected'):
        raise ValueError(f"negative_prev_kpn {negative_prev_kpn!r}: допустимы 'literal', 'zero', 'expected'")
    if month is not None and month <= 3:                 # НК ст. 350 п. 1, 2: только II, III, IV кварталы
        return 0.0
    if reorg_kind is not None:                           # НК ст. 350 п. 2 пп. 2) абз. 3
        new_person_reorg = new_person_advance_payer(reorg_kind, years_since_reorg, reorg_new_person_payer, year=year)
    if corrected_expected is not None and correction_filed_on is not None:      # НК ст. 350 п. 4 ч. 2
        deadline = date(year, 12, 31)
        if correction_deadline_reading == 'last_workday':
            from nk.core.calendar import is_workday
            while not is_workday(deadline):
                deadline -= timedelta(days=1)
        if correction_filed_on > deadline:
            corrected_expected = None
    if corrected_expected is not None:
        return max(corrected_expected, 0.0) / 12.0
    base = prev_year_kpn - prev_year_cfc_kpn
    zero = (prev_year_kpn == 0) or (zero_after_cfc_exclusion and base == 0)
    if base < 0 and negative_prev_kpn == 'expected':
        zero = True
    if digital_assets or new_person_reorg or zero:      # НК ст. 350 п. 2 пп. 2): исходя из предполагаемой суммы КПН за текущий период
        if expected_kpn is None:
            raise ValueError('НК ст. 350 п. 2 пп. 2): нужна предполагаемая сумма КПН за текущий налоговый период (expected_kpn)')
        return max(expected_kpn, 0.0) / 12.0
    if negative_prev_kpn == 'literal':                   # НК ст. 350 п. 2 пп. 1): одна двенадцатая исчисленного по ст. 345 п. 1
        return base / 12.0
    return max(base, 0.0) / 12.0


def advance_deadline(month_end: date, reading_64: str = 'B') -> date:
    """НК ст. 349 п. 3, 350 п. 5: авансовые платежи не позднее 25 числа каждого месяца.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(month_end.year, month_end.month, 25), reading_64)


def final_payment_deadline(declaration_deadline: date, reading_64: str = 'B') -> date:
    """НК ст. 347 п. 2: доплата по итогам периода не позднее десяти календарных дней после срока, установленного для представления декларации.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(declaration_deadline + timedelta(days=10), reading_64)


def final_payment(kpn_computed: float, advances_paid: float) -> float:
    """НК ст. 347 п. 2: авансовые платежи зачитываются в счёт КПН по декларации; остаток к уплате (отрицательный результат: превышение, возврат или зачёт по ст. 122-123)."""
    return kpn_computed - advances_paid


# --- М-1 часть 42 (обязательный список аудитора 5, № 55-58; Е4-16 пп. 1)-4)): варианты с «неизвестно» ---
def _unk_p(x) -> bool:
    return x is None or x is UNKNOWN


def foreign_credit_excluded_3vl(exempt_income=UNKNOWN, reduced_by_255=UNKNOWN, taxed_by_treaty_in_kz: bool = False):
    """Вариант foreign_credit_excluded с «неизвестно» (М-1, Е4-16 п. 4): НК ст. 346 п. 2: зачёт не предоставляется по доходам, «освобожденных от
    налогообложения» и «подлежащих уменьшению в соответствии со статьей 255». Оба факта (в основной функции по умолчанию «нет»: зачёт не исключён) не
    подставляются: True, False, None или UNKNOWN. Установлен хотя бы один: True при любом втором; оба «нет»: False; иначе UNKNOWN. taxed_by_treaty_in_kz,
    как в основной функции, зачёт целиком не снимает (абзац четвёртый п. 2: только «в пределах излишне уплаченной суммы», `treaty_excess_not_credited`)."""
    return by_cases3(foreign_credit_excluded, {'exempt_income': (True, False), 'reduced_by_255': (True, False)}, exempt_income=exempt_income,
                     reduced_by_255=reduced_by_255, taxed_by_treaty_in_kz=taxed_by_treaty_in_kz)


def source_withholding_carryover_ok_3vl(years_since_period_end, large=UNKNOWN):
    """Вариант source_withholding_carryover_ok с «неизвестно» (М-1, Е4-16 п. 2): НК ст. 345 п. 4 (перенос «в течение срока исковой давности»), ст. 65 п. 2:
    пять лет для категорий пп. 1) (крупное предпринимательство, контракт на недропользование, резиденты с обязательствами главы 33), три года в остальных
    случаях. Признак large (в основной функции по умолчанию «нет»: три года) не подставляется. Не более трёх лет: True при любом ответе; более пяти: False при
    любом ответе; от трёх до пяти лет без признака: UNKNOWN. Число лет не задано: UNKNOWN.
    Пример: 4 года после конца периода удержания: крупное предпринимательство True, иначе False, не задано UNKNOWN."""
    if _unk_p(years_since_period_end):
        return UNKNOWN
    return by_cases3(source_withholding_carryover_ok, {'large': (True, False)}, years_since_period_end=years_since_period_end, large=large)


def new_person_advance_payer_3vl(reorg_kind: str, years_since_reorg: int, is_advance_payer=UNKNOWN, text: str = 'rus'):
    """Вариант new_person_advance_payer с «неизвестно» (М-1, Е4-16 п. 1): НК ст. 348 п. 1 пп. 2) ч. 2: вновь возникшее при разделении или выделении лицо
    платит авансы в периоде реорганизации и двух последующих, «в случае, если реорганизованное путем разделения или выделения юридическое лицо исчисляло
    авансовые платежи ... в налоговом периоде, в котором осуществлена такая реорганизация». Этот факт (is_advance_payer; в основной функции по умолчанию «да»)
    не подставляется. Иной вид реорганизации или период за пределами трёх: False при любом ответе; иначе без факта UNKNOWN.
    text: переключатель развилки Р3.9-К348 (К-1.7), не факт: в государственном тексте ('kaz') условие относится только к двум последующим периодам,
    поэтому в периоде реорганизации ответ True и без факта.
    Пример: выделение, первый год после реорганизации: исчисляло True, не исчисляло False, не задано UNKNOWN."""
    return by_cases3(new_person_advance_payer, {'is_advance_payer': (True, False)}, reorg_kind=reorg_kind, years_since_reorg=years_since_reorg,
                     is_advance_payer=is_advance_payer, text=text)


def advance_after_declaration_3vl(prev_year_kpn, expected_kpn=UNKNOWN, corrected_expected=UNKNOWN, prev_year_cfc_kpn: float = 0.0,
                                  digital_assets=UNKNOWN, zero_after_cfc_exclusion: bool = False, new_person_reorg=UNKNOWN):
    """Вариант advance_after_declaration с «неизвестно» (М-1, Е4-16 п. 3; К-1.3): НК ст. 350 п. 2 пп. 1), 2), п. 4. Не подставляются:
    corrected_expected (п. 4: налогоплательщик «вправе откорректировать» сумму исходя из предполагаемого КПН): число (подан дополнительный расчёт с этой
    суммой), None или False (установлено, что корректировки нет; None читается как в основной функции: «основания нет»), UNKNOWN (по умолчанию: не
    установлено, сумма может быть любой);
    digital_assets (пп. 2) абзац четвёртый: деятельность в сфере цифровых активов; в основной функции по умолчанию «нет»): True, False, None или UNKNOWN;
    new_person_reorg (пп. 2) абзац третий: вновь возникшее при разделении или выделении лицо, плательщик авансов, в периоде реорганизации и двух
    последующих; в основной функции по умолчанию «нет»): True, False, None или UNKNOWN;
    expected_kpn (предполагаемая сумма КПН текущего периода): число, None или UNKNOWN. Основная функция в случаях пп. 2) без предполагаемой суммы (None)
    отвечает ValueError: значения «предполагаемой суммы нет» у нормы нет, поэтому здесь None и UNKNOWN в этих случаях дают UNKNOWN; вне случаев пп. 2)
    предполагаемая сумма результата не меняет.
    zero_after_cfc_exclusion: переключатель развилки Р3.7-7, не факт. Исход известен, если он один при всех значениях незаданных фактов.
    Пример: КПН прошлого периода 1 200 000, корректировки нет: цифровые активы «нет» и лицо не вновь возникшее: 100 000; цифровые активы «да» или вновь
    возникшее лицо и предполагаемый КПН 2 400 000: 200 000; один из двух признаков не задан: UNKNOWN; КПН прошлого периода 0 и предполагаемая сумма не
    задана: UNKNOWN."""
    if corrected_expected is UNKNOWN:
        return UNKNOWN                      # корректировка возможна на любую сумму
    if corrected_expected is not None and corrected_expected is not False:
        return advance_after_declaration(prev_year_kpn if not _unk_p(prev_year_kpn) else 0.0, corrected_expected=corrected_expected)
    if _unk_p(prev_year_kpn) or _unk_p(prev_year_cfc_kpn):
        return UNKNOWN
    base = prev_year_kpn - prev_year_cfc_kpn
    zero = (prev_year_kpn == 0) or (zero_after_cfc_exclusion and base == 0)
    outs = set()
    for d in ((True, False) if _unk_p(digital_assets) else (digital_assets,)):
        for r in ((True, False) if _unk_p(new_person_reorg) else (new_person_reorg,)):
            if (d or r or zero) and _unk_p(expected_kpn):
                return UNKNOWN              # пп. 2): нужна предполагаемая сумма, она не задана
            outs.add(advance_after_declaration(prev_year_kpn, None if _unk_p(expected_kpn) else expected_kpn, None, prev_year_cfc_kpn, d,
                                               zero_after_cfc_exclusion, r))
    return outs.pop() if len(outs) == 1 else UNKNOWN
