"""В3-105 п. 1 часть 6: тесты по нормам для выживших мутантов nk/property/legal.py, nk/land/tax.py, nk/transport/tax.py
(разбор в data/results/v3_mutants_b105_razbor.csv)."""
from datetime import date

import pytest

from nk.land import tax as land
from nk.property import legal as prop
from nk.property.individual import progressive_tax
from nk.transport import tax as tr


# --- Имущество юридических лиц (НК ст. 593, 595) ---

def test_cr_593_p6_sroki_tekushchih_platezhej():
    """НК ст. 593 п. 6, п. 8: 25 февраля, мая, августа, ноября; итог на 10-й день после срока декларации (31 марта)."""
    dates, final = prop.payment_dates(2026)
    assert dates == [date(2026, 2, 25), date(2026, 5, 25), date(2026, 8, 25), date(2026, 11, 25)]
    # было 10.04.2027 без переноса, по норме 10.04.2027 суббота -> 12.04.2027 понедельник (ст. 64 п. 2)
    assert final == date(2027, 4, 12)


def test_cr_593_p1_okruglenie_do_kopeek():
    """НК ст. 593 п. 1: налог в тенге с округлением до тиын: 1 234 567,89 * 1,5 % = 18 518,51835 -> 18 518,52."""
    assert prop.annual_tax(1_234_567.89, 0.015) == 18_518.52
    assert prop.annual_tax(1_234_567.89, 0.015, agri_producer_reduction=True) == 5_555.56


def test_cr_593_p2_summa_po_ob_ektam_okruglyaetsya_do_kopeek():
    """НК ст. 593 п. 2, ст. 602 п. 1: сумма по объектам округляется до тиын, не до десятых долей тиына."""
    objs = [([1_234_567.891] * 13, [0.0] * 13, False)]
    expected = round(progressive_tax(1_234_567.891), 2)
    got = prop.housing_program_tax_by_objects(objs)
    assert got == expected
    assert got == round(got, 2)
    assert prop.housing_program_tax_by_objects([]) == 0.0


def test_cr_595_p2_period_lessora_ot_mesyaca_do_mesyaca():
    """НК ст. 595 п. 2: период по месяцам, от 1-го числа месяца передачи до 1-го числа месяца возврата;
    передача и возврат в одном месяце: 0 месяцев, возврат раньше передачи: тоже 0, не 1."""
    assert prop.period_for_lessor('x', 5, 5) == 0
    assert prop.period_for_lessor('x', 5, 3) == 0
    assert prop.period_for_lessor('x', 5, 8) == 3
    assert prop.period_for_lessor('x', 5, None) == 8


def test_cr_591_p3_seti_v_tarifnoy_smete_isklyucheny_tselikom():
    """НК ст. 591 п. 3 ч. 4: стоимость сетей не включается в базу до учёта налога в тарифной смете: пока не учтён: 0,
    учтён (вариант А, доля 1,0): включается полностью; прочие сети: полностью."""
    assert prop.base_elec_networks(1_000_000.0, True, True) == 1_000_000.0
    assert prop.base_elec_networks(1_000_000.0, False, True) == 0.0
    assert prop.base_elec_networks(1_000_000.0, True, False) == 1_000_000.0


# --- Земельный налог (НК ст. 579, 581, 582) ---

def test_cr_582_p1_pochti_predel_korrektirovki_dopustim():
    """НК ст. 582 п. 1: корректировка ровно 50 процентов допустима (и в пределах допуска 1e-12), 50,01 процента нет."""
    assert land.local_factor(0.5, 'settlement') == 1.5
    assert land.local_factor(land.LOCAL_ADJ_MAX + 1e-12, 'settlement') == pytest.approx(1.5)
    with pytest.raises(ValueError):
        land.local_factor(0.5001, 'settlement')


def test_cr_579_p2_predel_snizheniya_promyshlennosti_30_procentov():
    """НК ст. 579 п. 2: снижение до 30 процентов включительно допустимо, больше нет."""
    assert land.local_factor(-0.3, 'industry_inside') == pytest.approx(0.7)
    assert land.local_factor(-land.INDUSTRY_CUT_MAX - 1e-12, 'industry_inside') == pytest.approx(0.7)
    with pytest.raises(ValueError):
        land.local_factor(-0.3001, 'industry_inside')


