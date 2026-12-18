"""КПН: признаки организации по главе 3 общей части: социальная сфера (ст. 15), сельскохозяйственный кооператив (ст. 16), участник «Астана Хаб» (ст. 17)."""

SHARE_MIN = 0.90        # ст. 15 п. 1; ст. 17 п. 1 пп. 2): не менее 90 процентов совокупного годового дохода


def social_sphere_org(total_income: float, social_activity_income: float, art15_p3_income: float = 0.0, excise_income: float = 0.0) -> bool:
    """НК ст. 15 п. 1, 3, 4: организация социальной сферы: доходы от видов деятельности п. 2 плюс доходы п. 3 (безвозмездно полученное имущество, взносы учредителей,
    вознаграждение по депозитам, превышение курсовой разницы) не менее 90% СГД (total_income), и нет дохода от подакцизных товаров (п. 4).
    Пример: СГД 100 млн, медуслуги 85 млн, депозиты и безвозмездно 6 млн: 91%, соцсфера (без п. 3 было бы 85%)."""
    if total_income <= 0 or excise_income > 0:
        return False
    return (social_activity_income + art15_p3_income) >= SHARE_MIN * total_income


def astana_hub_participant(registered_in_fund: bool, total_income: float, priority_ict_income: float, linked_other_income: float = 0.0,
                           own_production_goods: bool = True, year: int = 2026, other_income_linked: bool = True, legal_entity: bool = True,
                           for_art681_13: bool = False, reading_681_13: str = 'A') -> bool:
    """НК ст. 17 п. 1 пп. 1)-3): участник «Астана Хаб»: зарегистрирован в фонде; доходы от приоритетной ИКТ-деятельности не менее 90% СГД, с учётом связанных с ней безвозмездного имущества,
    вознаграждения по депозитам, превышения курсовой разницы, дохода по сомнительным обязательствам (linked_other_income); товары соответствуют критериям собственного производства.
    Статья 17 действует до 01.01.2029 (ст. 848 п. 2 пп. 3)): с 2029 года (year) участника нет.
    Ст. 17 п. 1 (sources/nk/st_0017.txt, строки 3, 7): «К участнику "Астана Хаб" относится юридическое лицо» (legal_entity=False: ИП и иные лица, False);
    прочие доходы учитываются, «если они связаны с получением дохода от осуществления приоритетных видов деятельности» (other_income_linked=False:
    linked_other_income в долю не идёт). Развилка Р2-3-7 (docs/v2/razvilki.md): for_art681_13=True (участник для целей ст. 681 пп. 13), у которого нет
    своей пометки о сроке) и reading_681_13 'A' (по умолчанию, как nk/nonres not_taxed_681): срок ст. 17 не применяется; 'B': с 2029 года участника нет;
    иное: ValueError. При for_art681_13=False (по умолчанию) прежний срок."""
    from nk.core.sunset import sunset_active
    if reading_681_13 not in ('A', 'B'):
        raise ValueError(f"reading_681_13={reading_681_13!r}: допустимо ('A', 'B') (Р2-3-7)")
    if not sunset_active('17', year) and not (for_art681_13 and reading_681_13 == 'A'):
        return False
    if not legal_entity or not registered_in_fund or total_income <= 0 or not own_production_goods:
        return False
    linked = linked_other_income if other_income_linked else 0.0     # ст. 17 п. 1 ч. 2: только связанные с ИКТ-доходом
    return (priority_ict_income + linked) >= SHARE_MIN * total_income


COOP_BEE_READINGS = ('A', 'B')      # развилка Р3.9-6 (docs/razvilki.md)


