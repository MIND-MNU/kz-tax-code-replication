"""Правки ядра по пачке p32: nk/property/individual.py (налог на имущество физических лиц, НК ст. 597-604).
Ожидаемые числа считаются по норме и выписаны явно; формула в комментарии."""
import pytest
from nk.property import individual as I

MRP = 4325


# --- tax_with_exemption -------------------------------------------------------------------------

def test_twe_aggregate_two_objects_300m():
    # НК ст. 600 п. 12 пп. 2): совокупная стоимость 600 000 000 > 450 000 000, база совокупная;
    # ст. 602 п. 1 последняя часть: 2 946 600 + 2% x (600 000 000 - 450 000 000) = 5 946 600
    assert I.tax_with_exemption([300_000_000, 300_000_000], 'none', MRP, None, 'A') == pytest.approx(5_946_600)


def test_twe_aggregate_two_objects_250m_and_per_object_200m():
    # совокупно 500 000 000: 2 946 600 + 2% x 50 000 000 = 3 946 600 (ст. 602 п. 1, ст. 600 п. 12 пп. 2))
    assert I.tax_with_exemption([250_000_000, 250_000_000], 'none', MRP, None, 'A') == pytest.approx(3_946_600)
    # совокупно 400 000 000 не больше предела: по каждому 796 600 + 0,7% x 50 000 000 = 1 146 600, итого 2 293 200 (ст. 600 п. 12 пп. 1))
    assert I.tax_with_exemption([200_000_000, 200_000_000], 'none', MRP, None, 'A') == pytest.approx(2_293_200)
    # одна квартира 300 000 000: 796 600 + 0,7% x 150 000 000 = 1 846 600
    assert I.tax_with_exemption([300_000_000], 'none', MRP, None, 'A') == pytest.approx(1_846_600)


def test_twe_aggregate_by_object():
    # ст. 604 п. 1 пп. 2): совокупная сумма x стоимость объекта / база: 3 946 600 x 300 / 500 = 2 367 960; 3 946 600 x 200 / 500 = 1 578 640
    assert I.tax_with_exemption([300_000_000, 200_000_000], 'none', by_object=True) == pytest.approx([2_367_960, 1_578_640])


def test_twe_category_typo_raises():
    # ст. 597 п. 2: категория вне перечня отвергается
    with pytest.raises(ValueError):
        I.tax_with_exemption([30_000_000], 'veteran_wwii', MRP, None, 'A')
    # сохранение: ветеран, 30 000 000 - 1 500 x 4 325 = 23 512 500: 46 600 + 0,5% x 3 512 500 = 64 162,50
    assert I.tax_with_exemption([30_000_000], 'veteran', MRP, None, 'A') == pytest.approx(64_162.5)


def test_twe_allocation_order():
    # ст. 597 п. 2 пп. 2): предел 6 487 500 от общей стоимости, к какому объекту отнести, норма молчит
    # на большую: налог(23 512 500) = 64 162,50 + налог(3 000 000) = 1 000 + 0,08% x 1 000 000 = 1 800: 65 962,50
    assert I.tax_with_exemption([30_000_000, 3_000_000], 'veteran', MRP, None, 'A') == pytest.approx(65_962.5)
    # сначала на малую: 0 + налог(30 000 000 - 3 487 500 = 26 512 500) = 46 600 + 0,5% x 6 512 500 = 79 162,50
    assert I.tax_with_exemption([30_000_000, 3_000_000], 'veteran', MRP, None, 'A', allocation='smallest_first') == pytest.approx(79_162.5)
    with pytest.raises(ValueError):
        I.tax_with_exemption([30_000_000], 'veteran', allocation='proportional')


def test_twe_orphan_age():
    # ст. 597 п. 2 пп. 3): сирота до 18 лет не плательщик по объектам пп. 1) ст. 599: 0; после 18 лет: 96 600 (46 600 + 0,5% x 10 000 000)
    assert I.tax_with_exemption([30_000_000], 'orphan', MRP, None, 'A') == 0
    assert I.tax_with_exemption([30_000_000], 'orphan', MRP, None, 'A', age=15) == 0
    assert I.tax_with_exemption([30_000_000], 'orphan', MRP, None, 'A', age=18) == pytest.approx(96_600)