def test_cr_581_p4_ne_ispolzuemyy_stroitelstvo_x10():
    """НК ст. 581 п. 4: земли промышленности вне населённых пунктов, неиспользуемые под строительство: ставка в 10 раз выше."""
    plain = land.annual_tax(land.Parcel('industry_outside', 10.0, bonitet=40))
    unused = land.annual_tax(land.Parcel('industry_outside', 10.0, bonitet=40, unused_construction=True))
    assert plain > 0
    assert unused == pytest.approx(plain * 10, abs=0.02)


def test_cr_581_p5_ne_ispolzuemyy_selhoz_otklyuchaet_mestnuyu_korrektirovku():
    """НК ст. 581 п. 5 и ст. 582 п. 1: на неиспользуемые по п. 4, 5 участки местная корректировка не распространяется;
    признак «не используется» работает и по одному из двух оснований (сельхоз, без строительства)."""
    p = land.Parcel('protected', 10.0, bonitet=40, protected_use='agri', unused_agri=True, granted_permanent=True)
    assert land.annual_tax(p, adj=0.2, x40_scope='B') == land.annual_tax(p, adj=0.0, x40_scope='B')
    assert land.annual_tax(p, adj=0.2) > land.annual_tax(p, adj=0.0)   # вариант А (Р-32): x40 нет, корректировка действует
    q = land.Parcel('protected', 10.0, bonitet=40, protected_use='agri', unused_agri=True, distressed_assets_org=True, granted_permanent=True)
    # организация по улучшению кредитных портфелей: повышенной ставки нет, значит корректировка действует
    assert land.annual_tax(q, adj=0.2) > land.annual_tax(q, adj=0.0)


def test_cr_582_p1_reshenie_do_1_dekabrya_vstupaet_s_1_yanvarya():
    """НК ст. 582 п. 1 ч. 3: решение, принятое до 1 декабря (включая 30 ноября и 1 декабря), действует с 1 января следующего года."""
    assert land.local_decision_effective(2026, 11, 30) == (date(2027, 1, 1), True)
    assert land.local_decision_effective(2026, 12, 1) == (date(2027, 1, 1), True)
    assert land.local_decision_effective(2026, 3, 15) == (date(2027, 1, 1), True)
    assert land.local_decision_effective(2026, 12, 15)[1] is False


# --- Транспортный налог (НК ст. 563-566) ---

def test_cr_565_p4_nadbavka_s_1501_kub_sm():
    """НК ст. 565 п. 4: надбавка 7 тенге за единицу сверх нижней границы градации; 1500 куб. см: нет, 1501: 7 тенге."""
    assert tr.surcharge(tr.Vehicle('car', engine_cc=1500)) == 0.0
    assert tr.surcharge(tr.Vehicle('car', engine_cc=1501)) == 7.0
    assert tr.annual_tax(tr.Vehicle('car', engine_cc=1501)) == 3 * 4325 + 7


def test_cr_564_p2_karernyy_samosval_ot_40_t_ne_obekt():
    """НК ст. 564 п. 2 пп. 1): карьерный самосвал грузоподъёмностью от 40 т не объект; 39,9 т объект; другой вид с полем 40 т объект."""
    assert not tr.is_object(tr.Vehicle('quarry_dump_truck', dump_truck_payload_t=40))
    assert tr.is_object(tr.Vehicle('quarry_dump_truck', dump_truck_payload_t=39.9))
    assert tr.is_object(tr.Vehicle('car', engine_cc=1000, dump_truck_payload_t=50))


def test_cr_565_p1_letatelnyy_bez_mosnosti_ne_oblagaetsya_po_umolchaniyu():
    """НК ст. 565 п. 1 пункт 7: ставка летательных с киловатта; мощность не задана: 0 кВт, налог 0."""
    assert tr.annual_tax(tr.Vehicle('aircraft')) == 0.0
    assert tr.annual_tax(tr.Vehicle('aircraft', power_kw=100)) == round(0.04 * 100 * 4325, 2)


def test_cr_565_p6_vozrast_po_umolchaniyu_god_vypuska_2026():
    """НК ст. 565 п. 6, п. 8: возраст = разность календарных лет; при году выпуска по умолчанию 2026 в 2037 году возраст 11 лет: 0,7."""
    v = tr.Vehicle('car', engine_cc=1000)
    assert tr.annual_tax(v, 2036) == 4325.0
    assert tr.annual_tax(v, 2037) == round(4325 * 0.7, 2)
    assert tr.annual_tax(v, 2046) == round(4325 * 0.7, 2)
    assert tr.annual_tax(v, 2047) == round(4325 * 0.5, 2)


