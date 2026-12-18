"""КПН: вычеты по подготовительным работам к добыче урана методом подземного скважинного выщелачивания (НК ст. 316)."""
from typing import Optional

ASSET_KINDS = ('pumping_injection_observation_wells', 'pipelines_to_sand_trap', 'pipelines_between_blocks', 'pipelines_on_blocks', 'acidification_units', 'solution_distribution_units',
               'technical_solution_receiving_units', 'acid_receiving_and_reagent_storage', 'process_pump_stations', 'solution_pumps', 'submersible_pumps', 'power_supply_objects',
               'control_automation_equipment', 'air_pipelines', 'access_roads', 'sand_traps_and_solution_tanks', 'sand_blowing_protection', 'sulfuric_acid_for_acidification')


def asset_in_group(kind: str, incurred_after_commercial_discovery_production_start: bool, in_blocks_or_polygons: bool = True) -> bool:
    """НК ст. 316 п. 1: затраты на приобретение и (или) создание амортизируемых активов при подготовке эксплуатационных блоков (полигонов) к добыче урана методом подземного скважинного выщелачивания в период после
    момента начала добычи после коммерческого обнаружения образуют отдельную группу в рамках контракта. Перечень (18 видов): скважины и геофизические исследования по ним; технологические трубопроводы;
    узлы закисления, распределения, приёмки; приём кислоты и склады реагентов; насосные станции; насосы; объекты энергоснабжения; аппаратура контроля; воздухопроводы; подъездные дороги; пескоотстойники
    и ёмкости; защита от выдувания песков; серная кислота на закисление."""
    return kind in ASSET_KINDS and incurred_after_commercial_discovery_production_start and in_blocks_or_polygons


def group_cost_included(actual_cost: float, other_ifrs_costs: float, normal_limit: Optional[float] = None) -> float:
    """НК ст. 316 п. 1 части третья-четвёртая: в стоимость включаются затраты на приобретение и создание и иные затраты по МСФО; в случаях, предусмотренных Кодексом, размер расходов, относимых в группу, не должен
    превышать нормы вычета для КПН (normal_limit)."""
    total = max(actual_cost, 0.0) + max(other_ifrs_costs, 0.0)
    return min(total, normal_limit) if normal_limit is not None else total


def amortization(c1: float, c2: float, c3: float, v1: float, v2: float, v3: float, v4: float, book_amortization: Optional[float] = None) -> float:
    """НК ст. 316 п. 2: сумма амортизации S группы: S = (C1 + C2 + C3) × V4 / (V1 + V2 + V3): C1 стоимость группы на начало периода; C2 стоимость активов, подготовленных в периоде к добыче; C3 стоимость группы,
    приобретённой у третьих лиц или полученной вкладом в капитал при приобретении права недропользования; V1 готовые к добыче запасы на начало; V2 запасы, подготовленные в периоде; V3 приобретённые запасы; V4 добытый
    уран за период с учётом нормируемых потерь. ФОРМУЛА В ТЕКСТЕ sources ОТСУТСТВУЕТ (картинка не извлечена): записан метод единиц производства по определениям переменных, см. Р2-3-6 и docs/voprosy.md.
    Вычет не больше амортизации по данным бухгалтерского учёта (book_amortization). Пример: C1 = 1 000, C2 = 200, C3 = 0, V1 = 500, V2 = 100, V3 = 0, V4 = 60: 1 200 × 60 / 600 = 120."""
    base_v = v1 + v2 + v3
    s = (max(c1, 0.0) + max(c2, 0.0) + max(c3, 0.0)) * max(v4, 0.0) / base_v if base_v > 0 else 0.0
    return min(s, max(book_amortization, 0.0)) if book_amortization is not None else s


def opening_group_cost_2026(accumulated_cost_on_2026_01_01: float) -> float:
    """НК ст. 316 п. 2 часть пятая: для 2026 года стоимость группы на начало периода = накопленные затраты по подготовке к добыче по п. 1 на 1 января 2026 года."""
    return max(accumulated_cost_on_2026_01_01, 0.0)


