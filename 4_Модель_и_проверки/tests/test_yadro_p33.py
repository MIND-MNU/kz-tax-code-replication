"""Правки ядра, пачка p33: nk/property/legal.py (налог на имущество юрлиц и ИП, НК ст. 588-596). Ожидаемые числа считаются по норме в комментариях."""
from datetime import date

import pytest

from nk.property import legal as P


# --- current_payments ---

def test_current_payments_tolko_platelshchik():
    # НК ст. 596 п. 1: плательщик текущих платежей, если расчётная сумма «свыше 300-кратного» МРП: 300 x 4 325 = 1 297 500
    # 86 600 000 x 1,5% = 1 299 000 > 1 297 500: 1 299 000 / 4 = 324 750 (ст. 593 п. 6 равными долями)
    assert P.current_payments(86_600_000, 0.015) == [324_750.0] * 4
    # 86 500 000 x 1,5% = 1 297 500 ровно 300 МРП: не плательщик текущих платежей (ст. 593 п. 5, 6)
    assert P.current_payments(86_500_000, 0.015) is None
    # ИП на упрощённой декларации не плательщик текущих платежей (ст. 596 п. 1)
    assert P.current_payments(100_000_000, 0.015, ip_simplified=True) is None
    # сохранение: 100 000 000 x 1,5% / 4 = 375 000
    assert P.current_payments(100_000_000, 0.015) == [375_000.0] * 4


def test_current_payments_vybytie_postupivshego_v_periode():
    # НК ст. 593 п. 7 ч. 5: выбывший объект, поступивший в текущем периоде, по первоначальной стоимости 13 000 000:
    # 0,015 x 13 000 000 / 13 x 6 (июль-декабрь) = 90 000, на 2 срока (август, ноябрь): 375 000 - 45 000 = 330 000
    got = P.current_payments(100_000_000, 0.015, (), [(7, 10_000_000, None, 13_000_000)])
    assert got == pytest.approx([375_000, 375_000, 330_000, 330_000])
    # прочие объекты: балансовая на начало периода 10 000 000: 0,015 x 10 000 000 / 13 x 6 = 69 230,77; / 2 = 34 615,38
    assert P.current_payments(100_000_000, 0.015, (), [(7, 10_000_000)]) == pytest.approx([375_000, 375_000, 340_384.62, 340_384.62])


def test_current_payments_pervoe_chislo_mesyaca_sroka():
    # НК ст. 596 п. 2 ч. 2: дополнительный расчёт по объектам, поступившим «по состоянию на первое число месяца» срока.
    # Поступление 1 мая: 0,015 x 13 000 000 / 13 x 8 (май-декабрь) = 120 000 на 3 срока: 375 000 + 40 000 = 415 000
    assert P.current_payments(100_000_000, 0.015, [(5, 13_000_000, 1)], ()) == pytest.approx([375_000, 415_000, 415_000, 415_000])
    # 2 мая: с августа на 2 срока: 375 000 + 60 000 = 435 000
    assert P.current_payments(100_000_000, 0.015, [(5, 13_000_000, 2)], ()) == pytest.approx([375_000, 375_000, 435_000, 435_000])


def test_current_payments_sroki():
    # НК ст. 593 п. 6: 25 февраля, мая, августа, ноября 2026 (рабочие дни); ст. 596 п. 2 ч. 1: доп. расчёт не позднее 10 дней до срока:
    # 15.08.2026 суббота, перенос на 17.08.2026 (ст. 64 п. 2, nk/core/calendar.py)
    got = P.current_payments(100_000_000, 0.015, [(7, 13_000_000)], (), year=2026)
    assert [g[0] for g in got] == [date(2026, 2, 25), date(2026, 5, 25), date(2026, 8, 25), date(2026, 11, 25)]
    assert [g[1] for g in got] == pytest.approx([375_000, 375_000, 420_000, 420_000])
    assert [g[2] for g in got] == [None, None, date(2026, 8, 17), None]


# --- is_object ---

def test_is_object_vid_vne_perechnya():
    # защита переключателя: опечатка в виде не должна молча давать «не объект»
    with pytest.raises(ValueError):
        P.is_object(True, 'land_plot')
    assert P.is_object(True, 'building') is True          # сохранение: здание - основное средство (НК ст. 590 п. 1 пп. 1))
    assert P.is_object(True, 'other') is False


