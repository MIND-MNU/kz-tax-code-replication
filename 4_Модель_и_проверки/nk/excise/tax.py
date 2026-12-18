"""Акцизы (НК ст. 534-554, главы 53-55). Деньги: тенге; ставки ст. 537 п. 6 пп. 1) по строкам таблицы, годовые ступени 2026-2030 для табака и энергетических напитков."""
from datetime import date, timedelta
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325
# (ставка, единица) по строкам таблицы ст. 537 п. 6 пп. 1); для строк с годовыми ступенями: словарь {год: ставка} (до 2030 включительно, 2030 и далее одинаково)
RATES = {
    1: (600, 'л'), 2: (1.0, 'л'), 3: (2550, 'л 100% спирта'), 4: (600, 'л 100% спирта'), 5: (0, 'л'), 6: (75, 'л 100% спирта'),
    7: (500, 'л 100% спирта'), 8: (2805, 'л 100% спирта'), 9: (38, 'л'), 10: (187, 'л'), 11: (1, 'л'), 12: (99, 'л'), 13: (0, 'л'),
    14: ({2026: 18051, 2027: 21163, 2028: 21880, 2029: 23279, 2030: 25607}, '1000 шт'),
    15: ({2026: 18051, 2027: 21163, 2028: 21880, 2029: 23279, 2030: 25607}, '1000 шт'),
    16: ({2026: 18051, 2027: 21163, 2028: 21880, 2029: 23279, 2030: 25607}, '1000 шт'),
    17: (825, 'шт'),
    18: ({2026: 15863, 2027: 18835, 2028: 19692, 2029: 20719, 2030: 22791}, 'кг'),
    19: ({2026: 11230, 2027: 11330, 2028: 11430, 2029: 11640, 2030: 12803}, '1000 шт'),
    20: (0, 'т'),
    21: (100, 'куб. см'),
    27: ({2026: 100, 2027: 140, 2028: 180, 2029: 200, 2030: 240}, 'л'),
}
AD_VALOREM = {22: 0.10, 23: 0.10, 24: 0.10, 25: 0.10, 26: 0.10}            # ст. 537 п. 6 пп. 1) строки 22-26: 10 процентов
CAR_VALUE_THRESHOLD_MRP, VESSEL_AIR_THRESHOLD_MRP = 18_000, 24_000          # ст. 536 пп. 10)
ENGINE_THRESHOLD_CC = 3000                                                  # ст. 536 пп. 6), строка 21
ALCOHOL_IMPORT_THRESHOLD, CIGAR_IMPORT_THRESHOLD = 500_000, 10_000          # ст. 537 п. 6 пп. 1) строки 22, 23
GOODS = ('spirit', 'alcohol', 'tobacco', 'heated_tobacco', 'fuel', 'vehicles_engine', 'crude_oil', 'medical_spirit', 'energy_drink')


# Расхождение русского и казахского текстов ст. 537 п. 6 пп. 1) (Н3.4-15, Р3.4-4): строка 8 (алкогольная продукция, кроме вин, вина наливом, пива и пивного напитка; 2805 / 2850), строка 10 (вино наливом, 187 / 180).
KAZ_TEXT_RATES = {8: (2850, 'л 100% спирта'), 10: (180, 'л')}


def rate(row: int, year: int = 2026, text: str = 'rus') -> float:
    """НК ст. 537 п. 6 пп. 1): ставка по строке таблицы. Годовые ступени: 2026, 2027, 2028, 2029, с 2030 (при year > 2030 берётся ставка 2030).
    text: 'rus' (по умолчанию, русский текст) или 'kaz' (казахский текст: строки 8 и 10 иные, Н3.4-15)."""
    if text not in ('rus', 'kaz'):
        raise ValueError("text: rus или kaz")
    if year < 2026:
        # p08: таблица ст. 537 п. 6 действует с 01.01.2026 (ст. 848 п. 1: кодекс вводится в действие с 1 января 2026 года); раньше год 2025 молча давал ставку 2026
        raise ValueError(f"year: {year}, ставки НК 2025 действуют с 2026 года (ст. 848 п. 1)")
    v = (KAZ_TEXT_RATES if text == 'kaz' else {}).get(row, RATES[row])[0]
    return v[min(max(year, 2026), 2030)] if isinstance(v, dict) else v


FUEL_TYPES_536_5 = ('gasoline', 'diesel', 'gasohol', 'benzanol', 'nefras', 'light_hydrocarbons', 'eco_fuel')   # НК ст. 536 пп. 5)


VEHICLE_TYPES_536_6 = ('car', 'pickup', 'truck', 'minibus', 'bus', 'trolleybus')   # НК ст. 536 пп. 6): виды ТС для is_excise_good


