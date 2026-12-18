"""КПН: вычеты по вознаграждению (тонкая капитализация, НК ст. 263), услугам взаимосвязанных нерезидентов (ст. 264), выплаченным обязательствам (ст. 265),
списанным (ст. 266) и сомнительным (ст. 267) требованиям."""
from datetime import date, timedelta
from typing import Optional

LIMIT_FINANCIAL = 7          # НК ст. 263 п. 5 пп. 3): предельный коэффициент для финансовых организаций (кроме микрофинансовых)
LIMIT_OTHER = 4              # для иных ЮЛ, включая микрофинансовые организации
RELATED_NONRESIDENT_SHARE = 0.03   # НК ст. 264 п. 1: 3% налогооблагаемого дохода до вычета этих расходов
DOUBTFUL_YEARS = 3           # НК ст. 267 п. 1


def interest_limit(a: float, b: float, v: float, g: float, d: float, equity_avg: float, liabilities_avg: float,
                   financial: bool = False) -> float:
    """НК ст. 263 п. 4-5: предел вычета вознаграждения = (А + Д) + (СК / СО) x ПК x (Б + В + Г).
    А прочие, Б взаимосвязанным сторонам, В лицам в льготных юрисдикциях, Г займы под депозит или обеспечение взаимосвязанной стороны, Д
    особые виды (кредитные товарищества, дисконт и купон по долговым бумагам). СК не меньше нуля (отрицательное значение принимается нулём);
    ПК 7 для финансовых организаций, иначе 4."""
    sk = max(equity_avg, 0.0)
    pk = LIMIT_FINANCIAL if financial else LIMIT_OTHER
    ratio = sk / liabilities_avg if liabilities_avg > 0 else 0.0
    return (a + d) + ratio * pk * (b + v + g)


def interest_deduction(accrued_total: float, a: float, b: float, v: float, g: float, d: float, equity_avg: float,
                       liabilities_avg: float, financial: bool = False) -> float:
    """НК ст. 263 п. 2-4: вычет вознаграждения не больше начисленного и не больше предела по формуле."""
    return min(accrued_total, interest_limit(a, b, v, g, d, equity_avg, liabilities_avg, financial))


def interest_paid_basis(paid: float, recognized_cap: float) -> float:
    """НК ст. 263 п. 3: вознаграждение банкам, МФО и иным перечисленным лицам вычитается в размере фактически уплаченного, в пределах расходов,
    признанных в отчётном и предшествующих периодах."""
    return max(min(paid, recognized_cap), 0.0)


RELATED_PAYMENT_KINDS = ('listed', 'ip_rights', 'other')
RELATED_TEXT_READINGS = ('rus', 'kaz')    # Н3.9-RK264-1: место оговорки о льготном государстве в русском и казахском тексте ст. 264 п. 1


def related_nonresident_services_deduction(amount: float, taxable_income_before: float, related: bool = True, preferential_state: bool = True,
                                           payment_kind: str = 'listed', text_reading: str = 'rus') -> float:
    """НК ст. 264 п. 1: управленческие, консультационные, аудиторские, юридические и иные услуги, роялти от взаимосвязанной стороны в льготной
    юрисдикции вычитаются не более 3% налогооблагаемого дохода до вычета этих расходов.
    Условия (sources/nk/st_0264.txt, строки 2-7), по умолчанию прежний результат (предел 3%):
    related=False: сторона не взаимосвязанная по п. 2 пп. 1)-3) (лица ст. 14, группа компаний, признаки взаимосвязанности, при непризнании
      налогоплательщиком установленные судом): предела нет;
    preferential_state=False: сторона «зарегистрированной в государстве с льготным налогообложением» не является: по русскому тексту предела нет;
    payment_kind: 'listed' (услуги перечня п. 1 и роялти), 'ip_rights' (права на использование объектов интеллектуальной собственности),
      'other' (платёж вне перечня: товары, вознаграждение по финансовым услугам «за исключением расходов по вознаграждению», то, что по ст. 7 п. 1 пп. 4),
      7), п. 2 не роялти, например обновление ПО для исправления ошибок, аренда судна без экипажа, полная реализация исключительных прав): предела нет;
    text_reading (Н3.9-RK264-1): 'rus' оговорка о льготном государстве ко всему перечню; 'kaz' (sources/nk2025_kaz.txt:4626) только к правам на
      объекты интеллектуальной собственности, услуги и роялти ограничены 3% при любой стране.
    Пример: 10 000 000 услуг, налогооблагаемый доход 100 000 000, сторона в обычном государстве: rus 10 000 000, kaz 3 000 000."""
    if payment_kind not in RELATED_PAYMENT_KINDS:
        raise ValueError(f'payment_kind={payment_kind!r}: допустимо {RELATED_PAYMENT_KINDS} (НК ст. 264 п. 1)')
    if text_reading not in RELATED_TEXT_READINGS:
        raise ValueError(f'text_reading={text_reading!r}: допустимо {RELATED_TEXT_READINGS} (Н3.9-RK264-1)')
    amount_pos = max(amount, 0.0)
    pref_needed = text_reading == 'rus' or payment_kind == 'ip_rights'
    if not related or payment_kind == 'other' or (pref_needed and not preferential_state):
        return amount_pos      # ст. 264 не применяется: вычет по общим правилам
    return max(min(amount, RELATED_NONRESIDENT_SHARE * max(taxable_income_before, 0.0)), 0.0)


