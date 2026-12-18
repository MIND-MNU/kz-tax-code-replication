"""Пункт 11.10: горизонтальное равенство (nk/analysis/gorizont.py)."""
from nk.analysis import gorizont as gz


def test_children_do_not_change_tax():
    d = gz.run()
    ch = d[(d.set == 'family') & (d.b == '1 работник и 3 ребёнка') & (d.a == '1 работник')]
    assert len(ch) == 6 and (ch['diff'] == 0).all()


def test_forms_gap_at_300m():
    d = gz.run()
    x = d[(d.set == 'forms') & (d.income == 300e6) & (d.a == 'ИП упрощёнка') & (d.b == 'ТОО с дивидендами')].iloc[0]
    assert x['diff'] == 72_000_000 - x.tax_a and x.diff_pct_income > 0.18 and x.flag


def test_family_sign_flips_with_income():
    d = gz.run()
    f = d[(d.set == 'family') & (d.a == '1 работник') & (d.b == '3 работника поровну')].set_index('income')
    assert f.loc[6e6, 'tax_b'] < f.loc[6e6, 'tax_a'] and f.loc[120e6, 'tax_b'] > f.loc[120e6, 'tax_a']


def test_new_forms_and_reasons():
    d = gz.run()
    f = d[d.set == 'forms']
    assert not (f.why.fillna('') == '').any()
    x = f[(f.income == 6e6) & (f.a == 'ТОО упрощёнка') & (f.b == 'ГПХ без ИП')].iloc[0]
    assert x.tax_a == 528_000 and abs(x.tax_b - 1_335_300) < 1
    assert not (d.why.fillna('') == '').any()
    pr = d[(d.set == 'property') & (d.a == 'без имущества') & (d.b == 'участок 1000 кв. м (село, без жилья)') & (d.income == 6e6)].iloc[0]
    assert abs(pr['diff'] - 200) < 0.01


def test_gph_form_no_base_deduction_in_social_object():
    """Б3-55 п. 1: объект ВОСМС и СО без 30 МРП (ОСМС ст. 29 п. 2, Соцкодекс ст. 245 п. 3); 30 МРП только в базе ИПН."""
    from nk import compare
    assert round(compare.gph_form(1e6)['tax']) == 165_000
    assert round(compare.gph_form(6e6)['tax']) == 1_335_300


def test_family_new_compositions_b3_57():
    d = gz.run()
    f = d[(d.set == 'family') & (d.a == '1 работник') & (d.income == 6e6)].set_index('b')
    assert f.loc['работник, ребёнок с инвалидностью', 'tax_b'] == 1_696_800
    assert f.loc['работник с инвалидностью 1-2 группы', 'tax_b'] == 1_404_000
    g = d[(d.set == 'family') & (d.a == '1 работник') & (d.income == 60e6)].set_index('b')
    assert g.loc['работник с инвалидностью 1-2 группы', 'tax_b'] == 13_707_800
    assert f.loc['работник пенсионного возраста', 'tax_b'] == 804_300  # Б3-58 п. 1: без ОПВ, ОПВР, СО, ВОСМС, ООСМС
    assert g.loc['работник пенсионного возраста', 'tax_b'] == 10_528_325
    assert f.loc['работник пенсионного возраста', 'tax_b'] < f.loc['работник с инвалидностью 3 группы', 'tax_b']


def test_property_plot_with_dwelling_b3_55_p3():
    d = gz.run()
    x = d[(d.set == 'property') & (d.income == 6e6) & (d.a == 'жильё 50 кв. м') & (d.b == 'жильё 50 кв. м и участок 3000 кв. м')].iloc[0]
    assert abs(x['diff'] - 12_200) < 0.01
