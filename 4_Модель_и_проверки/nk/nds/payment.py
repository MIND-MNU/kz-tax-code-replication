"""НДС: исчисление, ставки, период, декларация, сроки, импорт методом зачёта, расчёты с бюджетом (НК ст. 502-510)."""
from datetime import date, timedelta

RATE_STD = 0.16
RATE_REDUCED = {2026: 0.05, 2027: 0.10}      # ст. 503 п. 2
RATE_PRESS = 0.10                            # ст. 503 п. 3


# --- ст. 503: ставки ---
def rate(kind: str = 'std', year: int = 2026, exempt: bool = False, in_government_list: bool = True, medical_license: bool = True,
         domestic: bool = True, zero_confirmed: bool = True) -> float | None:
    """НК ст. 503: 'std' 16% (п. 1); 'reduced' 5% с 2026, 10% с 2027 (лекарства, медизделия, медуслуги, п. 2); 'press' 10% (отечественные периодические
    издания, п. 3); 'zero' 0 (глава 47, п. 4).
    Год до 2026: ValueError (кодекс вводится с 01.01.2026, ст. 848 п. 1; ст. 503 п. 2: «с 1 января 2026 года – 5 процентов»). Иной kind: ValueError.
    Условия, которые различает норма (по умолчанию выполнены, прежнее поведение):
    exempt=True: оборот освобождён (ст. 503 п. 2 пп. 1) ч. 1 и пп. 2) ч. 2, sources/nk/st_0503.txt, строки 5, 9: товары и медуслуги ст. 474 пп. 28),
    ст. 479 п. 1 пп. 17)): ставки нет, None;
    in_government_list=False: лекарство, медизделие не из перечня Правительства (п. 2 пп. 1) ч. 2, строка 7; акта в sources нет): ставка п. 1;
    medical_license=False: медуслуга субъекта без лицензии на медицинскую деятельность (п. 2 пп. 2), строка 8): ставка п. 1;
    domestic=False: периодическое издание не отечественное (п. 3, строка 10): ставка п. 1;
    zero_confirmed=False: оборот главы 47 не подтверждён (п. 4 ч. 2, строка 12): «по ставке, указанной в пункте 1», 16%."""
    if year < 2026:
        raise ValueError(f'year={year}: ставки ст. 503 действуют с 01.01.2026 (ст. 848 п. 1)')
    if kind not in ('std', 'reduced', 'press', 'zero'):
        raise ValueError(f"kind={kind!r}: допустимы ('std', 'reduced', 'press', 'zero')")
    if exempt:
        return None
    if kind == 'std':
        return RATE_STD
    if kind == 'reduced':
        if not (in_government_list and medical_license):
            return RATE_STD
        return RATE_REDUCED[min(year, 2027)]   # 10% с 2027 бессрочно (ст. 503 п. 2)
    if kind == 'press':
        return RATE_PRESS if domestic else RATE_STD
    return zero_rate_effective(zero_confirmed)


def zero_rate_effective(confirmed: bool) -> float:
    """НК ст. 503 п. 4 ч. 2: при неподтверждении нулевой ставки оборот облагается по ставке п. 1 (16%)."""
    return 0.0 if confirmed else RATE_STD


def deregistration_rate(asset_kind: str, rate_at_deregistration: float, rate_at_purchase: float) -> float:
    """НК ст. 503 п. 5: при снятии с учёта по НДС: запасы по ставке на дату снятия; основные средства, нематериальные и биологические активы,
    инвестиции в недвижимость по ставке на дату приобретения."""
    if asset_kind == 'inventory':
        return rate_at_deregistration
    if asset_kind in ('fixed_asset', 'intangible', 'biological', 'investment_property'):
        return rate_at_purchase
    raise ValueError(asset_kind)


