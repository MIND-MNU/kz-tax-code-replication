"""Акцизы, основные виды: НК ст. 535, 536, 537 п. 6, 540, 546, 552, 554 (независимая реализация, только по тексту норм).
Ставки по строкам таблицы ст. 537 п. 6 пп. 1). Единицы: литр, литр 100% спирта, 1000 штук, штука, кг, куб. см."""
from indep.constants import MRP

# строка: (единица, ставка по годам); одна ставка на все годы, если число
_BY_YEAR = lambda a, b, c, d, e: {2026: a, 2027: b, 2028: c, 2029: d, "2030+": e}
RATES = {
    1: 600.0, 2: 1.0, 3: 2550.0, 4: 600.0, 5: 0.0, 6: 75.0, 7: 500.0, 8: 2805.0,
    9: 38.0, 10: 187.0, 11: 1.0, 12: 99.0, 13: 0.0,
    14: _BY_YEAR(18051, 21163, 21880, 23279, 25607),   # сигареты с фильтром, за 1000 штук
    15: _BY_YEAR(18051, 21163, 21880, 23279, 25607),   # без фильтра, папиросы
    16: _BY_YEAR(18051, 21163, 21880, 23279, 25607),   # сигариллы
    17: 825.0,                                          # сигары, за штуку
    18: _BY_YEAR(15863, 18835, 19692, 20719, 22791),   # табак, за кг
    19: _BY_YEAR(11230, 11330, 11430, 11640, 12803),   # нагреваемый табак, за 1000 штук
    20: 0.0,                                            # сырая нефть, газовый конденсат, за тонну
    21: 100.0,                                          # ТС свыше 3000 куб. см, за куб. см
    27: _BY_YEAR(100, 140, 180, 200, 240),             # энергетические напитки, за литр
}
ADVALOREM = 0.10                       # строки 22-26
LUXURY_MRP = {"car": 18000, "vessel": 24000, "aircraft": 24000}   # ст. 536 пп. 10), строки 24-26
IMPORT_ALCOHOL_FLOOR = 500_000.0       # строка 22: стоимость свыше 500,0 тыс. тг
IMPORT_CIGAR_FLOOR = 10_000.0          # строка 23: свыше 10,0 тыс. тг
ENGINE_CC = 3000                       # ст. 536 пп. 6): более 3000 куб. см


def rate(row: int, year: int = 2026) -> float:
    r = RATES[row]
    if isinstance(r, dict):
        return float(r[year] if year in r else r["2030+"] if year >= 2030 else r[2026])
    return float(r)


def amount(row: int, quantity: float, year: int = 2026) -> float:
    """НК ст. 546: ставка на налоговую базу (ст. 540 ч. 1: объём в натуральном выражении). Для строк 3, 4, 6-8
    quantity задаётся в литрах 100% спирта; для строк 14-16 и 19 (ставка за 1 000 штук) количество в штуках."""
    q = quantity / 1000.0 if row in (14, 15, 16, 19) else quantity
    return rate(row, year) * q


def engine_excise(cc: int, whole_volume: bool = True) -> float:
    """НК ст. 537 п. 6 пп. 1) строка 21: «100 тенге / куб. см» для ТС с объёмом более 3000 куб. см.
    Развилка: на весь объём (А, буквально «ставка за куб. см» к объёму ТС) или на превышение над 3000 (Б)."""
    if cc <= ENGINE_CC:
        return 0.0
    return 100.0 * (cc if whole_volume else cc - ENGINE_CC)


def luxury_threshold(kind: str, mrp: float = MRP) -> float:
    """НК ст. 536 пп. 10): 18 000 МРП (легковые) и 24 000 МРП (суда, воздушные суда) на 1 января финансового года."""
    return LUXURY_MRP[kind] * mrp


def luxury_excise(value: float, kind: str = "car", mrp: float = MRP) -> float:
    """НК ст. 537 п. 6 пп. 1) строки 24-26: 10% стоимости приобретения при стоимости не ниже порога («составляет ... и выше»)."""
    return ADVALOREM * value if value >= luxury_threshold(kind, mrp) else 0.0


