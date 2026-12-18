"""Пункт 11.42: формулы строк форм налоговой отчётности против норм кодекса (sources/forms/formy_nalogovoy_otchetnosti_rus.txt,
приказ МФ РК от 12.11.2025 № 695). Здесь только те формулы, которые считают иначе, чем модули nk/ или норма: «форма буквально» против «закон».
Номера строк форм и статьи НК указаны в docstring каждой функции; перечень всех сверенных строк: docs/v3/formy_vs_zakon.md."""

SIMPL_RATE_LAW_MIN, SIMPL_RATE_LAW_MAX = 0.02, 0.06     # НК ст. 726 ч. 1-2: 4% и не более чем на 50% вниз или вверх
SIMPL_RATES_FORM_910_01_G = (0.04, 0.08)                # форма 910.01, п. 16 пп. 2) графа G: «4 %, 8 %» и ставка маслихата


def ip_scale_law(x: float, mrp: int = 4325) -> float:
    """НК ст. 363 пп. 4): 10% до 230 000 МРП включительно, свыше: налог с 230 000 МРП + 15% с превышения."""
    t = 230000 * mrp
    return max(x, 0.0) * 0.10 if x <= t else t * 0.10 + (x - t) * 0.15


def ip_scale_form_literal(x: float) -> float:
    """Форма 220.00, п. 21 пп. 5): строка 220.01.056 I = 220.01.055 x 10%; строка 220.01.056 II = 220.01.055 x 15%; 220.01.056 = I + II.
    Буквально обе строки умножают всю строку 055 (разбиения по порогу в тексте формы нет): итог 25% дохода."""
    return max(x, 0.0) * (0.10 + 0.15)


def kpn_due_form(taxable: float, rate: float, foreign_credit: float = 0.0, withheld: float = 0.0, carried_withheld: float = 0.0) -> dict:
    """Форма 100.00 (100.01.057): исчисленный КПН = 056 - (057 I + II + III + IV + V), «если разница меньше ноля, указывается ноль»;
    НК ст. 345 п. 1 (формула «минус» без нуля), п. 4: переносится только положительная разница удержанного у источника над исчисленным;
    для зачёта иностранного налога (ст. 346) переноса нет; foreign_credit уже ограничен ст. 346 п. 3 ч. 2 пп. 3) (nk.kpn.payment.foreign_tax_credit: не больше налога РК с иностранного дохода), поэтому остаток зачёта возможен только при внутреннем убытке или уменьшениях. Возвращает due, перенос удержанного, потерянный остаток зачёта (в норме не урегулирован)."""
    raw = taxable * rate
    excess = raw - foreign_credit - withheld - carried_withheld
    if excess >= 0:
        return {'due': excess, 'carry_withheld': 0.0, 'foreign_credit_unused': 0.0}
    over = -excess
    # сначала погашается удержанное у источника (его перенос ст. 345 п. 4), остаток относится на зачёт иностранного налога
    carry = min(over, withheld + carried_withheld)
    return {'due': 0.0, 'carry_withheld': carry, 'foreign_credit_unused': over - carry}


def vat_additional_credit_law(accrued: float, credit_allowed: float, excess_start: float) -> float:
    """НК ст. 490 п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80%, нулевое и отрицательное значение не учитывается."""
    return max((accrued - credit_allowed - excess_start) * 0.8, 0.0)


def vat_additional_credit_form(sales_vat: float, import_vat: float, credit_allowed: float, excess_start: float) -> float:
    """Форма 300.00, строка 300.00.025 IV: (300.00.012 - 025 I - 027 I - 029 В) x 80%, где 300.00.012 = 001 В + 003 В + 010 + 011 включает НДС по импорту зачётом
    (строка 011), а 029 В равна тому же числу (пояснение: «сумма строки 300.03.001 В переносится в строки 300.00.011 и 300.00.029 В»). Импортный НДС в формуле
    взаимно уничтожается, результат равен ст. 490 п. 4 (НДСобл = налог с облагаемого оборота по реализации). Находка Н3.7-4 о расхождении снята для неотрицательной разницы; при отрицательной см. vat_additional_credit_form_literal (В3-55)."""
    accrued_total = sales_vat + import_vat              # строка 012 (без недропользователей, строка 010)
    return max((accrued_total - credit_allowed - excess_start - import_vat) * 0.8, 0.0)   # 029 В = 011