def test_twe_ip_business_object_excluded():
    # ст. 597 п. 2 пп. 6): ИП по объекту деятельности (не жилище с базой ст. 600) не плательщик: 0; жильё ИП: 96 600
    assert I.tax_with_exemption([30_000_000], 'none', MRP, None, 'A', excluded=[True]) == 0
    assert I.tax_with_exemption([30_000_000], 'none', MRP, None, 'A', excluded=[False]) == pytest.approx(96_600)


def test_twe_months_and_held_dec31():
    # ст. 600 п. 12: объект 200 000 000 продан в сентябре (8 месяцев), на 31 декабря 300 000 000 не больше предела:
    # 1 846 600 + 1 146 600 / 12 x 8 = 764 400; итого 2 611 000 (ст. 603 п. 3)
    t = I.tax_with_exemption([300_000_000, 200_000_000], 'none', held_dec31=[True, False], months=[12, 8])
    assert t == pytest.approx(2_611_000)


def test_assessment_deadline():
    # ст. 603 п. 1, ст. 604 п. 1: исчисление налоговыми органами не позднее 1 июля года, следующего за периодом
    from datetime import date
    assert I.assessment_deadline(2026) == date(2027, 7, 1)
    assert I.payment_date(2026) == date(2027, 10, 1)   # ст. 603 п. 7, ст. 604 п. 2; 01.10.2027 пятница


def test_twe_benefit_months():
    # ст. 603 п. 6: право ветерана возникло с 1 июля (6 месяцев): 64 162,50 x 6 / 12 + 96 600 x 6 / 12 = 80 381,25
    assert I.tax_with_exemption([30_000_000], 'veteran', MRP, benefit_months=6) == pytest.approx(80_381.25)
    assert I.tax_with_exemption([30_000_000], 'veteran', MRP, benefit_months=12) == pytest.approx(64_162.5)


# --- exempt_value -------------------------------------------------------------------------------

def test_exempt_value_conditions():
    # ст. 597 п. 2 пп. 2): 1 500 x 4 325 = 6 487 500; проработавший в 1941-1945 годах меньше шести месяцев в категорию не входит: 0
    assert I.exempt_value('veteran', 10_000_000, MRP, False) == 6_487_500
    assert I.exempt_value('veteran', 10_000_000, MRP, False, wartime_work_months=5) == 0
    assert I.exempt_value('veteran', 10_000_000, MRP, False, wartime_work_months=6) == 6_487_500
    # пп. 3): сирота до 18 лет: вся стоимость; с 18 лет: 0
    assert I.exempt_value('orphan', 30_000_000, MRP, False, age=17) == 30_000_000
    assert I.exempt_value('orphan', 30_000_000, MRP, False, age=18) == 0
    # пп. 5) ч. 2: по адресу зарегистрированы исключительно пенсионеры: 1 000 x 4 325 = 4 325 000; иначе 0
    assert I.exempt_value('lonely_pensioner', 5_000_000, MRP, False, registered_at_address=['pensioner', 'pensioner']) == 4_325_000
    assert I.exempt_value('lonely_pensioner', 5_000_000, MRP, False, registered_at_address=['pensioner', 'employee']) == 0
    # пп. 6): ИП по объекту деятельности не плательщик: вся стоимость
    assert I.exempt_value(None, 10_000_000, MRP, False, ip_business_object=True) == 10_000_000
    assert I.exempt_value(None, 10_000_000, MRP, False) == 0
    with pytest.raises(ValueError):
        I.exempt_value('veterann', 10_000_000, MRP, False)


# --- exempt_threshold_mrp -----------------------------------------------------------------------

