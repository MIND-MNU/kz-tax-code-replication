"""КПН и ИПН: прибыль контролируемых иностранных компаний (НК ст. 335 п. 1-4)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

NO_STATEMENTS_COEFFICIENT = 0.5      # п. 4 пп. 2)
LOSS_PERIODS = 2                     # п. 2: убыток двух предыдущих периодов
PASSIVE_EXEMPT_SHARE = 0.20          # ст. 334 п. 1 пп. 5): доля пассивных доходов «менее 20 процентов»
EXEMPT_RATE_MIN = 0.20               # ст. 334 п. 1 пп. 3), 4): эффективная ставка «20 и более процентов»


def cfc_profit_formula_by_passive_share(use_passive_formula: bool) -> str:
    """НК ст. 335 п. 2 последняя часть: если резидент применяет формулу с долей пассивных доходов (П = Пдн × ДПД), он применяет её ко всем своим КИК и ПУ КИК за отчётный период (одна формула на все)."""
    return 'passive_share' if use_passive_formula else 'reductions_and_losses'


def single_cfc_profit(financial_profit_before_tax: float, formula: str, reductions_u: float = 0.0, loss_prev_two_periods: float = 0.0, passive_share: Optional[float] = None,
                      haven_registered: bool = False, loss_in_two_prior_periods: bool = True, loss_not_used_before: bool = True,
                      loss_statements_available: bool = True, loss_own_cfc: bool = True, reductions_documented: bool = True,
                      passive_share_documented: bool = True, reading_335_3: str = 'A', resident_has_haven_cfc: bool = False,
                      exempt_334: bool = False, exemption_documents: bool = True) -> float:
    """НК ст. 335 п. 2: положительная прибыль каждой КИК или ПУ КИК, подлежащая налогообложению в РК: П = Пдн - У - Уб (формула 1: У уменьшения по п. 5 (не для лиц из государств с льготным налогообложением),
    Уб убытки двух предшествующих периодов (для таких лиц убытки не используются)) или П = Пдн × ДПД (формула 2: доля пассивных доходов, не определяется у зарегистрированных в льготных государствах:
    для них считается 1). Пдн: положительная величина финансовой прибыли до налогообложения за период.
    Сноска (находка Н2.3-35): в тексте п. 2 У определено «в соответствии с пунктом 4», но уменьшения установлены п. 5 (п. 4 о прибыли без отчётности); ст. 333 пп. 3) ссылается на
    п. 5 верно, поэтому reductions_u берётся по п. 5 (nk/kpn2/cfc_reductions.py::total_reduction). Пример: КИК зарегистрирована не в государстве с льготным налогообложением
    (haven_registered=False, значение по умолчанию), Пдн 10 000 000, дивиденды из РК 3 000 000 (п. 5 пп. 3)): П = 7 000 000, КПН 1 400 000; буквально по п. 4: 10 000 000, КПН 2 000 000.
    Условие о регистрации решает числа примера (Е4-24): п. 5 последняя часть (sources/nk/st_0335.txt строка 72) «Положения части первой настоящего пункта не применяются к контролируемой
    иностранной компании и (или) постоянному учреждению контролируемой иностранной компании, которые зарегистрированы в государствах с льготным налогообложением»: при
    haven_registered=True уменьшения не применяются, П = 10 000 000 при обоих чтениях отсылки.
    Условия по тексту (sources/nk/st_0335.txt, по умолчанию выполнены, прежний результат):
    - Уб (строки 15-16, 19): убыток «возникшего в двух периодах, последовательно предшествующих отчетному» (loss_in_two_prior_periods), «уменьшенные убытки в
      последующих периодах не учитываются» (loss_not_used_before), отражён в утверждённой отчётности, «которая должна быть в наличии у резидента»
      (loss_statements_available), убыток этой же КИК, а не другой (loss_own_cfc, ч. 4 пп. 2)); любое False: Уб = 0;
    - У (строка 39, п. 11 пп. 3)-6), строка 130): уменьшение п. 5 «при наличии подтверждающих документов» (reductions_documented=False: У = 0);
    - ДПД (строка 14, ст. 332 п. 3 пп. 17)): у нельготной КИК обязательна (None: ValueError, раньше молча 1); п. 11 пп. 7) (строка 127): без документа
      о соотношении пассивных доходов (passive_share_documented=False) вторая формула не применяется: ValueError;
    - развилка Р3.9-335-3: reading_335_3 'A' (по умолчанию) или 'B' (иное ValueError); при 'B' и resident_has_haven_cfc=True (у резидента есть КИК из
      государства с льготным налогообложением, в том числе эта) вторая формула недоступна: ValueError;
    - ст. 333 пп. 1), ст. 334 п. 1 (sources/nk/st_0334.txt): exempt_334=True (освобождена по любому основанию ст. 334): 0; ст. 334 п. 1 пп. 5) (строка 7):
      доля пассивных доходов нельготной КИК «менее 20 процентов»: 0, если документы п. 2 пп. 4) в наличии (exemption_documents, по умолчанию True).
      Пример: Пдн 5 000 000, доля 0,1: было 500 000, стало 0."""
    if reading_335_3 not in ('A', 'B'):
        raise ValueError(f'reading_335_3={reading_335_3!r}: допустимо (\'A\', \'B\') (Р3.9-335-3)')
    if exempt_334:                       # ст. 333 пп. 1), ст. 334 п. 1
        return 0.0
    pdn = max(financial_profit_before_tax, 0.0)
    if formula == 'passive_share':
        if reading_335_3 == 'B' and (resident_has_haven_cfc or haven_registered):
            raise ValueError('ст. 332 п. 3 пп. 17) ч. 2, ст. 335 п. 2 (Р3.9-335-3, вариант Б): у резидента есть КИК из государства с льготным налогообложением, вторая формула недоступна')
        if haven_registered:
            share = 1.0                  # ст. 332 п. 3 пп. 17) ч. 2: доля не определяется (вариант А Р3.9-335-3)
        else:
            if passive_share is None:
                raise ValueError('ст. 335 п. 2, ст. 332 п. 3 пп. 17): у КИК не из государства с льготным налогообложением нужна доля пассивных доходов (passive_share)')
            if not passive_share_documented:
                raise ValueError('ст. 335 п. 11 пп. 7): доля пассивных доходов не подтверждена документом, формула с долей не применяется')
            if passive_share < PASSIVE_EXEMPT_SHARE and exemption_documents:    # ст. 334 п. 1 пп. 5), п. 2 пп. 4)
                return 0.0
            share = passive_share
        return pdn * min(max(share, 0.0), 1.0)
    if formula != 'reductions_and_losses':
        raise ValueError(formula)
    u = 0.0 if (haven_registered or not reductions_documented) else max(reductions_u, 0.0)
    loss_ok = loss_in_two_prior_periods and loss_not_used_before and loss_statements_available and loss_own_cfc
    ub = 0.0 if (haven_registered or not loss_ok) else max(loss_prev_two_periods, 0.0)
    return max(pdn - u - ub, 0.0)


def single_cfc_profit_3vl(financial_profit_before_tax: float, formula: str, reductions_u: float = 0.0, loss_prev_two_periods: float = 0.0, passive_share=None, haven_registered=None):
    """Вариант single_cfc_profit с «неизвестно» (М-1 часть 70): НК ст. 335 п. 2, п. 5 последняя часть, ст. 332 п. 3 пп. 17). Факты: haven_registered (КИК или ПУ КИК зарегистрированы
    в государстве с льготным налогообложением: уменьшения п. 5 «не применяются», убытки резидент использовать «не вправе», доля пассивных доходов «не определяется») и passive_share (доля
    пассивных доходов для второй формулы). Основная функция по умолчанию считает, что регистрация не льготная, а незаданную долю берёт равной 1. Здесь незаданный факт (None или UNKNOWN)
    перебирается: регистрация True и False, доля 0 и 1 (границы отрезка, прибыль по доле линейна). Все исходы совпали: число (например, нулевая прибыль до налогообложения, либо первая
    формула без уменьшений и убытков, либо вторая формула при льготной регистрации); иначе UNKNOWN. Пример: Пдн 10 000 000, уменьшения 3 000 000, регистрация не задана: UNKNOWN
    (7 000 000 или 10 000 000); не льготная: 7 000 000."""
    from nk.core.tri import by_cases3
    return by_cases3(single_cfc_profit, {'haven_registered': (True, False), 'passive_share': (0.0, 1.0)}, financial_profit_before_tax=financial_profit_before_tax, formula=formula,
                     reductions_u=reductions_u, loss_prev_two_periods=loss_prev_two_periods, passive_share=passive_share, haven_registered=haven_registered)


def total_cfc_profit(profits: list, shares: list, exempt_flags: Optional[list] = None, formulas: Optional[list] = None, haven_flags: Optional[list] = None,
                     reading_335_3: str = 'A', reading_335_2: str = 'A', control_flags: Optional[list] = None,
                     exemption_grounds: Optional[list] = None, effective_rates: Optional[list] = None, passive_shares_334: Optional[list] = None,
                     exemption_documents: Optional[list] = None) -> float:
    """НК ст. 335 п. 2: суммарная прибыль П = П1 × Д1 + ... + Пn × Дn по всем КИК и ПУ КИК, кроме освобождённых по ст. 334; Д: доля прямого, косвенного, конструктивного участия или контроля резидента.
    formulas: формула каждой КИК ('passive_share' или 'reductions_and_losses'); п. 2 последняя часть: применяя формулу с долей пассивных доходов к одной КИК, резидент применяет её
    ко всем остальным: смешение формул даёт ValueError.
    Развилка Р3.9-335-3 (А4-62, К-1.16; находка Н3.9-335-3): резидент с КИК из государства с льготным налогообложением и формула с долей пассивных доходов. Ст. 335 п. 2 последняя часть
    (sources/nk/st_0335.txt строка 22): «необходимо применять ту же формулу ко всем его остальным контролируемым иностранным компаниям»; ст. 332 п. 3 пп. 17) ч. 2 (sources/nk/st_0332.txt
    строка 71): «Доля пассивных доходов не определяется у контролируемых иностранных компаний или постоянных учреждений контролируемых иностранных компаний, зарегистрированных в
    государствах с льготным налогообложением». haven_flags: признак льготной регистрации каждой КИК (None: признаков нет, проверка не делается).
    reading_335_3='A' (по умолчанию, прежнее поведение): вторая формула доступна, для льготной КИК доля берётся равной 1 (single_cfc_profit), признаки на сумму не влияют.
    reading_335_3='B': доля у льготной КИК не определена, вторая формула к ней неприменима, а так как формула одна на все КИК, резидент с хотя бы одной не освобождённой льготной КИК
    второй формулой пользоваться не может: при formulas с 'passive_share' ValueError (считать все КИК по первой формуле). Пример: КИК 1 не льготная, Пдн 10 000 000, доля пассивных доходов
    0,4; КИК 2 льготная, Пдн 5 000 000; участие 100%: А 9 000 000 (КПН 20% 1 800 000), Б 15 000 000 (КПН 3 000 000), разница 1 200 000 тг.
    Ст. 335 п. 2 (sources/nk/st_0335.txt, строки 8, 17-21): Пi «положительная величина финансовой прибыли»; убыток КИК не уменьшает прибыль другой КИК и
    налогооблагаемый доход резидента, убытки льготной КИК не используются: отрицательная Пi входит нулём (раньше суммировалась и уменьшала П).
    Развилка Р3.9-335-2 (ст. 335 п. 8, строки 84-87): reading_335_2 'A' (по умолчанию: Д = shares) или 'B' (у КИК с control_flags[i] (контроль при малой доле
    участия) Д = 1); иное: ValueError. Пример: Пдн 100 000 000, участие 10 %, контроль по соглашению: А 10 000 000, Б 100 000 000.
    Ст. 334 (sources/nk/st_0334.txt): exemption_grounds[i] (номер подпункта п. 1, 1-6, или None: освобождение задаёт exempt_flags[i], как раньше) решает
    освобождение по фактам вместо exempt_flags[i]: пп. 1), 2), 6) освобождают; пп. 3), 4) при effective_rates[i] «20 и более процентов»; пп. 5) при
    passive_shares_334[i] «менее 20 процентов» и КИК не из государства с льготным налогообложением (haven_flags). П. 2 пп. 1)-4) (строки 9-32): документы
    для пп. 1)-5) (exemption_documents[i]=False: освобождение не применяется; для пп. 6) п. 2 документов не называет)."""
    if reading_335_3 not in ('A', 'B'):
        raise ValueError(reading_335_3)
    if reading_335_2 not in ('A', 'B'):
        raise ValueError(f"reading_335_2={reading_335_2!r}: допустимо ('A', 'B') (Р3.9-335-2)")
    if formulas and len(set(formulas)) > 1:
        raise ValueError('ст. 335 п. 2: одна формула на все КИК и ПУ КИК резидента')
    n = len(profits)
    ex = list(exempt_flags or [False] * n)
    haven = haven_flags or [False] * n
    for i in range(n):
        g = exemption_grounds[i] if exemption_grounds else None
        if g is not None:                # ст. 334 п. 1: освобождение по основанию
            if g in (1, 2, 6):
                ex[i] = True
            elif g in (3, 4):
                if not effective_rates or effective_rates[i] is None:
                    raise ValueError(f'ст. 334 п. 1 пп. {g}): нужна эффективная ставка (effective_rates)')
                ex[i] = effective_rates[i] >= EXEMPT_RATE_MIN
            elif g == 5:
                if not passive_shares_334 or passive_shares_334[i] is None:
                    raise ValueError('ст. 334 п. 1 пп. 5): нужна доля пассивных доходов (passive_shares_334)')
                ex[i] = (not haven[i]) and passive_shares_334[i] < PASSIVE_EXEMPT_SHARE
            else:
                raise ValueError(f'exemption_grounds: основание {g!r}, допустимо 1-6 (ст. 334 п. 1) или None')
        if exemption_documents is not None and not exemption_documents[i] and g != 6:    # ст. 334 п. 2
            ex[i] = False
    if reading_335_3 == 'B' and formulas and 'passive_share' in formulas and haven_flags and any(h and not e for h, e in zip(haven_flags, ex)):
        raise ValueError('ст. 332 п. 3 пп. 17) ч. 2, ст. 335 п. 2 (Р3.9-335-3, вариант Б): у КИК из государства с льготным налогообложением доля пассивных доходов не определяется, вторая формула недоступна')
    total = 0.0
    for i, (p, s) in enumerate(zip(profits, shares)):
        if ex[i]:
            continue
        if reading_335_2 == 'B' and control_flags and control_flags[i]:     # Р3.9-335-2, вариант Б: контроль не делится
            s = 1.0
        total += max(p, 0.0) * s       # ст. 335 п. 2: положительная величина прибыли
    return total


def financial_profit_basis_allowed(standard: str, audited: bool) -> bool:
    """НК ст. 335 п. 3 часть первая: прибыль определяется по утверждённой отдельной неконсолидированной отчётности по стандарту законодательства государства регистрации (standard 'national')
    или по МСФО ('ifrs'), но по МСФО право есть только при наличии аудированной финансовой отчётности."""
    if standard == 'national':
        return True
    if standard == 'ifrs':
        return audited
    raise ValueError(standard)


def no_statements_deadline(year: int, reading_64: str = 'B') -> date:
    """НК ст. 335 п. 4: 31 марта второго года, следующего за отчётным (отчётный 2026: 31.03.2028).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 2, 3, 31), reading_64)


