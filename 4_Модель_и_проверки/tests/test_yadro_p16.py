"""Правки ядра, пачка p16: nk/ipn/worker.py. Ожидаемые числа посчитаны по тексту норм (расчёт в комментариях).
МРП 4 325, МЗП 85 000 (2026). Базовый вычет 30 x 4 325 = 129 750 в месяц (НК ст. 403)."""
import pytest

from nk.ipn.params import Params
from nk.ipn.worker import base_deduction_cum

A = pytest.approx
P = Params()


# --- base_deduction_cum: НК ст. 403, ст. 437 п. 3 ---
def test_base_deduction_cum_sohranenie():
    assert base_deduction_cum(1, P, True) == A(30 * 4325)          # НК ст. 403: 129 750
    assert base_deduction_cum(12, P, True) == A(360 * 4325)        # 1 557 000
    assert base_deduction_cum(13, P, True) == A(360 * 4325)        # потолок 360 МРП
    assert base_deduction_cum(0, P, True) == 0.0
    assert base_deduction_cum(7, P, True) == A(7 * 30 * 4325)      # один агент весь год: 908 250


def test_base_deduction_cum_otricatelnye_mesyacy():
    # НК ст. 403: вычет «за каждый календарный месяц», месяцев меньше нуля нет: значение отвергается
    with pytest.raises(ValueError):
        base_deduction_cum(-1, P, True)


def test_base_deduction_cum_smena_agenta():
    # НК ст. 437 п. 3 ч. 3: при смене агента в июле непримененный у прежнего агента вычет за январь-июнь не учитывается:
    # у нового агента за 7-й месяц 1 x 30 x 4 325 = 129 750
    assert base_deduction_cum(7, P, True, first_month=7) == A(1 * 30 * 4325)
    assert base_deduction_cum(12, P, True, first_month=7) == A(6 * 30 * 4325)   # 778 500
    assert base_deduction_cum(6, P, True, first_month=7) == 0.0
    with pytest.raises(ValueError):
        base_deduction_cum(7, P, True, first_month=0)


# --- opv: Соцкодекс ст. 248 п. 2, п. 3, ст. 249 п. 1 ---
from nk.ipn.worker import opv  # noqa: E402


def test_opv_sohranenie():
    assert opv(300_000) == A(30_000)                 # ст. 249 п. 1 пп. 1): 10 % x 300 000
    assert opv(5_000_000) == A(425_000)              # предел 50 x 85 000 = 4 250 000
    assert opv(50_000) == A(5_000)


def test_opv_ip_dohod_dlya_nalogooblozheniya():
    # ст. 249 п. 1 пп. 2) ч. 2: «но не более дохода, определяемого для целей налогообложения»: заявлено 300 000, доход 200 000:
    # 10 % x 200 000 = 20 000
    assert opv(300_000, payer='ip', tax_income=200_000) == A(20_000)
    # пп. 3) так же для ГПХ с не агентом
    assert opv(300_000, payer='self', tax_income=200_000) == A(20_000)
    assert opv(300_000, payer='ip') == A(30_000)


def test_opv_ip_dohody_bez_opv():
    # ст. 249 п. 1 пп. 2) ч. 2: «за исключением доходов, с которых не уплачиваются ОПВ»: 300 000 - 100 000 = 200 000, ОПВ 20 000
    assert opv(300_000, payer='ip', non_opv_income=100_000) == A(20_000)


def test_opv_ip_pravo_1_mzp():
    # ст. 249 п. 1 пп. 2) ч. 4: доход 50 000 < 1 МЗП, право использовано: 10 % x 85 000 = 8 500; не использовано: 5 000
    assert opv(50_000, payer='ip', min_mzp=True) == A(8_500)
    assert opv(50_000, payer='ip') == A(5_000)
    with pytest.raises(ValueError):
        opv(50_000, payer='self', min_mzp=True)


@pytest.mark.parametrize('reason', ['pension_age', 'inv12_permanent', 'military', 'service_pension'])
def test_opv_osvobozhdenie(reason):
    # ст. 248 п. 3 пп. 1)-4): освобождаются от ОПВ: 0
    assert opv(300_000, exempt=reason) == 0.0