def test_exempt_threshold_mrp():
    assert I.exempt_threshold_mrp('lonely_pensioner') == 1000
    assert I.exempt_threshold_mrp('lonely_pensioner', registered_at_address=['pensioner', 'employee']) == 0   # пп. 5) ч. 2
    with pytest.raises(ValueError):
        I.exempt_threshold_mrp('pensioner')
    assert I.exempt_threshold_mrp('parent_disabled_child') == 0       # пп. 4): только земля, строения облагаются полностью
    assert I.exempt_threshold_mrp('orphan') is None and I.exempt_threshold_mrp('orphan', age=18) == 0   # пп. 3)
    assert I.exempt_threshold_mrp('ip') == 0 and I.exempt_threshold_mrp('ip', ip_business_object=True) is None   # пп. 6)
    assert I.exempt_threshold_mrp('other') == 0 and I.exempt_threshold_mrp('other', other_reading='veteran') == 1500   # Р3.2-9
    assert [I.exempt_threshold_mrp(c) for c in ('hero', 'veteran', 'disabled', 'large_family_mother')] == [1000, 1500, 1500, 1000]


# --- total_tax ----------------------------------------------------------------------------------

def test_total_tax_conditions():
    assert I.total_tax([30_000_000]) == pytest.approx(96_600)                      # сохранение: 46 600 + 0,5% x 10 000 000
    assert I.total_tax([300_000_000, 200_000_000]) == pytest.approx(3_946_600)      # сохранение: совокупно 2 946 600 + 2% x 50 000 000
    # ст. 600 п. 12: объект 200 000 000 продан в сентябре: 1 846 600 + 1 146 600 / 12 x 8 = 2 611 000
    assert I.total_tax([300_000_000, 200_000_000], held_dec31=[True, False], months=[12, 8]) == pytest.approx(2_611_000)
    # ст. 603 п. 3: куплена 15 июля, 6 месяцев: 96 600 / 12 x 6 = 48 300; продана 20 августа, 7 месяцев: 56 350
    assert I.total_tax([30_000_000], months=[6]) == pytest.approx(48_300)
    assert I.total_tax([30_000_000], months=[7]) == pytest.approx(56_350)
    # ст. 602 п. 7: снесён в мае, 5 месяцев: 96 600 / 12 x 5 = 40 250
    assert I.total_tax([30_000_000], months=[I.owned_months(None, None, 5)]) == pytest.approx(40_250)
    # ст. 603 п. 1: право зарегистрировано после 1 января следующего года: 0 месяцев, налога нет
    assert I.total_tax([30_000_000], months=[0]) == 0
    # ст. 603 п. 4, Р2-12: доля 1/2 квартиры 30 000 000: А 22 600 + 0,35% x 1 000 000 = 26 100; Б 96 600 / 2 = 48 300
    assert I.total_tax([30_000_000], shares=[0.5]) == pytest.approx(26_100)
    assert I.total_tax([30_000_000], shares=[0.5], share_reading='B') == pytest.approx(48_300)
    # ст. 604 п. 1 пп. 2): 3 946 600 x 300 / 500 = 2 367 960 и 1 578 640
    assert I.total_tax([300_000_000, 200_000_000], by_object=True) == pytest.approx([2_367_960, 1_578_640])
    # ст. 597 п. 1: собственник юрлицо: 0
    assert I.total_tax([30_000_000], owner_kind='legal') == 0
    with pytest.raises(ValueError):
        I.total_tax([30_000_000], owner_kind='company')
    # ст. 597 п. 2: пп. 5) и пп. 1) предел 1 000 x 4 325: 46 600 + 0,5% x (25 675 000 - 20 000 000) = 74 975; пп. 2) 64 162,50; пп. 3) 0
    assert I.total_tax([30_000_000], category='large_family_mother') == pytest.approx(74_975)
    assert I.total_tax([30_000_000], category='hero') == pytest.approx(74_975)
    assert I.total_tax([30_000_000], category='veteran') == pytest.approx(64_162.5)
    assert I.total_tax([30_000_000], category='orphan', age=15) == 0
    # ст. 597 п. 2 пп. 6), ст. 599 пп. 2): объект ИП в деятельности или земельный участок не облагаются по шкале: 0
    assert I.total_tax([30_000_000], excluded=[True]) == 0


# --- shared_object_tax --------------------------------------------------------------------------

