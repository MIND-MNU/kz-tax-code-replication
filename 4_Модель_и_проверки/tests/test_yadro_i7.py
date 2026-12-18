"""Задание I7: последние стыки после правок ядра (записи: docs/v5/yadro/i7.md). Ожидаемые числа посчитаны по норме вручную (формула в комментарии),
а не вызовом той же функции."""
import pytest


def test_farm_total_platezhi_rabotodatelya_subekt_7():
    # КФХ, субъект 7 популяции: оборот 140 041 708, фонд оплаты труда 52 800 668, 15 работников.
    # ИПН КФХ 0,5 % x 140 041 708 = 700 208,54 (НК ст. 730); глава КФХ за себя (Соцкодекс ст. 248 п. 4 пп. 1)): ОПВ 10 % x 50 МЗП x 12 = 5 100 000
    # (ст. 249 п. 1 пп. 2), доход месяца 11 670 142 выше потолка), СО 5 % x 7 МЗП x 12 = 357 000 (ст. 244, 245 п. 2), ВОСМС 5 % x 1,4 МЗП x 12 = 71 400 (ОСМС ст. 28 п. 3).
    # Платежи работодателя (НК ст. 731 п. 2: социальные платежи «в общеустановленном порядке»), средний работник g = 52 800 668 / 15 / 12 = 293 337,04:
    # ОПВР 3,5 % x g x 180 = 1 848 023,38 (Соцкодекс ст. 251 п. 1); СО 5 % x (g - ОПВ 10 %) x 180 = 2 376 030,06 (ст. 244 п. 1, 245 п. 1);
    # ООСМС 3 % x g x 180 = 1 584 020,04 (ОСМС ст. 27 п. 1); СН нет (НК ст. 731 п. 1 пп. 4)). Итого 12 036 682,02.
    from nk.analysis import chuvstvitelnost as C
    g = 52_800_668 / 15 / 12
    emp = 180 * (0.035 * g + 0.05 * 0.9 * g + 0.03 * g)
    expected = 700_208.54 + 5_100_000 + 357_000 + 71_400 + emp
    assert expected == pytest.approx(12_036_682.02, abs=0.01)
    assert C.farm_total(140_041_708, wage_bill=52_800_668, employees=15) == pytest.approx(12_036_682.02, abs=0.01)
    # без работников (умолчание) прежний итог: 700 208,54 + 5 528 400 = 6 228 608,54
    assert C.farm_total(140_041_708) == pytest.approx(6_228_608.54, abs=0.01)


def test_farm_total_mzp_dvigaet_predely_rabotodatelya():
    # Работник 50 000 в месяц (ниже МЗП): ОПВР и СО с 1 МЗП (Соцкодекс ст. 251 п. 2 ч. 2, ст. 245 п. 1 ч. 4). При МЗП 93 500 (+10 %):
    # ОПВР 3,5 % x 93 500 = 3 272,5, СО 5 % x 93 500 = 4 675, ООСМС 3 % x 50 000 = 1 500 в месяц; за год 12 x 9 447,5 = 113 370.
    from nk.analysis import chuvstvitelnost as C
    q = dict(C.QF0, mzp=93_500.0)
    assert C.farm_total(1_200_000, q, wage_bill=600_000, employees=1) - C.farm_total(1_200_000, q) == pytest.approx(113_370, abs=0.01)


class _Farm:
    # КФХ сверх предела площади (общий порядок, НК ст. 731 п. 2): оборот 200 000 000, прибыль 50 000 000, ФОТ 10 000 000, закупки 140 000 000, 5 000 га
    turnover = 200e6
    profit_before_tax = 50e6
    wage_bill = 10e6
    farm_land_ha = 5000