def test_opv_inv12_po_zayavleniyu():
    # ст. 248 п. 3 пп. 2) ч. 2: «уплата ... осуществляется по заявлению»: 10 % x 300 000 = 30 000
    assert opv(300_000, exempt='inv12_permanent', inv12_statement=True) == A(30_000)


def test_opv_inostranec_r3_6_4():
    # Р3.6-4: А (буква ст. 248 п. 2 пп. 1)) 30 000, Б 0
    assert opv(300_000, foreigner=True) == A(30_000)
    assert opv(300_000, foreigner=True, foreigner_reading='B') == 0.0


def test_opv_vne_perechnya():
    for kw in ({'payer': 'ИП'}, {'exempt': 'pensioner'}, {'foreigner_reading': 'C'}, {'tax_income': 1.0}):
        with pytest.raises(ValueError):
            opv(300_000, **kw)


# --- ipn_scale: НК ст. 363 пп. 1)-4) ---
from nk.ipn.worker import ipn_scale  # noqa: E402


def test_ipn_scale_sohranenie():
    assert ipn_scale(10_000_000) == A(1_000_000)                    # пп. 1): 10 %
    # пп. 1): 8 500 x 4 325 = 36 762 500; 3 676 250 + 15 % x 63 237 500 = 3 676 250 + 9 485 625 = 13 161 875
    assert ipn_scale(100_000_000) == A(13_161_875)
    assert ipn_scale(0) == 0.0


def test_ipn_scale_chastnaya_praktika():
    # пп. 2): 9 % x 10 000 000 = 900 000
    assert ipn_scale(10_000_000, kind='p2') == A(900_000)


def test_ipn_scale_dividendy():
    # пп. 3): 5 % до 230 000 x 4 325 = 994 750 000: 1 000 000 -> 50 000; 100 000 000 -> 5 000 000
    assert ipn_scale(1_000_000, kind='p3') == A(50_000)
    assert ipn_scale(100_000_000, kind='p3') == A(5_000_000)


def test_ipn_scale_ip_obshiy_rezhim():
    # пп. 4): 10 % до 994 750 000: 100 000 000 -> 10 000 000;
    # 1 000 000 000: 99 475 000 + 15 % x 5 250 000 = 99 475 000 + 787 500 = 100 262 500
    assert ipn_scale(100_000_000, kind='p4') == A(10_000_000)
    assert ipn_scale(1_000_000_000, kind='p4') == A(100_262_500)


def test_ipn_scale_vne_perechnya():
    with pytest.raises(ValueError):
        ipn_scale(1_000_000, kind='dividends')


# --- vosms: закон об ОСМС ст. 14 п. 2, ст. 28, ст. 29 ---
from nk.ipn.worker import vosms  # noqa: E402


def test_vosms_sohranenie():
    assert vosms(300_000) == A(6_000)               # ст. 28 п. 1: 2 % с 2021 года
    assert vosms(2_000_000) == A(34_000)            # п. 5-2: 20 x 85 000 = 1 700 000, 2 % = 34 000
    assert vosms(-100) == 0.0                       # отрицательного объекта нет


def test_vosms_god():
    # ст. 28 п. 1: с 1 января 2020 года 1 %: 3 000; с 2021 года 2 %: 6 000
    assert vosms(300_000, year=2020) == A(3_000)
    assert vosms(300_000, year=2021) == A(6_000)
    with pytest.raises(ValueError):
        vosms(300_000, year=2019)


def test_vosms_drugoy_rabotodatel_spravka():
    # ст. 28 п. 5-2: у первого 2 000 000, взнос с 1 700 000 уплачен, справка есть: у второго 0; справки нет: 2 % x 500 000 = 10 000
    assert vosms(500_000, other_paid_base=1_700_000) == 0.0
    assert vosms(500_000) == A(10_000)
    # у первого 1 500 000: у второго объект не больше 1 700 000 - 1 500 000 = 200 000, взнос 4 000
    assert vosms(500_000, other_paid_base=1_500_000) == A(4_000)