def test_osms_exempt_workers_b3_61():
    """Б3-61: ВОСМС и ООСМС сняты у многодетной матери с подвеской, студента очной формы, работника до 18 лет (ст. 26 п. 1 пп. 11), 13), 1)): 6 млн 1 788 300, 60 млн 16 699 325."""
    d = gz.run()
    f = d[(d.set == 'family') & (d.a == '1 работник') & (d.income == 6e6)].set_index('b')
    g = d[(d.set == 'family') & (d.a == '1 работник') & (d.income == 60e6)].set_index('b')
    for nm in ('работающая многодетная мать с подвеской', 'работающий студент очной формы', 'работник до 18 лет'):
        assert f.loc[nm, 'tax_b'] == 1_788_300 and bool(f.loc[nm, 'flag'])
        assert g.loc[nm, 'tax_b'] == 16_699_325 and not bool(g.loc[nm, 'flag'])


def test_hire_forms_by_employer_regime_b3_60():
    """Б3-60: тот же найм при R = 6 млн: юрлицо ОУР 1 757 613, ИП ОУР 1 600 250, упрощёнка 1 563 219, ЕП 1 340 705; ЕП вариант C при 60 млн 16,4%."""
    from nk import compare as c
    assert [round(f(6e6)['tax']) for f in (c.worker_form, c.worker_form_ip, c.worker_form_simpl, c.worker_form_ep)] == [1_757_613, 1_600_250, 1_563_219, 1_340_705]
    assert round(c.worker_form_ep(60e6, 'C')['tax'] / 60e6, 3) == 0.164
    d = gz.run()
    x = d[(d.set == 'forms') & (d.income == 6e6) & (d.a == 'найм') & (d.b == 'найм у агента ЕП')].iloc[0]
    assert bool(x['flag']) and round(x['diff']) == 416_908


def test_scholar_full_time_switch_b3_62():
    """Р3.2-8: вариант А (очно): ВОСМС и ООСМС не платятся; 45 работников-стипендиатов 73 275 670 -> 63 032 140 (-14,0%)."""
    from nk import run
    from nk.analysis import nagruzka as ng
    h, _ = ng.load_population()
    x = h[(h.scholarship_year.fillna(0) > 0) & (h.status == 'worker') & (~h.disability_group.isin(['inv12', 'inv3']))]
    try:
        run.SCHOLAR_FULL_TIME = False
        b = sum(run.person_burden(r)['total'] for r in x.itertuples())
        run.SCHOLAR_FULL_TIME = True
        a = sum(run.person_burden(r)['total'] for r in x.itertuples())
    finally:
        run.SCHOLAR_FULL_TIME = False
    # было 73 275 670 -> 63 032 140; по правке w_run person_burden читает натуральный доход работника (НК ст. 372 п. 2 пп. 2), 4 стипендиата) и доходы,
    # облагаемые самостоятельно (НК ст. 382 п. 3 пп. 6), 7), ст. 397, 1 стипендиат): 73 466 343 -> 63 211 368
    assert len(x) == 45 and round(b) == 73_466_343 and round(a) == 63_211_368


def test_other_reading_switch_b3_63():
    """Р3.2-9: чтение 'other': veteran/parent 57 808 377, inv3 48 359 248 у 45 работников; льготы run2 снимает только parent."""
    import pandas as pd
    from nk import total, run2
    src = pd.read_csv('data/population/households.csv')
    w = src[(src.disability_group == 'other') & (src.status == 'worker')]
    try:
        res = {}
        for r in ('veteran', 'inv3', 'parent'):
            total.OTHER_READING = r
            res[r] = (round(sum(total.worker(x.income_month, disability='other')['total'] for x in w.itertuples())), run2.is_disabled(w.iloc[0]))
    finally:
        total.OTHER_READING = 'veteran'
    assert len(w) == 45 and res['veteran'] == (57_808_377, True) and res['inv3'] == (48_359_248, True) and res['parent'] == (57_808_377, False)