# --- ст. 502: исчисление ---
def vat_accrued(turnover_taxable: float = 0.0, turnover_reduced: float = 0.0, turnover_press: float = 0.0, adjustments_464_465: float = 0.0,
                year: int = 2026, adjustments_reduced: float = 0.0, adjustments_press: float = 0.0, turnover_zero: float = 0.0,
                zero_confirmed: bool = True, turnover_nonresident: float = 0.0, adjustments_reduced_rate_year: int | None = None,
                adjustment_decrease_limit: float | None = None, error_correction: bool = False, adjustment_documents: bool = True,
                reimport_return: bool = False, adjustment_decrease_limit_reduced: float | None = None,
                adjustment_decrease_limit_press: float | None = None, flagged_rates: tuple = ('std', 'reduced', 'press')) -> float:
    """НК ст. 502 п. 2: начислено = ставка x (облагаемый оборот +/- обороты ст. 464, 465); нулевая ставка даёт 0 (ставка п. 4 ст. 503).
    Корректировки по ст. 464, 465 относятся к обороту своей ставки (ст. 502 п. 2): adjustments_464_465 к общей (16%), adjustments_reduced к 5/10%,
    adjustments_press к 10%. Пример: возврат лекарств на 1 000 000 тг в 2026: начисление минус 50 000 (adjustments_reduced=-1 000 000), не минус 160 000.
    Год до 2026: ValueError (rate).
    turnover_zero: обороты главы 47 (второе произведение ст. 502 п. 2, ставка 0). zero_confirmed=False: оборот не подтверждён, ст. 503 п. 4 ч. 2
    (sources/nk/st_0503.txt, строка 12): «по ставке, указанной в пункте 1», 16% независимо от ставки товара (неподтверждённый экспорт лекарства
    1 000 000: 160 000, не 50 000).
    turnover_nonresident: оборот по приобретению работ, услуг у нерезидента, НДС за нерезидента по ст. 502 п. 4 (vat_for_nonresident, 16%); по умолчанию 0.
    adjustments_reduced_rate_year: год ставки для adjustments_reduced (None: year). Ст. 465 п. 2, 3 (sources/nk/st_0465.txt, строки 9-10): уменьшение и
    последующее увеличение по сомнительному требованию «с применением ставки ..., действовавшей на дату совершения оборота по реализации»: вызывающий
    передаёт год исходного оборота; для ст. 464 п. 7 (увеличение) ставка на дату случая, то есть year.
    adjustment_decrease_limit: ранее отражённый оборот общей ставки; уменьшение adjustments_464_465 не больше него (ст. 464 п. 6, sources/nk/st_0464.txt,
    строка 13; ст. 465 п. 2). None: предела нет (прежнее поведение). Ст. 464 п. 6 «Корректировка размера облагаемого (необлагаемого) оборота в сторону
    уменьшения не должна превышать размер ранее отраженного ... оборота» ставку не выделяет (I11a, было: предел только у общей ставки):
    adjustment_decrease_limit_reduced и adjustment_decrease_limit_press: ранее отражённый оборот по ставке 5/10 % и 10 %, предел для adjustments_reduced и
    adjustments_press (None: предела нет).
    error_correction=True (ст. 464 п. 3, строка 10: исправление ошибок не корректировка), adjustment_documents=False (п. 4, строка 11: корректировка при
    наличии документов), reimport_return=True (п. 2 пп. 1), строка 4: возврат экспортированного товара по реимпорту): корректировка, к которой относится
    условие, не учитывается в текущем периоде. flagged_rates (I11a): к корректировкам каких ставок относятся эти условия: 'std' (adjustments_464_465),
    'reduced', 'press'; по умолчанию все три (прежнее поведение: вызов описывает одну корректировку); при смешанных корректировках вызывающий называет
    только ту, к которой условие относится, остальные учитываются. Значение вне перечня: ValueError."""
    if not set(flagged_rates) <= {'std', 'reduced', 'press'}:
        raise ValueError(f"flagged_rates: из 'std', 'reduced', 'press', получено {flagged_rates!r}")
    if error_correction or not adjustment_documents or reimport_return:
        if 'std' in flagged_rates:
            adjustments_464_465 = 0.0
        if 'reduced' in flagged_rates:
            adjustments_reduced = 0.0
        if 'press' in flagged_rates:
            adjustments_press = 0.0
    if adjustment_decrease_limit is not None and adjustments_464_465 < -adjustment_decrease_limit:
        adjustments_464_465 = -adjustment_decrease_limit
    if adjustment_decrease_limit_reduced is not None and adjustments_reduced < -adjustment_decrease_limit_reduced:
        adjustments_reduced = -adjustment_decrease_limit_reduced          # ст. 464 п. 6, ст. 465 п. 2
    if adjustment_decrease_limit_press is not None and adjustments_press < -adjustment_decrease_limit_press:
        adjustments_press = -adjustment_decrease_limit_press
    r_red = rate('reduced', year)
    r_red_adj = r_red if adjustments_reduced_rate_year is None else rate('reduced', adjustments_reduced_rate_year)
    zero_part = 0.0 if zero_confirmed else RATE_STD * turnover_zero        # ст. 503 п. 4 ч. 2
    return (RATE_STD * (turnover_taxable + adjustments_464_465) + r_red * turnover_reduced + r_red_adj * adjustments_reduced
            + RATE_PRESS * (turnover_press + adjustments_press) + zero_part + vat_for_nonresident(turnover_nonresident))