def vat_additional_credit_form_literal(sales_vat: float, import_vat: float, credit_allowed: float, excess_start: float) -> float:
    """В3-55: форма 300.00.025 IV буквально (файл форм строка 4809): (012 - 025 I - 027 I - 029 В) x 80% без оговорки ст. 490 п. 4 последний абзац
    («Полученное нулевое или отрицательное значение не учитывается»): результат может быть отрицательным. Строка 025 = сумма 025 I-IV (строка 4805).
    Пример: начислено 3 000 000, разрешённый зачёт 2 000 000, превышение на начало 4 000 000: закон 0, форма -2 400 000, 025 = 2 000 000 - 2 400 000 = -400 000."""
    return ((sales_vat + import_vat) - credit_allowed - excess_start - import_vat) * 0.8


def vat_credit_025_form_literal(sales_vat: float, import_vat: float, credit_allowed: float, excess_start: float) -> float:
    """Строка 300.00.025 буквально = 025 I (разрешённый зачёт) + 025 IV (буквально, может быть отрицательной)."""
    return credit_allowed + vat_additional_credit_form_literal(sales_vat, import_vat, credit_allowed, excess_start)


def vat_credit_025_law(sales_vat: float, credit_allowed: float, excess_start: float) -> float:
    return credit_allowed + vat_additional_credit_law(sales_vat, credit_allowed, excess_start)


def simplified_rate_ok_law(rate: float) -> bool:
    return SIMPL_RATE_LAW_MIN - 1e-12 <= rate <= SIMPL_RATE_LAW_MAX + 1e-12


def simplified_rate_ok_form(rate: float) -> bool:
    return any(abs(rate - r) < 1e-12 for r in SIMPL_RATES_FORM_910_01_G) or simplified_rate_ok_law(rate)


def transport_70_form_category(has_agri_producer_1: bool, agri_coop_2: bool) -> bool:
    """Форма 700.00, п. 6 строка G (отмечается только для производителей по пп. 1) п. 2 ст. 357) против НК ст. 566 п. 2 (уменьшение на 70% транспортного налога
    у производителей по пп. 1) и сельхозкооперативов по пп. 2))."""
    return has_agri_producer_1


def transport_70_law(has_agri_producer_1: bool, agri_coop_2: bool) -> bool:
    return has_agri_producer_1 or agri_coop_2


def property_rate_individual_business(variant: str = 'A') -> float:
    """Н3.7-10, развилка Р3.7-3: ставка налога на имущество физлица в предпринимательской деятельности без статуса ИП (НК ст. 601; форма 700.03 п. 31 пп. 5).
    А: 0,5% как у ИП (НК ст. 592 п. 2 пп. 1)); Б: 1,5% (НК ст. 592 п. 1, ставка по умолчанию)."""
    if variant not in ('A', 'B'):
        raise ValueError(variant)
    return 0.005 if variant == 'A' else 0.015


def vat_refund_rows_form_literal(row_ii: float, row_iii: float, row_iv: float, row_v: float, row_i: float = 0.0) -> dict:
    """Н3.7-8: форма 300.08, п. 53 пп. 3): 300.08.001 II «за исключением сумм, указанных в строках 300.09.001 I, III, IV и V». Формы 300.09 нет;
    при буквальном чтении вычитать нечего, строка II не очищена от III-V. По смыслу (300.08.001 I, III, IV, V) строка II без дублей."""
    gross_total = row_i + row_ii + row_iii + row_iv + row_v
    net_ii = max(row_ii - row_iii - row_iv - row_v - row_i, 0.0)
    return {'total_literal': gross_total, 'row_ii_net': net_ii, 'total_sense': row_i + net_ii + row_iii + row_iv + row_v}