def paid_obligation_deduction(paid: float, vat_correction_up: float = 0.0, previously_recognized_income: float | None = None) -> float:
    """НК ст. 265 п. 1: вычет суммы выплаты по обязательствам, ранее признанным доходом по сомнительным обязательствам или от списания, за вычетом
    корректировки НДС вверх, в пределах размера ранее признанного дохода (previously_recognized_income; None: предел не задан).
    Пример: доход 1 000 000, выплачено 1 200 000: вычет 1 000 000."""
    r = max(paid - vat_correction_up, 0.0)
    return r if previously_recognized_income is None else min(r, max(previously_recognized_income, 0.0))


def written_off_claim_deduction(kind: str, claim: float, previously_recognized_income: float, documented: bool = True,
                                recognized_doubtful: bool = False, sold_with_enterprise: bool = False,
                                from_sales: bool = True) -> float:
    """НК ст. 266: вычет списанного требования: невостребованное при ликвидации дебитора (kind 'liquidation'), по судебному акту (не больше ранее
    признанного дохода, 'court'), банкротство должника (не больше ранее признанного дохода, 'bankruptcy'). Нужны документы; не применяется к требованиям,
    признанным сомнительными (п. 4 пп. 1)). Ст. 266 п. 1 пп. 1): при ликвидации тоже «не более размера ранее признанного дохода»
    (пример: реализация 1 000 000 + НДС 160 000, требование 1 160 000: вычет 1 000 000). П. 4 пп. 2): при продаже предприятия как имущественного
    комплекса вычета нет (sold_with_enterprise); п. 1 пп. 3): только требования от реализации товаров, работ, услуг (from_sales)."""
    if not documented or recognized_doubtful or sold_with_enterprise or not from_sales:
        return 0.0
    if kind == 'liquidation':
        return min(claim, previously_recognized_income)
    if kind in ('court', 'bankruptcy'):
        return min(claim, previously_recognized_income)
    raise ValueError(kind)


def doubtful_claim_deduction(role: int, claim: float, years_elapsed: float, acquisition_cost: float = 0.0, penalties_income: float = 0.0,
                             documented: bool = True, bank_with_provisions: bool = False,
                             previously_recognized_income: float | None = None, debtor_kind: str = 'resident_legal') -> float:
    """НК ст. 267 п. 1 пп. 1): сомнительны требования только к ЮЛ-резидентам, ИП и нерезидентам с постоянным учреждением (debtor_kind 'resident_legal',
    'ip', 'nonresident_pe'; долг физлица 'individual' вычета не даёт). П. 3 пп. 1)-3): «но не более размера ранее признанного дохода»
    (previously_recognized_income; для приобретателя права по пп. 3): дохода по ст. 243, увеличенного на стоимость приобретения права требования).
    НК ст. 267: сомнительное требование, не удовлетворённое три года. role: 1 реализовавший и не уступивший (вся стоимость реализованного с налогом и т. д.);
    2 уступивший право (положительная разница между суммой требования и стоимостью уступки); 3 приобретатель права (сумма требования);
    4 по штрафам и пеням, включённым в доход по судебному акту (сумма признанного дохода). Не признаются сомнительными требования банков с провизиями
    (п. 6). Нужны документы (п. 7)."""
    if years_elapsed < DOUBTFUL_YEARS or not documented or bank_with_provisions:
        return 0.0
    if debtor_kind not in ('resident_legal', 'ip', 'nonresident_pe'):
        return 0.0
    cap = float('inf') if previously_recognized_income is None else max(previously_recognized_income, 0.0)
    if role == 1:
        return min(claim, cap)
    if role == 3:
        return min(claim, cap + acquisition_cost) if previously_recognized_income is not None else claim
    if role == 2:
        return min(max(claim - acquisition_cost, 0.0), cap)
    if role == 4:
        return penalties_income
    raise ValueError(role)