def vat_to_pay(accrued: float, credit_allowed: float, additional_credit: float = 0.0) -> float:
    """НК ст. 502 п. 1, 3: начислено минус разрешённый зачёт (ст. 488, 489) минус дополнительный зачёт (ст. 490). Положительное: к уплате;
    отрицательное: превышение зачёта над начисленным."""
    return accrued - credit_allowed - additional_credit


def vat_for_nonresident(turnover_purchase_from_nonresident: float) -> float:
    """НК ст. 502 п. 4: НДС за нерезидента = 16% x оборот по приобретению работ, услуг у нерезидента."""
    return RATE_STD * turnover_purchase_from_nonresident


# --- ст. 504-506 ---
def tax_period(d: date) -> tuple[int, int]:
    """НК ст. 504: налоговый период квартал: (год, номер квартала). При ликвидационной декларации период тот же квартал, но заканчивается датой её
    представления (ст. 74 п. 2): конец неполного периода даёт period_end(period, liquidation_declaration_date=...)."""
    return d.year, (d.month - 1) // 3 + 1


def period_end(period: tuple[int, int], liquidation_declaration_date: date | None = None) -> date:
    """НК ст. 504: последний день календарного квартала; квартал вне 1-4: ValueError.
    liquidation_declaration_date: ст. 74 п. 2 (sources/nk/st_0074.txt, строка 11): ликвидационная отчётность «за период с начала налогового периода ...
    до даты представления в налоговый орган такой отчетности»: период заканчивается этой датой (дата вне квартала: ValueError)."""
    y, q = period
    if q not in (1, 2, 3, 4):
        raise ValueError(f'квартал {q}: допустимы 1-4 (ст. 504)')
    m = q * 3
    e = (date(y, m + 1, 1) if m < 12 else date(y + 1, 1, 1)) - timedelta(days=1)
    if liquidation_declaration_date is not None:
        if tax_period(liquidation_declaration_date) != (y, q):
            raise ValueError(f'дата ликвидационной декларации {liquidation_declaration_date} вне периода {period}')
        return liquidation_declaration_date
    return e


def _month_after(d: date, n: int) -> tuple[int, int]:
    m = d.month - 1 + n
    return d.year + m // 12, m % 12 + 1


def declaration_window(period: tuple[int, int], registered: bool = True, art_447_sub: int = 1, liquidation: bool = False) -> tuple[date, date] | None:
    """НК ст. 505 п. 1: декларация не ранее 15 числа месяца, следующего за периодом, и не позднее 15 числа второго месяца.
    Последний день срока, пришедшийся на нерабочий день, переносится на ближайший рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt, строка 7;
    nk/core/calendar.py::next_workday): II квартал 2026: 15.08.2026 суббота -> 17.08.2026. Квартал вне 1-4: ValueError (period_end).
    п. 1 ч. 2: обязанность не распространяется на лиц пп. 2) п. 1 ст. 447 без постановки на учёт: при not declaration_required(registered, art_447_sub)
    None (по умолчанию плательщик на учёте, пп. 1)). п. 2: ликвидационная декларация (снятие с учёта по ст. 103, в том числе переход на спецрежим,
    ликвидация по главе 7): окна п. 1 нет («если иное не установлено настоящей статьей»), liquidation=True: None."""
    e = period_end(period)
    if liquidation or not declaration_required(registered, art_447_sub):
        return None
    from nk.core.calendar import next_workday
    y1, m1 = _month_after(e, 1)
    y2, m2 = _month_after(e, 2)
    return date(y1, m1, 15), next_workday(date(y2, m2, 15))


