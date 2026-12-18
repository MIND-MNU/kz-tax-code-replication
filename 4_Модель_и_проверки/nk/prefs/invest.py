"""Соглашения об инвестициях, об инвестиционных обязательствах, о переработке ТПИ (НК ст. 736, 737, 744, 745)."""
from typing import Optional

TERM_LAND_YEARS = 10      # ст. 736 п. 3 пп. 2)
TERM_PROPERTY_YEARS = 8   # ст. 736 п. 3 пп. 3)
TERM_NEW_KPN_YEARS = 10   # ст. 736 п. 4 пп. 1)
TERM_EXPAND_KPN_YEARS = 3 # ст. 736 п. 4 пп. 2), 3)
MAX_TERM = 10             # ст. 736 п. 5


def is_investment_agreement_holder(agreement_with_tax_prefs: bool, implements_priority_project: bool) -> bool:
    """НК ст. 736 п. 1 пп. 1), 2): юрлицо с соглашением об инвестициях, предусматривающим преференции, реализует проект по приоритетному виду деятельности."""
    return bool(agreement_with_tax_prefs and implements_priority_project)


def kpn_term(kind: str, agreement_year: int, commissioning_year: Optional[int] = None, ten_calendar_years: bool = False) -> tuple:
    """НК ст. 736 п. 4: предельный срок КПН-преференции (первый год, последний год включительно).
    new (пп. 1)): с 1 января года заключения, не более 10 последовательных лет, считая с 1 января следующего года: (заключения, заключения + 10).
    expand (пп. 2)): с 1 января года, следующего за годом ввода последнего актива, не более 3 лет с 1 января того же года: (ввод + 1, ввод + 3).
    staged (пп. 3)): то же отдельно по каждому активу (commissioning_year: год ввода данного актива).
    Р2-4-4: буквально 10 лет с 1 января следующего года плюс год заключения = 11 календарных лет (по умолчанию, вариант А); ten_calendar_years=True:
    всего 10 календарных лет, как в п. 5 (вариант Б)."""
    if kind == 'new':
        return agreement_year, agreement_year + (TERM_NEW_KPN_YEARS - 1 if ten_calendar_years else TERM_NEW_KPN_YEARS)
    if kind in ('expand', 'staged'):
        if commissioning_year is None:
            raise ValueError('нужен год ввода актива')
        return commissioning_year + 1, commissioning_year + TERM_EXPAND_KPN_YEARS
    raise ValueError(kind)


def land_term(agreement_year: int, agreement_month: int) -> tuple:
    """НК ст. 736 п. 3 пп. 2): земельный налог: с 1 числа месяца заключения, не позднее 10 последовательных лет с 1 января следующего года.
    Возвращает (первый год, месяц начала, последний год)."""
    return agreement_year, agreement_month, agreement_year + TERM_LAND_YEARS


def property_term(first_asset_year: int, first_asset_month: int) -> tuple:
    """НК ст. 736 п. 3 пп. 3): налог на имущество: с 1 числа месяца учёта первого актива в основных средствах, не позднее 8 лет с 1 января следующего года."""
    return first_asset_year, first_asset_month, first_asset_year + TERM_PROPERTY_YEARS


def term_cap(category_years: int) -> int:
    """НК ст. 736 п. 5: срок инвестиционных преференций по категории инвестирования (по стоимости проекта и виду деятельности), но не более 10 лет."""
    return min(category_years, MAX_TERM)


def capped_end_year(start_year: int, start_month: int, end_year: int, reading: str = 'A') -> tuple:
    """НК ст. 736 п. 3 пп. 2), 3), п. 5: срок земли (до 10 последовательных лет с 1 января следующего года) и имущества (до 8) начинается с 1 числа месяца,
    поэтому от начала до конца последнего года больше 10 (8) лет, а п. 5: срок инвестиционных преференций «не более 10 лет». Р2-4-17.
    Вариант А (по умолчанию): конец по п. 3 (end_year), п. 5 общий предел не сокращает. Вариант Б: общий срок не более 10 лет от начала:
    земля с 05.2026 заканчивается 30.04.2036. Возвращает (последний год, последний месяц включительно)."""
    if reading == 'B' and end_year - start_year >= MAX_TERM:
        return _end_by_months(start_year, start_month, MAX_TERM)     # 10 полных лет с 1 числа месяца начала; при начале с 1 января конец 31 декабря start_year + 9
    return end_year, 12