def writeoff_deduction_date(accounting_writeoff: date | None = None, liquidation_balance: date | None = None, bankruptcy_end: date | None = None) -> date:
    """НК ст. 266 п. 2: вычет по списанному требованию в периоде, на который по первичным документам приходится наиболее поздняя из дат: день списания в
    бухучёте; день утверждения ликвидационного баланса (ликвидация дебитора); день вступления в силу определения суда о завершении банкротства (либо
    решения госоргана по банкротству граждан). Берётся максимум из заданных дат."""
    dates = [d for d in (accounting_writeoff, liquidation_balance, bankruptcy_end) if d is not None]
    if not dates:
        raise ValueError('нет дат')
    return max(dates)


DOUBTFUL_HOLDERS = ('seller', 'assignee')
DOUBTFUL_ASSIGNEE_READINGS = ('latest', 'case')      # Р3.5-5
BANK_323_ITEMS = ('deposit', 'loan', 'documentary', 'contingent')   # НК ст. 267 п. 6 пп. 1)-4)


def doubtful_claim_start(holder: str, kind: str, due_date: date | None = None, delivery_date: date | None = None,
                         assignment_date: date | None = None, assignee_reading: str = 'latest', court_act_date: date | None = None,
                         debtor_eligible: bool = True, acquired_from_seller: bool = True, bank_323_item: str | None = None,
                         accrued_after_2012: bool = True) -> date | None:
    """НК ст. 267 п. 4: начало трёхлетнего срока по сомнительному требованию (п. 1 пп. 1)). holder: 'seller' (у лиц пп. 1), 2) п. 2: реализовавший,
    уступивший) или 'assignee' (пп. 3) п. 2: приобретатель права). kind: 'loan' и 'lease' (день после срока уплаты вознаграждения, лизингового платежа:
    due_date); 'other': у seller день после окончания срока исполнения (due_date), а если срок не определён, день передачи товара, работ, услуг
    (delivery_date); у assignee наиболее поздняя из дат: день после срока исполнения (due_date) и день переуступки (assignment_date).
    Развилка Р3.5-5 (Н3.5-23), п. 4 пп. 2) ч. 3-5 «в остальных случаях – со дня наиболее поздней из следующих дат»: assignee_reading
    'latest' (А, по умолчанию, как было): максимум двух дат; 'case' (Б): две даты это два взаимоисключающих случая (срок определён: день
    после срока; не определён: день переуступки), «наиболее поздняя» не применяется.
    Условия карточки p17 (sources/nk/st_0267.txt), по умолчанию прежний результат; None: требование сомнительным не признаётся, срока нет:
    court_act_date: требование п. 1 пп. 2) (штрафы и пени по банковскому займу по судебному акту, строка 4): срок «с даты вступления в законную силу
      судебного акта» (п. 5, строка 28);
    debtor_eligible=False: должник не юрлицо-резидент, не ИП и не нерезидент с постоянным учреждением, структурным подразделением (п. 1 пп. 1), строка 3): None;
    acquired_from_seller=False (holder 'assignee'): право приобретено не у лица п. 2 пп. 2) (реализовавшего и уступившего), а у другого приобретателя:
      п. 2 пп. 3) (строка 8) такого лица не называет: None;
    bank_323_item ('deposit', 'loan', 'documentary', 'contingent') у налогоплательщика с правом на провизии по ст. 323 п. 1, начисленное после
      31.12.2012 (accrued_after_2012): п. 6 пп. 1)-4) (строки 29-33): None; 'loan' не распространяется на финансовый лизинг (kind 'lease').
    Значения holder и assignee_reading вне перечня: ValueError."""
    if holder not in DOUBTFUL_HOLDERS:
        raise ValueError(f'holder={holder!r}: допустимо {DOUBTFUL_HOLDERS} (НК ст. 267 п. 2)')
    if assignee_reading not in DOUBTFUL_ASSIGNEE_READINGS:
        raise ValueError(f'assignee_reading={assignee_reading!r}: допустимо {DOUBTFUL_ASSIGNEE_READINGS} (Р3.5-5)')
    if bank_323_item is not None:
        if bank_323_item not in BANK_323_ITEMS:
            raise ValueError(f'bank_323_item={bank_323_item!r}: допустимо {BANK_323_ITEMS} (НК ст. 267 п. 6)')
        if accrued_after_2012 and not (bank_323_item == 'loan' and kind == 'lease'):   # п. 6 пп. 2) «за исключением финансового лизинга»
            return None
    if court_act_date is not None:      # п. 1 пп. 2), п. 5
        return doubtful_claim_start_court(court_act_date)
    if not debtor_eligible:             # п. 1 пп. 1)
        return None
    if holder == 'assignee' and not acquired_from_seller:   # п. 2 пп. 3), п. 4 пп. 2)
        return None
    if kind in ('loan', 'lease'):
        return due_date + timedelta(days=1)
    if kind != 'other':
        raise ValueError(kind)
    if holder == 'seller':
        return due_date + timedelta(days=1) if due_date is not None else delivery_date
    if holder == 'assignee' and assignee_reading == 'case':
        return due_date + timedelta(days=1) if due_date is not None else assignment_date
    if holder == 'assignee':
        dates = []
        if due_date is not None:
            dates.append(due_date + timedelta(days=1))
        if assignment_date is not None:
            dates.append(assignment_date)
        return max(dates)
    raise ValueError(holder)