def payment_due(period: tuple[int, int], kind: str = 'period', liquidation_declaration_date: date | None = None,
                deregistered_under_103: bool = True) -> date | None:
    """НК ст. 506: 'period' не позднее 25 числа второго месяца после налогового периода (в том числе НДС за нерезидента, пп. 1));
    'import' в сроки таможенного законодательства (пп. 2), None); 'liquidation' не позднее десяти календарных дней со дня ликвидационной
    декларации при снятии с учёта по ст. 103 (пп. 3)).
    Последний день срока на нерабочем дне переносится на ближайший рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt, строка 7): 25.11.2028 суббота -> 27.11.2028.
    deregistered_under_103 (по умолчанию True): пп. 3) только «в случае снятия ... в соответствии со статьей 103» (sources/nk/st_0506.txt, строка 5);
    ст. 103 п. 3: на условную постановку не распространяется. False: срок по пп. 1) за период. Квартал вне 1-4: ValueError."""
    from nk.core.calendar import next_workday
    e = period_end(period)
    if kind == 'liquidation' and not deregistered_under_103:
        kind = 'period'
    if kind == 'period':
        y, m = _month_after(e, 2)
        return next_workday(date(y, m, 25))
    if kind == 'import':
        return None
    if kind == 'liquidation':
        return next_workday(liquidation_declaration_date + timedelta(days=10))
    raise ValueError(kind)


def prior_period_payment_due(period: tuple[int, int], liquidation_declaration_date: date, reading_2421: str = 'B') -> date:
    """НК ст. 506 ч. 2: НДС за период, предшествующий периоду ликвидационной декларации, срок уплаты которого позже 10 календарных дней со дня
    ликвидационной декларации, уплачивается не позднее этих 10 дней; иначе в обычный срок.
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): последний день срока «ликвидационная декларация + 10 дней» нерабочий: срок в ближайший
    следующий рабочий день, как у payment_due. Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос, 'A' без переноса (прежнее поведение);
    иное: ValueError. Пример: III квартал 2026, декларация 01.10.2026: 11.10.2026 воскресенье, срок 12.10.2026."""
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421 {reading_2421!r}: допустимы ('A', 'B') (Р2-4-21)")
    d = liquidation_declaration_date + timedelta(days=10)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
        d = next_workday(d)
    return min(payment_due(period), d)


def declaration_required(registered: bool, art_447_sub: int = 1) -> bool:
    """НК ст. 505 п. 1 ч. 2: обязанность не распространяется на лиц пп. 2) п. 1 ст. 447, не поставленных на учёт по НДС."""
    return registered and art_447_sub == 1


# --- ст. 508, 509: импорт методом зачёта ---
OFFSET_GOODS = {'equipment', 'agri_machinery', 'road_freight_stock', 'aircraft', 'sea_vessels', 'rail_stock', 'spare_parts_2_6', 'breeding_animals',
                'cattle'}      # п. 1 пп. 1)-9)
USE_PERIOD_YEARS = 5
USE_PERIOD_POULTRY_MONTHS = 18


def leasing_import_offset_base(lease_payment_with_vat_vat: float, lease_payment_total: float, remuneration: float) -> float:
    """НК ст. 509 п. 7: по товарам, ввезённым из ЕАЭС по лизингу, метод зачёта применяется «в части суммы НДС, приходящейся на сумму лизингового
    платежа ... без учета вознаграждения»: НДС x (платёж - вознаграждение) / платёж. Пример: НДС 160 000, платёж 1 000 000, вознаграждение 100 000: 144 000."""
    return lease_payment_with_vat_vat * (lease_payment_total - remuneration) / lease_payment_total