def test_member_burden_scholar_inv12_no_double_exemption_g3_40():
    """Г3-40: работник со стипендией и inv12 (член 2785, 250 612 в месяц): освобождение от ОСМС не вычитается дважды, итог 703 718 в обоих вариантах."""
    from nk import run
    from nk.analysis import nagruzka as ng
    h, _ = ng.load_population()
    r = next(h.loc[[2785]].itertuples())
    try:
        res = []
        for f in (False, True):
            run.SCHOLAR_FULL_TIME = f
            t = ng.member_burden(r)['taxes']
            res.append(round(sum(t.values())))
            assert t['ВОСМС'] == 0 and t['ООСМС'] == 0
    finally:
        run.SCHOLAR_FULL_TIME = False
    assert res == [703_718, 703_718]


def test_parent_disabled_child_land_exempt_g3_41():
    """Г3-41: вариант 'parent' (НК ст. 597 п. 2 пп. 4)): земля при жилье у 87 домохозяйств группы other не облагается, было 31 домохозяйство и 25 704 тг (hh_id 36: 220)."""
    import pandas as pd
    from nk import total, run2
    src = pd.read_csv('data/population/households.csv')
    w = src[src.disability_group == 'other']
    try:
        out = {}
        for r in ('veteran', 'parent'):
            total.OTHER_READING = r
            out[r] = sum(run2.hh_wave2(x).get('Земля при жилье', 0) for x in w.itertuples())
    finally:
        total.OTHER_READING = 'veteran'
    assert out['parent'] == 0


def test_transport_category_by_reading_b3_65():
    """Б3-65 п. 5: 'other' при чтении 'veteran': основание пп. 5) ст. 563 п. 3 (категория '5'), inv12 и 'other' при 'inv3': пп. 6) (категория '6')."""
    from types import SimpleNamespace as N
    from nk import total, run2
    try:
        total.OTHER_READING = 'veteran'
        assert run2.transport_category(N(disability_group='other')) == '5' and run2.transport_category(N(disability_group='inv12')) == '6'
        total.OTHER_READING = 'inv3'
        assert run2.transport_category(N(disability_group='other')) == '6'
    finally:
        total.OTHER_READING = 'veteran'


def test_farm_forms_b3_66():
    """Б3-66: сельхоздоход в разных формах: 6 млн КФХ спецрежим 1 001 400, КФХ ОУР 1 115 688, ИП упрощёнка 1 211 400, ИП ОУР 1 452 360."""
    from nk import compare as c
    assert [round(f(6e6)['tax']) for f in (c.farm_special, c.farm_oyr, c.ip_simpl, c.ip_gen, c.too_agri)] == [1_001_400, 1_115_688, 1_211_400, 1_452_360, 471_000]
    assert [round(f(60e6)['tax']) for f in (c.farm_special, c.farm_oyr, c.ip_simpl, c.ip_gen, c.too_agri)] == [5_828_400, -522_312, 7_928_400, 10_959_360, -2_970_000]   # Б3-73: зачёт НДС ст. 490 п. 4 (12,8% R) при R выше 10 000 МРП
    assert [round(f(6e6, True)['tax']) for f in (c.farm_oyr, c.too_agri)] == [347_688, -297_000]   # добровольная постановка ниже порога
    assert [round(f(24e6, True)['tax']) for f in (c.farm_oyr, c.too_agri)] == [386_688, -1_188_000]
    assert [round(f(120e6)['tax']) for f in (c.farm_oyr, c.too_agri)] == [-6_402_312, -5_940_000]
    assert [round(f(300e6)['tax']) for f in (c.farm_oyr, c.too_agri)] == [-24_042_312, -14_850_000]


def test_too_social_b3_77():
    """Б3-77: ТОО соцсферы (ст. 357 п. 2 пп. 3): КПН 5%): R = 6 / 60 / 120 млн: 585 000 / 5 850 000 / 11 700 000."""
    from nk import compare as c
    assert [round(c.too_social(R)['tax']) for R in (6e6, 60e6, 120e6)] == [585_000, 5_850_000, 11_700_000]
    assert round(c.too(60e6)['tax'] - c.too_social(60e6)['tax']) == 8_550_000


