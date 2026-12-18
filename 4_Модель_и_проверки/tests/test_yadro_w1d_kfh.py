"""W1-D: КФХ. Порог площади (nk.analysis.kfh_porog.jump): НДС по НК ст. 490 п. 4 при любой доле закупок с НДС; перебор форм
(nk.analysis.poisk.v_farm): взносы главы КФХ за себя; nk.compare.farm_oyr (СН без дохода), nk.regimes.core.farm_income (благотворительная
помощь), nk.regimes.rules.farm_land_ok (зона вне 1-4)."""
import pytest


class Row:
    turnover = 200e6
    profit_before_tax = 50e6
    wage_bill = 10e6
    farm_land_ha = 5000


def test_kfh_vat_purchase_share_edges():
    """НК ст. 490 п. 4 (sources/nk/st_0490.txt:39-45): НДСдз = (НДСобл - НДСрз - НДСпр) x 80%, к уплате НДСобл - НДСрз - НДСдз.
    Оборот 200 000 000, прибыль 50 000 000, ФОТ 10 000 000: закупки 140 000 000; НДСобл = 16% x 200 000 000 = 32 000 000 (ст. 503 п. 1).
    Доля закупок с НДС 1.0: НДСрз = 22 400 000, НДСдз = 0,8 x 9 600 000 = 7 680 000, к уплате 1 920 000.
    Доля 0.0: НДСрз = 0, НДСдз = 0,8 x 32 000 000 = 25 600 000, к уплате 6 400 000.
    Доля 0.5: НДСрз = 11 200 000, НДСдз = 0,8 x 20 800 000 = 16 640 000, к уплате 4 160 000."""
    from nk.analysis import kfh_porog
    for share, credit, vat in ((1.0, 22_400_000, 1_920_000), (0.0, 0, 6_400_000), (0.5, 11_200_000, 4_160_000)):
        j = kfh_porog.jump(Row, 50, vat_purchase_share=share)
        assert j['vat_accrued'] == pytest.approx(32_000_000)
        assert j['vat_credit'] == pytest.approx(credit)
        assert j['vat'] == pytest.approx(vat)
    # разница нагрузки между краями = разница НДС к уплате: 6 400 000 - 1 920 000 = 4 480 000
    d1, d0 = (kfh_porog.jump(Row, 50, vat_purchase_share=s)['delta'] for s in (1.0, 0.0))
    assert d0 - d1 == pytest.approx(4_480_000)
    with pytest.raises(ValueError):
        kfh_porog.jump(Row, 50, vat_purchase_share=1.5)


def test_kfh_default_share_keeps_previous_delta():
    """Сохранение поведения (карточка Н3.7-47, совпало): по умолчанию доля 1.0, разница 2 393 538 / 3 117 288 / 4 202 788 по баллам 30, 50, 70
    (ИПН и взносы ОУР 6 760 688 + НДС 1 920 000 + земля 241 250 / 965 000 / 2 050 500 - спецрежим 6 528 400)."""
    from nk.analysis import kfh_porog
    assert [round(kfh_porog.jump(Row, b)['delta']) for b in (30, 50, 70)] == [2_393_538, 3_117_288, 4_202_788]


