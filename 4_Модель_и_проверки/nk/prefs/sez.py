"""Специальные экономические зоны (НК ст. 734, 735)."""
from typing import Optional

TERM_YEARS = {'A': 7, 'B': 15, 'C': 25}   # ст. 735 п. 10 части первая: пп. 1) - 3)
RATE_KPN = 0.20                           # ст. 345 -> ст. 357 п. 2 пп. 5) (иное)


def is_priority_org(is_member: bool, registered_in_sez_tax_office: bool, has_branches_outside: bool,
                    infrastructure_available: bool, priority_activity: bool, has_representation_only_outside: bool = True) -> bool:
    """НК ст. 734 п. 1 пп. 1)-4): организация (юрлицо) в СЭЗ, не совпадающей с таможенной границей ЕАЭС.
    пп. 3): при наличии на территории СЭЗ инфраструктуры филиалы и иные обособленные подразделения за её пределами запрещены, кроме представительств
    (has_branches_outside: филиалы и иные подразделения, не считая представительств; представительства допускаются всегда).
    Если инфраструктуры нет, запрет пп. 3) не действует."""
    ok3 = not (infrastructure_available and has_branches_outside)
    return bool(is_member and registered_in_sez_tax_office and ok3 and priority_activity)


def is_priority_org_or_ip_eaeu(is_member_eaeu_sez: bool, registered_in_sez_tax_office: bool, has_branches: bool,
                               priority_activity: bool) -> bool:
    """НК ст. 734 п. 2 пп. 1)-4): организация или ИП в СЭЗ, пределы которой полностью или частично совпадают с участками таможенной границы ЕАЭС.
    пп. 3): никаких филиалов и иных обособленных подразделений, кроме представительств (инфраструктурной оговорки здесь нет)."""
    return bool(is_member_eaeu_sez and registered_in_sez_tax_office and not has_branches and priority_activity)


def excluded_from_sez(subsoil_user=False, excisable_producer=False, special_regime=False, strategic_investment=False,
                      gambling=False, astana_hub=False, mfc=False, excisable_assembly_art536_6=False,
                      eaeu_sez=False, foreign_person=False) -> bool:
    """НК ст. 734 п. 3 пп. 1)-7): не относятся к СЭЗ: недропользователи; производители подакцизных (кроме производства, сборки подакцизных по пп. 6) ст. 536);
    применяющие спецрежимы; инвестпроект со стратегическим статусом, соглашения об инвестициях, об инвестобязательствах, о переработке ТПИ; игорный бизнес;
    Астана Хаб; МФЦА. Часть вторая: для СЭЗ на границе ЕАЭС заявителями не могут быть иностранные физические и юридические лица."""
    if eaeu_sez and foreign_person:
        return True
    excise = excisable_producer and not excisable_assembly_art536_6
    return bool(subsoil_user or excise or special_regime or strategic_investment or gambling or astana_hub or mfc)


def term_years(category: str, contract_year: int, contract_remaining_years: Optional[float] = None,
               sez_remaining_years: Optional[float] = None) -> Optional[float]:
    """НК ст. 735 п. 10: срок уменьшений на 100% (п. 1, 4, 5): категория A 7 лет, B 15, C 25, но не более срока договора и срока функционирования СЭЗ.
    Часть вторая: применяется при заключении договора после 1 января 2024 года (год заключения меньше 2024: None, норма п. 10 не применяется; договор самого 2024 года берётся как заключённый после 1 января, см. Р2-4-1).
    Пример: категория B, договор 2025, до конца СЭЗ осталось 9 лет: 9."""
    if contract_year < 2024:
        return None
    cap = [TERM_YEARS[category]]
    for x in (contract_remaining_years, sez_remaining_years):
        if x is not None:
            cap.append(x)
    return float(min(cap))


def priority_share(priority_income: float, total_income: float) -> float:
    """НК ст. 735 п. 2: сумма налога и платы по объектам смешанного использования определяется пропорционально удельному весу доходов от приоритетных видов
    деятельности в совокупном годовом доходе. Пример: 30 из 100: 0,3."""
    return 0.0 if total_income <= 0 else min(max(priority_income, 0.0) / total_income, 1.0)


def months_share(first_month: int, last_month: int = 12) -> float:
    """Доля налогового периода (года) с 1 числа месяца first_month по последний день месяца last_month включительно (месяцы 1-12)."""
    if not (1 <= first_month <= 12 and 1 <= last_month <= 12):
        raise ValueError('месяц от 1 до 12')
    return max(last_month - first_month + 1, 0) / 12