def loss_effects() -> dict:
    """НК ст. 335 п. 2 части пятая-шестая: убыток КИК или ПУ КИК не уменьшает: финансовую прибыль этой же КИК по п. 3; прибыль до налогообложения другой КИК; налогооблагаемый доход резидента;
    убытки КИК из государств с льготным налогообложением резидент не использует; убыток признаётся по утверждённой отдельной неконсолидированной отчётности с переводом на казахский или русский язык;
    использованный убыток в последующих периодах не учитывается повторно."""
    return {'reduces_own_profit_art335_p3': False, 'reduces_other_cfc_profit': False, 'reduces_resident_taxable_income': False, 'haven_losses_usable': False}


def taxable_total(total_profit: float, haven_part: float = 0.0, non_haven_part: float = 0.0) -> dict:
    """НК ст. 335 п. 1: суммарная прибыль КИК и ПУ КИК (кроме зарегистрированных в льготных государствах), определённая по п. 2, 3, 4, 5, является облагаемым доходом и облагается КПН или ИПН в РК; для зарегистрированных
    в льготных государствах: суммарная прибыль по п. 2 и 3 (без уменьшений п. 4, 5). Возвращает {'non_haven_taxable', 'haven_taxable', 'total'}."""
    return {'non_haven_taxable': max(non_haven_part, 0.0), 'haven_taxable': max(haven_part, 0.0), 'total': max(non_haven_part, 0.0) + max(haven_part, 0.0)}