def _end_by_months(start_year: int, start_month: int, years: int) -> tuple:
    """Последний (год, месяц) срока из years полных лет, начатого 1 числа месяца start_month года start_year."""
    total = (start_year * 12 + start_month - 1) + years * 12 - 1
    return total // 12, total % 12 + 1


def _share(year: int, start_ym: tuple, end_ym: tuple) -> float:
    """Доля года year между 1 числом месяца start_ym и концом месяца end_ym (оба включительно): (год, месяц)."""
    (sy, sm), (ey, em) = start_ym, end_ym
    if year < sy or year > ey:
        return 0.0
    first = sm if year == sy else 1
    last = em if year == ey else 12
    return max(last - first + 1, 0) / 12


def payable(kpn_assessed_project: float, land_tax: float, property_tax: float, year: int, kpn_term_: tuple,
            land_term_: tuple, prop_term_: tuple, leased_out: bool = False, reading: str = 'A',
            other_kpn_reductions_claimed: float = 0.0, category_years: Optional[int] = None) -> dict:
    """НК ст. 736 п. 2, 3, 5, 7: КПН по проекту уменьшается на 100% в сроке п. 4 (целыми годами); земельный налог (коэфф. 0) и налог на имущество (ставка 0) - в сроках п. 3
    с 1 числа месяца (land_term_ = (первый год, месяц начала, последний год), property_term_ то же): в первом году доля месяцев с месяца начала до конца года,
    в последнем весь год; не по объектам, переданным в пользование, доверительное управление или аренду (часть вторая п. 2).
    Пример: соглашение в мае 2026, земельный налог 1 200 000 за год: преференция 800 000, к уплате 400 000 (8 месяцев май-декабрь).
    п. 5 (reading, Р2-4-17): А срок по п. 3 (10 лет с 1 января следующего года), Б общий предел 10 лет от начала (конец земли 30.04.2036).
    category_years: срок по категории инвестирования (п. 5), не более 10 лет: сокращает сроки КПН (годы), земли и имущества (месяцы от начала); None: категория не задана.
    п. 7: держатель соглашения не вправе применять другие уменьшения КПН (любые), пониженные ставки и коэффициенты по налогу на имущество и земельному налогу:
    other_kpn_reductions_claimed - сумма других уменьшений КПН, заявленных держателем: не принимается (поле report 'rejected_other_kpn')."""
    k_last = kpn_term_[1]
    ly, lm = capped_end_year(land_term_[0], land_term_[1], land_term_[2], reading)
    py, pm = capped_end_year(prop_term_[0], prop_term_[1], prop_term_[2], reading)
    if category_years is not None:     # п. 5: срок по категории инвестирования (не более 10 лет): от начала срока
        cy = min(category_years, MAX_TERM)
        k_last = min(k_last, kpn_term_[0] + cy - 1)
        ly, lm = min((ly, lm), _end_by_months(land_term_[0], land_term_[1], cy))
        py, pm = min((py, pm), _end_by_months(prop_term_[0], prop_term_[1], cy))
    in_k = kpn_term_[0] <= year <= k_last
    k_land = 0.0 if leased_out else _share(year, (land_term_[0], land_term_[1]), (ly, lm))
    k_prop = 0.0 if leased_out else _share(year, (prop_term_[0], prop_term_[1]), (py, pm))
    return {'kpn': 0.0 if in_k else kpn_assessed_project,
            'land_tax': land_tax * (1 - k_land),
            'property_tax': property_tax * (1 - k_prop),
            'rejected_other_kpn': other_kpn_reductions_claimed}