def test_shared_object_tax_conditions():
    f = I.shared_object_tax
    assert f(30_000_000, [0.5, 0.5], 'A') == [26_100.0, 26_100.0]     # сохранение: 22 600 + 0,35% x 1 000 000
    # ст. 600 п. 12 пп. 2), ст. 604 п. 1 пп. 2): у первого ещё квартира 200 000 000: база 500 000 000, 3 946 600 x 300 / 500 = 2 367 960;
    # второй: 796 600 + 0,7% x 150 000 000 = 1 846 600
    assert f(600_000_000, [0.5, 0.5], 'A', other_values=[[200_000_000], []]) == pytest.approx([2_367_960, 1_846_600])
    # ст. 597 п. 2 пп. 2): ветеран, доля 15 000 000 - 6 487 500 = 8 512 500: 7 600 + 0,2% x 512 500 = 8 625
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['veteran', None]) == pytest.approx([8_625, 26_100])
    # пп. 3): сирота: 0; пп. 5): 15 000 000 - 4 325 000 = 10 675 000: 11 600 + 0,25% x 675 000 = 13 287,50
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['orphan', None]) == pytest.approx([0, 26_100])
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['lonely_pensioner', None]) == pytest.approx([13_287.5, 26_100])
    # ст. 597 п. 3: ветеран сдаёт объект в наём: льготы нет, 26 100
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['veteran', None], rented_out=[True, False]) == pytest.approx([26_100, 26_100])
    # Р4.8-2 Б: ИП, глава 66: 0,5% x 15 000 000 = 75 000; А: 26 100
    assert f(30_000_000, [0.5, 0.5], 'A', ip_property=['B', None]) == pytest.approx([75_000, 26_100])
    assert f(30_000_000, [0.5, 0.5], 'A', ip_property=['A', None]) == pytest.approx([26_100, 26_100])
    # ст. 598 п. 3, Р3.5-19: совместная 26 680 000; А: один плательщик 46 600 + 0,5% x 6 680 000 = 80 000; Б: поровну 16 600 + 0,3% x 1 340 000 = 20 620
    assert f(26_680_000, [0.5, 0.5], 'A', joint_payer=0) == pytest.approx([80_000, 0])
    assert f(26_680_000, [0.5, 0.5], 'A') == pytest.approx([20_620, 20_620])
    # ст. 603 п. 3: 6 месяцев: 26 100 / 12 x 6 = 13 050; 3 месяца 6 525; 7 месяцев 15 225; ст. 602 п. 7: снос в апреле, 4 месяца: 8 700
    assert f(30_000_000, [0.5, 0.5], 'A', months=[6, 6]) == pytest.approx([13_050, 13_050])
    assert f(30_000_000, [0.5, 0.5], 'A', months=[3, 3]) == pytest.approx([6_525, 6_525])
    assert f(30_000_000, [0.5, 0.5], 'A', months=[7, 7]) == pytest.approx([15_225, 15_225])
    assert f(30_000_000, [0.5, 0.5], 'A', months=[4, 4]) == pytest.approx([8_700, 8_700])
    # ст. 603 п. 6: сирота с 1 июля (льгота 6 месяцев): 26 100 x 6 / 12 = 13 050; сирота до 1 мая (льгота 4 месяца): 26 100 x 8 / 12 = 17 400
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['orphan', None], benefit_months=[6, 12]) == pytest.approx([13_050, 26_100])
    assert f(30_000_000, [0.5, 0.5], 'A', categories=['orphan', None], benefit_months=[4, 12]) == pytest.approx([17_400, 26_100])
    # ст. 603 п. 8 ч. 2: продающий долю, база прошлого периода 25 000 000: 46 600 + 0,5% x 5 000 000 = 71 600
    assert f(30_000_000, [0.5, 0.5], 'A', prev_share_values=[25_000_000, None]) == pytest.approx([71_600, 26_100])


# --- housing_value, statutory_value ---------------------------------------------------------------