def consolidated_adjustment(consolidated_profit: float, subsidiaries_profit_in_consolidated: float, intragroup_adjustment: float = 0.0, dividends_not_in_consolidated: float = 0.0,
                            audit_conclusion: bool = True) -> float:
    """НК ст. 335 п. 3 часть вторая-третья: если по закону государства КИК составляет только консолидированную отчётность без отдельной неконсолидированной: из прибыли (убытка) за период исключаются (по
    аудиторскому заключению) суммы прибыли (убытка) дочерних, ассоциированных, совместных организаций, вошедшие в консолидированную прибыль (увеличенные или уменьшенные на прибыль (убытки) от внутригрупповых
    операций); дивиденды, полученные или подлежащие получению от дочерних организаций и не отражённые в консолидированной прибыли, включаются в доходы КИК (с аудиторским заключением)."""
    if not audit_conclusion:
        return consolidated_profit
    return consolidated_profit - (subsidiaries_profit_in_consolidated - intragroup_adjustment) + max(dividends_not_in_consolidated, 0.0)


def exclude_art238_art257(profit_before_tax: float, income_like_art238_p1_pp2_and_8: float = 0.0, expenses_like_art257_p5_6: float = 0.0, document_signed: bool = True) -> float:
    """НК ст. 335 п. 3 часть последняя: из финансовой прибыли до налогообложения исключаются доходы, аналогичные пп. 2) и 8) п. 1 ст. 238, и расходы, аналогичные п. 5 и 6 ст. 257, если они входят в прибыль, при наличии
    документа за подписью первого руководителя КИК или ПУ КИК."""
    if not document_signed:
        return profit_before_tax
    return profit_before_tax - max(income_like_art238_p1_pp2_and_8, 0.0) + max(expenses_like_art257_p5_6, 0.0)


