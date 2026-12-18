"""Задание W-VAT-POP: nk/vat_pop.py::social_tax_year и analyse по карточкам перепроверки
docs/v5/pereprogon/1/nk.vat_pop__social_tax_year.csv и docs/v5/pereprogon/8/nk.vat_pop__analyse.csv.
Ожидаемые числа считаются по норме (формула в комментарии), МРП 4 325 (sources/budget2026_rus.txt, ст. 8)."""
from types import SimpleNamespace as NS

import pytest

from nk import vat_pop
from nk.vat_pop import social_tax_year as f

MRP = 4325


def row(**k):
    return NS(**{'employees': 0, 'wage_bill': 0.0, 'turnover': 100_000_000, **k})


TOO1 = dict(type='too_general_small', employees=1, wage_bill=6_000_000)      # 500 000 в месяц: ОПВ 50 000, ВОСМС 10 000, объект 440 000


# ---- сохранение поведения (строки «совпало» и «выполнено») ----
def test_sn_sohranenie():
    assert f(row(**TOO1)) == pytest.approx(12 * 0.06 * 440_000)                       # НК ст. 557 п. 1, ст. 556 п. 2
    assert f(row(type='ip_general')) == pytest.approx(12 * 2 * MRP)                    # ст. 557 п. 3: 2 МРП за себя
    assert f(row(type='ip_general', employees=2, wage_bill=2_400_000)) == pytest.approx(12 * (2 + 2) * MRP)
    assert f(row(type='too_general_small', employees=1, wage_bill=600_000)) == pytest.approx(12 * 0.06 * 14 * MRP)   # ст. 556 п. 3
    assert f(row(type='too_general_medium', employees=2, wage_bill=12_000_000)) == pytest.approx(2 * 12 * 0.06 * 440_000)


# ---- расхождения ----
def test_ip_bez_dohoda_sam_ne_obekt():
    # НК ст. 556 п. 4 пп. 2): ИП без дохода за год сам не объект: 0 (было 2 МРП x 12 = 103 800)
    assert f(row(type='ip_general', turnover=0)) == 0


def test_ip_rabotniki_bez_nachisleniya():
    # НК ст. 556 п. 4 пп. 3): работникам доход не начислялся (фонд 0): только за себя 12 x 2 x 4 325 = 103 800 (было 207 600)
    assert f(row(type='ip_general', employees=2, wage_bill=0)) == pytest.approx(103_800)


def test_kfh():
    # НК ст. 555 п. 2 пп. 1), ст. 731 п. 1 пп. 4): КФХ на спецрежиме не плательщик: 0 (было 155 700)
    assert f(row(type='farm', employees=1, wage_bill=1_200_000)) == 0
    assert f(row(type='farm')) == 0
    # НК ст. 557 п. 4: КФХ в общеустановленном порядке по сельхоздеятельности 0,6 МРП за себя и 0,3 МРП за работника
    assert f(row(type='farm'), farm_regime='general') == pytest.approx(12 * 0.6 * MRP)                     # 31 140
    assert f(row(type='farm', employees=2, wage_bill=2_400_000), farm_regime='general') == pytest.approx(12 * (0.6 + 2 * 0.3) * MRP)   # 62 280
    # та же КФХ не по сельхоздеятельности: ст. 557 п. 3
    assert f(row(type='farm', employees=1, wage_bill=1), farm_regime='general', agri=False) == pytest.approx(12 * 3 * MRP)
    with pytest.raises(ValueError):
        f(row(type='farm'), farm_regime='x')


def test_uproshchenka_ne_platit():
    # НК ст. 555 п. 2 пп. 1), ст. 722 п. 4 пп. 1): упрощённая декларация: 0 (было 155 700 и 316 800)
    assert f(row(type='ip_simplified', employees=1, wage_bill=1_200_000)) == 0
    assert f(row(type='too_simplified', employees=1, wage_bill=6_000_000)) == 0
    assert f(row(type='self_employed')) == 0


def test_vid_vne_perechnya():
    with pytest.raises(ValueError):
        f(row(type='xyz', employees=1, wage_bill=6_000_000))


# ---- не закодировано ----
def test_inostrannyi_personal():
    # НК ст. 556 п. 1 пп. 2): расходы по доходам иностранного персонала 1 000 000 за год входят в объект
    assert f(row(**TOO1), foreign_staff_expense=1_000_000) == pytest.approx(12 * 0.06 * 440_000 + 0.06 * 1_000_000)