def agri_coop_provisions_apply(has_land_rights: bool, beekeeping: bool = False, bee_production: bool = True, bee_processing: bool = True,
                               reading: str = 'A', art16_p1_activities: bool = True) -> bool:
    """НК ст. 16 п. 2: положения для сельскохозяйственных кооперативов применяются при наличии земельных участков на правах частной собственности и (или) землепользования
    (включая вторичное землепользование); не распространяется на кооперативы пчеловодства (производство продуктов пчеловодства, переработка и реализация собственной продукции).
    Развилка Р3.9-6 (ст. 16 п. 2 ч. 2, sources/nk/st_0016.txt строка 10: «в области производства продуктов пчеловодства, а также переработки и реализации указанной
    продукции собственного производства»): при beekeeping части деятельности bee_production и bee_processing (по умолчанию обе есть, прежний результат);
    reading 'A' (по умолчанию): нужны обе части, 'B': любая; иное: ValueError. Пример: без земли, только переработка и продажа собственного мёда: А False, Б True.
    Ст. 16 п. 1 (строки 2-7): кооперативом признаётся лицо, занимающееся видами деятельности пп. 1)-5), производство и переработка подакцизной продукции
    исключены (пп. 1), 3)); art16_p1_activities=False (подакцизная продукция или иная деятельность вне пп. 1)-5)): кооперативом не признаётся, False."""
    if reading not in COOP_BEE_READINGS:
        raise ValueError(f'reading={reading!r}: допустимо {COOP_BEE_READINGS} (Р3.9-6)')
    if not art16_p1_activities:
        return False
    bee = beekeeping and ((bee_production and bee_processing) if reading == 'A' else (bee_production or bee_processing))
    return has_land_rights or bee


# --- М-1 часть 42 (обязательный список аудитора 5, № 64-65): варианты с «неизвестно» (nk/core/tri.py) ---
def astana_hub_participant_3vl(registered_in_fund, total_income, priority_ict_income, linked_other_income: float = 0.0, own_production_goods=None,
                               year: int = 2026):
    """Вариант astana_hub_participant с «неизвестно» (М-1): НК ст. 17 п. 1 пп. 1)-3): условия одновременные; пп. 3): «в случае производства и реализации товаров
    такие товары соответствуют критериям собственного производства» (в основной функции по умолчанию «соответствуют»). Факты registered_in_fund и
    own_production_goods: True, False, None или UNKNOWN (own_production_goods=True: товаров нет или они соответствуют критериям). Исход известен, если он один
    при всех значениях незаданных фактов: с 2029 года (ст. 848 п. 2 пп. 3)) участника нет; доля доходов ниже 90% или СГД не больше 0: False;
    установленное «нет» по любому из двух фактов: False. Суммы доходов не заданы: UNKNOWN, если остальные условия не дают False.
    Пример: зарегистрирован, СГД 1 000 000, доход от приоритетных видов 950 000: критерии собственного производства не заданы: UNKNOWN; заданы «да»: True."""
    from nk.core.tri import UNKNOWN, by_cases3

    def unk(x):
        return x is None or x is UNKNOWN
    if unk(total_income) or unk(priority_ict_income) or unk(linked_other_income):
        # доля не известна: исход известен, только если остальные условия уже дают «нет»
        low = by_cases3(astana_hub_participant, {'registered_in_fund': (True, False), 'own_production_goods': (True, False)},
                        registered_in_fund=registered_in_fund, total_income=1.0, priority_ict_income=1.0, linked_other_income=0.0,
                        own_production_goods=own_production_goods, year=year)
        return False if low is False else UNKNOWN
    return by_cases3(astana_hub_participant, {'registered_in_fund': (True, False), 'own_production_goods': (True, False)},
                     registered_in_fund=registered_in_fund, total_income=total_income, priority_ict_income=priority_ict_income,
                     linked_other_income=linked_other_income, own_production_goods=own_production_goods, year=year)


def agri_coop_provisions_apply_3vl(has_land_rights=None, beekeeping=None):
    """Вариант agri_coop_provisions_apply с «неизвестно» (М-1): НК ст. 16 п. 2: положения для сельскохозяйственных кооперативов «применяются при наличии земельных
    участков на правах частной собственности и (или) землепользования»; требование «не распространяется» на кооперативы пчеловодства. Оба факта (пчеловодство в
    основной функции по умолчанию «нет») не подставляются: True, False, None или UNKNOWN. Установлена земля или пчеловодство: True при любом втором факте;
    оба «нет»: False; иначе UNKNOWN. Пример: земли нет, пчеловодство не задано: UNKNOWN (основная функция дала бы False)."""
    from nk.core.tri import by_cases3
    return by_cases3(agri_coop_provisions_apply, {'has_land_rights': (True, False), 'beekeeping': (True, False)}, has_land_rights=has_land_rights,
                     beekeeping=beekeeping)