def no_statements_profit(method: str, taxable_income_by_code: float = 0.0, bank_receipts: float = 0.0, internal_transfers: float = 0.0, loans_received_and_returned: float = 0.0,
                         erroneous_returned_in_period: float = 0.0, charter_contributions: float = 0.0, statements_available_until: Optional[date] = None,
                         deadline: Optional[date] = None) -> float:
    """НК ст. 335 п. 4: при отсутствии утверждённой отдельной неконсолидированной отчётности у резидента до 31 марта второго года, следующего за отчётным, финансовая прибыль до налогообложения определяется по
    выбору резидента: 1) в порядке определения налогооблагаемого дохода по Кодексу ('code_taxable_income'); 2) как доход КИК (по поступлениям денег на банковские счета за период) × 0,5 ('cash_half'); из
    поступлений исключаются: переводы между своими счетами; поступление и возврат заёмных средств (кроме вознаграждения, пени, штрафов; нужны договор займа и платёжное поручение); ошибочно зачисленные суммы,
    возвращённые в текущем периоде; вклады в уставный капитал. При получении документа после срока ст. 359 п. 4 резидент пересчитывает прибыль (см. recalculation_required)."""
    if statements_available_until is not None and deadline is not None and statements_available_until <= deadline:
        raise ValueError('п. 4 ст. 335 применяется только при отсутствии отчётности до срока no_statements_deadline')
    if method == 'code_taxable_income':
        return max(taxable_income_by_code, 0.0)
    if method == 'cash_half':
        income = bank_receipts - internal_transfers - loans_received_and_returned - erroneous_returned_in_period - charter_contributions
        return max(income, 0.0) * NO_STATEMENTS_COEFFICIENT
    raise ValueError(method)


def recalculation_required(statements_received_after_art359_p4_deadline: bool, document_under_art332_p3_pp1_available: bool) -> bool:
    """НК ст. 335 п. 4 части последние: резидент обязан пересчитать финансовую прибыль КИК или ПУ КИК при получении отчётности по п. 3 после срока по п. 4 ст. 359 и при наличии документа по пп. 1) п. 3 ст. 332
    (аудированной финансовой отчётности)."""
    return statements_received_after_art359_p4_deadline or document_under_art332_p3_pp1_available
