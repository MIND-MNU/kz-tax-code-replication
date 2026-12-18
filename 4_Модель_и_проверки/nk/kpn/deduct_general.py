"""КПН: общие положения о вычетах и отдельные виды вычетов (НК ст. 257-262)."""
from nk.ipn.params import Params

P = Params()
REPRESENTATION_LIMIT = 0.01      # ст. 262 п. 3: 1% расходов работодателя по доходам работников
AD_UNIT_MRP = 5                  # ст. 258 п. 7


def general_deduction(actual_expense: float, documented: bool, income_related: bool, capital: bool = False) -> float:
    """НК ст. 257 п. 1, 2, 4: вычету подлежат фактические расходы, связанные с деятельностью для получения дохода, при наличии документов;
    капитальные затраты (строительство, приобретение фиксированных активов) относятся на вычеты по ст. 275-282, а не здесь."""
    if capital or not documented or not income_related:
        return 0.0
    return actual_expense


def deduction_once(items: dict) -> float:
    """НК ст. 257 п. 8: одни и те же виды расходов, предусмотренные в нескольких статьях, вычитаются один раз (ключ расхода, значение сумма)."""
    return sum(items.values())


def fx_indexation_expense(amount_in_tenge_liability_change: float, payable_and_recognized_in_accounts: bool = True) -> float:
    """НК ст. 257 п. 7: корректировка (индексация) обязательства в теңге по курсу вычитается, если подлежит выплате и признаётся затратами (расходами)
    в бухгалтерском учёте (payable_and_recognized_in_accounts); относится к тому виду затрат (расходов), к которому отнесена в бухучёте, кроме случаев
    ст. 288 (не в составе курсовой разницы)."""
    return amount_in_tenge_liability_change if payable_and_recognized_in_accounts else 0.0


def inventory_method_change_deduction(negative_difference: float) -> float:
    """НК ст. 257 п. 11: вычету подлежит сумма отрицательной разницы при переходе на иной метод оценки запасов (ст. 248 для положительной разницы
    даёт доход). Пример: разница -2 000 000 тг: вычет 2 000 000, КПН (20%) меньше на 400 000."""
    return max(-negative_difference, 0.0) if negative_difference < 0 else 0.0


def penalty_deduction(amount: float, related_party_loan: bool = False, not_deductible_286: bool = False) -> float:
    """НК ст. 258 п. 3: вычет неустоек, кроме неустоек по займам между взаимосвязанными сторонами (вычет по ст. 263) и не относимых на вычеты
    по ст. 286."""
    return 0.0 if (related_party_loan or not_deductible_286) else amount


def vat_in_cost_kind(kind: str, used_for_income: bool = True, depreciable: bool = True) -> str:
    """НК ст. 259 п. 2-5: куда относится НДС, не разрешённый к зачёту. kind: 'unrealized_turnover' (ст. 482 п. 1, 489 п. 2 пп. 2), корректировки
    ст. 484 п. 2 пп. 1), 4)): п. 2, в стоимость приобретённых товаров (вычет через себестоимость, амортизацию); 'other' (ст. 488, 489 п. 2 пп. 3)): п. 3,
    вычет, если не в стоимости по бухучёту; 'adjustment' (п. 4): вычет в периоде корректировки, если товары использованы в деятельности на получение дохода (пп. 1)) и по вкладу в уставный капитал, кроме
    неамортизируемых (пп. 2)); неамортизируемые активы всегда 'initial_cost' (п. 5, проверяется раньше used_for_income); амортизируемые не для дохода 'cost' (п. 2 пп. 3)); 'nondepreciable' (п. 5): в первоначальную стоимость по ст. 253, 254.
    used_for_income относится только к пп. 1) п. 4; по вкладу в уставный капитал (пп. 2)) условия использования нет.
    Возвращает 'cost', 'deduction' или 'initial_cost'. Пример: НДС 1 600 000 по зданию в необлагаемом обороте (ст. 482 п. 1): 'cost'."""
    if kind == 'unrealized_turnover':
        return 'cost'
    if kind == 'other':
        return 'deduction'
    if kind == 'adjustment':
        if not depreciable:
            return 'initial_cost'              # п. 5: неамортизируемые активы (в т.ч. использованные не для облагаемого оборота, внесённые вкладом): в первоначальную стоимость по ст. 253, 254
        if not used_for_income:
            return 'cost'                      # п. 2 пп. 3): не для дохода: в стоимость
        return 'deduction'                     # п. 4 (условия выполнены): вычет в периоде корректировки
    if kind == 'nondepreciable':
        return 'initial_cost'
    raise ValueError(kind)