def test_isklyuchenie_429_i_681():
    # НК ст. 556 п. 2 пп. 3): доход по ст. 429 пп. 9) 100 000 в месяц уменьшает объект
    assert f(row(**TOO1), exempt_429=100_000, exempt_429_sub=9) == pytest.approx(12 * 0.06 * (440_000 - 100_000))
    # абз. 2: доход по ст. 429 пп. 2) не исключается
    assert f(row(**TOO1), exempt_429=100_000, exempt_429_sub=2) == pytest.approx(12 * 0.06 * 440_000)
    # НК ст. 556 п. 2 пп. 4): ст. 681 пп. 12) 50 000 в месяц
    assert f(row(**TOO1), exempt_681_12=50_000) == pytest.approx(12 * 0.06 * (440_000 - 50_000))


def test_mesyac_nayma():
    # НК ст. 556 п. 3 ч. 2: в месяце найма объект 44 000 (50 000 - 5 000 - 1 000) без минимума 14 МРП
    r = row(type='too_general_small', employees=1, wage_bill=600_000)
    assert f(r, hire_or_dismiss_months=1) == pytest.approx(11 * 0.06 * 14 * MRP + 0.06 * 44_000)


def test_ip_priostanovlenie():
    # НК ст. 556 п. 4 пп. 1): ИП приостановил отчётность на весь год: сам не объект
    assert f(row(type='ip_general'), suspended_months=12) == 0
    assert f(row(type='ip_general', employees=1, wage_bill=1_200_000), suspended_months=3) == pytest.approx(12 * 1 * MRP + 9 * 2 * MRP)


def test_selhoz_1_8():
    # НК ст. 557 п. 2: 1,8 % по объектам сельхоздеятельности
    assert f(row(**TOO1), agri=True) == pytest.approx(12 * 0.018 * 440_000)
    assert f(row(type='too_general_medium', employees=2, wage_bill=12_000_000), agri=True) == pytest.approx(2 * 12 * 0.018 * 440_000)


def test_po_kazhdomu_rabotniku():
    # НК ст. 556 п. 3, СК ст. 249 п. 1 пп. 1) (предел 50 МЗП = 4 250 000), закон об ОСМС ст. 28 (20 МЗП = 1 700 000):
    # 5 000 000: 5 000 000 - 425 000 - 34 000 = 4 541 000; 50 000: 44 000 < 14 МРП = 60 550
    r = row(type='too_general_small', employees=2, wage_bill=12 * (5_000_000 + 50_000))
    assert f(r, wages_month=[5_000_000, 50_000]) == pytest.approx(12 * 0.06 * (4_541_000 + 60_550))      # 3 313 116
    assert f(r) == pytest.approx(2 * 12 * 0.06 * (2_525_000 - 252_500 - 34_000))                         # по среднему, 3 223 440
    assert f(r, wages_month=[5_000_000, 50_000], hire_or_dismiss_months=[0, 1]) == pytest.approx(
        12 * 0.06 * 4_541_000 + 11 * 0.06 * 60_550 + 0.06 * 44_000)


# ================= analyse =================
# Субъект 67 (ИП ОУР): оборот 52 878 189, экспорт 10 275 377, закупки 30 842 322, прибыль 3 042 033, 5 работников.
# Субъект 46 (ТОО малое): оборот 58 595 531, экспорт 9 491 296, закупки 24 972 200.
T67, X67, P67 = 52_878_189, 10_275_377, 30_842_322
T46, X46, P46 = 58_595_531, 9_491_296, 24_972_200


@pytest.fixture(scope='module')
def base():
    return vat_pop.analyse()


def test_analyse_zakryto_w1a_w1b(base):
    s, c = base
    # НК ст. 503 п. 4 (закрыто W1-A): экспорт по нулевой ставке
    assert s.loc[67, 'vat_payable'] == pytest.approx(0.16 * (T67 - X67) - 0.16 * P67)
    assert s.loc[46, 'vat_payable'] == pytest.approx(0.16 * (T46 - X46) - 0.16 * P46)
    # НК ст. 339 п. 1, ст. 393 п. 1 (закрыто W1-B): перенос убытка
    assert c.loc[185, 'income_tax_general'] == pytest.approx(0.20 * (16_276_348 - 3_226_036))
    assert c.loc[105, 'income_tax_general'] == pytest.approx(0.10 * (7_909_429 - 4_682_345))
    # сохранение: упрощёнка 4 %, дробление без второго ИП
    assert c.loc[67, 'total_simplified'] == pytest.approx(0.16 * P67 + 0.04 * T67)
    assert c.loc[67, 'total_split'] == pytest.approx(0.16 * P67 + 0.10 * 3_042_033 + 12 * (2 + 5) * MRP)
    assert bool(c.loc[46, 'simpl_open'])