def test_cr_563_p3_pp2_kfh_bez_pashni_gruzovye_ne_osvobozhdayutsya():
    """НК ст. 563 п. 3 пп. 2): норма 1000 кВт на 1000 га пашни; пашни нет (по умолчанию 0): освобождения грузовых нет."""
    t = tr.Vehicle('truck', payload_t=2.0, power_kw=100.0)
    full = tr.annual_tax(t)
    assert tr.org_tax([t], 2026, 'kfh_regime') == full
    assert tr.org_tax([t], 2026, 'kfh_regime', arable_ha=0.0) == full
    assert tr.org_tax([t], 2026, 'kfh_regime', arable_ha=500.0) == 0.0


def test_cr_563_p3_pp2_okruglenie_edinicy_rovno_odna_ne_menyaetsya():
    """НК ст. 563 п. 3 пп. 2): ровно одна единица не округляется; 1,5 -> 2; 1,4 остаётся 1,4."""
    assert tr.round_units(1.0) == 1.0
    assert tr.round_units(1.5) == 2
    assert tr.round_units(1.4) == 1.4
    assert tr.round_units(0.7) == 0.7


# --- Часть 2: остальные места property/legal.py ---

def test_cr_592_p4_peredacha_v_arendu_menyaet_stavku_0_1_na_1_5():
    """НК ст. 592 п. 3, 4: библиотека (0,1 %): без передачи в аренду 0,1 %, с передачей 1,5 %; НКО по пп. 1) остаётся по 0,1 %."""
    assert prop.rate({'library'}) == 0.001
    assert prop.rate({'library'}, leases_out=False) == 0.001
    assert prop.rate({'library'}, leases_out=True) == 0.015
    assert prop.rate({'nko'}, leases_out=True) == 0.001
    assert prop.rate({'nko'}, leases_out=False) == 0.001


def test_cr_591_p3_chast_stoimosti_setey_ogranichena_ot_0_do_1():
    """НК ст. 591 п. 3 ч. 4, вариант Б Р3.5-18: в базу входит доля стоимости, равная учтённой доле налога, от 0 до 1."""
    assert prop.network_in_base(1000.0, 1.5, 'part') == 1000.0
    assert prop.network_in_base(1000.0, -0.5, 'part') == 0.0
    assert prop.network_in_base(1000.0, 0.25, 'part') == 250.0
    assert prop.network_in_base(1000.0, 0.0, 'part') == 0.0


@pytest.mark.parametrize('month,expected', [
    (2, [375000.0, 430000.0, 430000.0, 430000.0]),
    (5, [375000.0, 375000.0, 435000.0, 435000.0]),
    (8, [375000.0, 375000.0, 375000.0, 450000.0]),
])
def test_cr_593_p5_korrektirovka_s_pervogo_sroka_posle_postupleniya(month, expected):
    """НК ст. 593 п. 5-7, ст. 596 п. 2 ч. 2 (Б2-13): поступление 13 000 000 при базе 100 000 000 и ставке 1,5 %: корректировка
    15 000 * (13 - месяц), делится поровну на сроки, начиная с первого срока после месяца поступления (месяц срока не включается)."""
    assert prop.current_payments(100_000_000, 0.015, additions=[(month, 13_000_000)]) == expected


def test_cr_593_p5_korrektirovka_okruglyaetsya_do_tiyn():
    """НК ст. 593 п. 5: 0,015 * 1 000 000 / 13 * 12 / 4 = 3 461,538...; платёж 378 461,54 (два знака)."""
    got = prop.current_payments(100_000_000, 0.015, additions=[(1, 1_000_000)])
    assert got[0] == 378_461.54
    assert got == [round(x, 2) for x in got]


def test_cr_593_p7_vybytie_ne_daet_otritsatelnogo_platezha():
    """НК ст. 593 п. 7: платёж не бывает отрицательным: выбытие всей базы в январе: платежи 0."""
    got = prop.current_payments(100_000_000, 0.015, disposals=[(1, 100_000_000)])
    assert all(x >= 0.0 for x in got)