def test_kfh_population_both_edges():
    """Контроль задания (данные data/population/awkward_subjects.csv, 23 КФХ на 5 000 га и 23 на 1 000 га). Доля 1.0 совпадает с записью Н3.7-47,
    доля 0.0 с пересчётом аудитора 4 (НДС 3,2% оборота сверх порога): 5 000 га, балл 50: растёт у 4 и у 10, макс +2 886 023 и +7 074 162,
    сумма -38 748 505 и +4 978 064; балл 70: 6 и 13; балл 30: 3 и 8; 1 000 га, балл 50: 0 и 4."""
    from nk.analysis import kfh_porog
    # было run(1.0), run(0.0) без экспорта; по норме экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4; задание I7, умолчание 'confirmed'):
    # числа ниже относятся к варианту 'unconfirmed' (ст. 503 п. 4 ч. 2)
    d1, d0 = kfh_porog.run(1.0, 'unconfirmed'), kfh_porog.run(0.0, 'unconfirmed')
    up = lambda d, ha, b: int((d[(d.farm_land_ha == ha) & (d.ball == b)].delta > 0).sum())
    g1, g0 = (d[(d.farm_land_ha == 5000) & (d.ball == 50)] for d in (d1, d0))
    assert (up(d1, 5000, 50), up(d0, 5000, 50)) == (4, 10)
    assert round(g1.delta.max()) == 2_886_023 and round(g0.delta.max()) == 7_074_162
    assert abs(g1.delta.sum() + 38_748_505) < 2 and abs(g0.delta.sum() - 4_978_064) < 2
    assert (up(d1, 5000, 70), up(d0, 5000, 70)) == (6, 13)
    assert (up(d1, 5000, 30), up(d0, 5000, 30)) == (3, 8)
    assert (up(d1, 1000, 50), up(d0, 1000, 50)) == (0, 4)


def test_v_farm_head_contributions():
    """nk.analysis.poisk.v_farm: глава КФХ платит взносы за себя как ИП (Соцкодекс ст. 248 п. 4 пп. 1), sources/social/st_0248.txt:15
    «индивидуальными предпринимателями, в том числе главами крестьянских или фермерских хозяйств»). Оборот 12 000 000 (1 000 000 в месяц),
    прибыль 12 000 000, ФОТ 0 (закупок нет, НДС в закупках 0). База Р-7 'full' (весь доход в пределах потолков):
    ОПВ 10% x 1 000 000 = 100 000 в месяц (ст. 249 п. 1 пп. 2), st_0249.txt:5, потолок 50 МЗП = 4 250 000), за год 1 200 000;
    СО 5% x 7 МЗП = 5% x 595 000 = 29 750 в месяц (ст. 244 п. 1 st_0244.txt:2, ст. 245 п. 2 st_0245.txt:14), за год 357 000;
    ВОСМС 5% x 1,4 МЗП = 5 950 в месяц (закон об ОСМС ст. 28 п. 3, sources/osms/st_0028.txt:13, 18), за год 71 400;
    ИПН 0,5% x 12 000 000 = 60 000 (НК ст. 730). Итого 60 000 + 1 628 400 = 1 688 400.
    База 'min' (1 МЗП): ОПВ 8 500, СО 4 250, ВОСМС 5 950 в месяц: 12 x 18 700 = 224 400 + 60 000 = 284 400."""
    import nk.analysis.poisk as P
    old = P.IP_BASE
    try:
        P.IP_BASE = 'full'
        v, _ = P.v_farm(12e6, 12e6, 0.0, 0)
        assert v == pytest.approx(1_688_400)
        assert P._last['tax'] == pytest.approx(60_000) and P._last['contrib'] == pytest.approx(1_628_400)
        P.IP_BASE = 'min'
        assert P.v_farm(12e6, 12e6, 0.0, 0)[0] == pytest.approx(284_400)
    finally:
        P.IP_BASE = old


def test_v_farm_leave_regime_count():
    """Контроль задания: из 31 КФХ исходной популяции (nk.population.generator.subjects) с режима в переборе форм (НДС 'A', база 'full')
    уходят 30 (без взносов главы было 20)."""
    import nk.analysis.poisk as P
    from nk.population.generator import subjects
    s = subjects()
    f = s[s.type == 'farm'].copy()
    f['resident'] = f['resident'].fillna(True).astype(bool) if 'resident' in f else True      # как в __main__ модуля poisk
    r = P.search(f, 'A', 'full')
    # I11a п. 16: было 30; НДС в цене закупок у плательщика (сравнение путей без двойного вычета зачёта): 29
    assert len(r) == 31 and int((r.best_variant != 'КФХ').sum()) == 29