def c2_2026(cost_of_assets_prepared_and_started: float, cost_included_before_2026_not_started_by_2026_12_31: float) -> float:
    """НК ст. 316 п. 2 часть седьмая: C2 для 2026 года = стоимость активов, подготовленных к добыче и на которых начата добыча в периоде, минус стоимость активов, включённых в группу до 1 января 2026 года и на которых
    на 31 декабря 2026 года добыча не начата."""
    return max(cost_of_assets_prepared_and_started - max(cost_included_before_2026_not_started_by_2026_12_31, 0.0), 0.0)


def v2_2026(reserves_on_blocks_with_production_started: float, reserves_prior_periods_on_blocks_not_started_by_2026_12_31: float, new_blocks_started: Optional[float] = None,
            reserves_on_blocks_included_before_2026: float = 0.0, reading: Optional[str] = None) -> float:
    """НК ст. 316 п. 2 части восьмая и последняя-предпоследняя: V2 для 2026 года: запасы на подготовленных блоках, на которых начата добыча в периоде, минус запасы предыдущих периодов на блоках, где на 31.12.2026
    добыча не начата (часть 8); либо запасы на новых блоках с начатой добычей плюс запасы на блоках, стоимость которых включена до 2026 года (часть 14): два варианта, см. Н2.3-21. Возвращает по части 8, если
    new_blocks_started не задан.
    Развилка Р2-3-14: reading='A' (часть 8): max(начатые - запасы прошлых периодов без начала добычи, 0); reading='B' (часть 14): new_blocks_started + блоки до 2026 года.
    Пример: новые блоки с начатой добычей 100, блоки до 2026 года 30, прошлые без начала добычи 20: А 80 (или 110, если начатые включают блоки до 2026 года: 130 - 20), Б 130."""
    if reading == 'A':
        return max(reserves_on_blocks_with_production_started - max(reserves_prior_periods_on_blocks_not_started_by_2026_12_31, 0.0), 0.0)
    if reading == 'B' or (reading is None and new_blocks_started is not None):
        nb = reserves_on_blocks_with_production_started if new_blocks_started is None else new_blocks_started
        return max(nb, 0.0) + max(reserves_on_blocks_included_before_2026, 0.0)
    return max(reserves_on_blocks_with_production_started - max(reserves_prior_periods_on_blocks_not_started_by_2026_12_31, 0.0), 0.0)


def group_cost_end(c1: float, c2: float, purchased: float, contributed: float, amortization_sum: float) -> float:
    """НК ст. 316 п. 2 (после 2026): стоимость группы на конец периода = стоимость на начало плюс подготовленные в периоде активы плюс затраты по приобретению группы у третьих лиц плюс стоимость группы, полученной
    вкладом в уставный капитал, минус амортизация за период (п. 3: стоимость приобретения по МСФО; стоимость вклада по учредительным документам)."""
    return c1 + c2 + purchased + contributed - amortization_sum


def reserves_end(v1: float, v2: float, v3: float, v4: float, written_off_block_reserves: float = 0.0) -> float:
    """НК ст. 316 п. 2 (после 2026): объём готовых к добыче запасов на конец периода = на начало плюс подготовленные плюс приобретённые (вклад) минус добытый с учётом нормируемых потерь. Уменьшение количества запасов на
    блоке (перерасчёт запасов) уменьшает V2 периода утверждения перерасчёта (written_off_block_reserves)."""
    return v1 + max(v2 - max(written_off_block_reserves, 0.0), 0.0) + v3 - v4


def contract_end_deduction(group_cost_at_end: float, production_started: bool, last_production_period: bool) -> float:
    """НК ст. 316 п. 2 последняя часть: деятельность по контракту на добычу или совмещённую разведку и добычу завершена после начала добычи после коммерческого обнаружения: стоимость группы на конец периода вычитается в
    последнем налоговом периоде, в котором осуществлена добыча."""
    return max(group_cost_at_end, 0.0) if (production_started and last_production_period) else 0.0


def acquired_group_value(kind: str, ifrs_acquisition_cost: float = 0.0, charter_contribution_value: float = 0.0) -> float:
    """НК ст. 316 п. 3: порядок применяется и к группе, приобретённой у третьих лиц и (или) полученной вкладом в уставный капитал при приобретении права недропользования; стоимость: приобретение по МСФО,
    вклад по учредительным документам. kind: 'purchase' или 'contribution'."""
    if kind == 'purchase':
        return max(ifrs_acquisition_cost, 0.0)
    if kind == 'contribution':
        return max(charter_contribution_value, 0.0)
    raise ValueError(kind)
