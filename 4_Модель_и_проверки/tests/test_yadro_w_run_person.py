"""Задание w_run: nk/run.py::person_burden. Карточка docs/v5/pereprogon/7/nk.run__person_burden.csv.
МРП 4 325, МЗП 85 000 (sources/budget2026_rus.txt ст. 8). Работник 300 000 в месяц по норме: ОПВ 30 000, ВОСМС 6 000, ИПН 10 % x (300 000 - 30 000 - 6 000
- 129 750) = 13 425, ОПВР 10 500, СО 5 % x 270 000 = 13 500, ООСМС 9 000, СН 6 % x 264 000 = 15 840 (в месяц)."""
from types import SimpleNamespace as NS
import pytest
from nk import run

MRP, MZP = 4325, 85_000


def _row(**k):
    d = dict(status='worker', income_month=300_000.0, property_gain=0.0, property_held_years=0.0, dividends_year=0.0, disability_group=None,
             scholarship_year=0.0, pension_year=0.0)
    d.update(k)
    return NS(**d)


def _t(b, k):
    return b.get(f'tax:{k}', 0.0)


# --- «расхождение» ---

def test_pension_recipient_osms():
    """Закон об ОСМС ст. 26 п. 1 пп. 7) «получатели пенсионных выплат», ст. 28 п. 7 пп. 1) (взносы), ст. 27 п. 3 пп. 1) (отчисления): у строки есть
    pension_year > 0: ВОСМС и ООСМС 0; ИПН без вычета ВОСМС 10 % x (300 000 - 30 000 - 129 750) x 12 = 168 300, СН 6 % x 270 000 x 12 = 194 400;
    итог 168 300 + 360 000 + 126 000 + 162 000 + 194 400 = 1 010 700 (без пенсии 1 179 180)."""
    b = run.person_burden(_row(pension_year=1_200_000.0))
    assert _t(b, 'ВОСМС') == 0 and _t(b, 'ООСМС') == 0
    assert b['total'] == pytest.approx(1_010_700)
    assert run.person_burden(_row())['total'] == pytest.approx(1_179_180)


def test_in_kind_income_worker():
    """НК ст. 372 п. 2 пп. 2), п. 3 пп. 2); Соцкодекс ст. 248 п. 8; закон об ОСМС ст. 29 п. 1; НК ст. 556 п. 1: натуральный доход 360 000 в год
    (30 000 в месяц) входит в доход работника: месяц 330 000. ОПВ 33 000, ВОСМС 6 600, ИПН 10 % x (330 000 - 33 000 - 6 600 - 129 750) = 16 065,
    ОПВР 3,5 % x 330 000 = 11 550, СО 5 % x 297 000 = 14 850, ООСМС 9 900, СН 6 % x 290 400 = 17 424 (в месяц, x 12)."""
    b = run.person_burden(_row(in_kind_year=360_000.0))
    assert b['gross_year'] == pytest.approx(3_960_000)
    exp = {'ИПН': 16_065, 'ОПВ': 33_000, 'ВОСМС': 6_600, 'ОПВР': 11_550, 'СО': 14_850, 'ООСМС': 9_900, 'СН': 17_424}
    for k, v in exp.items():
        assert _t(b, k) == pytest.approx(v * 12), k
    assert run.person_burden(_row(in_kind_year=0.0))['gross_year'] == 3_600_000


@pytest.mark.parametrize('col', ['derivatives_result_year', 'digital_gain_year', 'fx_gain_year'])
def test_other_self_taxed_income(col):
    """НК ст. 382 п. 3 пп. 6), 7), ст. 397 (прочий доход), облагаются самостоятельно по ст. 363 пп. 1) 10 %: неработающий с результатом 1 000 000:
    ИПН 100 000; отрицательный результат (убыток) дохода не даёт: 0."""
    b = run.person_burden(_row(status='inactive', income_month=0.0, **{col: 1_000_000.0}))
    assert b['total'] == pytest.approx(100_000) and b['gross_year'] == pytest.approx(1_000_000)
    assert run.person_burden(_row(status='inactive', income_month=0.0, **{col: -500_000.0}))['total'] == 0