def test_vosms_samostoyatelny_platelshik():
    # ст. 28 п. 4, п. 6: 5 % x 85 000 = 4 250 при любом доходе
    assert vosms(2_000_000, payer='self') == A(0.05 * 85_000)


def test_vosms_rabotnik_ep():
    # ст. 28 п. 1-1: 8,1 % от ставки ЕП 24,8 % (НК ст. 822 п. 1): 300 000 x 0,248 x 0,081 = 6 026,40
    assert vosms(300_000, ep_employer=True) == A(6_026.40)


def test_vosms_obekt_st29():
    # ст. 29 п. 1: доход минус уменьшения ст. 400 п. 1: (300 000 - 100 000) x 2 % = 4 000
    assert vosms(300_000, reduction=100_000) == A(4_000)
    # ст. 29 п. 1 ч. 2: дипломат, начислено в РК в тенге 300 000 из 500 000: 6 000
    assert vosms(500_000, diplomat_kz_income=300_000) == A(6_000)
    # ст. 29 п. 4: выплата 50 000 не доход: (300 000 - 50 000) x 2 % = 5 000
    assert vosms(300_000, non_income=50_000) == A(5_000)


@pytest.mark.parametrize('reason', ['st26', 'military', 'special', 'law_enforcement', 'civil_protection'])
def test_vosms_osvobozhdenie(reason):
    # ст. 28 п. 7 пп. 1)-5): освобождаются: 0
    assert vosms(400_000, exempt=reason) == 0.0


def test_vosms_inostranec():
    # ст. 14 п. 2 ч. посл.: иностранец без постоянного проживания, не кандас, не плательщик взносов
    assert vosms(300_000, foreigner=True) == 0.0


def test_vosms_vne_perechnya():
    for kw in ({'payer': 'ip'}, {'exempt': 'pensioner'}):
        with pytest.raises(ValueError):
            vosms(300_000, **kw)


# --- social_deduction: НК ст. 404 п. 1 ---
from nk.ipn.worker import social_deduction  # noqa: E402

D882 = 882 * 4325        # 3 814 650
D5000 = 5000 * 4325      # 21 625 000


def test_social_deduction_sohranenie():
    assert social_deduction('inv12') == A(D5000)
    assert social_deduction('other') == A(D882)
    assert social_deduction(None) == 0.0


def test_social_deduction_vne_perechnya():
    # значение вне перечня: ValueError, а не молча 0. Было: и 'inv3' давал ValueError; по норме 3 группа законное основание пп. 2)
    # (НК ст. 404 п. 1 пп. 2) абз. 2): с I11a social_deduction('inv3') = 882 МРП (tests/test_yadro_i11a.py)
    with pytest.raises(ValueError):
        social_deduction('inv4')
    assert social_deduction('inv3') == A(D882)


def test_social_deduction_tyl_6_mesyacev():
    # пп. 2): «не менее шести месяцев»: 6 месяцев 3 814 650, 5 месяцев 0
    assert social_deduction('other', ww2_work_months=6) == A(D882)
    assert social_deduction('other', ww2_work_months=5) == 0.0


def test_social_deduction_za_kazhdogo():
    # пп. 3) «за каждого такого ребенка»: двое детей с инвалидностью 2 x 3 814 650 = 7 629 300
    assert social_deduction('other', disabled_children_under_18=2) == A(2 * D882)
    # ребёнку весь год 18 и больше (без инвалидности с детства): в число детей до 18 лет не входит: 0
    assert social_deduction('other', disabled_children_under_18=0) == 0.0
    # «за каждое такое лицо в течение его жизни»: двое подопечных с инвалидностью с детства: 7 629 300
    assert social_deduction('other', disabled_from_childhood_wards=2) == A(2 * D882)