def natural_loss_deduction(actual_loss: float, norm_loss: float) -> float:
    """НК ст. 258 п. 1 пп. 1), 2): потери вычитаются в пределах нормативных технических потерь (естественная монополия) или норм естественной убыли."""
    return max(min(actual_loss, norm_loss), 0.0)


NPP_MIN_INCOME_MRP = 60_000        # приказ МНЭ от 12.07.2023 № 137 п. 1 пп. 1): доход свыше 60 000 МРП
NPP_MID_INCOME_MRP = 1_500_000     # пп. 1) не более 1 500 000 МРП, пп. 2) свыше
NPP_LIMIT_MID_MRP = 160            # пп. 1): 160 МРП на 1 января отчётного года
NPP_LIMIT_TOP_MRP = 4_400          # пп. 2): 4 400 МРП на 1 января отчётного года


def npp_limit(prev_year_income: float, mrp_prev_jan1: float, mrp: float = 4325) -> float:
    """Предельный размер обязательных членских взносов в НПП (НК ст. 258 п. 5 пп. 2), приказ МНЭ РК от 12.07.2023 № 137 п. 1).
    prev_year_income: совокупный годовой доход за год, предшествующий отчётному; пороги в МРП на 1 января того года (mrp_prev_jan1);
    предел в МРП на 1 января отчётного года (mrp). До 60 000 МРП включительно приказ предела не задаёт, обязательных взносов нет: 0.
    Пример на 2026: доход 2025 года 1 млрд тг, МРП на 01.01.2025 3 932: 254 323 МРП, предел 160 x 4 325 = 692 000."""
    income_mrp = prev_year_income / mrp_prev_jan1
    if income_mrp > NPP_MID_INCOME_MRP:
        return NPP_LIMIT_TOP_MRP * mrp
    if income_mrp > NPP_MIN_INCOME_MRP:
        return NPP_LIMIT_MID_MRP * mrp
    return 0.0


def membership_fees_deduction(paid: float, workers_avg: float, mrp: int = 4325, nap_limit: float = None, earlier: tuple = (), reading: str = 'A',
                              paid_npp: float = 0.0) -> float:
    """НК ст. 258 п. 5: членские взносы объединениям субъектов частного предпринимательства: не больше 1 МРП на одного работника по среднесписочной
    численности за год (пп. 1)); НПП в пределах предельного размера обязательных взносов (nap_limit, пп. 2)). Если nap_limit задан без paid_npp, paid целиком считается взносом НПП
    (прежнее поведение); иначе пп. 1) по paid и пп. 2) по paid_npp складываются.
    Ч. 2 п. 5: взносы, уплаченные в отчётном периоде за предыдущие периоды (earlier: кортежи (сумма, работников, МРП того периода)). Развилка Р-25: 'A' (по умолчанию) один предел
    пп. 1) на всё уплаченное в отчётном периоде (МРП и численность отчётного периода); 'B' предел по каждому периоду, за который уплачено.
    Пример: 20 работников, в 2026 уплачено 86 500 за 2025 и 86 500 за 2026: A вычет 86 500 (20 x 4 325); B 86 500 + предел 2025 года."""
    if nap_limit is not None and paid_npp == 0.0:
        return max(min(paid, nap_limit), 0.0)
    if reading == 'B':
        part1 = max(min(paid, workers_avg * mrp), 0.0) + sum(max(min(a, w * m), 0.0) for a, w, m in earlier)
    else:
        part1 = max(min(paid + sum(a for a, _, _ in earlier), workers_avg * mrp), 0.0)
    part2 = max(min(paid_npp, nap_limit), 0.0) if (nap_limit is not None and paid_npp) else 0.0
    return part1 + part2