def test_housing_value_conditions():
    from datetime import date
    f = I.housing_value
    assert f(1, 50, 1.0, 1.0, 1.0, 1.0, 1.5) == pytest.approx(4_500_000)          # ст. 600 п. 8: 60 000 x 50 x 1,5
    with pytest.raises(ValueError):
        f(1, 50, 1.0, 1.0, 1.0, 1.0, 1.51)                                          # повышение больше 50% запрещено
    # ст. 600 п. 3: гараж 20 кв. м в Алматы: 60 000 x 15% x 20 = 180 000 (без К функц и К роск)
    assert f(1, 20, 1.0, 1.0, 1.0, 1.0, kind='garage_parking') == pytest.approx(180_000)
    # ст. 600 п. 8: К роск только по жилищам: дачная постройка 60 000 x 50 = 3 000 000
    assert f(1, 50, 1.0, 1.0, 1.0, 1.0, 1.5, kind='dacha') == pytest.approx(3_000_000)
    # ст. 600 п. 9: дом 100 кв. м с подвалом 20 кв. м: 6 000 000 + 60 000 x 25% x 20 = 6 300 000
    assert f(1, 100, 1.0, 1.0, 1.0, 1.0, parts=[('storage_cold_extension_basement', 20)]) == pytest.approx(6_300_000)
    # ст. 600 п. 11: село (строка 24) включено в Алматы: Сб прежней категории 2 700 x 50 = 135 000
    assert f(1, 50, 1.0, 1.0, 1.0, 1.0, prev_base_row=24) == pytest.approx(135_000)
    # ст. 600 п. 6: К зон 1,2 утверждён 15.12.2025: в 2026 году не действует: 3 000 000; утверждён 01.12.2025: 3 600 000
    assert f(1, 50, 1.0, 1.0, 1.2, 1.0, tax_year=2026, k_zone_approved=date(2025, 12, 15)) == pytest.approx(3_000_000)
    assert f(1, 50, 1.0, 1.0, 1.2, 1.0, tax_year=2026, k_zone_approved=date(2025, 12, 1)) == pytest.approx(3_600_000)
    # ст. 600 п. 8: решение о К роск 20.12.2025 в 2026 году не действует: 3 000 000
    assert f(1, 50, 1.0, 1.0, 1.0, 1.0, 1.5, tax_year=2026, k_lux_decided=date(2025, 12, 20)) == pytest.approx(3_000_000)
    assert f(1, 50, 1.0, 1.0, 1.0, 1.0, 1.5, tax_year=2026, k_lux_decided=date(2025, 11, 30)) == pytest.approx(4_500_000)


def test_statutory_value_conditions():
    f = I.statutory_value
    assert f(100, 1, 1.0, 1.0, 1.0, 1.0) == pytest.approx(6_000_000)                   # сохранение: 60 000 x 100
    assert f(100, 1, 1.0, 1.0, 1.0, 1.0, k_lux=1.5) == pytest.approx(9_000_000)        # ст. 600 п. 8
    with pytest.raises(ValueError):
        f(100, 1, 1.0, 1.0, 1.0, 1.0, k_lux=1.51)
    # Р3.6-1: МРП 2027 условно 4 500: А 6 000 000 x 4 500 / 4 325; Б 6 000 000 x 4 500 / 3 932
    assert f(100, 1, mrp_current=4500) == pytest.approx(6_000_000 * 4500 / 4325, abs=0.01)
    assert f(100, 1, mrp_current=4500, k_mrp_reading='B') == pytest.approx(6_000_000 * 4500 / 3932, abs=0.01)


# --- settlement_row ------------------------------------------------------------------------------

def test_settlement_row_conditions():
    f = I.settlement_row
    assert f(8, ((1, 0.5), (24, 0.5))) == 24                     # сохранение
    with pytest.raises(ValueError):
        f(8, ((25, 1.0),))                                         # строки 25 в таблице ст. 600 п. 2 нет
    with pytest.raises(ValueError):
        f(2, ((1, 0.5), (24, 0.3)))                                # доли в сумме 0,8
    assert f(4, known_row=2) == 2                                  # ст. 600 п. 2 ч. 2: категория по классификатору
    assert f(0, row_before_boundary_change=24) == 24               # ст. 600 п. 11: прежняя категория


# --- exempt_land ----------------------------------------------------------------------------------