def test_social_deduction_usynovlenie_r3_6_2():
    # Р3.6-2: усыновитель здорового ребёнка до 18 лет: А 3 814 650, Б 0
    assert social_deduction('other', adopted_under_18=1) == A(D882)
    assert social_deduction('other', adopted_under_18=1, adoption_reading='B') == 0.0


def test_social_deduction_priemnaya_semya_dogovor():
    # «на период срока действия договора»: договора в году нет, приёмных детей по договору 0: вычета нет
    assert social_deduction('other', foster_children=1) == A(D882)
    assert social_deduction('other', foster_children=0, disabled_children_under_18=0) == 0.0


def test_social_deduction_isklyucheniya_pp3():
    # пп. 3) не применяется к опекуну по службе и к вступающему в брак с родителем усыновляемого: 0
    assert social_deduction('other', guardian_excluded=True) == 0.0
    assert social_deduction('other', adopted_under_18=1, guardian_excluded=True) == 0.0


def test_social_deduction_summa_osnovaniy():
    # п. 1: основания самостоятельны: инвалидность 2 группы и родитель ребёнка с инвалидностью 21 625 000 + 3 814 650 = 25 439 650
    assert social_deduction('inv12', disabled_children_under_18=1) == A(D5000 + D882)


# --- withhold_year: НК ст. 400 п. 1, 402, 403, 404, 437, 441 ---
from nk.ipn.worker import withhold_year  # noqa: E402

# 1 000 000 в месяц, год: доход 12 000 000, ОПВ 1 200 000, ВОСМС 12 x 20 000 = 240 000, базовый 360 x 4 325 = 1 557 000:
# облагаемый без социального вычета 12 000 000 - 1 440 000 - 1 557 000 = 9 003 000
T0 = 9_003_000


def test_withhold_year_sohranenie():
    r = withhold_year([400_000, 400_000])
    # месяц 1: 400 000 - 40 000 - 8 000 - 129 750 = 222 250, ИПН 22 225; месяц 2 так же
    assert r[0].taxable_cum == A(222_250) and r[0].ipn_withheld == A(22_225) and r[1].ipn_withheld == A(22_225)
    assert withhold_year([1_000_000] * 12, social_group='other')[11].taxable_cum == A(T0 - D882)   # 5 188 350
    assert withhold_year([400_000], social_group=None)[0].vosms == A(8_000)


def test_withhold_year_vosms_invalid_osvobozhden():
    # ст. 402 «исчисленные в соответствии с законодательством»; ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12): лицо с инвалидностью
    # от ВОСМС освобождено: взноса 0, на руки 400 000 - 40 000 = 360 000
    r = withhold_year([400_000], social_group='inv12')[0]
    assert r.vosms == 0.0 and r.net == A(360_000)
    assert withhold_year([400_000], social_group='inv12', vosms_exempt=None)[0].vosms == A(8_000)


def test_withhold_year_osvobozhdeniya_opv_vosms():
    # Соцкодекс ст. 248 п. 3 пп. 1): пенсионный возраст: ОПВ 0; ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 7): получатель пенсии: ВОСМС 0
    assert withhold_year([400_000], opv_exempt='pension_age')[0].opv == 0.0
    assert withhold_year([400_000], vosms_exempt='st26')[0].vosms == 0.0
    assert withhold_year([400_000], vosms_exempt='military')[0].vosms == 0.0


def test_withhold_year_base_mode_vne_perechnya():
    with pytest.raises(ValueError):
        withhold_year([400_000], base_mode='weekly')
    with pytest.raises(ValueError):
        withhold_year([400_000], social_group='bogus')


def test_withhold_year_kopii_dokumentov():
    # НК ст. 437 п. 2 пп. 2): без копий подтверждающих документов агент социальный вычет не применяет: 9 003 000
    assert withhold_year([1_000_000] * 12, social_group='other', social_docs=False)[11].taxable_cum == A(T0)


def test_withhold_year_ostatok_socvycheta():
    # НК ст. 437 п. 4: у прежнего агента применено 3 000 000, остаток 3 814 650 - 3 000 000 = 814 650: 9 003 000 - 814 650 = 8 188 350
    r = withhold_year([1_000_000] * 12, social_group='other', social_applied_elsewhere=3_000_000)
    assert r[11].taxable_cum == A(T0 - (D882 - 3_000_000))