def test_is_object_osnovnye_sredstva_i_territoriya():
    # НК ст. 590 п. 1 пп. 1): здание в составе запасов (построено для продажи) не объект
    assert P.is_object(True, 'building', fixed_asset=False) is False
    # п. 2: ИП без бухучёта, здание для перепродажи (запасы, ст. 218 пп. 4)) не основное средство по пп. 9): не объект
    assert P.is_object(False, 'building', fixed_asset=False) is False
    assert P.is_object(False, 'building') is True
    # п. 1: «находящиеся на территории Республики Казахстан»: здание за рубежом не объект
    assert P.is_object(True, 'building', in_kz=False) is False


def test_is_object_aktivy_st316():
    # НК ст. 590 п. 1 пп. 4): активы ст. 316 объект (насос, кислота на закисление), в том числе незавершённые (п. 3 пп. 4))
    assert P.is_object(True, 'art316_asset') is True
    assert P.is_object(True, 'art316_asset', unfinished=True) is True
    # п. 2: у ИП без бухучёта объект только здания и сооружения - основные средства
    assert P.is_object(False, 'art316_asset') is False


# --- rate ---

def test_rate_ip_ne_yurlico_p3():
    # НК ст. 592 п. 3 «Юридические лица, указанные ниже»: ИП не юрлицо, ему 0,5% (п. 2 пп. 1)) при любом прочтении п. 7
    for k in ('library', 'nko', 'social_sphere'):
        assert P.rate({'ip', k}, False, False, None, 'A') == 0.005
        assert P.rate({'simplified_declaration_legal', k}, False, False, None, 'A') == 0.001    # сохранение: юрлицо, вариант А
    assert P.rate({'library'}) == 0.001


def test_rate_priznak_vne_perechnya():
    with pytest.raises(ValueError):
        P.rate({'libary'})


def test_rate_usloviya_podpunktov_p3():
    # п. 3 пп. 5): водохранилище не в госсобственности или не на бюджете: 1,5% (п. 1)
    assert P.rate({'reservoir'}) == 0.001
    assert P.rate({'reservoir'}, state_owned=False) == 0.015 and P.rate({'reservoir'}, budget_funded=False) == 0.015
    # «по объектам»: офис того же юрлица 1,5%
    assert P.rate({'reservoir'}, object_qualifies=False) == 0.015
    # пп. 6): не для орошения земель сельхозтоваропроизводителей и КФХ: 1,5%
    assert P.rate({'irrigation'}, irrigation_for_agri=False) == 0.015
    # пп. 8): аэропорт Астаны или Алматы: 1,5%; иной город 0,1%
    assert P.rate({'airfield_strip'}, city='Алматы') == 0.015 and P.rate({'airfield_strip'}, city='Шымкент') == 0.001
    # пп. 9): технопарк не по Закону о промышленной политике; доля национального института 49%; объект не основного вида: 1,5%
    assert P.rate({'tech_park'}, tech_park_created_under_law=False) == 0.015
    assert P.rate({'tech_park'}, tech_park_institute_share=0.49) == 0.015 and P.rate({'tech_park'}, tech_park_institute_share=0.5) == 0.001
    assert P.rate({'tech_park'}, object_qualifies=False) == 0.015
    # пп. 10): до 01.01.2029 (ст. 848 п. 2 пп. 3)); без стопроцентного участия государства 1,5%
    assert P.rate({'expo'}, year=2028) == 0.001 and P.rate({'expo'}, year=2029) == 0.015
    assert P.rate({'expo'}, expo_state_100=False) == 0.015
    # пп. 4): библиотечное обслуживание не основной вид деятельности: 1,5%
    assert P.rate({'library'}, library_main_activity=False) == 0.015


def test_rate_usloviya_p5():
    # п. 5 пп. 2): объект участника СЭЗ вне приоритетной деятельности; пп. 5): объект управляющей компании не для обслуживания зоны: 1,5%
    assert P.rate({'sez'}) == 0.0 and P.rate({'sez'}, object_qualifies=False) == 0.015
    assert P.rate({'sez_management'}) == 0.0 and P.rate({'sez_management'}, object_qualifies=False) == 0.015