def test_farm_oyr_no_income_no_social_tax():
    """nk.compare.farm_oyr: НК ст. 556 п. 4 ч. 2 пп. 2) (sources/nk/st_0556.txt:19, 21): «Объектом налогообложения не являются: ... сами плательщики
    социального налога, которые не получали в налоговом периоде доход»; СН КФХ за себя 0,6 МРП в месяц (ст. 557 п. 4, st_0557.txt:9-10) только при доходе.
    R = 0: ИПН 0, СН 0, остаются ОПВ 8 500, СО 4 250, ВОСМС 5 950 в месяц (минимумы ip_general): 12 x 18 700 = 224 400 (было 255 540 = 224 400 + 31 140).
    Сохранение (карточка, совпало): R = 6 000 000: 1 115 688; R = 6 100 000: 1 133 388."""
    from nk import compare
    assert compare.farm_oyr(0, False, False)['tax'] == pytest.approx(224_400)
    assert round(compare.farm_oyr(6_000_000, False, False)['tax']) == 1_115_688
    assert round(compare.farm_oyr(6_100_000, False, False)['tax']) == 1_133_388


def test_farm_oyr_loss_with_revenue_keeps_social_tax():
    """НК ст. 556 п. 4 ч. 2 пп. 2): освобождает только того, кто «не получал в налоговом периоде доход»; убыток при выручке доходом остаётся:
    прибыль -1 704 440 при выручке 123 998 904 (КФХ 1325 из awkward_subjects): СН за себя 0,6 x 4 325 x 12 = 31 140 остаётся.
    Нагрузка: минимумы ОПВ, СО, ВОСМС 224 400 + СН 31 140 = 255 540 (ИПН 0 при убытке)."""
    from nk import compare
    assert compare.farm_oyr(-1_704_440, False, False, income_received=123_998_904)['tax'] == pytest.approx(255_540)
    assert compare.farm_oyr(-1_704_440, False, False, income_received=0)['tax'] == pytest.approx(224_400)


def test_farm_income_charity_only_from_received_property():
    """nk.regimes.core.farm_income: НК ст. 729 п. 3 пп. 2) (sources/nk/st_0729.txt:6) «доход в виде безвозмездно полученного имущества (кроме
    благотворительной помощи)»: благотворительная помощь исключается только из полученного имущества, не из выручки.
    Выручка 1 000 000, благотворительная помощь 300 000 не в gratuitous_property: доход 1 000 000 (было 700 000).
    Социальная поддержка 500 000 (до 647 МРП = 2 798 275, ст. 9 пп. 4)) не в gratuitous_property: доход 1 000 000 (было 500 000).
    Сохранение (карточка, совпало): имущество 300 000, из него благотворительная 300 000: 1 000 000; имущество 3 000 000, поддержка 3 000 000:
    сверх 647 МРП 3 000 000 - 2 798 275 = 201 725; плюс выручка 1 000 000: 1 201 725; корректировка -1 500 000 к 1 000 000: 0."""
    from nk.regimes.core import farm_income as f
    assert f(agri_sales=1_000_000, charity_part=300_000) == pytest.approx(1_000_000)
    assert f(agri_sales=1_000_000, social_support_received=500_000) == pytest.approx(1_000_000)
    assert f(agri_sales=1_000_000, gratuitous_property=300_000, charity_part=300_000) == pytest.approx(1_000_000)
    assert f(gratuitous_property=3_000_000, social_support_received=3_000_000) == pytest.approx(201_725)
    assert f(agri_sales=1_000_000, gratuitous_property=3_000_000, social_support_received=3_000_000) == pytest.approx(1_201_725)
    assert f(agri_sales=1_000_000, adjustments=-1_500_000) == 0


def test_farm_land_ok_unknown_zone():
    """nk.regimes.rules.farm_land_ok: НК ст. 728 п. 2 (sources/nk/st_0728.txt:3-8): территориальных зон четыре (5 000, 3 500, 1 500, 500 га);
    зона 5 нормой не определена: ValueError (было KeyError). Сохранение: зона 4, 400 га: True; 600 га: False."""
    from nk.regimes.rules import farm_land_ok
    with pytest.raises(ValueError):
        farm_land_ok({5: 400})
    assert farm_land_ok({4: 400}) is True and farm_land_ok({4: 600}) is False