def is_excise_good(kind: str, *, engine_cc: int = 0, purchase_value: float = 0.0, mrp: float = MRP_2026, passengers: int = 0, disabled_adapted: bool = False,
                   vehicle_type: str = 'car', aviation: bool = False, fuel_type: str = 'gasoline', registered_as_medicine: bool = True,
                   additional_import_list: bool = False) -> bool:
    """НК ст. 536: подакцизные: спирт, алкоголь, табак, нагреваемый табак, топливо (кроме авиационного бензина), транспорт с двигателем свыше 3000 куб. см (10 и более человек
    - кроме микроавтобусов, автобусов и троллейбусов; легковые; на шасси легкового; кроме адаптированных для лиц с инвалидностью), сырая нефть и газовый конденсат,
    спиртосодержащая продукция медицинского назначения, энергетические напитки, пп. 10): легковые от 18 000 МРП, суда и воздушные суда от 24 000 МРП.
    p08: vehicle_type из VEHICLE_TYPES_536_6: 'car' (легковые и прочие для перевозки людей, абзац второй), 'pickup' (на шасси легкового автомобиля с
    платформой для грузов, абзац третий), 'truck' (иное грузовое ТС: ни под один абзац пп. 6) не подпадает, False), 'minibus', 'bus', 'trolleybus';
    иное значение: ValueError. registered_as_medicine (пп. 8) «зарегистрированная ... в качестве лекарственного средства»): False даёт False для
    'medical_spirit'. Вид 'luxury' без указания легкового, судна или воздушного судна не определяет порог пп. 10): ValueError (нужен 'car_luxury',
    'vessel_luxury', 'aircraft_luxury'). additional_import_list: товар включён в дополнительный перечень импортируемых товаров уполномоченного органа
    в области регулирования торговой деятельности (ст. 536 ч. 2; акта нет в sources, факт передаёт вызывающий): True даёт True."""
    if kind == 'luxury':
        raise ValueError("вид 'luxury' без порога: укажите 'car_luxury', 'vessel_luxury' или 'aircraft_luxury' (НК ст. 536 пп. 10))")
    if kind == 'medical_spirit':
        return registered_as_medicine     # НК ст. 536 пп. 8) (sources/nk/st_0536.txt:14)
    if kind == 'vehicles_engine':
        if vehicle_type not in VEHICLE_TYPES_536_6:
            raise ValueError(f"vehicle_type: {vehicle_type!r}, допустимо {VEHICLE_TYPES_536_6}")
        if vehicle_type == 'truck':
            return False      # НК ст. 536 пп. 6) (st_0536.txt:10-12): грузовое ТС не на шасси легкового и не для перевозки людей не названо
        # пп. 6) абзац первый: ТС на 10 и более человек (объём свыше 3000 куб. см), кроме микроавтобусов, автобусов и троллейбусов
        if passengers >= 10 and vehicle_type in ('minibus', 'bus', 'trolleybus'):
            return False
        # пп. 6) абзацы 2 и 3: исключение для ручного управления (лица с инвалидностью); к абзацу 1 (10 и более человек) оно не относится
        if passengers >= 10:
            return engine_cc > ENGINE_THRESHOLD_CC
        return engine_cc > ENGINE_THRESHOLD_CC and not disabled_adapted
    if kind == 'fuel':
        # пп. 5): бензин «за исключением авиационного» (aviation=True: авиационный бензин не подакцизен).
        # К-3.18: исключение стоит только при бензине; дизельное топливо, газохол, бензанол, нефрас, смесь легких углеводородов, экологическое топливо
        # подакцизны и при aviation=True (fuel_type: 'gasoline' по умолчанию, 'diesel', 'gasohol', 'benzanol', 'nefras', 'light_hydrocarbons', 'eco_fuel').
        if fuel_type not in FUEL_TYPES_536_5:
            raise ValueError(fuel_type)
        return not (aviation and fuel_type == 'gasoline')
    if kind == 'car_luxury':
        return purchase_value >= CAR_VALUE_THRESHOLD_MRP * mrp
    if kind in ('vessel_luxury', 'aircraft_luxury'):
        return purchase_value >= VESSEL_AIR_THRESHOLD_MRP * mrp
    return kind in GOODS or additional_import_list     # ст. 536 ч. 2 (st_0536.txt:19): дополнительный перечень импортируемых товаров


def vehicle_excise(engine_cc: int, year: int = 2026, whole_volume: bool = True) -> float:
    """НК ст. 537 п. 6 пп. 1) строка 21: 100 тенге за куб. см при объёме свыше 3000. Развилка Р2-10: ставка применяется ко всему объёму (А, в коде) или только к превышению над 3000 (Б);
    налоговая база по ст. 540 «объём в натуральном выражении» (куб. см двигателя)."""
    if engine_cc <= ENGINE_THRESHOLD_CC:
        return 0.0
    return rate(21, year) * (engine_cc if whole_volume else engine_cc - ENGINE_THRESHOLD_CC)


def luxury_excise(purchase_value: float, kind: str = 'car', mrp: float = MRP_2026) -> float:
    """НК ст. 537 п. 6 пп. 1) строки 24-26: 10% от стоимости приобретения для легковых от 18 000 МРП и судов, воздушных судов от 24 000 МРП. Обрыв у порога: Н2-17.
    Допущение (Н2.5-2, до сверки с Әділет): в sources/nk/st_0537.txt у строк 25 (суда) и 26 (воздушные суда) нет ячейки ставки, ставка строк 25, 26 принята по строке 24 (10%).
    Пример: судно 103 800 000 тг (24 000 МРП): 10 380 000 тг при допущении."""
    thr = (CAR_VALUE_THRESHOLD_MRP if kind == 'car' else VESSEL_AIR_THRESHOLD_MRP) * mrp
    return AD_VALOREM[24] * purchase_value if purchase_value >= thr else 0.0


IMPORT_ADV_KINDS = ('alcohol', 'cigar', 'cigarettes', 'cigarillos')       # ст. 537 п. 6 пп. 1): строки 22, 23 и табак без адвалорной части (строки 14, 16)
ROW22_TNVED, NOT_ROW22_TNVED = ('2204', '2205', '2206', '2208'), ('2203', '2207')   # строка 22: «из 2204, 2205, 2206 00 и 2208»; пиво 2203, спирт 2207