def test_withhold_year_smena_agenta():
    g = [100_000] * 6 + [400_000] * 6
    # один агент весь год: 3 000 000 - 360 000 - 360 x 4 325 = 1 083 000
    assert withhold_year(g)[11].taxable_cum == A(3_000_000 - 360_000 - 360 * 4325)
    # НК ст. 437 п. 3 ч. 3: агент сменился с июля: у нового 2 400 000 - 288 000 - 6 x 129 750 = 1 333 500
    r = withhold_year(g, agent_change_month=7)
    assert r[11].taxable_cum == A(2_400_000 - 288_000 - 6 * 129_750) and r[11].month == 12
    assert r[5].taxable_cum == withhold_year(g[:6])[5].taxable_cum


def test_withhold_year_za_kazhdogo_rebenka():
    # НК ст. 404 п. 1 пп. 3): двое детей с инвалидностью: 9 003 000 - 2 x 3 814 650 = 1 373 700
    amt = social_deduction('other', disabled_children_under_18=2)
    assert withhold_year([1_000_000] * 12, social_group='other', social_amount=amt)[11].taxable_cum == A(T0 - 2 * D882)
    # исключение пп. 3) (опекун по службе): вычета нет, 9 003 000
    amt0 = social_deduction('other', guardian_excluded=True)
    assert withhold_year([1_000_000] * 12, social_group='other', social_amount=amt0)[11].taxable_cum == A(T0)


def test_withhold_year_nalog_ischislenny_st441():
    # НК ст. 441: «минус сумма ... исчисленного ... за предыдущие налоговые периоды»: февраль без дохода: облагаемый нарастающим итогом
    # 400 000 - 48 000 - 2 x 129 750 = 92 500, налог 9 250; по букве формулы налог февраля 9 250 - 22 225 = -12 975 (перерасчёт)
    r = withhold_year([400_000, 0], negative_reading='formula')
    assert r[1].ipn_cum == A(9_250) and r[1].ipn_withheld == A(9_250 - 22_225)
    assert sum(m.ipn_withheld for m in r) == A(9_250)
    # по умолчанию правило модели Н3.7-1 (что делать с отрицательным результатом, норма не говорит): 0, переплата 22 225 - 9 250
    assert withhold_year([400_000, 0])[1].ipn_withheld == 0.0
    with pytest.raises(ValueError):
        withhold_year([400_000], negative_reading='refund')


R0 = 400_000 - 48_000 - 129_750          # 222 250: без уменьшения
R1 = 400_000 - 100_000 - 48_000 - 129_750  # 122 250: с уменьшением 100 000


@pytest.mark.parametrize('item,exp', [
    ({'sub': 4, 'amount': 100_000, 'hold_years': 4}, R1),                         # пп. 4): владение более трёх лет
    ({'sub': 4, 'amount': 100_000, 'hold_years': 2}, R0),                         # меньше трёх лет: не уменьшает
    ({'sub': 4, 'amount': 100_000, 'hold_years': 4, 'issuer_is_subsoil': True}, R0),
    ({'sub': 5, 'amount': 100_000, 'hold_years': 4}, R1),
    ({'sub': 5, 'amount': 100_000, 'hold_years': 4, 'preferential_resident': True}, R0),   # пп. 5): льготное государство
    ({'sub': 14, 'amount': 100_000}, R1),
    ({'sub': 14, 'amount': 100_000, 'moral_damage': 100_000}, R0),               # пп. 14): кроме морального вреда
    ({'sub': 16, 'amount': 100_000, 'child_age': 10}, R1),
    ({'sub': 16, 'amount': 100_000, 'child_age': 16}, R0),                       # пп. 16): ребёнку 16 лет и старше
])
def test_withhold_year_umensheniya_st400(item, exp):
    assert withhold_year([400_000], monthly_reduction_items=[[item]])[0].taxable_cum == A(exp)
