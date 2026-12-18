"""В3-105 п. 1 часть 9: таблицы коэффициентов nk/property/individual.py закреплены по тексту НК ст. 600 (sources/nk/st_0600.txt):
таблица износа (строки 120-150), этажности, углового положения, материала стен (строки 165-241), инженерных систем (строки 259-265), п. 12."""
from nk.property import individual as I


def test_st600_p4_depr_rates():
    # НК ст. 600 п. 4: группы капитальности 1-6, Н аморт 0,7; 0,8; 1,0; 2,0; 3,3; 6,6
    assert I.DEPR_RATE == {1: 0.7, 2: 0.8, 3: 1.0, 4: 2.0, 5: 3.3, 6: 6.6}
    # износ свыше 70 процентов (камень) и 65 процентов (иное): коэффициент 0,2
    assert (I.HEAVY_WEAR_STONE, I.HEAVY_WEAR_OTHER, I.HEAVY_WEAR_K) == (0.70, 0.65, 0.2)


def test_st600_p12_limit_value():
    # НК ст. 600 п. 12: предельный размер стоимости 450 000 000 тенге
    assert I.LIMIT_VALUE == 450_000_000


def test_st600_k_etage_corner_heat():
    assert I.K_ETAGE == {'first': 0.95, 'middle': 1.0, 'last': 0.9}
    assert I.K_CORNER == {'corner': 0.95, 'not_corner': 1.0}
    assert I.K_HEAT == {'central': 1.0, 'local_gas_or_fuel_oil': 0.98, 'local_water_solid_fuel': 0.95, 'stove': 0.9}


def test_st600_k_wall_all_16_rows():
    # строки таблицы К мат. ст по порядку 1-16
    expected = [('brick', 1.1), ('keramzit_block', 1.0), ('keramzit_brick_clad', 1.05), ('rc_panel', 1.0), ('rc_panel_brick_clad', 1.05),
                ('adobe', 0.5), ('adobe_brick_clad', 0.6), ('slag_monolith', 0.7), ('rc_block', 1.0), ('prefab_panel', 0.6),
                ('prefab_panel_brick_clad', 0.75), ('log', 0.85), ('sleeper', 0.75), ('sleeper_brick_clad', 0.95), ('reed_frame', 0.6), ('other', 1.0)]
    assert list(I.K_WALL.items()) == expected


def test_st604_exemption_reading_b_rounds_once_at_the_end():
    # чтение Б: налог объекта 8 373 110 х (1 - предел/стоимость) = 1 879,5544...; округление один раз в конце даёт 1 879,55
    # (начальное значение суммы больше нуля сдвинуло бы результат до 1 879,56)
    assert I.tax_with_exemption([8_373_110], 'veteran', reading='B') == 1879.55