def group_disposal_deduction(start_balance: float, disposal_price: float, group: str = 'II', variant: str = 'A') -> dict:
    """Н3.7-12, развилка Р3.7-4: форма 100.02.011 II = 006 II + 007 II + 008 II + 009 II + 010 II; НК ст. 276 п. 5, ст. 280 п. 2, ст. 282 п. 2.
    Выбыли все активы группы II-IV (кроме безвозмездной передачи): баланс на конец = начало - стоимость выбытия (ст. 279 п. 4-5);
    А (буквально): амортизация = норма x баланс на конец (ст. 280 п. 2) и сверх неё вычет всего баланса на конец (ст. 282 п. 2);
    Б (без повторного вычета): амортизация за этот период не начисляется на остаток, который вычитается целиком по ст. 282 п. 2.
    Возвращает вычет, остаток на начало следующего периода (ст. 276 п. 4: «положительное значение», минус не переносится) и превышение вычета над остатком."""
    from nk.kpn import fixed_assets as FA
    end = FA.balance_end(start_balance, 0.0, disposal_price)
    rest = FA.deduct_remaining_on_disposal(end, group=group, all_group_assets=True)
    dep = FA.depreciation(group, end) if variant == 'A' else 0.0
    total = dep + rest
    next_opening = max(end - dep - rest, 0.0)
    return {'balance_end': end, 'depreciation': dep, 'remaining_deduction': rest, 'total_deduction': total,
            'next_opening': next_opening, 'excess_over_balance': max(total - end, 0.0)}


# ---- В3-38: форма 270.02 (ИПН по декларации физлица), 220.01 (ИП на ОУР) против НК ст. 411, 412, 393 ----
def ipn_270_02_form_literal(prop_income: float, mrp: int = 4325, agent_income: float = 0.0) -> float:
    """Форма 270.02, строки 008, 009 (файл форм строки 4326-4331) буквально: 008 I = 001 (весь доход, порога нет), 008 II = 001 + 270.01.001 (опять весь доход
    вместе с доходом у агента), 009 = 008 I x 10% + 008 II x 15%. Порог 8 500 МРП в формулах не участвует: итог 25% всего дохода.
    Закон: НК ст. 412 п. 2, ст. 363 пп. 1): 10% до 8 500 МРП включительно, 15% с превышения. Пример: 10 000 000 -> форма 2 500 000, закон 1 000 000."""
    x = max(prop_income, 0.0)
    return x * 0.10 + (x + agent_income) * 0.15


def ipn_270_02_law(prop_income: float, mrp: int = 4325) -> float:
    """НК ст. 412 п. 2, ст. 363 пп. 1): 10% с суммы до 8 500 МРП включительно, 15% с превышения (без вычетов). Пример: 50 000 000: 3 676 250 + 1 985 625 = 5 661 875."""
    t = 8500 * mrp
    x = max(prop_income, 0.0)
    return x * 0.10 if x <= t else t * 0.10 + (x - t) * 0.15


def ipn_270_02_014_form_literal(s009: float, s010: float = 0.0, s011: float = 0.0, s012: float = 0.0, s013: float = 0.0, resident: bool = True) -> float:
    """Форма 270.02, строка 014 (файл форм строки 4337-4339) буквально: 014 I (резидент) = 009 - 010 - 011 - 012, 014 II (нерезидент) = 009 - 013, 014 = I + II,
    обе части берут весь 270.02.009 (по смыслу II от 009 III). Зачёт ст. 414 (013, КПН с дохода КИК из источников в РК) вычитается только в II.
    Закон: НК ст. 412 п. 3: зачёт по ст. 414 уменьшает ИПН и резидента. Пример: 009 = 1 000 000, 013 = 300 000: закон 700 000, форма (часть I резидента) 1 000 000;
    при буквальном сложении I + II (обе части берут весь 009) без зачётов 2 000 000 вместо 1 000 000. Параметр resident=False: только часть II."""
    part_i = s009 - s010 - s011 - s012
    part_ii = s009 - s013
    return part_i + part_ii if resident else part_ii


def ipn_270_02_014_form_resident_only(s009: float, s010: float = 0.0, s011: float = 0.0, s012: float = 0.0) -> float:
    """Форма 270.02.014 I для резидента (без части II): 009 - 010 - 011 - 012; зачёт ст. 414 (013) не вычитается. Пример: 009 = 1 000 000, 013 = 300 000: форма 1 000 000, закон 700 000."""
    return s009 - s010 - s011 - s012


def ipn_270_02_014_law(s009: float, s010: float = 0.0, s011: float = 0.0, s012: float = 0.0, s013: float = 0.0) -> float:
    """НК ст. 412 п. 3: ИПН к уплате = исчисленный - зачёт ст. 413 (010, 012) - ИПН у источника (011) - зачёт ст. 414 (013); не меньше нуля."""
    return max(s009 - s010 - s011 - s012 - s013, 0.0)