def import_alcohol_cigar_adv(kind: str, customs_value: float, personal_use: bool = False, reading: str = 'A', quantity: float | None = None, value: float | None = None,
                             *, tnved: str | None = None, imported: bool = True, max_retail_price: float | None = None, specific_row: int | None = None,
                             abv_share: float | None = None, year: int = 2026) -> float:
    """НК ст. 537 п. 6 пп. 1) строки 22, 23: импорт алкоголя стоимостью свыше 500 тыс. тг и сигар свыше 10 тыс. тг от таможенной стоимости (кроме личного потребления): 10% от стоимости
    (комбинированная ставка вместе со строкой 8 или 17; ст. 537 п. 2: суммируются).
    Развилка Р2-5-2 (строки 22, 23: «стоимостью свыше 500,0 тыс. теңге ... 10% от стоимости в теңге / литр» и «/ штука»): вариант А (по умолчанию): порог к стоимости всей партии;
    вариант Б (reading='B', quantity: литров или штук): порог к стоимости единицы (литра, штуки). Пример: вино 1 000 л по 600 тг (партия 600 000): А 60 000, Б 0;
    2 сигары по 6 000 тг (партия 12 000): А 1 200, Б 0; одна сигара за 15 000: А и Б 1 500.
    Вариант В (reading='C', value: стоимость; С-1 строка 116 таблицы B, С-2): по казахскому тексту «Құны кедендік құнынан 500,0 мың теңгеге асатын» порог относится к превышению стоимости
    над таможенной стоимостью (value - customs_value > порога), налог 10% от стоимости (value). Пример: таможенная 600 000, стоимость 1 000 000: А 60 000, В 0 (превышение 400 000 не больше 500 000);
    стоимость 1 200 000: В 120 000.
    p08 (НК ст. 537 п. 6 пп. 1) строки 22, 23, sources/nk/st_0537.txt:175-182; п. 2, строка 3):
    kind из IMPORT_ADV_KINDS: 'alcohol' (строка 22), 'cigar' (строка 23, «из 2402 ... (сигары)»), 'cigarettes', 'cigarillos' (строки 14, 16: адвалорной
    части нет, 0); иное: ValueError. tnved (только для 'alcohol'): код ТН ВЭД; строка 22 только «из 2204, 2205, 2206 00 и 2208»: '2203' (пиво) и
    '2207' (спирт этиловый) дают 0; None (по умолчанию): код из перечня строки 22, прежний результат. imported=False (реализация произведённого в РК):
    строки 22, 23 только «Импорт», 0. max_retail_price: п. 2: адвалорная часть комбинированной ставки считается от «максимальной розничной цены»;
    задана: 10% от неё (порог по-прежнему к таможенной стоимости), None: 10% от стоимости по варианту развилки, прежний результат.
    specific_row (8 для алкоголя, 17 для сигар и т. п.): п. 2: сумма акциза складывается из твёрдой части (excise_amount(specific_row, quantity, year,
    abv_share)) и адвалорной; None: только адвалорная часть, прежний результат. Пример: алкоголь 600 000 тг, 100 л 40%: 60 000 + 2 805 x 40 = 172 200."""
    if kind not in IMPORT_ADV_KINDS:
        raise ValueError(f"kind: {kind!r}, допустимо {IMPORT_ADV_KINDS}")
    # К-3.14: вариант без своего второго входа раньше молча давал число варианта А (Б без quantity) или 0 (В без value); теперь ошибка
    if reading not in ('A', 'B', 'C'):
        raise ValueError(reading)
    if tnved is not None and tnved not in ROW22_TNVED + NOT_ROW22_TNVED:
        raise ValueError(f"tnved: {tnved!r}, допустимо {ROW22_TNVED + NOT_ROW22_TNVED}")
    specific = 0.0
    if specific_row is not None:
        if not quantity:
            raise ValueError('твёрдая часть ставки (ст. 537 п. 2) требует quantity')
        specific = excise_amount(specific_row, quantity, year, abv_share)
    if (personal_use or not imported or kind in ('cigarettes', 'cigarillos')
            or (kind == 'alcohol' and tnved in NOT_ROW22_TNVED)):
        return specific
    thr = ALCOHOL_IMPORT_THRESHOLD if kind == 'alcohol' else CIGAR_IMPORT_THRESHOLD
    if reading == 'C':
        if value is None:
            raise ValueError("вариант В развилки Р2-5-2 требует value (стоимость)")
        adv_base = value if max_retail_price is None else max_retail_price
        return specific + (AD_VALOREM[22] * adv_base if value - customs_value > thr else 0.0)
    if reading == 'B' and not quantity:
        raise ValueError("вариант Б развилки Р2-5-2 требует quantity (литров или штук)")
    base_for_threshold = customs_value / quantity if reading == 'B' else customs_value
    adv_base = customs_value if max_retail_price is None else max_retail_price
    return specific + (0.0 if base_for_threshold <= thr else AD_VALOREM[22] * adv_base)


def excise_amount(row: int, quantity: float, year: int = 2026, abv_share: float | None = None) -> float:
    """НК ст. 546: сумма акциза = ставка × база (объём в натуральном выражении ст. 540). Для строк «л 100% спирта» база = литры × доля безводного спирта (abv_share, ст. 537 п. 3).
    Для строк 14-16, 19: единица 1000 штук (quantity в штуках)."""
    r = rate(row, year)
    unit = RATES[row][1]
    if '100% спирта' in unit:
        if abv_share is None:
            raise ValueError('нужна доля безводного спирта')
        return r * quantity * abv_share
    if unit == '1000 шт':
        return r * quantity / 1000
    return r * quantity


def beer_wine_vs_spirits_per_pure_alcohol_litre(abv_beer=0.05, abv_wine=0.12, year: int = 2026) -> dict:
    """Сравнение нагрузки на литр 100% спирта (Н2-18): водка/спирты 2805, вино 38/0,12, пиво 99/0,05."""
    return {'spirits': rate(8, year), 'wine': rate(9, year) / abv_wine, 'beer': rate(12, year) / abv_beer}


# --- Плательщики, объект, дата (ст. 535, 538, 539) ---

PAYER_ACTIVITIES = ('produce', 'import', 'fuel_wholesale', 'fuel_retail', 'confiscated', 'estate', 'assembly', 'other')   # НК ст. 535


