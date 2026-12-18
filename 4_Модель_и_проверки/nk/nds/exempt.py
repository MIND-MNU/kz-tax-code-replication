"""НДС: обороты по реализации, освобождённые от НДС (НК ст. 474). Освобождение без права на зачёт входного НДС (отличие от нулевой ставки, ст. 467-473)."""

EXEMPT_474 = {   # номер подпункта ст. 474: ключ вида оборота
    1: 'art_475_478', 2: 'islamic_spv_lease', 3: 'lottery_prizes', 4: 'tolling_in_eaeu', 5: 'condominium_management', 6: 'banknotes_coins', 7: 'disabled_employer',
    8: 'free_warranty_repair', 9: 'investment_gold', 10: 'inbound_domestic_tour', 11: 'loan_remuneration', 12: 'duty_free', 13: 'scrap_metal', 14: 'religious_services',
    15: 'religious_items', 16: 'funeral_services', 17: 'npo_social_services', 18: 'culture_state_task', 19: 'museums', 20: 'libraries', 21: 'theatres_philharmonic',
    22: 'restoration_works', 23: 'preschool_education', 24: 'additional_education_licensed', 25: 'educational_services_licensed', 26: 'autonomous_education_levels',
    27: 'autonomous_additional_education', 28: 'medicines_medical_services', 29: 'vehicles_with_imported_components', 30: 'sez_border_zone', 31: 'research_state_task',
    32: 'sports_state_task', 33: 'astana_hub_goods', 34: 'astana_hub_services', 35: 'sez_priority_goods', 36: 'vehicle_authorized_dealer', 37: 'postal_transit',
    38: 'charity_foundation', 39: 'refined_gold_silver_to_jewellers', 40: 'household_appliances', 41: 'concession_operation', 42: 'concession_management',
    43: 'rop_operators_fee', 44: 'green_vehicles_financing', 45: 'excise_stamps', 46: 'domestic_books', 47: 'archaeology', 48: 'bank_loan_quality_company',
}
from nk.core.sunset import SUNSET as _CORE_SUNSET
SUNSET = {int(k.split('/')[1]): v for k, v in _CORE_SUNSET.items() if k.startswith('474/')}   # подпункты ст. 474 с ограничением срока по ст. 848 п. 2: из единой таблицы core/sunset.py
DISABLED_SHARE = 0.51        # пп. 7): 51% численности и 51% расходов на оплату труда
DISABLED_MIN_HEADCOUNT = 10  # пп. 7): не менее 10 работников с инвалидностью
DISABLED_LOOKBACK_PERIODS = 4  # пп. 7): текущий и четыре предшествующих налоговых периода


def disabled_employer_exempt(periods: list[tuple[float, float, float, float]], excise_goods: bool = False, with_disabled_participation: bool = True,
                             long_term_contract: bool = False) -> bool:
    """НК ст. 474 пп. 7): освобождение, если в периоде реализации и за четыре предыдущих средняя численность лиц с инвалидностью не менее 51% и их оплата труда не менее 51% общей,
    численность таких работников не менее 10 и производство с их участием; не для подакцизных товаров. periods: список (численность с инвалидностью, всего работников,
    оплата труда лиц с инвалидностью, общая оплата труда) за периоды, последний элемент текущий.
    Часть пятая: для оборотов в рамках долгосрочных контрактов (long_term_contract) условия соблюдаются в течение всего периода действия
    контракта: проверяются все переданные периоды (от начала контракта), а не только текущий и четыре предыдущих."""
    if excise_goods or not with_disabled_participation or len(periods) < 1 + DISABLED_LOOKBACK_PERIODS:
        return False
    for dis, tot, pay_dis, pay_tot in (periods if long_term_contract else periods[-(1 + DISABLED_LOOKBACK_PERIODS):]):
        if tot <= 0 or pay_tot <= 0 or dis / tot < DISABLED_SHARE or pay_dis / pay_tot < DISABLED_SHARE or dis < DISABLED_MIN_HEADCOUNT:
            return False
    return True


