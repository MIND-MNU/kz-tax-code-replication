"""Недропользование, общие положения (НК ст. 753-756, глава 86)."""
from typing import Optional

SPECIAL_PAYMENTS = ('subscription_bonus', 'historic_costs', 'ant', 'royalty', 'psa_state_share', 'ndpi', 'excess_profit')   # ст. 753 п. 3 пп. 1)-7)
COMPLEX_PROVISIONS = ('305-5', '277-5', '280-5', '588-3-1-5', '743', '813-2-2', '814-2')   # ст. 756 п. 1
COMPLEX_EXTRA_4 = '306-1-1'     # ст. 756 п. 4 добавляет пп. 1) п. 1 ст. 306
COMPLEX_YEARS = 20


def ant_available(caspian_sector_fully: bool, top_depth_m: Optional[float] = None, bottom_depth_m: Optional[float] = None, top_at_least: bool = True) -> bool:
    """НК ст. 753 п. 5: АНН может исчисляться взамен платежа по возмещению исторических затрат, НДПИ и налога на сверхприбыль по контрактам на добычу или
    разведку и добычу углеводородов на участке недр, полностью расположенном в казахстанском секторе Каспийского моря, и (или) на участке с глубиной верхней
    точки залежей «не выше 4500 метров» и нижней точки «5000 метров и ниже». Р2-4-6: «не выше 4500»: вариант А (top_at_least=True, по умолчанию): верхняя точка
    залегает на глубине не менее 4500 м (выше отметки не лежит); вариант Б (False): глубина верхней точки не более 4500 м.
    Пример: верх 4600, низ 5200, не Каспий: вариант А да, вариант Б нет."""
    if caspian_sector_fully:
        return True
    if top_depth_m is None or bottom_depth_m is None:
        return False
    top_ok = top_depth_m >= 4500 if top_at_least else top_depth_m <= 4500
    return bool(top_ok and bottom_depth_m >= 5000)


def tax_law_year(year_of_obligation: int, contract_sign_year: Optional[int] = None, stable_by_art755: bool = False, party_or_operator: bool = True,
                 withheld_at_source: bool = False, complex_project_provision: bool = False, stability_year: Optional[int] = None) -> int:
    """НК ст. 754 п. 1, ст. 755 п. 1, ст. 756 п. 1: налоговое законодательство, по которому исчисляется обязательство: по умолчанию на момент возникновения
    обязательства. Исключения: (а) ст. 755 п. 1: режим соглашения о разделе продукции до 1.1.2009 или контракта, утверждённого Президентом, сохраняется для налогов,
    по которым стабильность прямо предусмотрена, только для сторон и операторов (год режима stability_year); налоги, удерживаемые у источника, всегда по
    праву момента возникновения; (б) ст. 756 п. 1: положения списка COMPLEX_PROVISIONS по сложным проектам - право на дату подписания контракта."""
    if withheld_at_source:
        return year_of_obligation
    if stable_by_art755 and party_or_operator and stability_year is not None:
        return stability_year
    if complex_project_provision and contract_sign_year is not None:
        return contract_sign_year
    return year_of_obligation


def cancelled_tax_continues(tax_cancelled: bool, contract_active: bool, stable_by_art755: bool = False, complex_project_not_onshore_gas: bool = False,
                            complex_provision: bool = False) -> bool:
    """НК ст. 755 п. 1 часть третья, ст. 756 п. 2: при отмене налога, предусмотренного стабильным режимом (ст. 755) или применяемого по праву на дату подписания
    контракта (ст. 756 п. 1, кроме газовых проектов на суше), недропользователь продолжает платить по прежнему праву до окончания срока контракта или изменения
    контракта по соглашению сторон."""
    if not tax_cancelled or not contract_active:
        return False
    return bool(stable_by_art755 or (complex_provision and complex_project_not_onshore_gas))


def complex_window(registration_year: int, contract_year: int, addendum_registration_year: Optional[int], export_start_year: int) -> Optional[tuple]:
    """НК ст. 756 п. 4: положения п. 5 ст. 277, п. 5 ст. 280, п. 5 ст. 305, пп. 1) п. 1 ст. 306, пп. 5) части первой п. 3 ст. 588, ст. 743, части второй п. 2 ст. 813,
    части второй ст. 814 применяются с даты регистрации контракта по сложному проекту, а по контрактам, заключённым до 31 декабря 2022 года, - с даты
    регистрации дополнения с новой редакцией по типовому контракту; до истечения 20 календарных лет с даты начала экспорта. Возвращает (первый год, последний год)
    с точностью до года (последний год: год начала экспорта + 20).
    Г2-10: контракт, заключённый до 2023 года, без дополнения: окна нет (None), complex_active даёт False. Пример: complex_window(2018, 2018, None, 2030) = None."""
    start = registration_year
    if contract_year < 2023:   # «до 31 декабря 2022 года» включительно: только с даты регистрации дополнения (Г2-10); без дополнения окно не открывается
        if addendum_registration_year is None:
            return None
        start = addendum_registration_year
    return start, export_start_year + COMPLEX_YEARS