def stable_rate(rate_at_signing: float, rate_now: float, always_signing: bool = False, kind: str = 'rate', holder: bool = True,
                in_pref_term: bool = True, leased_out: bool = False, early_terminated: bool = False) -> float:
    """НК ст. 736 п. 2 пп. 4), п. 8: при увеличении коэффициентов и ставок земельного налога и налога на имущество берутся значения на дату заключения.
    При снижении п. 8 молчит: берётся текущая (меньшая). Это Р2-4-3. Вариант А (по умолчанию): при снижении текущая; вариант Б (always_signing=True): на дату заключения всегда.
    kind: 'rate' (коэффициент, ставка земельного налога и налога на имущество, прежнее поведение) или 'kpn_reduction' (размер уменьшения КПН):
    п. 8 для КПН стабилизирует любое «изменение размера уменьшения», не только увеличение: всегда значение на дату заключения при обоих вариантах Р2-4-3.
    Стабильности нет (действует rate_now), если: holder=False (не лицо по п. 1 пп. 1), 2): соглашение по Предпринимательскому кодексу с преференциями и
    проект по приоритетному виду, см. is_investment_agreement_holder; п. 2 «при соблюдении условий, предусмотренных пунктом 1»); in_pref_term=False
    (год вне срока преференции п. 3-5: п. 2 пп. 4) «до даты окончания сроков преференций»); leased_out=True для kind='rate' (п. 2 ч. 2: пп. 2), 3) не
    применяются при передаче объекта в пользование, доверительное управление или аренду); early_terminated=True (п. 9: гарантия стабильности
    аннулируется с даты заключения). Умолчания дают прежний результат."""
    if kind not in ('rate', 'kpn_reduction'):
        raise ValueError(f"kind: 'rate' или 'kpn_reduction', получено {kind!r}")
    if not holder or not in_pref_term or early_terminated or (leased_out and kind == 'rate'):
        return rate_now                                   # ст. 736 п. 1, п. 2 пп. 4), ч. 2, п. 3-5, п. 9: стабильности нет
    if kind == 'kpn_reduction':
        return rate_at_signing                            # ст. 736 п. 8: «либо изменение размера уменьшения» - любое изменение
    return rate_at_signing if (always_signing or rate_now > rate_at_signing) else rate_now


def back_years(signing_year: int, termination_year: int) -> list:
    """НК ст. 736 п. 9: при досрочном прекращении преференции аннулируются с даты заключения; дополнительная отчётность (30 календарных дней: процедура)
    за периоды от заключения до расторжения включительно."""
    return list(range(signing_year, termination_year + 1))


# --- ст. 737 ---
def is_commodity_producer(own_goods_income: float, total_income_prev_year: float) -> bool:
    """НК ст. 737 п. 1 пп. 2) часть вторая: не менее 70% совокупного годового дохода за год перед подачей заявки - доход от товаров собственного производства
    либо добытых и (или) переработанных полезных ископаемых."""
    return total_income_prev_year > 0 and own_goods_income / total_income_prev_year >= 0.70


def is_inv_obligations_holder(agreement_with_government: bool, own_goods_income: float, total_income_prev_year: float, hydrocarbons_or_refiner: bool,
                              large_or_medium: bool, excisable_producer: bool, special_regime: bool) -> bool:
    """НК ст. 737 п. 1 пп. 1)-5): соглашение с Правительством; товаропроизводитель, кроме добывающих углеводороды и производителей нефтепродуктов;
    крупный или средний бизнес; нет производства подакцизных; нет спецрежима."""
    return bool(agreement_with_government and not hydrocarbons_or_refiner and is_commodity_producer(own_goods_income, total_income_prev_year)
                and large_or_medium and not excisable_producer and not special_regime)