def test_other_income_worker_declaration():
    """Работник 300 000 в месяц и доход от цифровых активов 1 000 000: совокупный доход 4 600 000 ниже 8 500 МРП (36 762 500), по варианту Б Р-6 (по
    умолчанию) декларация: 10 % x (3 600 000 + 1 000 000 - 360 000 - 72 000 - 12 x 129 750) - удержанный агентом 161 100 = 100 000."""
    b = run.person_burden(_row(digital_gain_year=1_000_000.0))
    assert sum(v for k, v in b.items() if k.startswith('tax:ИПН') and k != 'tax:ИПН') == pytest.approx(100_000)


# --- «не закодировано»: параметры, умолчания = прежнее поведение ---

@pytest.mark.parametrize('cat,key,exp', [('pension_age', 'ОПВ', 0), ('pension_age', 'СО', 0), ('born_before_1975', 'ОПВР', 0),
                                         ('foreign_temp', 'СО', 0), ('foreign_temp', 'ОПВ', 360_000)])
def test_category(cat, key, exp):
    """Соцкодекс ст. 248 п. 3 пп. 1) (ОПВ), п. 6 ч. 3 пп. 6) (ОПВР за родившихся до 1975 года), ст. 243 ч. 2, 3 (СО): категория работника передаётся
    в total.worker; по умолчанию None (обычный работник): ОПВ 360 000, ОПВР 126 000, СО 162 000."""
    assert _t(run.person_burden(_row(), category=cat), key) == pytest.approx(exp)
    d = run.person_burden(_row())
    assert (_t(d, 'ОПВ'), _t(d, 'ОПВР'), _t(d, 'СО')) == pytest.approx((360_000, 126_000, 162_000))


def test_foreign_opv_reading():
    """Развилка Р3.6-4: иностранец без постоянного проживания: А ОПВ 360 000, Б 0."""
    assert _t(run.person_burden(_row(), category='foreign_temp', foreign_opv_reading='B'), 'ОПВ') == 0


def test_disability_indefinite():
    """Соцкодекс ст. 248 п. 3 пп. 2): бессрочная инвалидность 1, 2 группы: ОПВ 0 (по умолчанию срок неизвестен: 360 000)."""
    assert _t(run.person_burden(_row(disability_group='inv12')), 'ОПВ') == pytest.approx(360_000)
    assert _t(run.person_burden(_row(disability_group='inv12'), disability12_indefinite=True), 'ОПВ') == 0


def test_osms_ground_and_scholar():
    """Закон об ОСМС ст. 26 п. 1 пп. 11) (многодетная мать с подвеской), пп. 13) (очное обучение), ст. 28 п. 7 пп. 1): ВОСМС 0 (по умолчанию 72 000)."""
    assert _t(run.person_burden(_row(), osms_ground='11'), 'ВОСМС') == 0
    s = _row(scholarship_year=500_000.0)
    assert _t(run.person_burden(s), 'ВОСМС') == pytest.approx(72_000)
    assert _t(run.person_burden(s, scholar_full_time=True), 'ВОСМС') == 0


def test_zero_reading():
    """Развилка Р-36 (Соцкодекс ст. 245 п. 1 ч. 4): работник без начислений: А СО 5 % x 85 000 x 12 = 51 000; Б объекта нет: 0."""
    z = _row(income_month=0.0)
    assert _t(run.person_burden(z), 'СО') == pytest.approx(51_000)
    assert _t(run.person_burden(z, zero_reading='B'), 'СО') == 0


def test_simpl_rate():
    """НК ст. 726 ч. 2: ИП на упрощёнке 500 000 в месяц, ставка маслихата 2 %: 2 % x 6 000 000 = 120 000 (по умолчанию 4 %: 240 000)."""
    r = _row(status='ip_simplified', income_month=500_000.0)
    assert _t(run.person_burden(r), 'ИПН (упрощёнка)') == pytest.approx(240_000)
    assert _t(run.person_burden(r, simpl_rate=0.02), 'ИПН (упрощёнка)') == pytest.approx(120_000)


def test_ip_base():
    """Развилка Р-7: ИП на упрощёнке 500 000 в месяц: Б ОПВ 600 000, СО 300 000; А ('min'): ОПВ 10 % x 85 000 x 12 = 102 000, СО 5 % x 85 000 x 12 = 51 000."""
    r = _row(status='ip_simplified', income_month=500_000.0)
    b = run.person_burden(r, ip_base='min')
    assert _t(b, 'ОПВ за себя') == pytest.approx(102_000) and _t(b, 'СО за себя') == pytest.approx(51_000)
    assert _t(run.person_burden(r), 'ОПВ за себя') == pytest.approx(600_000)