def is_payer(activity: str, *, individual: bool = False, business_import_from_eaeu: bool = False, bought_luxury_in_kz: bool = False, state_body_selling_confiscated: bool = False,
             assembly_agreement: bool = False, assembly_reading: str = 'A', within_duty_free_norms: bool = False,
             excise_paid_before: bool = False, good_in_536_5_7: bool = True, state_body_state_reserve: bool = False) -> bool:
    """НК ст. 535: плательщики: производитель, импортёр, оптовая или розничная реализация топлива, реализация конфискованного и имущественной массы, сборка (комплектация) транспорта;
    физлица: импорт из ЕАЭС для предпринимательской деятельности, импорт или приобретение дорогих ТС (пп. 10)); нерезиденты и их подразделения; не плательщики: уполномоченные органы при
    реализации конфискованного и т. п. (п. 4). activity: 'produce','import','fuel_wholesale','fuel_retail','confiscated','estate','assembly'.
    Развилка Р2-5-1 (ст. 535 п. 1 пп. 1), 6): «за исключением импорта подакцизных товаров, по которым произведена уплата, в соответствии с таможенным законодательством, а также при наличии
    соглашения о промышленной сборке»): вариант А (по умолчанию): соглашение о промышленной сборке производителя и сборщика не освобождает; вариант Б (assembly_reading='B'): производитель
    и сборщик с соглашением не плательщики. Пример: автомобиль 3 500 куб. см: А акциз 350 000 тг, Б 0.
    Б2-46: физлицо, импортирующее подакцизный товар (п. 1 пп. 2)), плательщик, кроме ввоза в пределах норм беспошлинного ввоза (ст. 554 п. 1: within_duty_free_norms); п. 2 пп. 1), 2) сохранены.
    Пример: 20 л напитка 40% сверх норм: 8 л безводного спирта x 2 550 = 20 400 тг.
    К-3.16: п. 1 пп. 4) и 5): реализующий конфискованные (и т. п.) товары и имущественную массу плательщик только по товарам, «по которым акциз на территории
    Республики Казахстан ранее не был уплачен в соответствии с законодательством Республики Казахстан»: excise_paid_before=True для 'confiscated' и 'estate' даёт False.
    По умолчанию False (акциз ранее не уплачен), прежний результат.
    В4-65: пп. 4) относится только к товарам, «указанных в подпунктах 5) – 7) части первой статьи 536» (топливо пп. 5), транспортные средства пп. 6), сырая нефть и
    газовый конденсат пп. 7)): good_in_536_5_7=False (конфискованные спирт, алкоголь, табак и иные товары вне пп. 5)-7)) для 'confiscated' даёт False.
    Умолчание True оставлено ради прежнего результата и означает допущение «товар из пп. 5)-7)»; вызывающий с иным товаром обязан передать False.
    На 'estate' (пп. 5): «указанных в статье 536», любые подакцизные товары) признак не действует.
    p08: activity из PAYER_ACTIVITIES ('other': иная деятельность, не плательщик), иное значение ValueError; assembly_reading вне ('A', 'B'): ValueError.
    Ст. 535 п. 4 (sources/nk/st_0535.txt:14): не плательщики также уполномоченные государственные органы, осуществляющие «закладку и выпуск материальных
    ценностей из государственного материального резерва» товаров пп. 5), 6), 7) ст. 536: state_body_state_reserve=True (при good_in_536_5_7) даёт False."""
    if activity not in PAYER_ACTIVITIES:
        raise ValueError(f"activity: {activity!r}, допустимо {PAYER_ACTIVITIES}")
    if assembly_reading not in ('A', 'B'):
        raise ValueError(f"assembly_reading: {assembly_reading!r}, допустимо ('A', 'B') (Р2-5-1)")
    if state_body_selling_confiscated:
        return False
    if state_body_state_reserve and good_in_536_5_7:
        return False     # ст. 535 п. 4: выпуск из государственного материального резерва
    if excise_paid_before and activity in ('confiscated', 'estate'):
        return False     # ст. 535 п. 1 пп. 4), 5): акциз по таким товарам уже уплачен
    if activity == 'confiscated' and not good_in_536_5_7:
        return False     # ст. 535 п. 1 пп. 4): только товары пп. 5)-7) части первой ст. 536
    if assembly_agreement and assembly_reading == 'B' and activity in ('produce', 'assembly'):
        # НК ст. 535 п. 1 пп. 1), 6): исключение «при наличии соглашения о промышленной сборке» относится ко всем плательщикам п. 1, в том числе физлицам (Б2-56)
        return False
    if individual:
        # п. 1: «физические и юридические лица, которые» производят (пп. 1)), реализуют топливо оптом и в розницу (пп. 3)), реализуют конфискованное,
        # имущественную массу, осуществляют сборку (пп. 4)-6)) (В3-85 п. 8, Б2-54)
        return (business_import_from_eaeu or bought_luxury_in_kz or (activity == 'import' and not within_duty_free_norms)
                or activity in ('produce', 'fuel_wholesale', 'fuel_retail', 'confiscated', 'estate', 'assembly'))
    return activity in ('produce', 'import', 'fuel_wholesale', 'fuel_retail', 'confiscated', 'estate', 'assembly')


def operation_exempt(kind: str) -> bool:
    """НК ст. 538 п. 3: освобождены: экспорт (при условиях ст. 545), спирт в пределах квот государственным организациям здравоохранения, товары, подлежащие перемаркировке, если акциз ранее
    уплачен, спиртосодержащая продукция медицинского назначения (кроме бальзамов), списанные средства идентификации, давальческое топливо на экспорт."""
    return kind in ('export_confirmed', 'spirit_quota_health', 'remarking_paid', 'medical_spirit_not_balm', 'identification_written_off', 'tolling_fuel_export')


def operation_date(kind: str, *, shipment: date | None = None, to_branch: date | None = None, tolling_transfer: date | None = None, own_use: date | None = None,
                   moved: date | None = None, written_off: date | None = None, loss: date | None = None, accepted_for_accounting: date | None = None,
                   imported: date | None = None, registered: date | None = None, marked: bool = False,
                   product_transferred: date | None = None, use_decision: date | None = None, for_rate: bool = False,
                   import_excise_paid: bool = False, assembly_agreement: bool = False, assembly_reading: str = 'A',
                   in_kind_for_met_rent: bool = False, aviation_gasoline: bool = False) -> date | None:
    """НК ст. 539: дата совершения операции: день отгрузки получателю (п. 1, по умолчанию); через структурные подразделения: день отгрузки им (п. 2); давальческое сырьё и продукты переработки:
    день передачи (п. 3); собственные нужды: день передачи (п. 4); перемещение с адреса производства (п. 5); порча: день акта о списании, утрата: день утраты (п. 6); импорт из ЕАЭС: день принятия
    на учёт (п. 7); дорогие ТС, импорт: день ввоза (п. 8); приобретение в РК: день регистрации ТС (п. 9). Год даты определяет ставку (ступени 2026-2030).
    Маркируемые подакцизные товары (marked=True, ст. 175), импорт из ЕАЭС: ст. 553 п. 2 ч. 2: сумма уточняется и применяется ставка, действующая на дату импорта (imported, день ввоза), а не
    дата принятия на учёт. Пример: ввезён 28.12.2026, принят на учёт 05.01.2027: ставка 2026 года.
    p08: ст. 539 п. 7 (sources/nk/st_0539.txt:13) даёт дату операции при импорте из ЕАЭС для всех товаров (дата принятия на учёт), ст. 553 п. 2 ч. 2
    меняет только ставку. Поэтому дата ввоза маркируемых товаров возвращается только при for_rate=True (дата, по году которой берётся ставка);
    по умолчанию дата операции по п. 7 (раньше при marked=True возвращалась дата ввоза).
    Вид 'tolling_product' (ст. 539 п. 3 ч. 2, st_0539.txt:5): продукт переработки давальческого сырья из пп. 5) ст. 536: день передачи изготовленных
    товаров заказчику (product_transferred). 'spoilage' (п. 6, st_0539.txt:11): «или день принятия решения об их дальнейшем использовании в производственном
    процессе»: use_decision задана, берётся она (решение об использовании и акт о списании взаимоисключающи).
    Нет объекта (ст. 538 п. 1, st_0538.txt:4, 8, 12-13), возвращается None: import_excise_paid (реализация импортированных товаров, по которым акциз уплачен
    при импорте); assembly_agreement при assembly_reading='B' (развилка Р2-5-1, как в is_payer; 'A' по умолчанию: соглашение не освобождает);
    in_kind_for_met_rent (натуральная оплата в счёт НДПИ, рентного налога на экспорт); aviation_gasoline (авиационный бензин не подакцизен, ст. 536 пп. 5))."""
    if assembly_reading not in ('A', 'B'):
        raise ValueError(f"assembly_reading: {assembly_reading!r}, допустимо ('A', 'B') (Р2-5-1)")
    if (import_excise_paid or (assembly_agreement and assembly_reading == 'B') or in_kind_for_met_rent or aviation_gasoline):
        return None
    if kind == 'import_eaeu' and marked and for_rate:
        if imported is None:
            raise ValueError('для маркируемых товаров нужна дата импорта')
        return imported      # ст. 553 п. 2 ч. 2: ставка на дату импорта
    if kind == 'spoilage' and use_decision is not None:
        return use_decision
    pick = {'shipment': shipment, 'branch': to_branch, 'tolling': tolling_transfer, 'tolling_product': product_transferred, 'own_use': own_use, 'moved': moved,
            'spoilage': written_off, 'loss': loss, 'import_eaeu': accepted_for_accounting, 'luxury_import': imported, 'luxury_purchase': registered}[kind]
    if pick is None:
        raise ValueError('не задана дата для вида операции ' + kind)
    return pick