def test_kfh_porog_eksport_nulevaya_stavka():
    # Экспорт 40 000 000: НДСобл = 16 % x (200 000 000 - 40 000 000) = 25 600 000 (НК ст. 503 п. 1, экспорт по нулевой ставке ст. 467 п. 1, ст. 503 п. 4 ч. 1);
    # НДСрз = 16 % x 140 000 000 = 22 400 000; НДСдз = (25 600 000 - 22 400 000) x 80 % = 2 560 000 (ст. 490 п. 4); к уплате 3 200 000 - 2 560 000 = 640 000.
    # Неподтверждённый экспорт (ст. 503 п. 4 ч. 2): 20 % x (32 000 000 - 22 400 000) = 1 920 000 (прежний расчёт).
    from nk.analysis import kfh_porog
    row = type('R', (_Farm,), {'export_turnover': 40e6})
    assert kfh_porog.jump(row, 50)['vat'] == pytest.approx(640_000)
    assert kfh_porog.jump(row, 50)['vat_accrued'] == pytest.approx(25_600_000)
    assert kfh_porog.jump(row, 50, vat_export='unconfirmed')['vat'] == pytest.approx(1_920_000)
    assert kfh_porog.jump(_Farm, 50)['vat'] == pytest.approx(1_920_000)      # без экспорта прежнее


def test_kfh_porog_prevyshenie_perenos_i_vozvrat():
    # Экспорт 80 000 000: НДСобл 16 % x 120 000 000 = 19 200 000 < НДСрз 22 400 000, превышение 3 200 000, НДСдз 0 (ст. 490 п. 4: отрицательное не учитывается).
    # 'carry': переносится (ст. 510 п. 1), НДС года 0. 'refund': доля нулевой ставки 40 % < 70 % (ст. 126 п. 2), реализация непостоянная, возврат
    # min(превышение 3 200 000, зачёт x доля 22 400 000 x 0,4 = 8 960 000) = 3 200 000 (ст. 125 п. 2 пп. 1), ст. 126 п. 1 пп. 2)): НДС года -3 200 000.
    from nk.analysis import kfh_porog
    row = type('R', (_Farm,), {'export_turnover': 80e6})
    assert kfh_porog.jump(row, 50)['vat'] == pytest.approx(0.0)
    assert kfh_porog.jump(row, 50, vat_excess='refund')['vat'] == pytest.approx(-3_200_000)
    with pytest.raises(ValueError):
        kfh_porog.jump(row, 50, vat_excess='x')


def test_chuvstvitelnost_vat_burden_vozvrat():
    # Блок V, плательщик: оборот 100 000 000, закупки 60 000 000, экспорт 80 000 000 (80 % >= 70 %, постоянная реализация, ст. 126 п. 2):
    # 16 % x (100 000 000 - 80 000 000 - 60 000 000) < 0, превышение 6 400 000; 'carry' 0 (ст. 510 п. 1); 'refund' всё превышение (ст. 126 п. 1 пп. 1)): -6 400 000.
    from nk.analysis import chuvstvitelnost as C
    data = [(100e6, 60e6, 80e6)]
    assert C.vat_burden(0, C.QV0, data) == pytest.approx(0.0)
    assert C.vat_burden(0, C.QV0, data, 'refund') == pytest.approx(-6_400_000)
    # экспорт 20 000 000 (20 %): превышения нет, 16 % x (100 - 20 - 60) млн = 3 200 000 в обоих вариантах
    assert C.vat_burden(0, C.QV0, [(100e6, 60e6, 20e6)], 'refund') == pytest.approx(3_200_000)
    with pytest.raises(ValueError):
        C.run(vat_excess='x')


def test_sanctions_vat_year_pereklyuchateli():
    # ИП ОУР: оборот 50 000 000, прибыль 5 000 000, ФОТ 5 000 000, закупки 40 000 000, экспорт 20 000 000 (40 %):
    # 'confirmed', 'carry': 16 % x (30 000 000 - 40 000 000) < 0, превышение 1 600 000 переносится (ст. 510 п. 1): 0;
    # 'refund': возврат min(1 600 000, 6 400 000 x 0,4 = 2 560 000) = 1 600 000 (ст. 126 п. 1 пп. 2)): -1 600 000;
    # 'unconfirmed': 16 % x (50 000 000 - 40 000 000) = 1 600 000 (ст. 503 п. 4 ч. 2).
    import pandas as pd
    from nk.analysis import sanctions as S
    near = pd.DataFrame({'turnover': [50e6], 'profit_before_tax': [5e6], 'wage_bill': [5e6], 'export_turnover': [20e6]})
    assert S.vat_year(near).iloc[0] == pytest.approx(0.0)
    assert S.vat_year(near, vat_excess='refund').iloc[0] == pytest.approx(-1_600_000)
    assert S.vat_year(near, vat_export='unconfirmed').iloc[0] == pytest.approx(1_600_000)
    with pytest.raises(ValueError):
        S.vat_year(near, vat_export='x')


