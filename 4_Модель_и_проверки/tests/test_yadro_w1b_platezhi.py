"""Задание W1-B: платежи работодателя с фонда оплаты труда в главном прогоне (nk/run.py::subject_burden), перенос убытка прошлых лет,
база подоходного налога до или после платежей работодателя (PROFIT_BASIS), предел упрощённой декларации. Записи: docs/v5/yadro/w1b_platezhi_rabotodatelya.md.
Ожидаемые числа посчитаны по норме вручную (формула в комментарии), а не вызовом той же функции."""
import math
import pytest
from nk import run
from nk.analysis import nagruzka as ng
from nk.analysis import poisk


def _row(**kw):
    return next(run.subjects().head(1).assign(loss_prior_periods=0.0, **kw).itertuples())


# Работник по 100 000 в месяц (фонд 2 400 000 на двоих): ОПВР 3,5 % = 3 500 (Соцкодекс ст. 251 п. 1, sources/social/st_0251.txt:5);
# СО 5 % от (100 000 - ОПВ 10 000) = 4 500 (ст. 244 п. 1, ст. 245 п. 1, sources/social/st_0244.txt:2, st_0245.txt:2-7);
# ООСМС 3 % = 3 000 (закон об ОСМС ст. 27 п. 1, sources/osms/st_0027.txt:6);
# СН 6 % от (100 000 - ОПВ 10 000 - ВОСМС 2 000) = 5 280 (НК ст. 556 п. 2, ст. 557 п. 1, sources/nk/st_0557.txt:2).
OPVR, SO, OOSMS, SN = 2 * 12 * 3_500, 2 * 12 * 4_500, 2 * 12 * 3_000, 2 * 12 * 5_280


@pytest.mark.parametrize('t', ['too_general_small', 'too_general_medium', 'too_general_large'])
def test_too_general_platezhi_rabotodatelya_i_sn(t):
    # ТОО общего режима: КПН 20 % x 3 000 000 = 600 000, ИПН с дивидендов 5 % x 2 400 000 = 120 000 (НК ст. 357 п. 2 пп. 5), ст. 363 пп. 3)),
    # плюс ОПВР, СО, ООСМС и СН 6 % за двух работников (НК ст. 555 п. 1 пп. 3): ЮЛ-резидент плательщик СН)
    b = run.subject_burden(_row(type=t, turnover=12_000_000, wage_bill=2_400_000, profit_before_tax=3_000_000, employees=2))
    assert b['tax:ОПВР (работодатель)'] == pytest.approx(OPVR)
    assert b['tax:СО (работодатель)'] == pytest.approx(SO)
    assert b['tax:ООСМС (работодатель)'] == pytest.approx(OOSMS)
    assert b['tax:СН (работодатель)'] == pytest.approx(SN)
    assert b['total'] == pytest.approx(600_000 + 120_000 + OPVR + SO + OOSMS + SN)     # 1 110 720


def test_too_simplified_platezhi_bez_sn():
    # ТОО на упрощёнке: 4 % x 12 000 000 = 480 000 (НК ст. 726) + ОПВР, СО, ООСМС = 264 000; СН не платит (НК ст. 555 п. 2 пп. 1))
    b = run.subject_burden(_row(type='too_simplified', turnover=12_000_000, wage_bill=2_400_000, profit_before_tax=0, employees=2))
    assert b['total'] == pytest.approx(480_000 + OPVR + SO + OOSMS)    # 744 000
    assert 'tax:СН (работодатель)' not in b