def complex_active(year: int, window: Optional[tuple]) -> bool:
    if window is None:
        return False
    return window[0] <= year <= window[1]


def after_termination(termination_year: int, year: int, not_onshore_gas: bool = True) -> dict:
    """НК ст. 756 п. 3: при прекращении (в том числе досрочном) контракта по сложному проекту (кроме газовых проектов на суше) применяются последствия по контракту;
    налоги, не уплаченные из-за предоставленных по контракту освобождений и льгот, не доначисляются; после прекращения - право на дату возникновения обязательства,
    начиная с налогового периода, следующего за датой прекращения. Возвращает: доначислять ли льготы и по какому праву.
    К-3.1: исключение «(за исключением газовых проектов на суше)» стоит в первом предложении п. 3, второе («по таким контрактам») идёт за ним, а третье
    (право после прекращения) исключения не содержит. Поэтому для газового проекта на суше (not_onshore_gas=False): clawback=None (о доначислении п. 3 молчит,
    решают контракт и общие нормы), current_law считается так же, как у остальных сложных проектов. Тексты на двух языках построены одинаково."""
    return {'clawback': False if not_onshore_gas else None, 'current_law': year > termination_year}


def consortium_share(total_obligation: float, share: float, method: int) -> dict:
    """НК ст. 755 п. 3: простое товарищество (консорциум) по соглашению о разделе продукции: способ 1 - каждый участник исполняет только долю обязательства
    (оператор может от имени участника); способ 2 - оператор сводно по соглашению (если предусмотрено соглашением), налогоплательщик в формах - оператор.
    Возвращает сумму к уплате участником и плательщика в формах."""
    if method == 1:
        return {'participant_pays': total_obligation * share, 'payer_in_forms': 'участник'}
    if method == 2:
        return {'participant_pays': 0.0, 'payer_in_forms': 'оператор', 'operator_pays': total_obligation}
    raise ValueError(method)


def nonresident_extra(is_nonresident: bool) -> tuple:
    """НК ст. 754 п. 2: недропользователь-нерезидент дополнительно облагается по ст. 688-691 (раздел 15, исполнитель 3, пункт 8.5)."""
    return ('688', '689', '690', '691') if is_nonresident else ()


def outside_contract_regime_year(year_of_obligation: int) -> int:
    """НК ст. 754 п. 3: деятельность за рамками контракта облагается по праву на дату возникновения обязательства (льготный режим контракта не распространяется)."""
    return year_of_obligation


COMPLEX_COEFF = {'complex_onshore': 1.5, 'complex_offshore': 2.0}      # НК ст. 305 п. 5 (абзацы первый и второй)
COMPLEX_AMORT_CAP = {'I': 0.15, 'II': 0.375, 'III': 0.60, 'IV': 0.225}  # НК ст. 280 п. 5, таблица, графа 4


def complex_initial_cost(base_cost: float, project: str, year: int, window: Optional[tuple]) -> float:
    """НК ст. 277 п. 5: недропользователь по контракту на разведку и добычу или добычу углеводородов по сложным проектам (кроме газовых проектов на суше) определяет
    первоначальную стоимость активов в порядке ст. 277, «с применением соответствующего коэффициента, предусмотренного пунктом 5 статьи 305»: 1,5 по сложным проектам
    на суше, 2,0 по сложным морским. Действует в окне ст. 756 п. 4 (complex_window; вне окна коэффициента нет). project: 'ordinary', 'gas_onshore' (без коэффициента),
    'complex_onshore', 'complex_offshore'. Пример: стоимость 100, морской проект в окне: 200."""
    if project in ('ordinary', 'gas_onshore') or not complex_active(year, window):
        return max(base_cost, 0.0)
    return max(base_cost, 0.0) * COMPLEX_COEFF[project]


def complex_amortization(balance_end_of_period: float, chosen_rate: float, group: str, project: str, year: int, window: Optional[tuple]) -> float:
    """НК ст. 280 п. 5 (с особенностями п. 4 ст. 756): для сложных проектов (кроме газовых на суше) амортизация = норма из налогового регистра (не выше предельной: группа I 15%,
    II 37,5%, III 60%, IV 22,5%) x стоимостный баланс объекта группы I или группы (II-IV) на конец налогового периода. Вне окна complex_window или для иных проектов предельные нормы
    общей таблицы ст. 280 (не эта функция): ValueError. Пример: баланс 1 000, норма 50%, группа I, морской проект в окне: 150."""
    if project in ('ordinary', 'gas_onshore') or not complex_active(year, window):
        raise ValueError('ст. 280 п. 5 применяется только к сложным проектам (кроме газовых на суше) в окне ст. 756 п. 4')
    return max(balance_end_of_period, 0.0) * min(max(chosen_rate, 0.0), COMPLEX_AMORT_CAP[group])