def property_land_preference(land_tax: float, property_tax: float, land_rent_fee: float, priority_income: float = 1.0,
                            total_income: float = 1.0, mixed_use: bool = False, active: bool = True,
                            contract_month: Optional[int] = None, object_month: Optional[int] = None,
                            lease_end_month: int = 12, sez_end_month: int = 12) -> dict:
    """НК ст. 735 п. 1, 2: земельный налог и плата за землю - коэффициент 0, налог на имущество - ставка 0 по объектам в СЭЗ, используемым при
    приоритетных видах деятельности; смешанное использование (п. 2) - пропорционально доле приоритетных доходов. Возвращает суммы к уплате и размер преференции.
    Начало (п. 1 часть третья), суммы за налоговый период год заключения договора (None: договор заключён раньше, весь год):
    земельный налог: с 1 числа месяца заключения договора (contract_month);
    налог на имущество: с даты возникновения объекта, но не ранее даты заключения договора: с месяца max(object_month, contract_month) (object_month None: объект
    возник не позже начала года или до договора, берётся договор); дата берётся с точностью до месяца (допущение: суммы по месяцам равны);
    плата за землю: с 1 числа месяца заключения договора до окончания договора аренды (lease_end_month: последний месяц аренды в году), но не более срока СЭЗ
    (sez_end_month: последний месяц действия СЭЗ в году). Пример: договор 10.07.2026, земельный налог 1 200 000 за год: преференция 600 000, к уплате 600 000."""
    k = priority_share(priority_income, total_income) if mixed_use else 1.0
    if not active:
        k = 0.0
    cm = contract_month or 1
    om = max(object_month or 1, cm)
    s_land = months_share(cm)
    s_prop = months_share(om)
    s_fee = months_share(cm, min(lease_end_month, sez_end_month))
    pref_land, pref_prop, pref_fee = land_tax * k * s_land, property_tax * k * s_prop, land_rent_fee * k * s_fee
    to_pay = {'land_tax': land_tax - pref_land, 'property_tax': property_tax - pref_prop, 'land_fee': land_rent_fee - pref_fee}
    return {'to_pay': to_pay, 'preference': pref_land + pref_prop + pref_fee}