# --- Вычеты, корректировка (ст. 547, 548) ---

DEDUCTION_RAW_KINDS = ('other', 'spirit', 'crude_oil', 'gas_condensate', 'luxury_car', 'luxury_vessel', 'luxury_aircraft')   # НК ст. 548 п. 3


def deduction(excise_calculated: float, excise_paid_on_raw: float, raw_kind: str = 'other', imported_excise_row21: float = 0.0,
              *, used_as_main_raw: bool = True, paid_in_kz: bool = True, used_share: float = 1.0, documents_complete: bool = True,
              excise_on_goods_from_raw: float | None = None, row21_reading: str = 'A') -> float:
    """НК ст. 548: вычитаются суммы акциза на основное сырьё (приобретённое, импортированное, собственное, давальческое), кроме спирта, сырой нефти, газового конденсата (п. 3);
    сумма превышения уплаченного над исчисленным не вычитается (п. 9): вычет не больше исчисленной суммы. П. 10: при импорте дорогих ТС вычитается акциз по строке 21.
    Возвращает акциз к уплате.
    p08 (НК ст. 548, sources/nk/st_0548.txt): raw_kind из DEDUCTION_RAW_KINDS, иное ValueError; 'luxury_car', 'luxury_vessel', 'luxury_aircraft' (товары пп. 10)
    ст. 536): п. 3 пп. 1) «за исключением подакцизных товаров, указанных в подпункте 10)», вычета нет. Новые ключевые параметры (умолчания: прежний результат):
    used_as_main_raw (п. 2: «использованным в качестве основного сырья для производства других подакцизных товаров»), paid_in_kz (п. 2: «уплаченные в
    Республике Казахстан»), documents_complete (п. 5-8: документы по перечню для своего источника сырья: приобретение в РК, собственное производство,
    импорт, давальческое): False у любого: вычета по сырью нет; used_share (п. 4: доля объёма сырья, фактически использованного на изготовление в периоде):
    вычет = уплачено x used_share; excise_on_goods_from_raw (п. 9: акциз, исчисленный «для изготовленных из этого сырья подакцизных товаров»): предел вычета
    по сырью (None: предел исчисленный акциз периода, прежнее).
    Развилка п. 10 (вычет акциза строки 21 при импорте товаров пп. 10)): row21_reading='A' (по умолчанию, буква: предела в п. 10 нет, предел п. 9 только для
    сырья, акциз к уплате может стать отрицательным: 1 000 - 1 200 = -200); 'B': вычет не больше остатка исчисленного акциза (прежнее поведение, 0)."""
    if raw_kind not in DEDUCTION_RAW_KINDS:
        raise ValueError(f"raw_kind: {raw_kind!r}, допустимо {DEDUCTION_RAW_KINDS}")
    if row21_reading not in ('A', 'B'):
        raise ValueError(f"row21_reading: {row21_reading!r}, допустимо ('A', 'B') (ст. 548 п. 10)")
    if (raw_kind != 'other' or not used_as_main_raw or not paid_in_kz or not documents_complete):
        paid = 0.0      # п. 3 ч. 2 (спирт, сырая нефть, газовый конденсат), п. 3 пп. 1) (товары пп. 10)), п. 2, п. 5-8
    else:
        cap = excise_calculated if excise_on_goods_from_raw is None else excise_on_goods_from_raw
        paid = min(excise_paid_on_raw * used_share, cap)      # п. 4, п. 9
    if row21_reading == 'B':
        return excise_calculated - paid - min(imported_excise_row21, max(0.0, excise_calculated - paid))
    return excise_calculated - paid - imported_excise_row21       # п. 10 (st_0548.txt:32; было «:47», уточнение I11b): предела нет


def export_correction_base(base: float, sold_abroad_alcohol: float, abv_over_15: bool = False, is_producer: bool = True,
                           excise_paid_on_movement: bool = True) -> float:
    """НК ст. 547 п. 2: налоговая база по алкоголю и табаку (кроме водки и крепче 15%) корректируется в периоде экспорта; база может быть отрицательной.
    К-3.15: два условия того же пункта: корректирует «производитель подакцизного товара» (is_producer) и только «в случае, если по такому подакцизному товару
    ранее уплачен акциз в связи с его перемещением, осуществленным производителем с указанного в лицензии адреса производства» (excise_paid_on_movement).
    Нет хотя бы одного: корректировки нет. Умолчания True сохраняют прежний результат (оба условия считаются выполненными)."""
    if abv_over_15 or not is_producer or not excise_paid_on_movement:
        return base
    return base - sold_abroad_alcohol


def spoilage_excise(excise: float, within_natural_loss: bool, force_majeure: bool) -> float:
    """НК ст. 542 п. 1, 2: при порче, утрате акциз уплачивается в полном размере, за исключением случаев, возникших в результате чрезвычайных ситуаций; потери в пределах норм естественной убыли
    не являются утратой (текст оговорки: «за исключением случаев, возникших в результате...»)."""
    return 0.0 if (within_natural_loss or force_majeure) else excise


def identification_loss_excise(excise_declared: float, emergency_or_written_off: bool, tobacco: bool) -> float:
    """НК ст. 543: порча, утрата средств идентификации, марок: акциз в размере заявленного ассортимента; перерасчёт при чрезвычайной ситуации или принятом органами акте о списании (п. 2);
    табачные изделия: не уплачивается при ЧС (п. 3)."""
    if emergency_or_written_off:
        return 0.0
    return excise_declared


# --- Сроки (ст. 549, 551, 553) ---