def is_exempt(kind_no: int, year: int = 2026, place_in_kz: bool = True, **conds) -> bool:
    """НК ст. 474: оборот освобождён от НДС, если место реализации РК, подпункт действует в году (подпункты 33, 34, 48 до 01.01.2029, 40 до 01.01.2028) и условия подпункта выполнены.
    Для пп. 7) условие передаётся как periods (см. disabled_employer_exempt); для остальных подпунктов условие через параметр condition_met (по умолчанию True)."""
    if kind_no not in EXEMPT_474:
        raise ValueError(kind_no)
    if not place_in_kz:
        return False
    if kind_no in SUNSET and year >= SUNSET[kind_no]:
        return False
    if kind_no == 7:
        return disabled_employer_exempt(conds.get('periods', []), conds.get('excise_goods', False), conds.get('with_disabled_participation', True),
                                        long_term_contract=conds.get('long_term_contract', False))   # ч. 5: все периоды долгосрочного контракта
    spec = _specific_conditions(kind_no, conds)
    if spec is not None:
        return spec
    return conds.get('condition_met', True)


_SPEC_KEYS = {8: {'free_of_charge', 'in_warranty_period', 'warranty_in_deal'}, 9: {'on_exchange', 'special_party', 'art_472_applies'},
              29: {'materials_exempt_479', 'imported_by_seller', 'in_list'}, 36: {'bought_from_producer_no_vat', 'in_rep_list'},
              40: {'seller_role', 'in_list', 'materials_exempt', 'in_rep_list', 'bought_no_vat'}}


def _specific_conditions(kind_no: int, c: dict):
    """НК ст. 474 пп. 8), 9), 29), 36), 40): условия подпунктов. Если переданы их аргументы, проверяются (непереданные считаются невыполненными); иначе None (работает condition_met).
    пп. 8): безвозмездно, в гарантийный срок, гарантия качества предусмотрена сделкой. Пп. 9): сделка на бирже или сторона банк второго уровня, уполномоченная организация,
    профучастник, Нацбанк (special_party), и не случай ст. 472. Пп. 29): три условия вместе. Пп. 36): техника приобретена у производителя без НДС по пп. 29), лицо в перечне.
    Пп. 40): по роли продавца: 'producer' (ввезённое сырьё освобождено, materials_exempt), 'representative' (приобретено у производителя без НДС, лицо в перечне),
    'other' (приобретено у производителя или представителя без НДС, лицо в перечне); товар в перечне (in_list)."""
    keys = _SPEC_KEYS.get(kind_no)
    if not keys or not (keys & set(c)):
        return None
    g = lambda k: bool(c.get(k, False))
    if kind_no == 8:
        return g('free_of_charge') and g('in_warranty_period') and g('warranty_in_deal')
    if kind_no == 9:
        return (g('on_exchange') or g('special_party')) and not g('art_472_applies')
    if kind_no == 29:
        return g('materials_exempt_479') and g('imported_by_seller') and g('in_list')
    if kind_no == 36:
        return g('bought_from_producer_no_vat') and g('in_rep_list')
    role = c.get('seller_role')
    if not g('in_list'):
        return False
    if role == 'producer':
        return g('materials_exempt')
    if role == 'representative':
        return g('bought_no_vat') and g('in_rep_list')
    if role == 'other':
        return g('bought_no_vat') and g('in_rep_list')
    return False


def input_vat_offset_allowed(exempt: bool) -> bool:
    """Освобождённый оборот не даёт права на зачёт входного НДС (НК ст. 474 как необлагаемый оборот ст. 450); нулевая ставка даёт."""
    return not exempt


# М-1 часть 26 (исполнитель 5, 10.12.2026): варианты с третьим значением «неизвестно» (nk/core/tri.py). Старые функции не меняются:
# в них непереданный факт подставляется по умолчанию (место реализации РК, условие выполнено, товар не подакцизный, участие работников есть).
from nk.core.tri import UNKNOWN, and3


def _unk(x) -> bool:
    return x is UNKNOWN or x is None


def _not3(x):
    return UNKNOWN if _unk(x) else (not x)