def test_cr_592_p4_peredacha_v_arendu_variant_b_p7():
    """НК ст. 592 п. 4, п. 7, вариант Б Р2-7 (ставка по порядку пунктов): та же логика передачи в аренду."""
    assert prop.rate({'library'}, p7_reading='B') == 0.001
    assert prop.rate({'library'}, leases_out=True, p7_reading='B') == 0.015
    assert prop.rate({'nko'}, leases_out=True, p7_reading='B') == 0.001
    assert prop.rate({'ip', 'library'}, p7_reading='B') == 0.005
    assert prop.rate({'ip', 'library'}, p7_reading='A') == 0.005    # было 0.001; по норме ст. 592 п. 3 ставка 0,1% только у юрлиц, ИП 0,5% (п. 2 пп. 1))


# --- В3-105 п. 1 часть 8: выжившие мутанты nk/land/tax.py ---

def test_cr_577_stroki_27_28_zhile_graf4():
    """НК ст. 577, строки 27, 28, графа 4 (жилищный фонд): 0,39 и 0,19 тенге за кв. м, не от ставки центра."""
    assert land.settlement_rate(27, housing=True) == 0.39
    assert land.settlement_rate(28, housing=True) == 0.19
    assert land.settlement_rate(27, housing=True, centre_rate=5.0) == 0.39


def test_cr_577_stroki_27_28_procenty_ot_centra():
    """НК ст. 577, строки 27, 28, графа 3: 85 и 75 процентов ставки областного центра: 1,2 -> 1,02 и 0,9."""
    assert land.settlement_rate(27, False, 1.2) == 1.02
    assert land.settlement_rate(28, False, 1.2) == 0.9


def test_cr_577_okruglenie_stavki_centra_ekvivalentno():
    """Округление до 4 знаков в строках 27, 28 (мутант 4 -> 5) эквивалентно: все ставки таблицы ст. 577 имеют не более 2 знаков,
    85 и 75 процентов дают не более 4 знаков, округление до 4 и до 5 знаков одно и то же."""
    for r in land.T['settlements'].values():
        for v in (r['non_housing'], r['housing']):
            assert round(0.85 * v, 4) == round(0.85 * v, 5)
            assert round(0.75 * v, 4) == round(0.75 * v, 5)


def test_cr_581_p4_stroki_27_30_bez_nadbavki_v_naselennom_punkte():
    """НК ст. 581 п. 4: десятикратная ставка не применяется к строкам 27-30 таблицы ст. 577; строка 26 (5,02 тг) умножается: 50,2."""
    for row, centre in ((27, 1.2), (28, 1.2), (29, None), (30, None)):
        base = land.base_rate(land.Parcel('settlement', 100, row=row, centre_rate=centre))
        got = land.base_rate(land.Parcel('settlement', 100, row=row, centre_rate=centre, unused_construction=True))
        assert got == base
    assert land.base_rate(land.Parcel('settlement', 100, row=26, unused_construction=True)) == pytest.approx(50.2)


def test_cr_581_p4_stroki_27_30_bez_nadbavki_blizhnego_punkta():
    """НК ст. 581 п. 1-4: парковка на землях другой категории по ставке близлежащего пункта: для строк 27-30 надбавки нет,
    для строки 26: 5,02 * 10 000 * 10 = 502 000."""
    for row, centre in ((27, 1.2), (28, 1.2), (29, None), (30, None)):
        a = land.base_rate(land.Parcel('industry_outside', 1, bonitet=40, use='parking', nearby_row=row, centre_rate=centre))
        b = land.base_rate(land.Parcel('industry_outside', 1, bonitet=40, use='parking', nearby_row=row, centre_rate=centre, unused_construction=True))
        assert a == b
    assert land.base_rate(land.Parcel('industry_outside', 1, bonitet=40, use='parking', nearby_row=26, unused_construction=True)) == pytest.approx(502_000)


def test_cr_580_zemli_zapasa_pod_selhoz_x40():
    """НК ст. 580, ст. 581 п. 5: охраняемые земли в сельхозпользовании без использования: ставка ст. 576 (балл 40, степь: 120,6) * 40 = 4 824."""
    p = land.Parcel('forest', 10.0, bonitet=40, protected_use='agri', unused_agri=True, granted_permanent=True)
    assert land.base_rate(p, x40_scope='B') == pytest.approx(4824.0)
    assert land.base_rate(p) == pytest.approx(120.6)     # вариант А (Р-32): земли лесного фонда не сельхозназначения, x40 нет
    assert land.base_rate(land.Parcel('forest', 10.0, bonitet=40, protected_use='agri', granted_permanent=True)) == pytest.approx(120.6)