SCALE_602 = [  # НК ст. 602 п. 1 (sources/nk/st_0602.txt:6-53): (стоимость, налог по шкале)
    (1_000_000, 0.0005 * 1_000_000),
    (2_000_000, 0.0005 * 2_000_000),
    (4_000_000, 1000 + 0.0008 * 2_000_000),
    (6_000_000, 2600 + 0.001 * 2_000_000),
    (8_000_000, 4600 + 0.0015 * 2_000_000),
    (10_000_000, 7600 + 0.002 * 2_000_000),
    (12_000_000, 11600 + 0.0025 * 2_000_000),
    (14_000_000, 16600 + 0.003 * 2_000_000),
    (16_000_000, 22600 + 0.0035 * 2_000_000),
    (18_000_000, 29600 + 0.004 * 2_000_000),
    (20_000_000, 37600 + 0.0045 * 2_000_000),
    (30_000_000, 46600 + 0.005 * 10_000_000),
    (75_000_000, 46600 + 0.005 * 55_000_000),
    (100_000_000, 321600 + 0.006 * 25_000_000),
    (150_000_000, 471600 + 0.0065 * 50_000_000),
    (350_000_000, 796600 + 0.007 * 200_000_000),
    (400_000_000, 2196600 + 0.0075 * 50_000_000),
    (450_000_000, 2196600 + 0.0075 * 100_000_000),
    (500_000_000, 2946600 + 0.02 * 50_000_000),
    (900_000_000, 2946600 + 0.02 * 450_000_000),
    (1_800_000_000, 2946600 + 0.02 * 1_350_000_000),
]


@pytest.mark.parametrize('value,tax', SCALE_602)
def test_rate_zhile_programmy_shkala_602(value, tax):
    # НК ст. 592 п. 6, ст. 593 п. 2: перечневое юрлицо по объекту программы: ставки ст. 602 п. 1, эффективная ставка = налог / стоимость
    assert P.rate(set(), False, True, None, 'A', object_value=value) == pytest.approx(tax / value)


def test_rate_zhile_programmy_perechen():
    # п. 6: юрлицо не из перечня уполномоченного органа: по п. 1 1,5%
    assert P.rate(set(), False, True, None, 'A', housing_list_member=False, object_value=2_000_000) == 0.015
    # без стоимости объекта одной ставки у шкалы нет
    assert P.rate(set(), False, True, None, 'A') is None


# --- annual_tax ---

def test_annual_tax_agri_tolko_yurlico():
    # НК ст. 593 п. 1 ч. 2: уменьшение на 70% у юридических лиц - производителей: 100 000 000 x 0,5% x 0,3 = 150 000
    assert P.annual_tax(100_000_000, 0.005, True) == pytest.approx(150_000)
    # ИП-производитель права нет: 500 000
    assert P.annual_tax(100_000_000, 0.005, True, payer_kind='ip') == pytest.approx(500_000)
    with pytest.raises(ValueError):
        P.annual_tax(1, 0.015, payer_kind='too')


def test_annual_tax_zhile_programmy_602():
    # НК ст. 593 п. 2, ст. 602 п. 1: объект 3 000 000: 1 000 + 0,08% x 1 000 000 = 1 800; объект 5 000 000 (дебиторская задолженность): 2 600 + 0,1% x 1 000 000 = 3 600
    assert P.annual_tax(3_000_000, 0.015, housing_program_602=True) == pytest.approx(1_800)
    assert P.annual_tax(5_000_000, None, housing_program_602=True) == pytest.approx(3_600)
    assert P.annual_tax(3_000_000, 0.015) == pytest.approx(45_000)      # обычный плательщик 1,5%


def test_annual_tax_period_neregistrirovannogo():
    # НК ст. 593 п. 9: передача в июле: передающий с 1 января до 1 июля, приобретающий с 1 июля: по 12 000 000 x 1,5% x 6/12 = 90 000
    assert P.annual_tax(12_000_000, 0.015, months=6) == pytest.approx(90_000)
    assert P.annual_tax(12_000_000, 0.015) == pytest.approx(180_000)


def test_annual_tax_srok():
    # НК ст. 593 п. 8, ст. 596 п. 3: 31.03.2027 + 10 дней = 10.04.2027 (суббота) -> 12.04.2027 (ст. 64 п. 2)
    assert P.annual_tax(100_000_000, 0.015, year=2026) == (1_500_000, date(2027, 4, 12))


# --- network_in_base, base_elec_networks ---

def test_network_in_base_usloviya():
    # НК ст. 591 п. 3 ч. 4: исключение только для энергопередающей организации и только для электрических сетей
    assert P.network_in_base(500_000_000, 0.0, 'whole') == 0
    assert P.network_in_base(500_000_000, 0.0, 'whole', energy_transmission_org=False) == 500_000_000
    assert P.network_in_base(500_000_000, 0.0, 'whole', electric=False) == 500_000_000
    # налог учтён в смете с 1 июля: сети в балансовой стоимости на 7 датах из 13 (ст. 591 п. 3 ч. 1): 500 000 000 x 7/13
    assert P.network_in_base(500_000_000, 1.0, 'whole', covered_from_month=7) == pytest.approx(500_000_000 * 7 / 13)
    assert P.network_in_base(500_000_000, 1.0, 'whole') == 500_000_000
    # учёт не по п. 8 ст. 13-1 Закона «Об электроэнергетике»: сети вне базы
    assert P.network_in_base(500_000_000, 1.0, 'whole', per_power_law=False) == 0