def test_status_property_pairs_b3_68():
    """Б3-68: цифры аудитора: жильё 15 млн по ст. 600: 26 100 / 13 287,50 / 8 625; 40 млн: 146 600 / 124 975 / 114 162,50; пенсионер с работающим членом не льготник."""
    import pandas as pd
    d = pd.DataFrame(gz.status_property_pairs())
    x = d[d.a.str.contains('15 млн по ст. 600')].set_index(['a', 'b'])
    r = x.loc[('пенсионер один, жильё 15 млн по ст. 600', 'пенсионер, по адресу работающий сын, жильё 15 млн по ст. 600')]
    assert (r.tax_a, r.tax_b, r['diff'], bool(r.flag)) == (13287.5, 26100.0, 12812.5, True)
    r2 = x.loc[('работник без льгот, жильё 15 млн по ст. 600', 'работник с инвалидностью, жильё 15 млн по ст. 600')]
    assert (r2.tax_a, r2.tax_b) == (26100.0, 8625.0)
    y = d[d.a.str.contains('40 млн по ст. 600')].set_index(['a', 'b'])
    assert y.loc[('работник без льгот, жильё 40 млн по ст. 600', 'пенсионер один, жильё 40 млн по ст. 600')].tax_b == 124975.0
    assert y.loc[('работник без льгот, жильё 40 млн по ст. 600', 'работник с инвалидностью, жильё 40 млн по ст. 600')].tax_b == 114162.5


def test_private_practice_form_b3_71():
    """Б3-71: частная практика (НК ст. 363 пп. 2), ст. 411 п. 1): числа аудитора."""
    from nk import compare
    assert round(compare.practice_form(6e6)['tax']) == 1_414_644
    assert round(compare.practice_form(60e6)['tax']) == 10_426_644
    assert round(compare.practice_form(120e6)['tax']) == 15_826_644
    d = gz.run()
    x = d[(d.set == 'forms') & (d.income == 60e6) & (d.a == 'ИП упрощёнка') & (d.b == 'частная практика')].iloc[0]
    assert round(x['diff']) == 2_498_244 and x.flag
    y = d[(d.set == 'forms') & (d.income == 6e6) & (d.a == 'ИП общий') & (d.b == 'частная практика')].iloc[0]
    assert round(y['diff']) == 37_716 and not y.flag


def test_mother_with_badge_b3_70():
    """Б3-70 п. 5: мать с подвеской: жильё пп. 5) и одно ТС ст. 563 п. 3 пп. 5): 0 против 13 675 у пенсионера."""
    d = gz.run()
    s = d[d.set == 'status_property']
    x = s[(s.income == 6e6) & s.a.str.startswith('пенсионер один, жильё 15 млн (50') & s.b.str.startswith('мать с подвеской (жильё пп. 5)') & s.b.str.contains('авто 1600')].iloc[0]
    assert x.tax_a == 13675 and x.tax_b == 0 and x.flag
    assert len(s) == 112 and int(s.flag.sum()) == 68   # Б3-78: набор 9 статусов по ст. 600 (было 5, 60 пар)
    y = s[(s.income == 6e6) & s.a.str.startswith('герой, кавалер ордена, жильё 15 млн') & s.b.str.startswith('ветеран, жильё 15 млн')].iloc[0]
    assert (y.tax_a, y.tax_b, y['diff']) == (13287.5, 8625.0, 4662.5) and y.flag
    z = s[(s.income == 6e6) & s.a.str.startswith('сирота до 18 лет, жильё 40 млн') & s.b.str.startswith('родитель ребёнка с инвалидностью, жильё 40 млн')].iloc[0]
    assert (z.tax_a, z.tax_b) == (0.0, 146600.0)