STABLE_YEARS = 10
CURRENT_REGIME_TAXES = ('vat', 'excise', 'environment_fee', 'ipn', 'kpn_withheld_at_source')   # п. 3
# НК ст. 201 п. 1 (sources/nk/st_0201.txt строки 3-25): налоги и платежи в бюджет, кроме названных в ст. 737 п. 3
STABLE_REGIME_TAXES = ('kpn', 'property', 'land', 'transport', 'social', 'rent_export', 'subsoil', 'gambling',
                       'state_duty', 'fees', 'land_fee', 'natural_resources_fee', 'outdoor_ad_fee', 'radio_spectrum_fee',
                       'telecom_fee', 'digital_mining_fee')
REPORT_DAYS_737 = 30      # ст. 737 п. 4 ч. 2: не позднее тридцати календарных дней с даты расторжения


def regime_year(tax: str, agreement_year: int, year: int, early_terminated: bool = False, terminated_year: Optional[int] = None,
                financed_share: float = 0.0, holder: bool = True, abolished_after_signing: bool = False,
                abolished_reading: str = 'A', contract_kind: str = 'agreement', contract_end_year: Optional[int] = None,
                termination_date=None, with_report_deadline: bool = False):
    """НК ст. 737 п. 2-4: год налогового режима, по которому считается налог за год year. Гарантия стабильности: режим на момент заключения в течение
    10 лет с 1 января года заключения (п. 2). п. 3: НДС, акциз, плата за негативное воздействие, ИПН и КПН у источника: режим на момент возникновения
    обязательства. п. 4: досрочное прекращение: гарантия аннулируется с даты заключения; при финансировании не менее 90% суммы только с 1 января года
    прекращения. п. 5 (отменённые налоги платятся по режиму заключения) в расчёт ставки не входит.
    К-3.10: при досрочном прекращении с финансированием не менее 90% год прекращения (terminated_year) обязателен: без него п. 4 ч. 3 («аннулируется с 1 января
    года, в котором прекращено действие соглашения») не применить; раньше в таком вызове гарантия не аннулировалась вовсе. Теперь ValueError.
    tax: код налога или платежа из CURRENT_REGIME_TAXES (п. 3) или STABLE_REGIME_TAXES (ст. 201 п. 1); иное -> ValueError (опечатка не должна молча
    ставить налог п. 3 под гарантию).
    п. 2 «в течение десяти лет, начиная с 1 января года, в котором заключено такое соглашение»: до года заключения гарантии нет, режим года year.
    holder: лицо по п. 1 пп. 1)-5) (факт от is_inv_obligations_holder); False: гарантии нет, режим года year.
    п. 5: abolished_after_signing=True: налог отменён после заключения, уплата по режиму заключения, в том числе для налогов п. 3 (п. 5 ими не
    ограничен). Срок п. 5 в норме не назван: abolished_reading 'A' (по умолчанию) в пределах десяти лет гарантии п. 2, 'B' без предела.
    ст. 837 п. 1 пп. 1), 2): contract_kind='invest_contract' (инвестиционный контракт по инвестиционному приоритетному проекту, заключённый до
    1 января 2026 года): гарантия стабильности до истечения срока контракта (contract_end_year, последний год включительно, обязателен) вместо десяти
    лет; перечень п. 3 применяется и к контракту (допущение: условия контрактов в sources нет). contract_kind='agreement' (по умолчанию): соглашение ст. 737
    (ст. 837 п. 2: соглашения до 2026 года сохраняют ту же гарантию). Иное значение -> ValueError.
    п. 4 ч. 2: with_report_deadline=True (нужны early_terminated и termination_date): возвращает (год режима, срок дополнительной отчётности) - дата
    расторжения + 30 календарных дней, с переносом с нерабочего дня (ст. 64 п. 2 ч. 2, nk.core.calendar.next_workday). termination_date без terminated_year
    задаёт и год прекращения."""
    if tax not in CURRENT_REGIME_TAXES and tax not in STABLE_REGIME_TAXES:
        raise ValueError(f'tax: один из {CURRENT_REGIME_TAXES + STABLE_REGIME_TAXES}, получено {tax!r}')
    if contract_kind not in ('agreement', 'invest_contract'):
        raise ValueError(f"contract_kind: 'agreement' или 'invest_contract', получено {contract_kind!r}")
    if abolished_reading not in ('A', 'B'):
        raise ValueError(f"abolished_reading: 'A' или 'B', получено {abolished_reading!r}")
    if termination_date is not None and terminated_year is None:
        terminated_year = termination_date.year
    deadline = None
    if with_report_deadline:
        if not early_terminated or termination_date is None:
            raise ValueError('срок дополнительной отчётности (НК ст. 737 п. 4 ч. 2): нужны early_terminated=True и termination_date')
        import datetime as _dt
        from nk.core.calendar import next_workday
        deadline = next_workday(termination_date + _dt.timedelta(days=REPORT_DAYS_737))   # ст. 737 п. 4 ч. 2, ст. 64 п. 2 ч. 2
    r = _regime_year(tax, agreement_year, year, early_terminated, terminated_year, financed_share, holder, abolished_after_signing,
                     abolished_reading, contract_kind, contract_end_year)
    return (r, deadline) if with_report_deadline else r