def _disabled_numeric_3vl(periods, long_term_contract):
    """Численные условия НК ст. 474 пп. 7) ч. 1-2 по ряду периодов; long_term_contract неизвестен: если оба окна дают один исход, он и есть ответ."""
    if _unk(periods):
        return UNKNOWN
    if _unk(long_term_contract):
        a = disabled_employer_exempt(periods, False, True, long_term_contract=False)
        b = disabled_employer_exempt(periods, False, True, long_term_contract=True)
        return a if a == b else UNKNOWN
    return disabled_employer_exempt(periods, False, True, long_term_contract=bool(long_term_contract))


def disabled_employer_exempt_3vl(periods=None, excise_goods=UNKNOWN, with_disabled_participation=UNKNOWN, long_term_contract=UNKNOWN):
    """НК ст. 474 пп. 7) (М-1): True, False или UNKNOWN. periods None: ряд численности и оплаты труда не задан. Подакцизность (ч. 4), участие работников
    с инвалидностью в производстве (ч. 3) и долгосрочный контракт (ч. 5) не задаются по умолчанию. Установленное отрицание любого условия даёт False."""
    return and3(_not3(excise_goods), None if _unk(with_disabled_participation) else bool(with_disabled_participation),
                _disabled_numeric_3vl(periods, long_term_contract))


def _specific_conditions_3vl(kind_no: int, c: dict):
    """Условия пп. 8), 9), 29), 36), 40) в трёхзначной логике: непереданный факт UNKNOWN (в _specific_conditions он считается невыполненным).
    Нет ни одного аргумента подпункта: None (решает condition_met)."""
    keys = _SPEC_KEYS.get(kind_no)
    if not keys or not (keys & set(c)):
        return None
    g = lambda k: UNKNOWN if _unk(c.get(k)) else bool(c[k])
    if kind_no == 8:
        return and3(g('free_of_charge'), g('in_warranty_period'), g('warranty_in_deal'))
    if kind_no == 9:
        from nk.core.tri import or3
        return and3(or3(g('on_exchange'), g('special_party')), _not3(g('art_472_applies')))
    if kind_no == 29:
        return and3(g('materials_exempt_479'), g('imported_by_seller'), g('in_list'))
    if kind_no == 36:
        return and3(g('bought_from_producer_no_vat'), g('in_rep_list'))
    role = c.get('seller_role')
    if _unk(role):
        # роль продавца не задана: исход по роли известен, только если у производителя и у представителя (иного лица) он одинаков
        prod = g('materials_exempt')
        other = and3(g('bought_no_vat'), g('in_rep_list'))
        by_role = prod if (prod is not UNKNOWN and other is not UNKNOWN and prod == other) else UNKNOWN
        return and3(g('in_list'), by_role)
    if role == 'producer':
        return and3(g('in_list'), g('materials_exempt'))
    if role in ('representative', 'other'):
        return and3(g('in_list'), g('bought_no_vat'), g('in_rep_list'))
    return False


def is_exempt_3vl(kind_no: int, year: int = 2026, place_in_kz=UNKNOWN, **conds):
    """НК ст. 474 (М-1): оборот освобождён от НДС; True, False или UNKNOWN. Вводная часть: «местом реализации которых является Республика Казахстан»:
    место не задано: UNKNOWN (в is_exempt по умолчанию РК). Подпункт, срок которого истёк (ст. 848 п. 2, SUNSET), не освобождает при любых фактах.
    Пп. 7): disabled_employer_exempt_3vl. Пп. 8), 9), 29), 36), 40): _specific_conditions_3vl. Остальные: condition_met, не задан: UNKNOWN (в is_exempt True)."""
    if kind_no not in EXEMPT_474:
        raise ValueError(kind_no)
    if kind_no in SUNSET and year >= SUNSET[kind_no]:
        return False
    place = None if _unk(place_in_kz) else bool(place_in_kz)
    if kind_no == 7:
        cond = disabled_employer_exempt_3vl(conds.get('periods'), conds.get('excise_goods', UNKNOWN),
                                            conds.get('with_disabled_participation', UNKNOWN), conds.get('long_term_contract', UNKNOWN))
    else:
        spec = _specific_conditions_3vl(kind_no, conds)
        if spec is not None:
            cond = spec
        else:
            cm = conds.get('condition_met', UNKNOWN)
            cond = UNKNOWN if _unk(cm) else bool(cm)
    return and3(place, cond)