def kpn_reduction(taxable_priority: float, taxable_other: float, rate: float = RATE_KPN, active: bool = True,
                  construction_social_infra: float = 0.0, eaeu_sez: bool = False, other_100pct_reduction: bool = False,
                  construction_sale_in_priority_list: bool = True, category: Optional[str] = None, contract_date=None,
                  year: Optional[int] = None, contract_remaining_years: Optional[float] = None,
                  sez_remaining_years: Optional[float] = None, p10_boundary_reading: str = 'A',
                  separate_accounting: bool = True, cfc_kpn: float = 0.0, foreign_tax_credit: float = 0.0,
                  withheld_at_source: float = 0.0, withheld_carryforward: float = 0.0) -> dict:
    """НК ст. 735 п. 4, 6, 7, 8: КПН, исчисленный по ст. 345, уменьшается на 100% по доходам от приоритетных видов деятельности; иное облагается в общем порядке (п. 7).
    Часть вторая п. 4: уменьшение не применяется к доходам от реализации больниц, школ, детсадов и т. д., инфраструктуры, административного и жилого комплексов,
    кроме случаев, когда такая реализация входит в перечень приоритетных видов в СЭЗ на границе ЕАЭС (construction_social_infra: часть taxable_priority).
    п. 8: другие положения НК об уменьшении КПН на 100% организации не применяются (other_100pct_reduction: попытка применить второе уменьшение,
    считается как ноль дополнительного уменьшения). К-3.22: исключение из части второй п. 4 действует не для всякой зоны на границе ЕАЭС, а в «случаях,
    когда такая реализация входит в перечень приоритетных видов деятельности» такой зоны: construction_sale_in_priority_list=False (имеет значение только при
    eaeu_sez=True): реализация в перечень не входит, уменьшение на construction_social_infra не применяется; умолчание True даёт прежний результат.
    Возвращает исчисленный, уменьшение, к уплате.
    п. 10 (срок уменьшения): category ('A', 'B', 'C'), contract_date (дата договора, datetime.date) и year (налоговый период) заданы вместе: при договоре
    после 1 января 2024 года (ч. 2; Р2-4-1: p10_boundary_reading 'A' по умолчанию договор от 01.01.2024 входит, как в term_years; 'B' не входит) срок 7, 15,
    25 лет с даты договора, но не более contract_remaining_years и sez_remaining_years (term_years); год целиком после срока: уменьшения нет; год, в котором
    срок кончается: доля месяцев до конца срока (допущение: доход приоритетных видов равномерен по месяцам). Договор раньше: срок категорий не применяется.
    category None: срок не считается (прежнее поведение, срок задаёт вызывающий флагом active).
    п. 6: separate_accounting=False: раздельного учёта нет, доход приоритетных видов не определён, уменьшения нет (последствие п. 6 не названо;
    допущение по п. 4 «по доходам ... приоритетных видов»).
    ст. 345 п. 1, 3, 4: исчисленный КПН = доходы x ставка + cfc_kpn (КПН с облагаемого дохода КИК, п. 3, уменьшению п. 4 не подлежит) - foreign_tax_credit
    (зачёт ст. 346) - withheld_at_source (удержанный в периоде у источника, ст. 352) - withheld_carryforward (перенос превышения удержанного, п. 4).
    Уменьшение не больше исчисленного (не меньше нуля). Умолчания (0) дают прежний результат."""
    if taxable_priority < 0 or taxable_other < 0:
        raise ValueError('доходы по видам деятельности раздельно, убыток здесь не передаётся')
    if min(cfc_kpn, foreign_tax_credit, withheld_at_source, withheld_carryforward) < 0:
        raise ValueError('cfc_kpn, foreign_tax_credit, withheld_at_source, withheld_carryforward: не меньше 0')
    share = 1.0 if (active and separate_accounting) else 0.0       # п. 10 (флаг), п. 6
    if category is not None:
        share *= _p10_year_share(category, contract_date, year, contract_remaining_years, sez_remaining_years, p10_boundary_reading)
    exempt_base = taxable_priority * share
    if not (eaeu_sez and construction_sale_in_priority_list):
        exempt_base = max(exempt_base - construction_social_infra * share, 0.0)
    assessed = (taxable_priority + taxable_other) * rate + cfc_kpn - foreign_tax_credit - withheld_at_source - withheld_carryforward   # ст. 345 п. 1
    red = min(exempt_base * rate, max(assessed, 0.0))
    return {'assessed': assessed, 'reduction': red, 'to_pay': assessed - red}


def _p10_year_share(category: str, contract_date, year: Optional[int], contract_remaining_years: Optional[float],
                    sez_remaining_years: Optional[float], reading: str = 'A') -> float:
    """НК ст. 735 п. 10: доля налогового периода year в сроке уменьшения по категории (1 - весь год в сроке, 0 - вне срока)."""
    import datetime as _dt
    if category not in TERM_YEARS:
        raise ValueError(f'category: одна из {tuple(TERM_YEARS)}, получено {category!r}')
    if reading not in ('A', 'B'):
        raise ValueError(f"p10_boundary_reading: 'A' или 'B', получено {reading!r}")
    if contract_date is None or year is None:
        raise ValueError('НК ст. 735 п. 10: при category нужны contract_date и year')
    border = _dt.date(2024, 1, 1)
    applies = contract_date >= border if reading == 'A' else contract_date > border     # ч. 2 «после 1 января 2024 года», Р2-4-1
    if not applies:
        return 1.0
    term = term_years(category, contract_date.year, contract_remaining_years, sez_remaining_years)
    end = contract_date.year * 12 + contract_date.month - 1 + round(term * 12)            # первый месяц после срока (счёт с месяца договора)
    return min(max((end - year * 12) / 12, 0.0), 1.0)