def test_sn_sroki_perenos_st64():
    # НК ст. 560 п. 1: СН за март 2026 не позднее 25.04.2026 (суббота); ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): ближайший рабочий день 27.04.2026 (понедельник)
    from datetime import date
    from nk.social import sn
    assert sn.payment_deadline(date(2026, 3, 31)) == date(2026, 4, 27)
    assert sn.payment_deadline(date(2026, 3, 31), reading_64='A') == date(2026, 4, 25)
    assert sn.payment_deadline(date(2026, 1, 31)) == date(2026, 2, 25)          # среда, переноса нет
    # НК ст. 562 п. 1: III квартал 2026 года, 15.11.2026 воскресенье -> 16.11.2026; II квартал, 15.08.2026 суббота -> 17.08.2026
    assert sn.return_deadline(date(2026, 9, 30)) == date(2026, 11, 16)
    assert sn.return_deadline(date(2026, 6, 30)) == date(2026, 8, 17)
    assert sn.return_deadline(date(2026, 9, 30), reading_64='A') == date(2026, 11, 15)
    with pytest.raises(ValueError):
        sn.payment_deadline(date(2026, 3, 31), reading_64='C')


def test_self_employed_social_due_pereklyuchatel():
    # Самозанятый за март 2026: ИПН не позднее 25.04.2026 (суббота) -> 27.04.2026 (НК ст. 720 п. 4, ст. 64 п. 2); соцплатежи по Соцкодексу ст. 246 п. 10:
    # 'A' (по умолчанию) 25.04.2026 без переноса (ст. 64 НК не применяется); 'B' по закону «О правовых актах» ст. 14 п. 3 ч. 2: 27.04.2026
    from datetime import date
    from nk.regimes.core import self_employed_month
    # было: умолчание 'A' (25.04.2026); с I9 умолчание 'B' (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9)
    assert self_employed_month(100_000, period=(2026, 3))['social_due'] == date(2026, 4, 27)
    assert self_employed_month(100_000, period=(2026, 3), reading_social_due='A')['social_due'] == date(2026, 4, 25)
    assert self_employed_month(100_000, period=(2026, 3), reading_social_due='B')['social_due'] == date(2026, 4, 27)
    assert self_employed_month(100_000, period=(2026, 3))['ipn_due'] == date(2026, 4, 27)
    with pytest.raises(ValueError):
        self_employed_month(100_000, period=(2026, 3), reading_social_due='X')


def test_np_invoice_odno_umolchanie_s_nds_invoice():
    # НК ст. 208 п. 4 и ст. 491 п. 4: «вправе в течение пятнадцати календарных дней с даты совершения поставщиком оборота»: 06.02.2026 + 15 = 21.02.2026 (суббота).
    # Умолчание пары (как nk/nds/invoice.py): перенос на 23.02.2026 (понедельник); 'A' без переноса.
    from datetime import date
    from nk.admin import np_invoice as npi
    from nk.nds import invoice as inv
    d, req = date(2026, 2, 6), date(2026, 2, 23)
    assert npi.buyer_request_in_time(d, req, 'simplified_regime', 'cash_register_receipt')
    assert inv.buyer_request_in_time(d, req, 'cash_register_receipt')
    assert not npi.buyer_request_in_time(d, req, 'simplified_regime', 'cash_register_receipt', reading='A')
    assert not inv.buyer_request_in_time(d, req, 'cash_register_receipt', reading='A')
    assert not npi.buyer_request_in_time(d, date(2026, 2, 24), 'simplified_regime', 'cash_register_receipt')
    with pytest.raises(ValueError):
        npi.buyer_request_in_time(d, req, 'simplified_regime', 'cash_register_receipt', reading='C')
    # НК ст. 209 п. 1 и ст. 492 п. 1: ввод бумажного счёта-фактуры 15 дней: 07.02.2026 + 15 = 22.02.2026 (воскресенье) -> 23.02.2026 в обеих функциях по умолчанию
    assert npi.paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert inv.paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