def test_cr_583_p9_kondominium_rus_i_kaz():
    """НК ст. 583 п. 9: участок 1000 кв. м, доли 0,2, 0,3, 0,5: рус 200 / 300 / 500, каз 200 / 800 / 0."""
    r = land.condo_split(1000, 0.2, 0.3, 0.5, 'rus')
    assert (r['physical_housing_untaxed_m2'], r['housing_col4_m2'], r['nonresidential_col3_m2']) == (200.0, 300.0, 500.0)
    k = land.condo_split(1000, 0.2, 0.3, 0.5, 'kaz')
    assert (k['physical_housing_untaxed_m2'], k['housing_col4_m2'], k['nonresidential_col3_m2']) == (200.0, 800.0, 0.0)


def test_cr_583_p1_annual_tax_vse_mnozhiteli():
    """НК ст. 583 п. 1, ст. 582: налог = ставка * площадь * (1 + корректировка) * коэффициент * доля * месяцы / 12, округление до тиын."""
    p = land.Parcel('industry_outside', 10.0, bonitet=40)
    base = land.base_rate(p)
    assert land.annual_tax(p, adj=0.1, coef=0.1, share=0.5, months=7) == round(base * 10.0 * 1.1 * 0.1 * 0.5 * 7 / 12, 2)
    assert land.annual_tax(p) == round(base * 10.0, 2)
    assert land.annual_tax(p, share=0.25) == round(base * 10.0 * 0.25, 2)
    q = land.Parcel('industry_outside', 0.001234, bonitet=100)
    assert land.annual_tax(q) == round(land.base_rate(q) * 0.001234, 2)


def test_cr_581_p3_parking_mnozhitel_granicy():
    """НК ст. 581 п. 3 ч. 3: множитель для парковок от 1 до 10 включительно: 1, 1,05 и 10 допустимы; 0,99 и 10,01 ошибка."""
    for m in (1.0, 1.05, 10.0):
        assert land.parking_local_multiplier(m) == m
    for m in (0.99, 10.01):
        with pytest.raises(ValueError):
            land.parking_local_multiplier(m)


def test_cr_582_p1_chast3_resheniye_1_dekabrya():
    """НК ст. 582 п. 1 ч. 3: решение 01.12.2026 вовремя (с 01.01.2027); 15.12.2026 поздно: А с 01.01.2028, Б не действует."""
    assert land.local_decision_effective(2026, 12, 1) == (date(2027, 1, 1), True)
    assert land.local_decision_effective(2026, 11, 30) == (date(2027, 1, 1), True)
    assert land.local_decision_effective(2026, 12, 2) == (date(2028, 1, 1), False)
    assert land.local_decision_effective(2026, 12, 15) == (date(2028, 1, 1), False)
    assert land.local_decision_effective(2026, 12, 15, 'B') == (None, False)


def test_cr_583_p7_bonitet_smezhnyh_min_max_mean():
    """НК ст. 583 п. 7 и Р2-5: смежные участки 60 и 80: среднее 70, минимум 60, максимум 80."""
    assert land.bonitet_when_unknown([60, 80]) == 70
    assert land.bonitet_when_unknown([60, 80], 'min') == 60
    assert land.bonitet_when_unknown([60, 80], 'max') == 80


def test_r32_x40_scope_oba_varianta():
    """НК ст. 581 п. 5, развилка Р-32: 10 га леса в сельхозпользовании, балл 40, не используется: А 1 206 тг, Б 48 240 тг; земли сельхозназначения x40 в обоих вариантах."""
    p = land.Parcel('forest', 10.0, bonitet=40, protected_use='agri', unused_agri=True, granted_permanent=True)
    assert land.annual_tax(p) == pytest.approx(1206.0)
    assert land.annual_tax(p, x40_scope='B') == pytest.approx(48240.0)
    a = land.Parcel('agri', 10.0, bonitet=40, unused_agri=True)
    assert land.annual_tax(a) == land.annual_tax(a, x40_scope='B') == pytest.approx(10 * 120.6 * 40)
    d = land.Parcel('defense_agri_use', 10.0, bonitet=40, unused_agri=True)
    assert land.annual_tax(d) == pytest.approx(1206.0) and land.annual_tax(d, x40_scope='B') == pytest.approx(48240.0)