@pytest.mark.parametrize('t', ['ip_simplified', 'ip_general', 'farm'])
def test_ip_i_kfh_opvr_so_oosms_bez_sn_6(t):
    # ИП на упрощёнке, КФХ: не плательщики СН (НК ст. 555 п. 2 пп. 1)); ИП общего режима: СН по ст. 557 п. 3 (1 МРП за работника) в total.ip_general,
    # объект ст. 556 п. 1 к ИП не применяется (ст. 556 п. 1 ч. 2). ОПВР, СО, ООСМС за работников платят все (Соцкодекс ст. 248 п. 6, ст. 243; НК ст. 731 п. 2 для КФХ)
    b = run.subject_burden(_row(type=t, turnover=12_000_000, wage_bill=2_400_000, profit_before_tax=3_000_000, employees=2))
    assert b['tax:ОПВР (работодатель)'] == pytest.approx(OPVR)
    assert b['tax:СО (работодатель)'] == pytest.approx(SO)
    assert b['tax:ООСМС (работодатель)'] == pytest.approx(OOSMS)
    assert 'tax:СН (работодатель)' not in b
    if t == 'ip_general':
        assert b['tax:СН'] == pytest.approx((2 + 2) * 4_325 * 12)     # НК ст. 557 п. 3: 2 МРП за себя + 1 МРП за каждого работника


def test_bez_rabotnikov_platezhey_net():
    b = run.subject_burden(_row(type='self_employed', turnover=12_000_000, wage_bill=0, profit_before_tax=0, employees=0))
    assert not [k for k in b if '(работодатель)' in k]


def test_predely_baz():
    # Один работник 10 000 000 в месяц: ОПВР 3,5 % от 50 МЗП = 148 750 (Соцкодекс ст. 251 п. 2 ч. 2); СО 5 % от 7 МЗП = 29 750 (ст. 245 п. 1 ч. 3);
    # ООСМС 3 % от 40 МЗП = 102 000 (закон об ОСМС ст. 27 п. 2-2); СН 6 % x (10 000 000 - ОПВ 10 % от 50 МЗП 425 000 - ВОСМС 2 % от 20 МЗП 34 000) = 572 460
    p = run.employer_payments('too_general_small', 120_000_000, 1)
    assert p['ОПВР (работодатель)'] == pytest.approx(12 * 148_750)
    assert p['СО (работодатель)'] == pytest.approx(12 * 29_750)
    assert p['ООСМС (работодатель)'] == pytest.approx(12 * 102_000)
    assert p['СН (работодатель)'] == pytest.approx(12 * 572_460)


# Итоги subject_row (data/results/v3_nagruzka.csv) от правки не меняются: платежи работодателя там уже были. Значения сняты вызовом
# nk.analysis.nagruzka.subject_row до правки (позиция в load_population(), ключи tax:, без строки «НДС к уплате», которую правит другое задание).
DO_PRAVKI = {
    7: {'ИПН КФХ 0,5%': 700208.54, 'ОПВ за себя': 5100000.0, 'СО за себя': 357000.0, 'ВОСМС за себя': 71400.0,
        'ОПВР (работодатель)': 1848023.38, 'СО (работодатель)': 2376030.06, 'ООСМС (работодатель)': 1584020.04},
    26: {'КПН упрощёнка 4%': 5511578.013333334, 'ОПВР (работодатель)': 2024532.02, 'СО (работодатель)': 2602969.74, 'ООСМС (работодатель)': 1735313.16},
    1: {'КПН': 3529212.0, 'ИПН с дивидендов': 705842.4, 'ОПВР (работодатель)': 4921080.22, 'СО (работодатель)': 6327103.14,
        'ООСМС (работодатель)': 4218068.76, 'СН (работодатель)': 7423801.0176},
    193: {'КПН': 78077791.6, 'ИПН с дивидендов': 15615558.32, 'ОПВР (работодатель)': 22404761.12, 'СО (работодатель)': 28806121.44,
          'ООСМС (работодатель)': 19204080.96, 'СН (работодатель)': 33799182.4896},
    55: {'КПН': 265166636.4, 'ИПН с дивидендов': 59624981.84, 'ОПВР (работодатель)': 217309267.56, 'СО (работодатель)': 279397629.72,
         'ООСМС (работодатель)': 186265086.48, 'СН (работодатель)': 327826552.2048},
    1400: {'КПН': 11506379.0, 'ОПВР (работодатель)': 2718206.4, 'СО (работодатель)': 3494836.8, 'ООСМС (работодатель)': 2329891.2,
           'СН (работодатель)': 4100608.512, 'ИПН дивиденды учредителю': 1150637.9},
}
# у ИП (функции total.ip_* правит другое задание) сверяются только платежи работодателя
DO_PRAVKI_IP = {
    9: {'ОПВР (работодатель)': 354252.01, 'СО (работодатель)': 455466.87, 'ООСМС (работодатель)': 303644.58},
    0: {'ОПВР (работодатель)': 73642.625, 'СО (работодатель)': 94683.375, 'ООСМС (работодатель)': 63122.25},
    1013: {'ОПВР (работодатель)': 26906136.74, 'СО (работодатель)': 34593604.38, 'ООСМС (работодатель)': 23062402.92},
}