def ip_reduction(ipn_assessed_priority: float, ipn_assessed_other: float, eaeu_sez: bool, general_regime: bool = True,
                 active: bool = True, ipn_construction_social_infra: float = 0.0, construction_sale_in_priority_list: bool = True,
                 subsoil_user: bool = False, foreign_person: bool = False, registered_in_sez_tax_office: bool = True,
                 has_branches: bool = False, priority_activity: bool = True) -> dict:
    """НК ст. 735 п. 5: ИП в общеустановленном порядке в СЭЗ на границе ЕАЭС уменьшает ИПН на 100% по доходам от приоритетных видов деятельности.
    Вне такой СЭЗ ИПН ИП не уменьшается (в п. 5 только зона ЕАЭС; для зон вне границы ЕАЭС норма ИП по ИПН отсутствует, п. 7: иное в общем порядке).
    К-3.12, п. 4 ч. 2: «положение части первой настоящего пункта и пункта 5 настоящей статьи не применяется по доходам от реализации следующих объектов
    строительства» (больницы, школы и т. д., инфраструктура, административный и жилой комплексы), кроме случаев, когда такая реализация входит в перечень
    приоритетных видов деятельности в СЭЗ на границе ЕАЭС. ipn_construction_social_infra: часть ipn_assessed_priority, исчисленная с доходов от реализации таких
    объектов; construction_sale_in_priority_list=False: такая реализация в перечень не входит, на эту часть ИПН не уменьшается. Умолчания (0 и True) дают
    прежний результат; True отвечает допущению kpn_reduction для зоны на границе ЕАЭС.
    Статус ИП в СЭЗ на границе ЕАЭС (ст. 734 п. 2 пп. 1)-4), п. 3): registered_in_sez_tax_office, has_branches, priority_activity проверяет
    is_priority_org_or_ip_eaeu (пп. 3): никаких филиалов и обособленных подразделений, кроме представительств); subsoil_user (п. 3 пп. 1)) и
    foreign_person (п. 3 ч. 2: иностранное физическое лицо заявителем не является) проверяет excluded_from_sez; не участник: уменьшения нет.
    Умолчания дают прежний результат."""
    if ipn_construction_social_infra < 0 or ipn_construction_social_infra > ipn_assessed_priority:
        raise ValueError('ipn_construction_social_infra: часть ipn_assessed_priority, от 0 до всей суммы')
    participant = (is_priority_org_or_ip_eaeu(eaeu_sez, registered_in_sez_tax_office, has_branches, priority_activity)
                   and not excluded_from_sez(subsoil_user=subsoil_user, special_regime=not general_regime,
                                             eaeu_sez=eaeu_sez, foreign_person=foreign_person))   # ст. 734 п. 2, п. 3
    red = ipn_assessed_priority if (eaeu_sez and general_regime and active and participant) else 0.0
    if red and not construction_sale_in_priority_list:
        red -= ipn_construction_social_infra      # ст. 735 п. 4 ч. 2: п. 5 не применяется по доходам от реализации этих объектов строительства
    return {'reduction': red, 'to_pay': ipn_assessed_priority + ipn_assessed_other - red}


def management_company(land_tax: float, property_tax: float, land_fee: float) -> dict:
    """НК ст. 735 п. 9: управляющие компании СЭЗ и индустриальных зон по объектам для обслуживания зон: земельный налог и плата коэффициент 0, имущество ставка 0."""
    return {'to_pay': {'land_tax': 0.0, 'property_tax': 0.0, 'land_fee': 0.0}, 'preference': land_tax + property_tax + land_fee}


def annulment(violation_period_start_year: int, assessed_years: list) -> list:
    """НК ст. 735 п. 3: при расторжении договора управляющей компанией преференции аннулируются с начала налогового периода, в котором допущено нарушение:
    возвращает налоговые периоды, по которым нужна дополнительная отчётность (срок 30 календарных дней со дня расторжения: процедура)."""
    return [y for y in assessed_years if y >= violation_period_start_year]


def stabilization_years_left(first_change_year: int, contract_end_year: int, year: int, terminated_unilaterally: bool = False) -> bool:
    """НК ст. 735 п. 12: применяются положения главы, действовавшие на дату заключения договора, пока действует договор, но не более десяти лет со дня
    вступления в действие первого изменения; при одностороннем расторжении органом управления СЭЗ не применяются.
    True: действуют старые положения в году year."""
    if terminated_unilaterally:
        return False
    return year <= contract_end_year and year < first_change_year + 10


def other_100pct_allowed(is_sez_participant: bool) -> bool:
    """НК ст. 735 п. 8: организация, осуществляющая деятельность в СЭЗ, не вправе применять другие положения НК об уменьшении КПН (ст. 345) на 100%
    (ст. 330 НКО социальной сферы, ст. 331 организации лиц с инвалидностью при 10 и более лицах, ст. 736 п. 7 и иные). False для участника СЭЗ."""
    return not is_sez_participant