def offset_method_applies(good: str, importer_is_payer: bool, intended_for_resale_or_intl_leasing: bool = False,
                          for_finance_lease: bool = False, spare_part_for_listed_agri_machinery: bool = False,
                          in_government_list: bool = True, international_lease: bool = False, release_for_domestic_consumption: bool = True,
                          docs_530_submitted: bool = True, tnved_docs_submitted: bool = True, excise_paid: bool = True) -> bool:
    """НК ст. 508 п. 1-2, ст. 509 п. 1-2: НДС методом зачёта для плательщика НДС (ст. 447 п. 1 пп. 1)) по товарам перечня, не предназначенным для
    дальнейшей реализации или международного лизинга (п. 2 пп. 1)), либо ввозимым для финансового лизинга (пп. 2)), либо запасным частям по пп. 7)
    для производства сельхозтехники из перечня (пп. 3)).
    пп. 2) п. 2: «за исключением передачи в международный финансовый лизинг»: при international_lease=True пп. 2) не применяется (остаётся пп. 1)).
    Пример: самолёт ввезён для международного финансового лизинга, база 500 000 000: НДС 16% = 80 000 000 к уплате при ввозе (метод зачёта не применяется).
    international_lease=True исключает и пп. 1): товар «для ... передачи в международный финансовый лизинг» (ст. 508 п. 2 пп. 1), sources/nk/st_0508.txt,
    строка 16) не подходит и тогда, когда флаг intended_for_resale_or_intl_leasing не выставлен.
    in_government_list: товар в перечне Правительства (ст. 508 п. 1 ч. 2, ст. 509 п. 1 ч. 2; акта в sources нет).
    Только для ст. 508 (ввоз не из ЕАЭС): release_for_domestic_consumption (ст. 508 п. 1, строка 2: «помещаемым под таможенную процедуру выпуска для
    внутреннего потребления»). Только для ст. 509 (ввоз из ЕАЭС; для ст. 508 вызывающий оставляет True): docs_530_submitted (ст. 509 п. 3 пп. 1),
    sources/nk/st_0509.txt, строка 20: документы ст. 530 п. 2 одновременно с заявлением о ввозе), tnved_docs_submitted (п. 3 пп. 2), строка 21),
    excise_paid (п. 4, строка 22: без фактической уплаты НДС «при условии уплаты ... акцизов по подакцизным товарам»; для неподакцизного товара True;
    через eaeu_offset_without_actual_payment). Все по умолчанию True (прежнее поведение); False: метод зачёта не применяется."""
    if good not in OFFSET_GOODS:
        raise ValueError(good)
    if not (importer_is_payer and in_government_list):
        return False
    if not (release_for_domestic_consumption and docs_530_submitted and tnved_docs_submitted and eaeu_offset_without_actual_payment(excise_paid)):
        return False
    if good == 'spare_parts_2_6' and spare_part_for_listed_agri_machinery:
        return True
    if international_lease:          # ст. 508 п. 2 пп. 1), пп. 2): международный финансовый лизинг исключён в обоих подпунктах
        return False
    return for_finance_lease or not intended_for_resale_or_intl_leasing


def use_period_months(poultry: bool = False) -> int:
    """НК ст. 508 п. 3, ст. 509 п. 5: обязательный период использования: пять лет, сельхозптица 18 месяцев."""
    return USE_PERIOD_POULTRY_MONTHS if poultry else USE_PERIOD_YEARS * 12


def offset_violation(months_used: int, disposed: bool, poultry: bool = False, forced_slaughter_or_natural_loss: bool = False,
                     reexport: bool = False, deregistered: bool = False, accident_written_off: bool = False) -> bool:
    """НК ст. 508 п. 3, ст. 509 п. 5: использование или выбытие в течение периода с нарушением условий: НДС на импорт подлежит уплате с пенями;
    не нарушение: вынужденный забой и естественная убыль, реэкспорт (только ст. 508), снятие с учёта по НДС после выпуска, списание при аварии
    при документе о невозможности восстановления. Общая для ст. 508 и 509: исключение «реэкспорт» есть только в ст. 508 п. 3 пп. 2) (для ст. 509 вызывающий передаёт reexport=False)."""
    if not disposed or months_used >= use_period_months(poultry):
        return False
    return not (forced_slaughter_or_natural_loss or reexport or deregistered or accident_written_off)