def _regime_year(tax, agreement_year, year, early_terminated, terminated_year, financed_share, holder, abolished_after_signing,
                 abolished_reading, contract_kind, contract_end_year) -> int:
    if not holder or year < agreement_year:          # ст. 737 п. 1; п. 2 «начиная с 1 января года, в котором заключено»
        return year
    if contract_kind == 'invest_contract':
        if contract_end_year is None or agreement_year >= 2026:
            raise ValueError('НК ст. 837 п. 1: инвестиционный контракт до 1 января 2026 года, нужен contract_end_year')
        last = contract_end_year                     # ст. 837 п. 1: «до истечения его срока действия»
    else:
        last = agreement_year + STABLE_YEARS - 1     # ст. 737 п. 2: десять лет с 1 января года заключения
    p5 = abolished_after_signing and (abolished_reading == 'B' or year <= last)
    if not p5 and (tax in CURRENT_REGIME_TAXES or year > last):
        return year
    annulled_from = None
    if early_terminated:
        if financed_share >= 0.90:
            if terminated_year is None:
                raise ValueError('нужен terminated_year: НК ст. 737 п. 4 ч. 3, гарантия аннулируется с 1 января года прекращения соглашения')
            annulled_from = terminated_year
        else:
            annulled_from = agreement_year            # п. 4 ч. 1: с даты заключения
    if annulled_from is not None and year >= annulled_from:
        return year
    return agreement_year                             # п. 2 гарантия; п. 5 отменённый налог по режиму заключения


# --- ст. 744, 745 ---
def is_solid_minerals_holder(agreement_with_tax_prefs: bool, excisable_producer: bool, special_regime: bool) -> bool:
    """НК ст. 744 п. 1 пп. 1)-3)."""
    return bool(agreement_with_tax_prefs and not excisable_producer and not special_regime)


def solid_term(kind: str, agreement_year: int, agreement_month: int = 1, first_asset_year: Optional[int] = None,
               first_asset_month: Optional[int] = None, agreement_end_year: Optional[int] = None) -> tuple:
    """НК ст. 745 п. 2-4: kpn: (заключения, заключения + 10); land: (год, месяц, заключения + 10) с 1 числа месяца заключения;
    property: с 1 числа месяца учёта первого актива, не позднее 8 лет: (ввод, ввод + 8); с first_asset_month (Г2-7, п. 4): (год, месяц, последний год).
    п. 2-4 «заканчивается не позднее»: это предел; соглашение может установить более короткий срок. agreement_end_year: последний год срока
    преференции по соглашению (факт передаёт вызывающий); последний год = min(предел, agreement_end_year). None: соглашение срока короче предела не
    устанавливает (прежний результат). Пример: соглашение 2026 года со сроком до 2030 года: kpn (2026, 2030)."""
    if kind == 'kpn':
        last = agreement_year + 10
    elif kind == 'land':
        last = agreement_year + 10
    elif kind == 'property':
        if first_asset_year is None:
            raise ValueError('год учёта первого актива')
        last = first_asset_year + 8
    else:
        raise ValueError(kind)
    if agreement_end_year is not None:
        last = min(last, agreement_end_year)      # ст. 745 п. 2-4: «не позднее» - предел, соглашение может дать меньше
    if kind == 'kpn':
        return agreement_year, last
    if kind == 'land':
        return agreement_year, agreement_month, last
    if first_asset_month is not None:
        return first_asset_year, first_asset_month, last
    return first_asset_year, last