def import_adv(kind: str, customs_value: float, personal: bool = False) -> float:
    """НК ст. 537 п. 6 пп. 1) строки 22, 23: 10% таможенной стоимости импортной алкогольной продукции свыше 500 тыс. тг и
    сигар свыше 10 тыс. тг (кроме личного потребления). «Свыше» - строго больше."""
    if personal:
        return 0.0
    floor = {"alcohol": IMPORT_ALCOHOL_FLOOR, "cigar": IMPORT_CIGAR_FLOOR}[kind]
    return ADVALOREM * customs_value if customs_value > floor else 0.0


def is_excise_vehicle(cc: int, passengers: int = 5, body: str = "car", adapted_disabled: bool = False,
                      minibus_bus_trolley: bool = False) -> bool:
    """НК ст. 536 пп. 6): >3000 куб. см; на 10 и более человек кроме микроавтобусов, автобусов, троллейбусов;
    легковые и прочие для перевозки людей; на шасси легкового с грузовой платформой; кроме адаптированных для лиц с инвалидностью."""
    if cc <= ENGINE_CC:
        return False
    if passengers >= 10:
        # абзац 1: исключение для лиц с инвалидностью к нему не относится (оно только в абзацах 2 и 3)
        return not minibus_bus_trolley
    if adapted_disabled:
        return False
    return body in ("car", "people", "chassis_platform")


def is_payer(*, producer=False, importer=False, fuel_seller=False, individual=False, eaeu_business_import=False,
             luxury_buyer=False, state_body_special=False, confiscated_sale=False, estate_mass_sale=False, assembly=False,
             import_third_country=False, personal_norms_met=False, excise_paid_before=False, goods_536_pp5_7=True) -> bool:
    """НК ст. 535 п. 1 пп. 1)-6), п. 2 пп. 1), 2), п. 4 (уполномоченные госорганы при реализации конфискованного не плательщики).

    В4-64: пп. 4) и 5) называют плательщиком только по товарам, «по которым акциз на территории Республики Казахстан ранее не был уплачен
    в соответствии с законодательством Республики Казахстан» (каз. «бұрын төленбеген»): excise_paid_before=True (акциз по этим товарам уже
    уплачен) снимает основания confiscated_sale и estate_mass_sale; на пп. 1)-3), 6) и п. 2 факт не действует, в их тексте этого условия нет.

    В4-64.1: пп. 4) называет плательщиком только по подакцизным товарам, «указанных в подпунктах 5) – 7) части первой статьи 536 настоящего
    Кодекса» (каз. «536-бабы бірінші бөлігінің 5) – 7) тармақшаларында көрсетілген»): бензин и иное топливо пп. 5), транспортные средства пп. 6),
    сырая нефть и газовый конденсат пп. 7). goods_536_pp5_7=False (спирт, алкоголь, табак и прочие товары ст. 536) снимает основание
    confiscated_sale; умолчание True (прежнее поведение). В пп. 5) (имущественная масса) стоит «указанных в статье 536 настоящего Кодекса»,
    ограничения видом нет: на estate_mass_sale факт не действует.

    п. 1 пп. 4) реализация конфискованных, бесхозяйных и т. п. товаров (confiscated_sale), пп. 5) реализация имущественной массы (estate_mass_sale),
    пп. 6) сборка (комплектация) (assembly). Физлицо, импортирующее из третьих стран, плательщик по п. 1 пп. 2) («физические и юридические лица, которые
    импортируют»), если ввоз не по нормам таможенного законодательства (ст. 554 п. 1: personal_norms_met освобождает).
    """
    if state_body_special:
        return False
    other = (((confiscated_sale and goods_536_pp5_7) or estate_mass_sale) and not excise_paid_before) or assembly
    if individual:
        third = import_third_country and importer and not personal_norms_met
        return (importer and eaeu_business_import) or luxury_buyer or third or producer or fuel_seller or other
    return producer or importer or fuel_seller or other


def import_exempt_personal(personal_norms_met: bool) -> bool:
    """НК ст. 554 п. 1: товары, ввезённые физлицами по нормам таможенного законодательства, не облагаются."""
    return personal_norms_met