def import_vat_on_sale_after_period(months_since_release: int, poultry: bool = False) -> bool:
    """НК ст. 508 п. 4: реализация после обязательного периода использования НДС на импортируемые товары не облагается (False: облагается)."""
    return months_since_release < use_period_months(poultry)


def offset_vat_reflection(vat_paid_by_offset: float) -> tuple[float, float]:
    """НК ст. 508 п. 3 ч. 1, ст. 509 п. 5 ч. 1: сумма методом зачёта отражается в декларации одновременно в начислении и в зачёте: нетто ноль.
    Возвращает (начислено, зачёт)."""
    return vat_paid_by_offset, vat_paid_by_offset


def finance_lease_of_offset_goods_exempt() -> bool:
    """НК ст. 508 п. 5, ст. 509 п. 6: передача в финансовый лизинг товаров, по которым НДС уплачен методом зачёта, освобождена от НДС."""
    return True


def eaeu_offset_without_actual_payment(excise_paid: bool = True) -> bool:
    """НК ст. 509 п. 4: ввоз с территории ЕАЭС без фактической уплаты НДС при уплате акцизов по подакцизным товарам."""
    return excise_paid


# --- ст. 510: расчёты с бюджетом ---
def excess_offsettable_against(payment_kind: str) -> bool:
    """НК ст. 510 п. 1: превышение зачитывается в счёт предстоящих платежей НДС, но не в уплату НДС по импорту и при приобретении работ, услуг
    у нерезидента."""
    return payment_kind == 'domestic_vat'


def excess_written_off_on_deregistration(art_496_p2_conditions_met: bool, art_439_p1_p3_done: bool = True, reading: str = 'A') -> bool:
    """НК ст. 510 п. 3: у снятого с учёта плательщика списывается превышение налога, сложившееся на дату снятия «в случае невыполнения условий
    пункта 2 статьи 496» и «после выполнения требований подпункта 3) пункта 1 статьи 439». Обе отсылки неточны (ст. 496 п. 2 о реквизитах
    счёта-фактуры при совместной деятельности; в ст. 439 п. 1 подпунктов нет), условия списания не определимы: развилка Р-13.
    reading 'A' (по умолчанию, прежнее поведение): списывается, если не выполнены условия п. 2 ст. 496 либо выполнены требования ст. 439.
    reading 'B': списывается только при невыполнении условий ст. 496 п. 2 (вторая отсылка пустая и во внимание не берётся)."""
    if reading == 'B':
        return not art_496_p2_conditions_met
    if reading != 'A':
        raise ValueError(reading)
    return (not art_496_p2_conditions_met) or art_439_p1_p3_done


def offset_method_applies_3vl(good, importer_is_payer=None, intended_for_resale_or_intl_leasing=None, for_finance_lease=None,
                              spare_part_for_listed_agri_machinery=None, in_government_list=None, international_lease=None):
    """НК ст. 508 п. 1-2, ст. 509 п. 1-2 (М-1, Е4-16 п. 7, исполнитель 5): True, False или UNKNOWN. В offset_method_applies по умолчанию товар в перечне Правительства
    (in_government_list=True), не для перепродажи, не для лизинга; здесь незаданный факт (None или UNKNOWN) не подставляется, исход известен, только если
    все его значения дают один ответ (nk/core/tri.py::by_cases3). Вид товара good обязателен (неизвестный вид: ValueError, как в offset_method_applies)."""
    from nk.core.tri import by_cases3
    if good not in OFFSET_GOODS:
        raise ValueError(good)
    tb = (True, False)
    cases = {n: tb for n in ('importer_is_payer', 'intended_for_resale_or_intl_leasing', 'for_finance_lease', 'spare_part_for_listed_agri_machinery',
                             'in_government_list', 'international_lease')}
    return by_cases3(offset_method_applies, cases, good=good, importer_is_payer=importer_is_payer,
                     intended_for_resale_or_intl_leasing=intended_for_resale_or_intl_leasing, for_finance_lease=for_finance_lease,
                     spare_part_for_listed_agri_machinery=spare_part_for_listed_agri_machinery, in_government_list=in_government_list,
                     international_lease=international_lease)