def social_payments_deduction(paid: float, accrued: float) -> float:
    """НК ст. 258 п. 6: вычет отчислений в ГФСС, ФСМС и ОПВР: в сумме уплаченных, в пределах исчисленных (удержанных, начисленных)."""
    return max(min(paid, accrued), 0.0)


def ad_goods_deduction(book_value_per_unit: float, units: int, unit_price: float, p: Params = P) -> float:
    """НК ст. 258 п. 7: безвозмездно переданный рекламный товар вычитается по балансовой стоимости, если стоимость единицы не более 5 МРП."""
    return book_value_per_unit * units if unit_price <= AD_UNIT_MRP * p.mrp else 0.0


def per_diem_deduction(amount_decided: float, documented: bool = True) -> float:
    """НК ст. 260 п. 1 пп. 3): суточные в размере, установленном по решению налогоплательщика, без предела (у работника доход свыше 6 и 8 МРП
    за день, ст. 366 пп. 2) облагается ИПН): вычет полной суммы при наличии документов."""
    return amount_decided if documented else 0.0


def travel_deduction(fare: float, lodging: float, per_diem: float, visa: float = 0.0, documented: bool = True,
                     intra_city_fare: float = 0.0, disability_lodging: float = 0.0, inpatient: bool = False) -> float:
    """НК ст. 260 п. 1: проезд к месту командировки и обратно (кроме проезда в пределах одного населённого пункта), проживание, суточные,
    визы и страхование. Ч. 4: проживание и суточные при нетрудоспособности (disability_lodging) вычитаются, кроме случаев стационарного лечения
    командированного (inpatient=True)."""
    if not documented:
        return 0.0
    extra = 0.0 if inpatient else disability_lodging
    return (fare - intra_city_fare) + lodging + per_diem + visa + extra


def board_member_trip_deduction(fare: float, lodging: float, daily_money: float, visa: float = 0.0, documented: bool = True,
                                body_is_supreme: bool = False) -> float:
    """НК ст. 261 п. 1: поездки членов органа, не являющегося высшим органом управления (body_is_supreme=False): проезд, проживание, деньги за время
    поездки, визы: вычет при наличии документов."""
    return fare + lodging + daily_money + visa if (documented and not body_is_supreme) else 0.0


def representation_deduction(actual: float, worker_expenses_426: float, documented: bool = True) -> float:
    """НК ст. 262 п. 2-3: основания (приказ, смета, отчёт, документы) и предел 1% (п. 3) расходов работодателя по доходам работников (база: ст. 426 пп. 1))."""
    if not documented:
        return 0.0
    return max(min(actual, REPRESENTATION_LIMIT * worker_expenses_426), 0.0)


def vat_to_deduction(vat_not_credited: float, vat_in_cost_in_accounts: bool = False, kind: str | None = None, **kw) -> float:
    """НК ст. 259 п. 3: плательщик НДС вправе отнести на вычеты сумму НДС, не разрешённого к зачёту, если в бухучёте она не включена в стоимость.
    Если задан вид НДС kind (см. `vat_in_cost_kind`), немедленный вычет только при результате 'deduction' (п. 3, п. 4 при выполнении условий);
    при 'cost' и 'initial_cost' НДС входит в стоимость и вычитается через себестоимость или амортизацию (здесь 0). Ст. 259 п. 6 (НДС по недрам,
    ст. 314) вне модели (недропользование)."""
    if kind is not None and vat_in_cost_kind(kind, **kw) != 'deduction':
        return 0.0
    return 0.0 if vat_in_cost_in_accounts else vat_not_credited