def tolling_term_end(accepted: date, contract_term_end: date | None = None) -> date:
    """НК ст. 539 п. 3 ч. 3: срок переработки подакцизного давальческого сырья, вывезенного в ЕАЭС или ввезённого из ЕАЭС, определяется договором (контрактом) на переработку и не может
    превышать два года с даты принятия на учёт и (или) отгрузки давальческого сырья (accepted); возвращает последний день срока: меньший из срока договора и двух лет."""
    try:
        two = accepted.replace(year=accepted.year + 2)
    except ValueError:
        two = date(accepted.year + 2, 2, 28)
    return min(two, contract_term_end) if contract_term_end else two


def tolling_overdue_object(contract_product_volume: float, accepted: date, today: date, contract_term_end: date | None = None, products_returned_in_term: bool = False) -> dict:
    """НК ст. 539 п. 3 ч. 4: при превышении срока переработки давальческого сырья (вывоз в ЕАЭС или ввоз из ЕАЭС) объектом обложения акцизом является предполагаемый объём продукта
    переработки в соответствии с условиями договора (контракта) по ставкам, «утверждённым Правительством» (не таблица ст. 537; акт вне sources, см. NEED_SOURCES.md; ставка поступает входом). Датой операции принято
    день, следующий за окончанием срока (tolling_term_end): нормой дата не установлена, допущение записано в docs/v2/voprosy.md. Возвращает {'overdue', 'taxable_volume', 'operation_date'}."""
    end = tolling_term_end(accepted, contract_term_end)
    overdue = (not products_returned_in_term) and today > end
    return {'overdue': overdue, 'taxable_volume': max(contract_product_volume, 0.0) if overdue else 0.0,
            'operation_date': date.fromordinal(end.toordinal() + 1) if overdue else None}


def return_correction_base(returned_volume: float, row: int, year: int, abv_share: float | None = None) -> float:
    """НК ст. 547 п. 1: налоговая база корректируется в том налоговом периоде, в котором произведён возврат подакцизного товара: возвращаемый объём уменьшает базу периода возврата
    (отрицательная корректировка). Пример: возврат в феврале 1 000 л водки 40% (400 л безводного спирта): -400 x 2 805 = -1 122 000 в феврале.
    Возвращает уменьшение суммы акциза периода (отрицательное число): -(акциз по ставке строки row за возвращённый объём)."""
    return -excise_amount(row, returned_volume, year, abv_share)


ALCOHOL_PRODUCER_PRODUCTS = ('alcohol', 'bulk_wine', 'beer', 'beer_drink', 'spirit', 'other')   # НК ст. 549 п. 4: выбор только у 'alcohol'


def payment_deadline_alcohol_producer(choice: str, marks_received: date | None = None, shipment: date | None = None, excise_commitment_art175: bool = False,
                                      product: str = 'alcohol', calendar_transfer_reading: str = 'B') -> date:
    """НК ст. 549 п. 4: акциз на алкогольную продукцию (пп. 2) части первой ст. 536), кроме вина наливом (виноматериала), пива и пивного напитка, производители уплачивают по выбору: 'marks'
    - до получения учётно-контрольных марок (дата получения marks_received); 'shipment' - в день отгрузки (передачи) при представлении обязательства об уплате акциза по ст. 175
    (excise_commitment_art175 обязательно). Выбор только для алкогольной продукции пп. 2) ст. 536, «за исключением вина наливом (виноматериала), пива и пивного напитка»
    (product 'bulk_wine', 'beer', 'beer_drink'): для них общий срок п. 1: 20 число месяца, следующего за налоговым периодом (месяцем отгрузки): пиво, отгрузка 07.03.2026: 20.04.2026.
    p08: выбор п. 4 только для пп. 2) ст. 536 ('alcohol'); 'spirit' (пп. 1)) и 'other' (иной подакцизный товар производителя) идут по общему сроку п. 1;
    product вне ALCOHOL_PRODUCER_PRODUCTS: ValueError. Общий срок п. 1 с переносом с нерабочего дня (ст. 64 п. 2, развилка Р2-4-21,
    calendar_transfer_reading 'B' по умолчанию, 'A' без переноса): пиво, отгрузка 15.05.2026: 20.06.2026 (суббота) -> 22.06.2026."""
    if product not in ALCOHOL_PRODUCER_PRODUCTS:
        raise ValueError(f"product: {product!r}, допустимо {ALCOHOL_PRODUCER_PRODUCTS}")
    if product != 'alcohol':
        ref = shipment or marks_received
        if ref is None:
            raise ValueError('нужна дата отгрузки')
        return payment_deadline('monthly', ref, calendar_transfer_reading=calendar_transfer_reading)
    if choice == 'marks':
        if marks_received is None:
            raise ValueError('нужна дата получения марок')
        return marks_received
    if choice == 'shipment':
        if shipment is None or not excise_commitment_art175:
            raise ValueError('нужны дата отгрузки и обязательство по ст. 175')
        return shipment
    raise ValueError(choice)


PAYMENT_DEADLINE_KINDS = ('monthly', 'tolling', 'crude', 'import_eaeu', 'individual_luxury', 'individual_luxury_import', 'marked_import', 'import_customs')