def ip_ucp_taxable_form_220(income: float, deductions: float, adj_288: float) -> dict:
    """Форма 220.01, строки 042-044 (файл форм строки 3452-3454): 043 = 020 - 041 (вычеты без корректировки), 044 (убыток) от 042 (с корректировкой), как в 100.00
    (строки 263-264) обе от 100.01.044. НК ст. 393 п. 2: облагаемый доход = доход - вычеты +(-) корректировка ст. 288. Пример: доход 50 000 000, вычеты 30 000 000,
    корректировка вычетов +5 000 000 (вычеты по ст. 288 уменьшены на 5 000 000, облагаемый доход растёт): закон 25 000 000 (ИПН 2 500 000), форма 20 000 000 (ИПН 2 000 000).
    adj_288: поправка к облагаемому доходу со знаком (плюс увеличивает)."""
    law = income - deductions + adj_288
    form = income - deductions
    return {'law': law, 'form': form, 'ipn_law': max(law, 0.0) * 0.10, 'ipn_form': max(form, 0.0) * 0.10}


def farm_income_form_920_literal(agri_sales: float = 0.0, processed_sales: float = 0.0, budget_funds: float = 0.0, debt_written_off: float = 0.0,
                                 gratuitous_property: float = 0.0, adjustments: float = 0.0) -> float:
    """Форма 920.00, строка 920.00.001 (файл форм строка 9527) буквально: только реализация сельхозпродукции и продуктов переработки, 001 А бюджетные средства;
    строки для доходов НК ст. 729 п. 3 (списание обязательств, безвозмездное имущество) в форме нет: debt_written_off и gratuitous_property не входят.
    Закон: nk.regimes.core.farm_income. Пример: списано обязательств 10 000 000: закон ИПН 50 000 (0,5%, ст. 730), по форме 0 (В3-36 п. 1)."""
    return max(agri_sales + processed_sales + budget_funds + adjustments, 0.0)


def sgd_form_220_020(income_001_019: float, adj_i: float = 0.0, adj_ii: float = 0.0, red_iii: float = 0.0, exempt_iv: float = 0.0,
                     stock_end_021_ii: float = 0.0, stock_in_021_iii: float = 0.0, literal: bool = True) -> float:
    """Форма 220.01, строка 220.01.020 (СГД; файл форм строка 3394, В3-47). Буквально: «сумма строк с 220.01.001 по 220.01.019 +(-) 220.01.020I - 220.01.021 II - 220.01.021 III»:
    вычитаются запасы на конец (021 II) и поступившие запасы и услуги (021 III) из раздела «Вычеты» (строки 3404-3408), корректировка ТЦО 020 II, уменьшение ст. 255 020 III
    и освобождённый доход 020 IV (строки 3396-3402) не участвуют. По образцу 100.01.021 (строка 197) верно: +(-) 020 I +(-) 020 II - 020 III - 020 IV (literal=False).
    Пример В3-47: доход 50 000 000, поступило 20 000 000, запасы на конец 8 000 000: буквально СГД 22 000 000, верно 50 000 000."""
    if literal:
        return income_001_019 + adj_i - stock_end_021_ii - stock_in_021_iii
    return income_001_019 + adj_i + adj_ii - red_iii - exempt_iv


def ip_ucp_taxable_220_sgd(income: float, stock_in: float, stock_end: float, stock_start: float = 0.0, literal: bool = True) -> dict:
    """В3-47: облагаемый доход ИП на ОУР и ИПН 10% (НК ст. 393 п. 1, ст. 257 п. 1): СГД минус вычет «себестоимость» 220.01.021 = начало - конец + поступило (строка 3404, при прочих строках 0).
    literal=True: СГД по строке 3394 буквально."""
    ded = stock_start - stock_end + stock_in
    sgd = sgd_form_220_020(income, stock_end_021_ii=stock_end, stock_in_021_iii=stock_in, literal=literal)
    taxable = max(sgd - ded, 0.0)
    return {'sgd': sgd, 'deduction_021': ded, 'taxable': taxable, 'ipn': taxable * 0.10}


def sgd_form_100_literal(domestic_income: float, foreign_income: float, rate: float = 0.20) -> dict:
    """В3-46: форма 100.01.021 (СГД, файл форм строка 197) = сумма строк с 100.01.001 по 100.01.020 +(-) 021 I-IV; строка 100.01.020 «носит справочный характер» (строка 196):
    итоги графы F формы 100.05 по кодам 2010-2190 уже перенесены в 001, 012, 019 (строки 428-430), и те же итоги идут в 020 (строка 431). Сумма строк 001-020
    считает иностранный доход дважды. НК ст. 237 (СГД это все доходы один раз). Пример: РК 100 000 000, иностранный (код 2010) 10 000 000: закон 110 000 000, форма 120 000 000,
    КПН 20% лишние 2 000 000 (для 220.01 ИПН 10% лишние 1 000 000, ставка 0.10)."""
    law = domestic_income + foreign_income
    form = law + foreign_income
    return {'law': law, 'form': form, 'extra_tax': (form - law) * rate}