def test_exempt_land_conditions():
    f = I.exempt_land
    assert f('orphan', 'yard') and not f('orphan', 'yard', age=18)                                   # ст. 597 п. 2 пп. 3)
    assert f('parent_disabled_child', 'yard') and not f('parent_disabled_child', 'yard', benefit_parent=False)   # пп. 4) «один из родителей»
    assert f('large_family_mother', 'yard') and not f('large_family_mother', 'yard', award_holder=False)    # пп. 5) звание или «Алтын алқа»
    assert not f('ip', 'commercial') and f('ip', 'commercial', ip_business_object=True)              # пп. 6)
    assert not f('condo_owner', 'housing_fund') and f('condo_owner', 'housing_fund', condo_share=True)  # пп. 7)


# --- payer_in_case --------------------------------------------------------------------------------

def test_payer_in_case_conditions():
    f = I.payer_in_case
    assert f('trust_state', False, True) == 'by_general_rules'                                  # сохранение: исключение ст. 67 п. 1
    assert f('trust_state', False, True, grid_connected=False) == 'manager'                     # «непосредственно ... подключены»
    assert f('trust_state', False, True, grid_state_economic_right=False) == 'manager'          # хозяйственное ведение, оперативное управление
    assert f('trust_state', False, True, grid_art13_1=False) == 'manager'                       # ст. 13-1 закона об электроэнергетике
    assert f('trust_state', False, False) == 'manager'
    assert f('trust_state', False, False, trust_effective=False) == 'by_general_rules'          # ст. 67 п. 2: до даты регистрации или договора
    assert f('joint', False, False) == 'one_by_agreement'
    assert f('joint', False, False, joint_agreed=False, joint_reading='B') == 'each_owner'      # Р3.5-19 Б
    assert f('joint', False, False, joint_registered=True) == 'one_named_in_application'        # ст. 598 п. 3 ч. 2
    assert f('no_documents', False, False) == 'actual_user'
    assert f('no_documents', False, False, object_kind='dwelling') == 'by_general_rules'        # п. 4 только о земельном участке
    assert f('no_documents', False, False, basis=False) == 'by_general_rules'                   # п. 4 пп. 1), 2): основание
    with pytest.raises(ValueError):
        f('trust', False, False)


# --- progressive_tax, tax_base_choice -------------------------------------------------------------

def test_progressive_tax_object():
    assert I.progressive_tax(30_000_000) == pytest.approx(96_600)
    assert I.progressive_tax(30_000_000, is_object=False) == 0          # ст. 599: вне РК или не на праве собственности


def test_tax_base_choice_conditions():
    f = I.tax_base_choice
    assert f([300_000_000, 200_000_000]) == ('aggregate', 500_000_000)
    assert f([300_000_000, 200_000_000], held_dec31=[True, False]) == ('per_object', 300_000_000)   # ст. 600 п. 12: на 31 декабря
    assert f([300_000_000, 200_000_000], excluded=[False, True]) == ('per_object', 300_000_000)     # ст. 599: вне РК, не в собственности, земля


# --- yard_plot_tax, housing_land_rate -------------------------------------------------------------

def test_yard_plot_tax_conditions():
    f = I.yard_plot_tax
    assert f(1500, True, False, None) == pytest.approx(3_200)                    # 1000 x 0,20 + 500 x 6,00
    assert f(1500, True, False, None, settlement_land=False) == pytest.approx(300)   # ст. 602 п. 4: 0,15 га = 15 x 20
    assert f(1500, True, False, None, built_area_m2=200) == pytest.approx(2_000)     # п. 3 ч. 3: 1 300: 200 + 300 x 6
    assert f(1500, True, False, None, is_object=False) == 0                          # ст. 599 пп. 2)


def test_housing_land_rate_conditions():
    from datetime import date
    f = I.housing_land_rate
    assert f(5, 0.3) == pytest.approx(0.754)                       # 0,58 x 1,3
    assert f(5, 0.3, zoning_based=False) == pytest.approx(0.58)    # ст. 602 п. 6: только на основании зонирования
    assert f(5, 0.3, individual=True) == pytest.approx(0.58)       # индивидуально запрещено
    assert f(5, 0.3, decided=date(2026, 12, 2), tax_year=2027) == pytest.approx(0.58)   # позднее 1 декабря
    assert f(5, 0.3, decided=date(2026, 12, 1), tax_year=2027) == pytest.approx(0.754)
    assert f(5, 0.3, published=False) == pytest.approx(0.58)       # не опубликовано