def solid_annul_from(financed_share: float, signing_year: int, termination_year: int, reading: str = 'A') -> int:
    """НК ст. 744 п. 2: досрочное прекращение: преференции аннулируются с даты заключения; при финансировании не менее 90% суммы по кодексу о недрах -
    с 1 января года прекращения. В части третьей назван «договор об инвестиционных обязательствах» (ошибка текста, Н2-4-2).
    Развилка Р2-4-2а (А2-5): 'A' (по умолчанию) по смыслу: исключение части третьей применяется к соглашению о переработке ТПИ; 'B' буквально: исключение относится к другому институту
    (ст. 734, 737, 837), к этому соглашению не применяется, аннулирование всегда с даты заключения."""
    if reading == 'B':
        return signing_year
    return termination_year if financed_share >= 0.90 else signing_year


def solid_payable(land_tax: float, property_tax: float, year: int, agreement_year: int, agreement_month: int,
                  first_asset_year: Optional[int] = None, first_asset_month: int = 1, leased_out: bool = False,
                  lease_reading: str = 'A', agreement_provides_prefs: bool = True, excisable_producer: bool = False,
                  special_regime: bool = False, land_used_for_agreement: bool = True, property_used_for_agreement: bool = True,
                  early_terminated: bool = False, financed_share: float = 0.0, termination_year: Optional[int] = None,
                  annul_reading: str = 'A', land_owned_from_month: int = 1, land_owned_to_month: int = 12) -> dict:
    """НК ст. 745 п. 1 пп. 2), 3), п. 3, 4 (Г2-7): земельный налог с коэффициентом 0 по участкам соглашения о переработке ТПИ с 1 числа месяца заключения до 31 декабря
    года (заключения + 10); налог на имущество со ставкой 0 с 1 числа месяца учёта первого актива в основных средствах до 31 декабря года (учёта + 8). Доля месяцев
    льготы как в payable. Пример: соглашение в апреле 2026, земельный налог 1 200 000 за год: к уплате 300 000; первый актив учтён в сентябре 2027, налог на
    имущество 800 000 за год: 2027: 533 333,33; 2035: 0; 2036: 800 000. Нет учтённого актива (first_asset_year None): налог на имущество без льготы.
    Объекты, переданные в пользование, аренду: льгота как в payable (leased_out) не применяется (ст. 745 п. 1 говорит «используемым для реализации соглашения»).
    Развилка Р3.9-К745 (К-3.11): в ст. 745 нет оговорки ст. 736 п. 2 ч. 2 («не применяются в случаях передачи объектов налогообложения в пользование,
    доверительное управление или аренду»). lease_reading='A' (по умолчанию, прежнее поведение): переданный в аренду объект не считается используемым для
    реализации соглашения, льготы нет; 'B': запрета в ст. 745 нет, объект, переданный в аренду и по-прежнему используемый для реализации соглашения, льготу сохраняет
    (leased_out не действует). Пример: соглашение в апреле 2026, участок сдан в аренду, земельный налог за 2027 год 1 200 000: А 1 200 000, Б 0.
    Налог на имущество (ст. 745 п. 4, ст. 744 п. 1 пп. 1)): срок с месяца учёта первого актива, но не раньше месяца заключения соглашения: до соглашения
    лица, заключившего соглашение, нет, преференция соглашения не действует (актив учтён в январе 2026, соглашение в апреле 2026: льгота с апреля).
    Льготы нет совсем (оба налога в полной сумме), если: agreement_provides_prefs=False (ст. 745 п. 1 «может предусматривать», ст. 744 п. 1 пп. 1):
    соглашение с уполномоченным органом по Кодексу о недрах, предусматривающее преференции), excisable_producer или special_regime (ст. 744 п. 1 пп. 2), 3);
    статус проверяет is_solid_minerals_holder); досрочное прекращение (ст. 744 п. 2, early_terminated, financed_share, termination_year, annul_reading
    как в solid_annul_from): за годы не раньше года аннулирования. land_used_for_agreement=False, property_used_for_agreement=False (ст. 745 п. 1 пп. 2), 3)
    «используемым для реализации соглашения»): льготы нет по этому налогу.
    Неполный период владения участком (ст. 583 п. 3, ст. 584 п. 2): land_tax исчислен за месяцы land_owned_from_month..land_owned_to_month года year
    (по умолчанию весь год); льгота: доля этих месяцев, попавших в срок п. 3. Пример: участок получен в июне 2026, налог 700 000 за июнь-декабрь,
    соглашение в апреле 2026: к уплате 0 (при владении весь год 175 000)."""
    if lease_reading not in ('A', 'B'):
        raise ValueError(lease_reading)
    if not (1 <= land_owned_from_month <= land_owned_to_month <= 12):
        raise ValueError('land_owned_from_month, land_owned_to_month: месяцы 1-12, начало не позже конца')
    if lease_reading == 'B':
        leased_out = False
    full = {'land_tax': land_tax, 'property_tax': property_tax}
    if not is_solid_minerals_holder(agreement_provides_prefs, excisable_producer, special_regime):
        return full                                            # ст. 744 п. 1 пп. 1)-3), ст. 745 п. 1
    if early_terminated:
        if termination_year is None:
            raise ValueError('нужен termination_year: НК ст. 744 п. 2')
        if year >= solid_annul_from(financed_share, agreement_year, termination_year, annul_reading):
            return full                                        # ст. 744 п. 2: преференции аннулированы
    ly, lm = solid_term('land', agreement_year, agreement_month)[2], 12
    k_land = 0.0
    if not leased_out and land_used_for_agreement:
        # ст. 584 п. 2: налог за фактический период владения: доля месяцев владения в сроке ст. 745 п. 3
        own = land_owned_to_month - land_owned_from_month + 1
        in_term = sum(1 for m in range(land_owned_from_month, land_owned_to_month + 1)
                      if (agreement_year, agreement_month) <= (year, m) <= (ly, lm))
        k_land = in_term / own
    k_prop = 0.0
    if first_asset_year is not None and not leased_out and property_used_for_agreement:
        start = max((first_asset_year, first_asset_month), (agreement_year, agreement_month))   # ст. 745 п. 4, ст. 744 п. 1 пп. 1): не раньше соглашения
        k_prop = _share(year, start, (first_asset_year + 8, 12))
    return {'land_tax': land_tax * (1 - k_land), 'property_tax': property_tax * (1 - k_prop)}


def solid_kpn(kpn_assessed_new_assets: float, year: int, term_: tuple) -> float:
    """НК ст. 745 п. 1 пп. 1): КПН по ст. 345 от доходов по видам деятельности соглашения от новых фиксированных активов уменьшается на 100% в сроке п. 2."""
    return 0.0 if term_[0] <= year <= term_[1] else kpn_assessed_new_assets


def gas_onshore_kpn(kpn_assessed_contract: float, art756_p4_applies_reduction: bool = True) -> float:
    """НК ст. 743 п. 1, 2: недропользователь по сложному газовому проекту на суше уменьшает КПН по контракту, исчисленный по ст. 345, на 100%
    с учётом особенностей п. 4 ст. 756 (признак входом: пока 8.8 не разобрана, ст. 756 п. 4 не закодирован)."""
    return 0.0 if art756_p4_applies_reduction else kpn_assessed_contract