def test_ipn_r6():
    """Развилка Р-6 (НК ст. 411 п. 1): работник 300 000 продаёт жильё (прирост 1 000 000, полгода): А 10 % x 1 000 000 = 100 000;
    Б (по умолчанию) 10 % x (3 600 000 + 1 000 000) - 161 100 = 298 900."""
    r = _row(property_gain=1_000_000.0, property_held_years=0.5)
    assert _t(run.person_burden(r), 'ИПН имущ. доход') == pytest.approx(298_900)
    assert _t(run.person_burden(r, ipn_r6='A'), 'ИПН имущ. доход') == pytest.approx(100_000)


def test_dividend_nonresident():
    """НК ст. 682 п. 1 пп. 5): нерезидент с долей менее 25 %: 15 % x 1 000 000 = 150 000 (резидент 5 %: 50 000)."""
    r = _row(status='inactive', income_month=0.0, dividends_year=1_000_000.0)
    assert _t(run.person_burden(r), 'ИПН дивиденды') == pytest.approx(50_000)
    assert _t(run.person_burden(r, dividend_holder='nonresident'), 'ИПН дивиденды') == pytest.approx(150_000)


@pytest.mark.parametrize('kw,exp', [(dict(employer_regime='simplified'), 0), (dict(employer_regime='farm'), 0), (dict(employer_sn_case='disabled_org'), 0),
                                    (dict(agri=True), 0.018 * 264_000 * 12), (dict(employer_sn_case='kfh_agri'), 0.3 * MRP * 12),
                                    (dict(sn_min_object='A'), 6 * 0)])
def test_employer_sn(kw, exp):
    """НК ст. 555 п. 2 пп. 1) (работодатель на упрощёнке, спецрежиме КФХ), пп. 2) (специализированная организация лиц с инвалидностью): СН 0;
    ст. 557 п. 2: сельхозпроизводитель 1,8 % x 264 000 x 12 = 57 024; п. 4: КФХ по сельхоздеятельности 0,3 МРП за работника в месяц = 15 570 в год.
    По умолчанию работодатель общего режима: 190 080."""
    if 'sn_min_object' in kw:
        # Р-19 (НК ст. 556 п. 3): работник 65 000: А с 14 МРП сравнивается объект до исключений: 6 % x (65 000 - 6 500 - 1 300) x 12 = 41 184; Б 43 596
        lo = _row(income_month=65_000.0)
        assert _t(run.person_burden(lo), 'СН') == pytest.approx(43_596)
        assert _t(run.person_burden(lo, **kw), 'СН') == pytest.approx(41_184)
        return
    assert _t(run.person_burden(_row()), 'СН') == pytest.approx(190_080)
    assert _t(run.person_burden(_row(), **kw), 'СН') == pytest.approx(exp)


def test_harmful_work_oppv():
    """Соцкодекс ст. 248 п. 5, ст. 250 п. 1: ОППВ 5 % за работника на вредных работах: 5 % x 300 000 x 12 = 180 000; пенсионный возраст (п. 5 пп. 1)): 0."""
    assert _t(run.person_burden(_row()), 'ОППВ') == 0
    b = run.person_burden(_row(), harmful_work=True)
    assert _t(b, 'ОППВ') == pytest.approx(180_000) and b['total'] == pytest.approx(1_179_180 + 180_000)
    assert _t(run.person_burden(_row(), harmful_work=True, category='pension_age'), 'ОППВ') == 0


def test_so_reading_r28():
    """Развилка Р-28 (Соцкодекс ст. 243 ч. 2, ст. 207 п. 2, 3): женщина 55 лет, 5 детей, доход 400 000: А СО 5 % x 360 000 x 12 = 216 000; Б 0."""
    r = _row(income_month=400_000.0)
    assert _t(run.person_burden(r, age_207_other=True), 'СО') == pytest.approx(216_000)
    assert _t(run.person_burden(r, age_207_other=True, so_reading='B'), 'СО') == 0


def test_bad_switch_values():
    for kw in (dict(employer_sn_case='x'), dict(dividend_holder='res'), dict(so_reading='C'), dict(ipn_r6='b')):
        with pytest.raises(ValueError):
            run.person_burden(_row(), **kw)