# --- М-1, часть 50 (исполнитель 16): обязательный список аудитора 5, строки 82-85 ---
_TB_M1 = (True, False)


def offset_violation_3vl(months_used, disposed=None, poultry=None, forced_slaughter_or_natural_loss=None, reexport=None, deregistered=None,
                         accident_written_off=None):
    """НК ст. 508 п. 3, ст. 509 п. 5 (М-1): нарушение условий метода зачёта: True, False или UNKNOWN. В offset_violation по умолчанию товар не сельхозптица
    (период пять лет, а не 18 месяцев) и ни одного исключения (вынужденный забой или естественная убыль, реэкспорт, снятие с учёта по НДС, списание при аварии) нет;
    здесь незаданный факт (None или UNKNOWN) не подставляется. Исход известен, если все значения незаданных фактов дают один ответ (nk/core/tri.py::by_cases3):
    выбытия нет или прошло 60 месяцев: «нет» при любом остальном; установлено хотя бы одно исключение: «нет»; 18 месяцев и больше, но меньше 60, а птица ли это,
    не задано: UNKNOWN. Для ст. 509 вызывающий передаёт reexport=False (исключения «реэкспорт» в ст. 509 п. 5 нет)."""
    from nk.core.tri import by_cases3
    cases = {n: _TB_M1 for n in ('disposed', 'poultry', 'forced_slaughter_or_natural_loss', 'reexport', 'deregistered', 'accident_written_off')}
    return by_cases3(offset_violation, cases, months_used=months_used, disposed=disposed, poultry=poultry,
                     forced_slaughter_or_natural_loss=forced_slaughter_or_natural_loss, reexport=reexport, deregistered=deregistered,
                     accident_written_off=accident_written_off)


def import_vat_on_sale_after_period_3vl(months_since_release, poultry=None):
    """НК ст. 508 п. 4 (М-1): реализация до истечения обязательного периода использования (True: облагается НДС на импорт), False или UNKNOWN.
    Признак «сельскохозяйственная птица» (18 месяцев вместо пяти лет, п. 3) не подставляется: меньше 18 месяцев: True, 60 и больше: False при любом признаке,
    между ними без признака: UNKNOWN."""
    from nk.core.tri import by_cases3
    return by_cases3(import_vat_on_sale_after_period, {'poultry': _TB_M1}, months_since_release=months_since_release, poultry=poultry)


def eaeu_offset_without_actual_payment_3vl(excise_paid=None):
    """НК ст. 509 п. 4 (М-1): ввоз товаров п. 1 из ЕАЭС без фактической уплаты НДС «при условии уплаты в установленном порядке акцизов по подакцизным товарам».
    В eaeu_offset_without_actual_payment условие по умолчанию выполнено; здесь не заданное условие (None или UNKNOWN) даёт UNKNOWN."""
    from nk.core.tri import by_cases3
    return by_cases3(eaeu_offset_without_actual_payment, {'excise_paid': _TB_M1}, excise_paid=excise_paid)


def excess_written_off_on_deregistration_3vl(art_496_p2_conditions_met=None, art_439_p1_p3_done=None, reading='A'):
    """НК ст. 510 п. 3 (М-1): списание превышения у снятого с учёта плательщика: True, False или UNKNOWN. В excess_written_off_on_deregistration требования
    ст. 439 по умолчанию выполнены; здесь оба факта могут быть не заданы (None или UNKNOWN). reading это переключатель развилки Р-13, не факт.
    Вариант 'A': условия ст. 496 п. 2 не выполнены или требования ст. 439 выполнены: «да» при любом втором факте. Вариант 'B': факт о ст. 439 на ответ не влияет."""
    from nk.core.tri import by_cases3
    return by_cases3(excess_written_off_on_deregistration, {'art_496_p2_conditions_met': _TB_M1, 'art_439_p1_p3_done': _TB_M1},
                     art_496_p2_conditions_met=art_496_p2_conditions_met, art_439_p1_p3_done=art_439_p1_p3_done, reading=reading)