def payment_deadline(kind: str, event: date, documents_filed: date | None = None, tolling_for_export: bool = False,
                     *, export_confirmed: bool = False, assembly_agreement: bool = False, assembly_reading: str = 'A',
                     calendar_transfer_reading: str = 'B') -> date | None:
    """НК ст. 549, 553: акциз не позднее 20 числа месяца, следующего за налоговым периодом (п. 1); давальческое: в день передачи; нефть на переработку: в день передачи; алкоголь по выбору: до получения марок
    или в день отгрузки; импорт из ЕАЭС: до 20 числа после месяца принятия на учёт (ст. 553 п. 3); физлица, дорогие ТС: 20 числа месяца после приобретения или в день подачи документов на регистрацию, что раньше (п. 6).
    kind: 'monthly' (event: любой день отчётного месяца), 'tolling','crude','import_eaeu' (event: день принятия на учёт), 'individual_luxury' (event: день приобретения),
    'marked_import' (маркируемые товары, ст. 553 п. 2: срок до получения средств идентификации или учётно-контрольных марок, event: дата получения).
    'individual_luxury' (ст. 549 п. 6): не позднее более ранней из дат: 20 числа месяца, следующего за приобретением, и дня подачи документов на государственную регистрацию ТС
    (documents_filed): покупка 10.12.2026, документы 15.12.2026: 15.12.2026; документы 25.01.2027: 20.01.2027.
    К-3.17: ст. 549 п. 2: срок «в день передачи» по давальческой продукции действует «за исключением передачи продукции, реализуемой в дальнейшем на экспорт»:
    при kind='tolling' и tolling_for_export=True особый срок п. 2 не применяется, остаётся общий срок п. 1 (20 число месяца, следующего за периодом передачи);
    есть ли при этом сам акциз, решает ст. 538 п. 3 пп. 6) (operation_exempt). По умолчанию False, прежний результат.
    p08: kind из PAYMENT_DEADLINE_KINDS, иное ValueError. Новые виды: 'import_customs' (ст. 553 п. 1, импорт из третьих стран: день уплаты таможенных
    платежей, event: этот день по таможенному законодательству, акта нет в sources), 'individual_luxury_import' (ст. 553 п. 3 ч. 3: физлица, ввоз товаров
    пп. 10) ст. 536: 20 число месяца после месяца ввоза, event: дата ввоза). export_confirmed=True при tolling_for_export (ст. 538 п. 3 пп. 6): экспорт
    подтверждён по ст. 545): акциза нет, None. assembly_agreement при assembly_reading='B' (развилка Р2-5-1, 'A' по умолчанию): объекта нет, None.
    calendar_transfer_reading (развилка Р2-4-21, НК ст. 64 п. 2 ч. 2): 'B' (по умолчанию): последний день срока нерабочий, срок переносится на
    ближайший рабочий день (nk/core/calendar.py::next_workday); 'A': без переноса. Пример: акциз за май 2026: 20.06.2026 (суббота): Б 22.06.2026, А 20.06.2026.
    Срок 'marked_import' («до получения» марок) не переносится."""
    if kind not in PAYMENT_DEADLINE_KINDS:
        raise ValueError(f"kind: {kind!r}, допустимо {PAYMENT_DEADLINE_KINDS}")
    if assembly_reading not in ('A', 'B'):
        raise ValueError(f"assembly_reading: {assembly_reading!r}, допустимо ('A', 'B') (Р2-5-1)")
    if calendar_transfer_reading not in ('A', 'B'):
        raise ValueError(f"calendar_transfer_reading: {calendar_transfer_reading!r}, допустимо ('A', 'B') (Р2-4-21)")
    if assembly_agreement and assembly_reading == 'B':
        return None           # ст. 538 п. 1 пп. 1): при соглашении о промышленной сборке объекта нет (вариант Б Р2-5-1)
    if kind == 'tolling' and tolling_for_export:
        if export_confirmed:
            return None       # ст. 538 п. 3 пп. 6): давальческая продукция на экспорт, подтверждённом по ст. 545: освобождена
        kind = 'monthly'      # ст. 549 п. 2: исключение для продукции, реализуемой в дальнейшем на экспорт; действует п. 1

    def shift(d: date) -> date:
        # НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7), развилка Р2-4-21: 'B' перенос на ближайший рабочий день, 'A' без переноса
        if calendar_transfer_reading == 'A':
            return d
        from nk.core.calendar import next_workday
        return next_workday(d)

    if kind == 'marked_import':
        return event          # ст. 553 п. 2: до получения средств идентификации, учётно-контрольных марок (event: дата их получения), переноса нет
    if kind in ('tolling', 'crude', 'import_customs'):
        return shift(event)   # 'import_customs': ст. 553 п. 1: день уплаты таможенных платежей по таможенному законодательству (event: этот день)
    y, m = event.year + (event.month // 12), event.month % 12 + 1
    if kind == 'individual_luxury' and documents_filed is not None:
        return min(shift(date(y, m, 20)), documents_filed)
    return shift(date(y, m, 20))


def declaration_deadline(period_end: date, reading_64: str = 'B') -> date:
    """НК ст. 551 п. 1, 2: налоговый период месяц; декларация не позднее 15 числа второго месяца после периода.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = period_end.month + 2
    y = period_end.year + (1 if m > 12 else 0)
    return shift_64(date(y, m - 12 if m > 12 else m, 15), reading_64)


def individual_declaration_deadline(purchase: date, reading_64: str = 'B') -> date:
    """НК ст. 551 п. 5: физлица, приобретшие подакцизные ТС в РК: декларация не позднее 15 числа месяца, следующего за приобретением.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = purchase.month + 1
    y = purchase.year + (1 if m > 12 else 0)
    return shift_64(date(y, m - 12 if m > 12 else m, 15), reading_64)


def import_exempt(kind: str, personal_norms_met: bool = False) -> bool:
    """НК ст. 554: не облагаются: товары физлиц в пределах норм ЕАЭС и РК (п. 1); п. 2: для эксплуатации международных перевозок, повреждённые, для дипломатов, по таможенным процедурам, спиртосодержащая
    продукция медицинского назначения (кроме бальзамов), самолёты гражданской авиации по расписанию."""
    if kind == 'individual_import':
        return personal_norms_met
    return kind in ('transport_in_transit', 'damaged', 'diplomatic', 'customs_procedure', 'medical_spirit', 'scheduled_aircraft')


def export_excise(excise_if_domestic: float, confirmed_in_time: bool, confirmed_late: bool = False) -> dict:
    """НК ст. 538 п. 3 пп. 1), ст. 545 п. 5, 6: экспорт освобождён при подтверждении документами ст. 545; не подтверждён: акциз как при реализации в РК и пени; подтверждён позже срока п. 3:
    уплаченный акциз зачитывается и возвращается по ст. 120 и 122 (первая часть задач: исполнитель 1, пункт 9.2). Возвращает {'due': ..., 'refundable': ...}; пени вне функции (глава 5)."""
    if confirmed_in_time:
        return {'due': 0.0, 'refundable': 0.0, 'penalty_applies': False}
    return {'due': excise_if_domestic, 'refundable': excise_if_domestic if confirmed_late else 0.0, 'penalty_applies': True}


EXPORT_CONFIRM_DAYS = 180       # НК ст. 545 п. 3: документы можно представить в течение 180 календарных дней с даты операции


def export_confirmation_deadline(operation: date, reading_64: str = 'B') -> date:
    """НК ст. 545 п. 3 ч. 2: 180 календарных дней с даты совершения операции.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(operation + timedelta(days=EXPORT_CONFIRM_DAYS), reading_64)


def fuel_sale_sphere(supplier: str, buyer_resells: bool, buyer_is_individual: bool = False, own_production_use: bool = False, to_own_branch_for_resale: bool = False, reading: str = 'A',
                     *, raw_owned: bool = True, registered_104: bool = True, own_fuel: bool = True, supplier_for_resale: bool = True,
                     sale_contract: bool = True, fuel_type: str = 'gasoline', aviation: bool = False, branch_reading: str = 'B') -> str:
    """Развилка Р2.2-55 (Б2-55): покупатель ИП (физлицо), купивший топливо для перепродажи, подпадает под п. 1 (опт) и под п. 2 пп. 2) (бензин физлицам). Вариант А (по умолчанию,
    reading='A'): розница по п. 2 пп. 2). Вариант Б (reading='B'): опт по п. 1 как специальное условие о перепродаже. НК ст. 544: оптовая реализация топлива: покупатель обязуется использовать для дальнейшей реализации, поставщик: производитель; поставщик нефти, получивший топливо из давальческого сырья;
    налогоплательщик на учёте по отдельным видам деятельности (ст. 104), ввёзший собственное топливо; отгрузка структурным подразделениям для реализации. Розничная: реализация
    физлицам и для производственных нужд, собственные нужды (поставщики из п. 1). supplier: 'producer','tolling_owner','importer_registered','other'. Возвращает 'wholesale'/'retail'/'none'.
    p08 (НК ст. 544, sources/nk/st_0544.txt): условия п. 1, раньше входившие в значения параметров, заданы отдельно (умолчания True дают прежний результат;
    False: поставщик не из перечня п. 1, а п. 2 отсылает к тем же поставщикам: 'none'):
    raw_owned: давальческое сырьё «принадлежащего ему на праве собственности» (пп. 2), только 'tolling_owner'); registered_104: учёт «по отдельным видам
    деятельности в соответствии со статьей 104» (пп. 3), только 'importer_registered'); own_fuel: ввезено «собственных» топливо (пп. 3));
    supplier_for_resale: поставщик получил (ввёз) топливо «с целью их дальнейшей реализации» (пп. 2), 3)); sale_contract: реализация «по договору
    купли-продажи (мены)» (п. 1 ч. 1); False (комиссия, поручение, хранение): 'none', кроме отгрузки подразделению.
    fuel_type: вид топлива из FUEL_TYPES_536_5 или 'other' (керосин, мазут и иное вне статьи: 'none'); aviation=True при бензине: 'none' («за исключением
    авиационного»). reading вне ('A', 'B'): ValueError.
    Развилка (ст. 544 п. 1 ч. 2: «К сфере оптовой реализации относится также отгрузка ... структурным подразделениям юридического лица для дальнейшей
    реализации»): branch_reading='B' (по умолчанию, прежнее): «также» связывает часть вторую с кругом поставщиков части первой, поставщик не из перечня: 'none';
    'A': часть вторая круга поставщиков не называет, отгрузка подразделению любым лицом: 'wholesale'."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо ('A', 'B') (Р2.2-55)")
    if branch_reading not in ('A', 'B'):
        raise ValueError(f"branch_reading: {branch_reading!r}, допустимо ('A', 'B') (ст. 544 п. 1 ч. 2)")
    if fuel_type not in FUEL_TYPES_536_5 + ('other',):
        raise ValueError(f"fuel_type: {fuel_type!r}, допустимо {FUEL_TYPES_536_5 + ('other',)}")
    if fuel_type == 'other' or (aviation and fuel_type == 'gasoline'):
        return 'none'     # заголовок и п. 1, 2 ст. 544: только перечисленные виды топлива, бензин «за исключением авиационного»
    if to_own_branch_for_resale and branch_reading == 'A':
        return 'wholesale'
    if supplier not in ('producer', 'tolling_owner', 'importer_registered'):
        return 'none'
    if supplier == 'tolling_owner' and not (raw_owned and supplier_for_resale):
        return 'none'     # ст. 544 п. 1 пп. 2) (st_0544.txt:4)
    if supplier == 'importer_registered' and not (registered_104 and own_fuel and supplier_for_resale):
        return 'none'     # ст. 544 п. 1 пп. 3) (st_0544.txt:5)
    if to_own_branch_for_resale:
        return 'wholesale'
    if not sale_contract:
        return 'none'     # ст. 544 п. 1 ч. 1 (st_0544.txt:2): «по договору купли-продажи (мены)»
    if buyer_resells and (not buyer_is_individual or reading == 'B') and not own_production_use:
        return 'wholesale'
    return 'retail'