def moral_damage_deduction(amount: float, moral: bool = False) -> float:
    """НК ст. 258 п. 8 пп. 1): возмещение вреда, причинённого жизни и здоровью физического лица, вычитается, за исключением морального вреда
    (moral=True: вычета нет)."""
    return 0.0 if moral else amount


# ---- М-1 часть 15: «неизвестно» в вычетах КПН (НК ст. 257-262) ----
from nk.core.tri import UNKNOWN, and3


def _unk(x) -> bool:
    return x is UNKNOWN or x is None


def _not3(x):
    """Отрицание с «неизвестно»: UNKNOWN остаётся UNKNOWN."""
    return UNKNOWN if _unk(x) else (not x)


def _gate(condition, value):
    """Вычет value при условии condition (True, False, UNKNOWN). Если условие не определено, но вычет равен нулю при любом исходе, ответ известен: 0."""
    if condition is True:
        return value
    if condition is False:
        return 0.0
    return 0.0 if value == 0 else UNKNOWN


def general_deduction_3vl(actual_expense, documented=UNKNOWN, income_related=UNKNOWN, capital=UNKNOWN):
    """Вариант general_deduction с «неизвестно» (М-1 часть 15): НК ст. 257 п. 1, 2, 4. Расход вычитается, если есть документы И он связан с получением
    дохода И он не капитальный (капитальные: ст. 275-282). Нет документов, нет связи или капитальный затрат: 0 даже при неизвестных остальных фактах.
    actual_expense не задан: UNKNOWN."""
    if _unk(actual_expense):
        return UNKNOWN
    return _gate(and3(documented, income_related, _not3(capital)), actual_expense)


def fx_indexation_expense_3vl(amount_in_tenge_liability_change, payable_and_recognized_in_accounts=UNKNOWN):
    """Вариант fx_indexation_expense с «неизвестно»: НК ст. 257 п. 7, признание в бухучёте не задано: UNKNOWN (кроме нулевой суммы)."""
    if _unk(amount_in_tenge_liability_change):
        return UNKNOWN
    return _gate(and3(payable_and_recognized_in_accounts), amount_in_tenge_liability_change)


def penalty_deduction_3vl(amount, related_party_loan=UNKNOWN, not_deductible_286=UNKNOWN):
    """Вариант penalty_deduction с «неизвестно»: НК ст. 258 п. 3. Вычет, если неустойка НЕ по займу между взаимосвязанными сторонами И
    не относится к невычитаемым по ст. 286. Любое установленное исключение даёт 0."""
    if _unk(amount):
        return UNKNOWN
    return _gate(and3(_not3(related_party_loan), _not3(not_deductible_286)), amount)


def moral_damage_deduction_3vl(amount, moral=UNKNOWN):
    """Вариант moral_damage_deduction с «неизвестно»: НК ст. 258 п. 8 пп. 1). Моральный вред не задан: UNKNOWN."""
    if _unk(amount):
        return UNKNOWN
    return _gate(_not3(moral), amount)


def board_member_trip_deduction_3vl(fare, lodging, daily_money, visa=0.0, documented=UNKNOWN, body_is_supreme=UNKNOWN):
    """Вариант board_member_trip_deduction с «неизвестно»: НК ст. 261 п. 1. Вычет при документах И органе, не являющемся высшим органом управления."""
    parts = (fare, lodging, daily_money, visa)
    if any(_unk(x) for x in parts):
        return UNKNOWN
    return _gate(and3(documented, _not3(body_is_supreme)), sum(parts))


def representation_deduction_3vl(actual, worker_expenses_426, documented=UNKNOWN):
    """Вариант representation_deduction с «неизвестно»: НК ст. 262 п. 2-3. Нет документов: 0. Расходы работодателя по ст. 426 пп. 1) не заданы:
    UNKNOWN, кроме случая actual <= 0 (предел не важен: вычет 0)."""
    if _unk(actual):
        return UNKNOWN
    if documented is False or actual <= 0:
        return 0.0
    if _unk(worker_expenses_426):
        return UNKNOWN
    return _gate(and3(documented), max(min(actual, REPRESENTATION_LIMIT * worker_expenses_426), 0.0))