def doubtful_claim_start_court(act_in_force: date) -> date:
    """НК ст. 267 п. 5 (п. 1 пп. 2)): трёхлетний срок исчисляется с даты вступления в законную силу судебного акта."""
    return act_in_force


def avg_liabilities(monthly_max_by_category: list) -> float:
    """НК ст. 263 п. 5 пп. 2): среднегодовая сумма обязательств = среднее арифметическое максимальной суммы обязательств в каждом месяце периода; в расчёт
    не берутся начисленные обязательства по налогам и платежам в бюджет, зарплате и иным доходам работников, доходам будущих периодов (кроме от
    взаимосвязанной стороны), вознаграждениям и комиссиям, дивидендам, оценочным. monthly_max_by_category: по месяцам словарь
    {'total': максимальная сумма, 'excluded': сумма исключаемых категорий} (excluded уже включает только перечисленные категории)."""
    if not monthly_max_by_category:
        return 0.0
    vals = [max(m['total'] - m.get('excluded', 0.0), 0.0) for m in monthly_max_by_category]
    return sum(vals) / len(vals)


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
from nk.core.tri import UNKNOWN  # noqa: E402

_TF = (True, False)


def _unk263(*xs) -> bool:
    from nk.core.tri import UNKNOWN
    return any(x is None or x is UNKNOWN for x in xs)


def interest_limit_3vl(a, b, v, g, d, equity_avg, liabilities_avg, financial=None):
    """Вариант interest_limit с «неизвестно»: НК ст. 263 п. 4-5. В основной функции лицо по умолчанию не финансовая организация (предельный коэффициент 4,
    а не 7). Здесь признак не подставляется: предел известен, только если он один при обоих коэффициентах (нет сумм Б, В, Г, собственный капитал не больше
    нуля или обязательств нет)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk263(a, b, v, g, d, equity_avg, liabilities_avg):
        return UNKNOWN
    return by_cases3(interest_limit, {'financial': _TF}, a=a, b=b, v=v, g=g, d=d, equity_avg=equity_avg, liabilities_avg=liabilities_avg, financial=financial)


def interest_deduction_3vl(accrued_total, a, b, v, g, d, equity_avg, liabilities_avg, financial=None):
    """Вариант interest_deduction с «неизвестно»: НК ст. 263 п. 2-5. Признак финансовой организации не подставляется: вычет известен, только если он один
    при обоих предельных коэффициентах (например, начисленное вознаграждение не больше предела при коэффициенте 4)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk263(accrued_total, a, b, v, g, d, equity_avg, liabilities_avg):
        return UNKNOWN
    return by_cases3(interest_deduction, {'financial': _TF}, accrued_total=accrued_total, a=a, b=b, v=v, g=g, d=d, equity_avg=equity_avg,
                     liabilities_avg=liabilities_avg, financial=financial)