def test_immigrant_person_side_b3_78a():
    from nk.analysis.gorizont import immigrant_person_side, worker_person_side, immigrant_pairs
    a = immigrant_person_side(1_000_000, 'A', False)
    b = immigrant_person_side(1_000_000, 'B', False)
    assert a['ipn'] == 1_127_340            # 207 600 + 10% x (1 000 000 - 173 000 - 60 550) x 12
    assert a['total'] == 2_327_340 and b['total'] == 1_127_340
    assert immigrant_person_side(1_000_000, 'A', True)['total'] == 2_567_340
    assert worker_person_side(1_000_000) == 2_340_300
    assert len(immigrant_pairs()) == 30

def test_forms_agri_split_b379():
    """Б3-79: сводка по группам набора forms (числа аудитора 2): 484 пары без сельхоза, 403 отмечено, 54 471 600; все 900 пар: максимум 96 042 312."""
    import pytest
    from nk import compare
    d = gz.run()
    s = gz.forms_summary(d)
    f = d[d.set == 'forms']
    nh = f[~(f.a.str.contains('Астана Хаб') | f.b.str.contains('Астана Хаб'))]     # без форм Б3-81: числа аудитора Б3-79
    # было 780: I11a умолчание Р-11 'B' (потолки СО, ВОСМС, ООСМС в ЕП) меняет 2 пары
    assert len(nh) == 900 and int(nh.flag.sum()) == 782 and int(nh['diff'].max()) == 96_042_312
    base = nh[~nh.a.isin(gz.AGRI_FORMS) & ~nh.b.isin(gz.AGRI_FORMS)]
    assert len(base) == 484 and int(base.flag.sum()) == 405 and int(base['diff'].max()) == 54_471_600 and round(base.diff_pct_income.max() * 100, 1) == 28.8
    # I11a (умолчание Р-11 'B': потолки СО, ВОСМС, ООСМС в ЕП): было 403 отмечено без сельхоза и 582 с «Астана Хаб»; стало 405 и 581
    # с формами «Астана Хаб» (Б3-81, Б3-95 без ОСМС у работника): 676 / 581 / 57 000 000 (ТОО с дивидендами 72 000 000 против участника 15 000 000, R = 300 млн), всего 1 156
    assert s['без сельхоздеятельности']['пар'] == 676 and s['без сельхоздеятельности']['отмечено'] == 581 and s['без сельхоздеятельности']['макс_разница'] == 57_000_000
    assert s['все']['пар'] == 1156 and s['все']['макс_разница'] == 96_042_312 and s['все']['макс_доля'] == 33.2
    assert compare.ip_general_agri(60e6)['tax'] == pytest.approx(10_959_360 - 0.128 * 60e6)      # ст. 490 п. 4: 80% x 16% x R
    assert compare.ip_general_agri(6e6)['tax'] == pytest.approx(compare.ip_gen(6e6)['tax'])      # ниже 10 000 МРП зачёта нет
    assert compare.ip_general_agri(60e6)['tax'] - compare.farm_oyr(60e6)['tax'] == pytest.approx(3_801_672)
    mixed = d[(d.set == 'forms') & ~d.same_activity]
    assert len(mixed) == 368 and int(mixed.flag.sum()) == 331 and mixed.why.str.startswith('РАЗНЫЙ ВИД ДЕЯТЕЛЬНОСТИ').all()
    # Б3-84 п. 1: упрощёнка входит в обе группы: сельхозформы между собой 6 форм, 120 пар, 113 отмечено, максимум 50 442 312 (ТОО упрощёнка против КФХ ОУР, R = 300 млн)
    g = s['сельхозформы между собой']
    assert g['пар'] == 120 and g['отмечено'] == 113 and g['макс_разница'] == 50_442_312 and g['доля_макс_пары'] == 16.8 and g['макс_доля'] == 25.0
    assert not mixed.a.isin(gz.SIMPL_FORMS).any() and not mixed.b.isin(gz.SIMPL_FORMS).any()