def vat_to_deduction_3vl(vat_not_credited, vat_in_cost_in_accounts=UNKNOWN):
    """Вариант vat_to_deduction (без kind) с «неизвестно»: НК ст. 259 п. 3. Вычет, если НДС не включён в стоимость по бухучёту; не задано: UNKNOWN."""
    if _unk(vat_not_credited):
        return UNKNOWN
    return _gate(_not3(vat_in_cost_in_accounts), vat_not_credited)


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
_TF = (True, False)


def vat_in_cost_kind_3vl(kind: str, used_for_income=None, depreciable=None):
    """Вариант vat_in_cost_kind с «неизвестно»: НК ст. 259 п. 2-5. В основной функции по умолчанию товары использованы в деятельности на получение дохода и
    актив амортизируемый (итог 'deduction' для корректировки п. 4). Здесь оба признака не подставляются: для kind 'adjustment' исход известен, только если
    он один при всех значениях незаданных признаков (неамортизируемый актив: 'initial_cost' при любом использовании); для остальных видов признаки не нужны."""
    from nk.core.tri import by_cases3
    return by_cases3(vat_in_cost_kind, {'used_for_income': _TF, 'depreciable': _TF}, kind=kind, used_for_income=used_for_income, depreciable=depreciable)


def membership_fees_deduction_3vl(paid, workers_avg, mrp: int = 4325, nap_limit=UNKNOWN, earlier: tuple = (), reading: str = 'A', paid_npp: float = 0.0):
    """Вариант membership_fees_deduction с «неизвестно»: НК ст. 258 п. 5 пп. 1), 2). В основной функции предел обязательных взносов НПП по умолчанию None
    (взносов НПП нет, действует только предел пп. 1)). Здесь nap_limit=None значит то же, а неизвестный предел (UNKNOWN, по умолчанию) перебирается:
    None, 0 и без ограничения; исход известен, только если он один (например, ничего не уплачено)."""
    from nk.core.tri import by_cases3
    if _unk(paid) or _unk(workers_avg) or _unk(paid_npp):
        return UNKNOWN
    cases = {'nap_limit': (None, 0.0, float('inf'))} if nap_limit is UNKNOWN else {}
    return by_cases3(membership_fees_deduction, cases, paid=paid, workers_avg=workers_avg, mrp=mrp, nap_limit=nap_limit, earlier=earlier, reading=reading,
                     paid_npp=paid_npp)


def per_diem_deduction_3vl(amount_decided, documented=None):
    """Вариант per_diem_deduction с «неизвестно»: НК ст. 260 п. 1 пп. 3). В основной функции документы по умолчанию есть. Здесь не задано: UNKNOWN,
    кроме нулевой суммы (0 при любом ответе)."""
    from nk.core.tri import by_cases3
    if _unk(amount_decided):
        return UNKNOWN
    return by_cases3(per_diem_deduction, {'documented': _TF}, amount_decided=amount_decided, documented=documented)


def travel_deduction_3vl(fare, lodging, per_diem, visa: float = 0.0, documented=None, intra_city_fare: float = 0.0, disability_lodging: float = 0.0,
                         inpatient=None):
    """Вариант travel_deduction с «неизвестно»: НК ст. 260 п. 1, ч. 4. В основной функции документы по умолчанию есть, стационарного лечения
    командированного нет. Здесь оба признака не подставляются: документов нет: 0 при любом ответе о лечении; расходов при нетрудоспособности нет:
    признак лечения на сумму не влияет."""
    from nk.core.tri import by_cases3
    if any(_unk(x) for x in (fare, lodging, per_diem, visa, intra_city_fare, disability_lodging)):
        return UNKNOWN
    return by_cases3(travel_deduction, {'documented': _TF, 'inpatient': _TF}, fare=fare, lodging=lodging, per_diem=per_diem, visa=visa,
                     documented=documented, intra_city_fare=intra_city_fare, disability_lodging=disability_lodging, inpatient=inpatient)