def paid_obligation_deduction_3vl(paid, vat_correction_up: float = 0.0, previously_recognized_income=UNKNOWN):
    """Вариант paid_obligation_deduction с «неизвестно»: НК ст. 265 п. 1 («в пределах размера ранее признанного дохода»). В основной функции предел по
    умолчанию None: вычет без предела. Здесь None значит то же, а неизвестный размер ранее признанного дохода (UNKNOWN или не задан) перебирается
    (без предела и 0): вычет известен, только если выплаты за вычетом корректировки НДС нет."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk263(paid, vat_correction_up):
        return UNKNOWN
    unknown = previously_recognized_income is UNKNOWN
    return by_cases3(paid_obligation_deduction, {'previously_recognized_income': (None, 0.0)} if unknown else {}, paid=paid,
                     vat_correction_up=vat_correction_up, previously_recognized_income=previously_recognized_income)


def written_off_claim_deduction_3vl(kind: str, claim, previously_recognized_income, documented=None, recognized_doubtful=None, sold_with_enterprise=None,
                                    from_sales=None):
    """Вариант written_off_claim_deduction с «неизвестно»: НК ст. 266 п. 1, 4. В основной функции по умолчанию документы есть, требование не признано
    сомнительным, предприятие не продано как имущественный комплекс, требование возникло от реализации. Здесь эти признаки не подставляются: установленное
    отсутствие одного условия или нулевая сумма дают 0, иначе при незаданном признаке UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk263(claim, previously_recognized_income):
        return UNKNOWN
    return by_cases3(written_off_claim_deduction, {'documented': _TF, 'recognized_doubtful': _TF, 'sold_with_enterprise': _TF, 'from_sales': _TF},
                     kind=kind, claim=claim, previously_recognized_income=previously_recognized_income, documented=documented,
                     recognized_doubtful=recognized_doubtful, sold_with_enterprise=sold_with_enterprise, from_sales=from_sales)


DEBTOR_KINDS_267 = ('resident_legal', 'ip', 'nonresident_pe', 'individual')    # НК ст. 267 п. 1 пп. 1): первые три дают вычет


def doubtful_claim_deduction_3vl(role: int, claim, years_elapsed, acquisition_cost: float = 0.0, penalties_income: float = 0.0, documented=None,
                                 bank_with_provisions=None, previously_recognized_income=UNKNOWN, debtor_kind=None):
    """Вариант doubtful_claim_deduction с «неизвестно»: НК ст. 267 п. 1, 3, 6, 7. В основной функции по умолчанию документы есть, лицо не банк с
    провизиями, должник юридическое лицо-резидент, предела ранее признанного дохода нет. Здесь признаки и вид должника (перебор DEBTOR_KINDS_267) не
    подставляются; previously_recognized_income=None значит «предел не применяется» (как в основной функции), неизвестный размер (UNKNOWN или не задан)
    перебирается (без предела и 0). Не прошло трёх лет: 0 при любом остальном."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk263(claim, years_elapsed, acquisition_cost, penalties_income):
        return UNKNOWN
    unknown = previously_recognized_income is UNKNOWN
    cases = {'documented': _TF, 'bank_with_provisions': _TF, 'debtor_kind': DEBTOR_KINDS_267}
    if unknown:
        cases['previously_recognized_income'] = (None, 0.0)
    return by_cases3(doubtful_claim_deduction, cases, role=role, claim=claim, years_elapsed=years_elapsed, acquisition_cost=acquisition_cost,
                     penalties_income=penalties_income, documented=documented, bank_with_provisions=bank_with_provisions,
                     previously_recognized_income=previously_recognized_income, debtor_kind=debtor_kind)