def test_status_property_readings_b382():
    """Б3-82: счёт отмеченных пар по трём чтениям Р2-14 (аудитор 2) и пара «герой - ветеран» при жилье 15 млн."""
    import pytest
    def cnt(reading):
        rows = gz.status_property_pairs(reading)
        out = {}
        for r in rows:
            if 'по ст. 600' in r['a']:
                v = r['a'].split('жильё ')[1].split(' млн')[0]
                out[v] = out.get(v, 0) + int(r['flag'])
        return out
    assert cnt('A') == {'15': 29, '40': 23} and cnt('B') == {'15': 23, '40': 23} and cnt('C') == {'15': 14, '40': 8}
    hv = {rd: [r for r in gz.status_property_pairs(rd) if r['a'].startswith('герой') and r['b'].startswith('ветеран') and ' 15 млн' in r['a']][0] for rd in 'ABC'}
    assert hv['A']['diff'] == pytest.approx(4662.50) and hv['B']['diff'] == pytest.approx(3762.75) and hv['C']['diff'] == pytest.approx(2406.25)
    assert hv['A']['flag'] and not hv['B']['flag'] and not hv['C']['flag']


def test_farm_oyr_no_credit_b380():
    """Б3-80 п. 4: farm_oyr(vat_credit=False) не вычитает зачёт ст. 490 даже выше 10 000 МРП; по умолчанию вычитает (Б3-73)."""
    import pytest
    from nk import compare
    R = 60e6
    assert compare.farm_oyr(R)['tax'] == pytest.approx(compare.farm_oyr(R, vat_credit=False)['tax'] - 0.128 * R)
    assert compare.farm_oyr(R, vat_credit=False)['tax'] == pytest.approx(7_157_688)
    from nk.analysis import kfh_porog
    class Row: turnover = 100e6; profit_before_tax = 50e6; wage_bill = 0.0; farm_land_ha = 5000
    j = kfh_porog.jump(Row, 50)
    assert j['oyr'] == pytest.approx(compare.farm_oyr(50e6, vat_credit=False)['tax'])


def test_astana_hub_forms_b381():
    """Б3-81, Б3-95: ТОО участник Астана Хаб и найм у участника (числа аудитора 2): 300 000 / 3 000 000 / 6 000 000 и 1 238 095 / 10 228 302 / 13 624 528 (ОСМС у работника нет: ОСМС ст. 29 п. 1)."""
    import pytest
    from nk import compare
    for R, t, w in ((6e6, 300_000, 1_238_095), (60e6, 3_000_000, 10_228_302), (120e6, 6_000_000, 13_624_528)):
        assert compare.too_hub(R)['tax'] == pytest.approx(t) and round(compare.worker_form_hub(R)['tax']) == w
    assert compare.too_hub(6e6, year=2029)['tax'] == pytest.approx(compare.too(6e6)['tax'])      # после 2028 года глава не действует (ст. 848 п. 2 пп. 3))


def test_social_org_kpn_readings_r3210():
    """Б3-87, Р3.2-11: два чтения НК ст. 357 п. 2 пп. 3), R = 60 млн, доля ровно 90%."""
    from nk.kpn.rates import social_org_kpn as s
    from nk.ipn.other import ipn_dividends as d
    R, sd = 60e6, 54e6
    tot = lambda y, r: s(R, sd, y, r) + d(R - s(R, sd, y, r))
    hi = s(R, sd - 1, 2026) + d(R - s(R, sd - 1, 2026))
    assert (tot(2026, 'A'), tot(2026, 'B'), hi) == (6_705_000, 5_850_000, 14_400_000)
    assert hi - tot(2026, 'A') == 7_695_000 and hi - tot(2026, 'B') == 8_550_000
    assert (tot(2027, 'A'), tot(2027, 'B')) == (9_270_000, 8_700_000)