def test_analyse_snizhennaya_stavka():
    # НК ст. 503 п. 2: весь оборот без экспорта по 5 %: 0,05 x (52 878 189 - 10 275 377) - 0,16 x 30 842 322
    s, _ = vat_pop.analyse(vat_reduced={67: 1.0})
    assert s.loc[67, 'vat_payable'] == pytest.approx(0.05 * (T67 - X67) - 0.16 * P67)
    # экспорт не подтверждён (ст. 503 п. 4 ч. 2): экспорт по 16 %, остальное по 5 %
    assert s.loc[67, 'vat_payable_unconfirmed'] == pytest.approx(0.16 * X67 + 0.05 * (T67 - X67) - 0.16 * P67)
    # НК ст. 503 п. 3: печатные издания 10 % на половину оборота без экспорта
    s, _ = vat_pop.analyse(vat_press={67: 0.5})
    assert s.loc[67, 'vat_payable'] == pytest.approx(0.10 * 0.5 * (T67 - X67) + 0.16 * 0.5 * (T67 - X67) - 0.16 * P67)


def test_analyse_god_postanovki():
    # НК ст. 101 п. 2 пп. 4), п. 3, ст. 99 п. 5: оборот 4 882 961 в месяц, порог 43 250 000 превышен в 9-м месяце (8,86),
    # first_year_start='month' (переключатель; было умолчанием до I11a): НДС с октября: 3 месяца из 12
    s, c = vat_pop.analyse(vat_first_year={46}, first_year_start='month')
    full = 0.16 * (T46 - X46) - 0.16 * P46
    assert s.loc[46, 'vat_payable'] == pytest.approx(full * 3 / 12)
    assert s.loc[46, 'vat_embedded_before_reg'] == pytest.approx(0.16 * P46 * 9 / 12)
    # I11a п. 16: было full x 3/12 + 0,16 x P x 9/12 (НДС закупок только до постановки); стало: НДС закупок 0,16 x P весь год (поставщику, в обоих путях)
    assert c.loc[46, 'total_general'] == pytest.approx(full * 3 / 12 + 0.16 * P46 + c.loc[46, 'income_tax_general'] + c.loc[46, 'social_tax'])
    # умолчание с I11a 'day' (ст. 101 п. 3: заявление не позднее пяти рабочих дней, ст. 99 п. 5: с даты заявления)
    s2, _ = vat_pop.analyse(vat_first_year={46})
    assert s2.loc[46, 'vat_payable'] == pytest.approx(full * (1 - 43_250_000 / T46))
    assert s.loc[67, 'vat_payable'] == pytest.approx(0.16 * (T67 - X67) - 0.16 * P67)    # другие субъекты не меняются


def test_analyse_stavka_maslihata():
    # НК ст. 726 ч. 2: ставка понижена на 50 %: 2 %
    _, c = vat_pop.analyse(simpl_rate=0.02)
    assert c.loc[67, 'total_simplified'] == pytest.approx(0.16 * P67 + 0.02 * T67)
    for r in (0.019, 0.07):
        with pytest.raises(ValueError):
            vat_pop.analyse(simpl_rate=r)


def test_analyse_zapret_uproshchenki():
    # НК ст. 723 п. 2 пп. 1): ТОО 46 с долей участия ЮЛ более 25 % упрощёнку не применяет
    _, c = vat_pop.analyse(simpl_banned={46})
    assert not bool(c.loc[46, 'simpl_open'])
    assert c.loc[46, 'best_option'] != 'simplified'


def test_analyse_droblenie_na_dva_ip():
    # НК ст. 556 п. 4, ст. 557 п. 3: вторая часть ИП платит за себя 2 МРП в месяц
    _, c = vat_pop.analyse(split_second='ip')
    assert c.loc[67, 'total_split'] == pytest.approx(0.16 * P67 + 0.10 * 3_042_033 + 12 * (2 + 2 + 5) * MRP)
    with pytest.raises(ValueError):
        vat_pop.analyse(split_second='x')
    with pytest.raises(ValueError):
        vat_pop.analyse(first_year_start='x')