# ---- В3-48, В3-50: форма 300.00 (доля облагаемого оборота) и 270.02 (дивиденды) против НК ст. 488, 411 п. 5, 412 п. 3 ----
def vat_credit_300_00(taxable: float, vat_for_credit: float, outside_rk: float = 0.0, exempt: float = 0.0,
                      art474_stock: float = 0.0, gambling: float = 0.0, special_regime: float = 0.0, lottery: float = 0.0,
                      literal: bool = True) -> dict:
    """Форма 300.00, п. 16 пп. 12), 14) (файл форм строки 4766, 4768): 006 = 001 А + 002 + 003 А + 004 + 005, 007 = (001 А + 002 + 003 А) / 006.
    В 006 входят только оборот вне РК (004, НК ст. 450 пп. 2)) и освобождённый (005, пп. 1)); НК ст. 488 п. 1: О общ = облагаемые + необлагаемые обороты, а необлагаемый оборот
    ст. 450 включает ещё остатки товаров ст. 474 (пп. 3)), игорный бизнес (пп. 4)), оборот по специальному налоговому режиму (пп. 5)), лотереи (пп. 6)): строк для них в 300.00 нет.
    Пример: облагаемый 60 000 000, игорный бизнес 40 000 000, НДС для зачёта 5 000 000: закон 60% и 3 000 000, форма 100% и 5 000 000."""
    others = outside_rk + exempt
    if not literal:
        others += art474_stock + gambling + special_regime + lottery
    total = taxable + others
    share = taxable / total if total else 1.0     # ст. 488 п. 1 ч. 5: нет оборота - зачёт целиком
    return {'share': share, 'allowed': vat_for_credit * share, 'not_allowed': vat_for_credit * (1 - share)}


def ipn_270_02_dividends(dividends_total: float, source_taxed: float = 0.0, art400_cut: float = 0.0, ded_applied: float = 0.0,
                         ded_not_applied: float = 0.0, foreign_credit: float = 0.0, art414_credit: float = 0.0,
                         source_ipn: float = 0.0, mrp: int = 4325, literal: bool = True, art409: bool = False) -> dict:
    """Форма 270.02 строки 024-028 (файл форм строки 4353-4364): 024 = I (вычеты агента) + II (не применённые агентом), 025 = 011 - 023 - 024, 028 = 026 - 027 (только иностранный налог).
    НК ст. 411 п. 5: вычитаются только вычеты, «примененные налоговым агентом»; ст. 412 п. 3: к уплате = исчисленный - зачёт ст. 413 - зачёт КПН ст. 414 - ИПН, исчисленный с доходов
    у источника выплаты, если они включены в облагаемую сумму. Шкала ст. 363 пп. 3): 5% до 230 000 МРП включительно, свыше: налог с 230 000 МРП + 15% с превышения.
    Пример 1: дивиденды у источника 10 000 000, удержано 500 000: закон 0, форма 500 000. Пример 2: не применённый агентом вычет 1 000 000: налог меньше на 50 000."""
    t = 230000 * mrp
    ded = ded_applied + (ded_not_applied if (literal or art409) else 0.0)   # art409: вариант Б развилки Р3.5-3 (НК ст. 409 п. 2)
    base = max(dividends_total - art400_cut - ded, 0.0)
    calc = base * 0.05 if base <= t else t * 0.05 + (base - t) * 0.15
    due = calc - foreign_credit
    if not literal:
        due -= art414_credit + source_ipn
    return {'base': base, 'calculated': calc, 'due': max(due, 0.0)}