@pytest.fixture(scope='module')
def pop():
    h, s = ng.load_population()
    return s.reset_index(drop=True)


@pytest.mark.parametrize('i', sorted(DO_PRAVKI))
def test_subject_row_ne_menyaetsya(pop, i):
    rr = ng.subject_row(next(pop.iloc[[i]].itertuples()))
    got = {k[4:]: v for k, v in rr.items() if k.startswith('tax:') and k != 'tax:НДС к уплате'}
    assert got == pytest.approx(DO_PRAVKI[i])


@pytest.mark.parametrize('i', sorted(DO_PRAVKI_IP))
@pytest.mark.parametrize('ip_base', ['full', 'min'])
def test_subject_row_ip_platezhi_ne_menyayutsya(pop, i, ip_base):
    rr = ng.subject_row(next(pop.iloc[[i]].itertuples()), ip_base=ip_base)
    assert {k: rr['tax:' + k] for k in DO_PRAVKI_IP[i]} == pytest.approx(DO_PRAVKI_IP[i])
    assert 'tax:СН (работодатель)' not in rr


def test_poisk_platezhi_rabotodatelya():
    # Перебор форм: те же платежи, что в subject_burden. НДС выключен (VAT_MODE 'none'), чтобы сравнить налоги.
    old = poisk.VAT_MODE
    poisk.VAT_MODE = 'none'
    try:
        # ТОО на упрощёнке: 480 000 + ИПН с дивидендов 0 (прибыль 0) + ОПВР, СО, ООСМС 264 000
        assert poisk.v_too_simplified(12_000_000, 0.0, 2_400_000, 2)[0] == pytest.approx(480_000 + OPVR + SO + OOSMS)
        # ТОО общего режима без зарплаты владельцу: КПН 600 000 + ИПН с дивидендов 120 000 + ОПВР, СО, ООСМС, СН 6 % = 390 720
        # (раньше только СН 126 720 из nk.vat_pop.social_tax_year)
        assert poisk.v_too_general(12_000_000, 3_000_000, 2_400_000, 2, owner_share=0.0)[0] == pytest.approx(720_000 + OPVR + SO + OOSMS + SN)
        assert poisk._last['contrib'] == pytest.approx(OPVR + SO + OOSMS)
        # ИП на упрощёнке и ИП общего режима: разница с вариантом без работников по тому же обороту и прибыли = ОПВР + СО + ООСМС (+ СН 1 МРП за работника у ИП ОУР)
        a = poisk.v_ip_simplified(12_000_000, 0.0, 2_400_000, 2)[0] - poisk.v_ip_simplified(12_000_000, 0.0, 0.0, 0)[0]
        assert a == pytest.approx(OPVR + SO + OOSMS)
        a = poisk.v_ip_general(12_000_000, 3_000_000, 2_400_000, 2)[0] - poisk.v_ip_general(12_000_000, 3_000_000, 0.0, 0)[0]
        assert a == pytest.approx(OPVR + SO + OOSMS + 2 * 4_325 * 12)
    finally:
        poisk.VAT_MODE = old