def misuse_recalc(volume: float, base_rate: float, paid_rate: float, *, misused: bool = True, recipient: bool = True,
                  acquired_for: str = 'alcohol_production', buyer_alcohol_producer: bool = True, state_medical_institution: bool = True) -> float:
    """НК ст. 541 п. 2, 3, 4: спирт или виноматериал, приобретённые с акцизом по ставке ниже базовой и использованные не по назначению (не для алкоголя или спирта), пересчитываются: доплата =
    (базовая ставка - уплаченная) × объём; п. 4: то же при нецелевом использовании спирта для медицинских услуг (плательщики: госмедорганизации).
    p08 (sources/nk/st_0541.txt:3-5): условия пересчёта входами (умолчания дают прежний результат): misused: спирт использован «не для производства алкогольной
    продукции» (п. 2), виноматериал «не для производства спирта и (или) алкогольной продукции» (п. 3), спирт для медицинских услуг использован не по назначению
    (п. 4); False: пересчёта нет. recipient: расчёт для получателя («Пересчет и уплата акциза производятся получателем»); False (продавец): 0.
    acquired_for: 'alcohol_production' (п. 2, 3: приобретён «производителем алкогольной продукции»; buyer_alcohol_producer=False: 0) или 'medical_services'
    (п. 4: плательщики «государственные медицинские учреждения, получившие спирт без акциза»; state_medical_institution=False: 0); иное ValueError."""
    if acquired_for not in ('alcohol_production', 'medical_services'):
        raise ValueError(f"acquired_for: {acquired_for!r}, допустимо ('alcohol_production', 'medical_services')")
    if not misused or not recipient:
        return 0.0
    if acquired_for == 'alcohol_production' and not buyer_alcohol_producer:
        return 0.0
    if acquired_for == 'medical_services' and not state_medical_institution:
        return 0.0
    return max(0.0, base_rate - paid_rate) * volume


def excise_place(activity: str) -> str:
    """НК ст. 550: по месту нахождения объекта обложения; топливо: по месту объектов, связанных с налогообложением; импорт из ЕАЭС, дорогие ТС: по месту нахождения (жительства) налогоплательщика (п. 3, сокращённо)."""
    return {'fuel': 'objects', 'import_eaeu': 'taxpayer', 'luxury': 'taxpayer'}.get(activity, 'object')