def kpn_100_00_obligation(kpk_061: float, net_income_062: float, net_income_tax_063: float, literal: bool = True) -> dict:
    """Форма 100.00 п. 14 пп. 1), 2) (файл форм строки 105-106): 100.00.001 = сумма 100.01.061, 100.00.002 = сумма 100.01.062 (чистый доход, это база). 100.01.061 = 057 - 058 + 060 (строка 297),
    КПН на чистый доход 100.01.063 (НК ст. 689 п. 1, 15%; строки 299-303) в 061 не входит и в 100.00 не переносится. Закон: итог обязательства включает и 063.
    Пример: чистый доход 10 000 000, налог 1 500 000: форма 0 в строке исчисленного КПН, закон 1 500 000."""
    total = kpk_061 + (0.0 if literal else net_income_tax_063)
    return {'calculated_001': total, 'net_income_002': net_income_062}


def foreign_tax_credit_220_04(foreign_income: float, foreign_tax_paid: float, treaty_tax: float = None, mrp: int = 4325, literal: bool = True) -> dict:
    """Форма 220.04 графа G (файл форм строки 3589-3593, В3-58 п. 1; слова «по ставке, установленной статьей 357» в строке 3593): зачёт иностранного налога ИП «наименьшая из величин»: уплачено за рубежом, по договору,
    ИПН с иностранного дохода «по ставке, установленной статьей 357» (КПН 20%). НК ст. 413 п. 1: зачёт «в пределах» ИПН, ставки ст. 363 пп. 4): 10% до 230 000 МРП
    и 15% с превышения (иностранный доход считается отдельно, прочий доход не учитывается). В 270.09 (строка 4586) верно «статьёй 363».
    Пример: иностранный доход 10 000 000, иностранный налог 2 000 000: закон 1 000 000, форма 2 000 000, ИПН ниже на 1 000 000."""
    t = 230000 * mrp
    ipn = foreign_income * 0.10 if foreign_income <= t else t * 0.10 + (foreign_income - t) * 0.15
    cap = foreign_income * 0.20 if literal else ipn
    credit = min(foreign_tax_paid, cap, treaty_tax if treaty_tax is not None else foreign_tax_paid)
    return {'ipn_on_foreign': ipn, 'credit': credit, 'ipn_due_on_foreign': ipn - credit}


def fx_income_ipn(amount_fx: float, rate_day: float, rate_prev_day: float, rate_year_avg: float, variant: str = 'form_270_09', mrp: int = 4325) -> dict:
    """В3-59: пересчёт иностранного дохода в тенге и ИПН 10% (ниже 230 000 МРП; прочих доходов нет).
    'law_270_09': НК ст. 405 п. 3, ст. 382 п. 7: среднеарифметический официальный курс за календарный год (форма 270.09 графа F, строка 4581, берёт «рыночный курс ... в последний
    рабочий день, предшествующий дате совершения операции» = 'form_270_09': rate_prev_day). Доход ИП на ОУР (220.04 графа F, строка 3588): 'ip_A' официальный курс на дату операции
    (НК ст. 220 п. 1, специальная норма учёта ИП), 'ip_B' среднегодовой (ст. 405 п. 1 пп. 2), п. 3), 'form_220_04' курс предыдущего рабочего дня (не совпадает ни с А, ни с Б).
    Пример 270.09: 10 000 долларов, курс предыдущего дня 500, среднегодовой 470: закон 470 000, форма 500 000. Пример ИП: курс дня 500, предыдущего дня 498, среднегодовой 470:
    А 500 000, форма 498 000, Б 470 000."""
    rate = {'form_270_09': rate_prev_day, 'law_270_09': rate_year_avg, 'ip_A': rate_day, 'ip_B': rate_year_avg, 'form_220_04': rate_prev_day}[variant]
    income = amount_fx * rate
    t = 230000 * mrp
    ipn = income * 0.10 if income <= t else t * 0.10 + (income - t) * 0.15
    return {'income': income, 'ipn': ipn}


def ip_mfca_220_08_ipn(consulting_income: float, literal: bool = True) -> float:
    """В3-57 п. 1: форма 220.08 (файл форм строка 3672) освобождает доходы ИП от ИПН «в соответствии с пунктами 3, 4 и 7 статьи 6 Конституционного закона» о МФЦА, но п. 3, 4 освобождают
    только от корпоративного подоходного налога участников Центра (юридических лиц, ст. 1 пп. 5)), ИПН освобождают п. 6 (иностранные работники) и п. 7 (прирост стоимости, дивиденды).
    Пример: ИП, консалтинг 10 000 000: закон ИПН 10% = 1 000 000 (ниже 230 000 МРП), форма 0 (доход в разделах 42, 43, 45 формы 220.08)."""
    return 0.0 if literal else consulting_income * 0.10