def test_base_elec_networks_usloviya():
    assert P.base_elec_networks(1_000_000, False, True) == 0
    assert P.base_elec_networks(1_000_000, False, True, energy_transmission_org=False) == 1_000_000
    assert P.base_elec_networks(1_000_000, False, True, electric=False) == 1_000_000
    # Р3.5-18 вариант Б, учтено 40%: 400 000
    assert P.base_elec_networks(1_000_000, False, True, covered_share=0.4, reading='part') == pytest.approx(400_000)
    assert P.base_elec_networks(1_000_000, False, True, covered_share=0.4, reading='whole') == 0
    # учтено с 1 июля: 7 x 1 300 000 / 13 = 700 000
    assert P.base_elec_networks(1_300_000, True, True, covered_from_month=7) == pytest.approx(700_000)
    # ст. 591 п. 3 ч. 2, 3: оценка обязательств 200 000 при отдельном учёте вне базы: 800 000
    assert P.base_elec_networks(1_000_000, True, False, excluded_obligations=200_000) == pytest.approx(800_000)
    assert P.base_elec_networks(1_000_000, True, False) == 1_000_000


# --- average_annual_value ---

def test_average_annual_value_seti():
    # НК ст. 591 п. 3 ч. 4: сети энергопередающей организации 10 000 000 из 30 000 000 до учёта налога в смете вне базы: 20 000 000
    assert P.average_annual_value([30_000_000] * 13, None, [10_000_000] * 13) == pytest.approx(20_000_000)
    assert P.average_annual_value([30_000_000] * 13) == pytest.approx(30_000_000)
    with pytest.raises(ValueError):
        P.average_annual_value([1.0] * 13, None, [1.0] * 12)


# --- leased_share ---

def test_leased_share_vid_i_period():
    # НК ст. 591 п. 5: база по доле переданного только у религиозных объединений и госпредприятий исправительных учреждений: 300 / 1000 = 0,3
    assert P.leased_share(300, 1000, 240_000_000, 800_000_000, 'area') == pytest.approx(0.3)
    assert P.leased_share(300, 1000, 240_000_000, 800_000_000, 'area', lessor_kind='prison_enterprise') == pytest.approx(0.3)
    # иное юрлицо (ст. 588 п. 1 пп. 1)): база вся, 1,0 (так же для земли ст. 585 п. 2 / ст. 571 п. 1)
    assert P.leased_share(300, 1000, 240_000_000, 800_000_000, 'area', lessor_kind='other') == 1.0
    assert P.leased_share(300, 1000, 0, 1, 'area', lessor_kind='other') == 1.0
    with pytest.raises(ValueError):
        P.leased_share(300, 1000, 0, 1, 'area', lessor_kind='too')
    # ст. 591 п. 3 ч. 1: передана с 1 июля: 7 из 13 дат: 0,3 x 7/13
    assert P.leased_share(300, 1000, 240_000_000, 800_000_000, 'area', leased_dates_13=7) == pytest.approx(0.3 * 7 / 13)


# --- payer_in_case ---

def test_payer_in_case_usloviya():
    # НК ст. 67 п. 2: управляющий исполняет обязательства с даты госрегистрации права (или договора); до неё по общим правилам
    assert P.payer_in_case('trust_state', False, False) == 'manager'
    assert P.payer_in_case('trust_state', False, False, trust_started=False) == 'by_general_rules'
    # ст. 589 п. 3: один собственник «по согласованию между ними»; согласования нет: каждый (ст. 588 п. 1, Р3.5-19 Б)
    assert P.payer_in_case('joint') == 'one_by_agreement'
    assert P.payer_in_case('joint', joint_agreed=False) == 'each_owner'
    # ст. 589 п. 4: финансовая аренда, не соответствующая МСФО и законодательству о бухучёте: по общим правилам
    assert P.payer_in_case('finance_rent') == 'lessor'
    assert P.payer_in_case('finance_rent', finance_rent_compliant=False) == 'by_general_rules'
    # ст. 589 п. 6: без акта приёмки (сделки) или объект, не подлежащий регистрации: п. 6 не применяется
    assert P.payer_in_case('unregistered') == 'actual_user'
    assert P.payer_in_case('unregistered', unregistered_basis=False) == 'by_general_rules'
    assert P.payer_in_case('unregistered', registration_required=False) == 'by_general_rules'
