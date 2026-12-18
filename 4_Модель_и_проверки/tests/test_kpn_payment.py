from datetime import date
import pytest
from nk.kpn import payment as P

MRP = 4325


def test_kpn_payable_and_carry():
    r = {'other': 0.20, 'agri': 0.03}
    assert P.kpn_payable({'other': 1000, 'agri': 1000}, r, cfc_tax=10, foreign_credit=20, withheld_at_source=30) == (200 + 30 + 10 - 20 - 30, 0)
    assert P.kpn_payable({'other': 100}, r, withheld_at_source=50) == (0, 30)
    assert P.kpn_payable({'other': 100}, r, withheld_at_source=0, withheld_carried=5) == (15, 0)


def test_foreign_credit():
    assert P.foreign_tax_credit(50, 60, 80) == 50 and P.foreign_tax_credit(90, 60, 80) == 60 and P.foreign_tax_credit(90, 100, 70) == 70
    assert P.foreign_tax_credit(50, 60, 80, has_document=False) == 0
    assert P.foreign_credit_excluded(exempt_income=True) and not P.foreign_credit_excluded()


def test_advance_payer():
    lim = 600000 * MRP
    assert P.advance_payer(lim + 1, MRP) and not P.advance_payer(lim, MRP)
    assert not P.advance_payer(10 * lim, MRP, newly_created=True) and not P.advance_payer(10 * lim, MRP, exempt_category=True)
    assert P.advance_payer(1, MRP, newly_created=True, digital_assets=True)


def test_advances_and_deadlines():
    assert P.advance_first_quarter(1200) == 100
    assert P.advance_after_declaration(1200) == 100 and P.advance_after_declaration(0, expected_kpn=600) == 50
    assert P.advance_after_declaration(1200, corrected_expected=2400) == 200
    assert P.advance_deadline(date(2026, 5, 31)) == date(2026, 5, 25)
    assert P.final_payment_deadline(date(2027, 3, 31), reading_64='A') == date(2027, 4, 10)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert P.final_payment_deadline(date(2027, 3, 31)) == date(2027, 4, 12)   # 10.04.2027 суббота -> 12.04.2027 (НК ст. 64 п. 2 ч. 2)
    assert P.final_payment(1000, 700) == 300 and P.final_payment(500, 700) == -200


def test_a78():
    assert P.foreign_tax_credit(150_000, 100_000, 200_000) == 100_000
    assert P.foreign_tax_credit(150_000, 100_000, 200_000, exempt_income=True) == 0
    assert P.treaty_excess_not_credited(150_000, 100_000) == 50_000
    assert not P.foreign_credit_excluded(taxed_by_treaty_in_kz=True)
    assert P.advance_after_declaration(1200, corrected_expected=-2400) == 0
    assert P.source_withholding_carryover_ok(3) and not P.source_withholding_carryover_ok(3.5)
    assert P.source_withholding_carryover_ok(5, large=True) and not P.source_withholding_carryover_ok(5.5, large=True)   # НК ст. 65 п. 2 пп. 1)


def test_a78b():
    assert P.cfc_credit_kpn(100_000_000, 1.0, 12) == 12_000_000
    assert P.cfc_credit_kpn(100, 1.0, 12, preferential_state=True) == 0
    assert P.new_person_advance_payer('split', 2) and not P.new_person_advance_payer('split', 3)
    assert not P.new_person_advance_payer('merge', 0)


def test_b10_348_hub_sunset():
    lim = P.ADV_THRESHOLD_MRP * MRP
    assert not P.advance_payer(10 * lim, MRP, hub_participant=True, year=2028)
    assert P.advance_payer(10 * lim, MRP, hub_participant=True, year=2029)


def test_advance_after_declaration_cfc_and_digital_v3_45():
    """В3-45 п. 2: КПН прошлого года 12 000 000, из них с прибыли КИК 2 400 000: аванс 800 000 в месяц, не 1 000 000; за девять месяцев лишние 1 800 000."""
    f = P.advance_after_declaration
    assert f(12_000_000) == 1_000_000
    assert f(12_000_000, prev_year_cfc_kpn=2_400_000) == 800_000
    assert 9 * (f(12_000_000) - f(12_000_000, prev_year_cfc_kpn=2_400_000)) == 1_800_000
    # цифровые активы: всегда по предполагаемому (ст. 350 п. 2 пп. 2) абз. 4)
    assert f(12_000_000, expected_kpn=6_000_000, digital_assets=True) == 500_000
    # развилка Р3.7-7: КПН прошлого периода только с КИК
    assert f(2_400_000, expected_kpn=6_000_000, prev_year_cfc_kpn=2_400_000) == 0
    assert f(2_400_000, expected_kpn=6_000_000, prev_year_cfc_kpn=2_400_000, zero_after_cfc_exclusion=True) == 500_000
    # исправление корректировкой по п. 4 приоритетнее
    assert f(12_000_000, corrected_expected=2_400_000, prev_year_cfc_kpn=2_400_000) == 200_000



def test_v3_96_п2_границы_и_формула_кик():
    """В3-96 п. 2 (kpn/payment места 13, 42, 56, 57). НК ст. 345 п. 4: удержанный у источника налог переносится в пределах срока 3 года,
    3,2 года уже нет; ст. 346 п. 4: зачёт КИК = прибыль x доля x ставка / 100 (1 000 000 x 0,5 x 20 / 100 = 100 000); НК ст. 348 п. 1 пп. 2)
    и ст. 350 п. 2 пп. 2): в год реорганизации (0) плательщик авансов сохраняет статус, до реорганизации (-1) нет."""
    from nk.kpn import payment as P
    assert P.source_withholding_carryover_ok(2.9)
    assert P.source_withholding_carryover_ok(3.0)
    assert not P.source_withholding_carryover_ok(3.2)
    assert P.cfc_credit_kpn(1_000_000, 0.5, 20) == pytest.approx(100_000)
    assert P.new_person_advance_payer('spin_off', 0)
    assert not P.new_person_advance_payer('split', -1)


def test_k1_3_advance_after_declaration_350_p2_pp2():
    """К-1.3. НК ст. 350 п. 2 пп. 2) (sources/nk/st_0350.txt, строки 5-8): «исходя из предполагаемой суммы корпоративного подоходного налога за текущий
    налоговый период в следующих случаях: если сумма корпоративного подоходного налога, исчисленного за предыдущий налоговый период в соответствии с
    пунктом 1 статьи 345 и статьей 689 настоящего Кодекса, равна нулю, включая нулевые показатели по налоговой отчетности автоматически сформированной
    информационной системой налогового органа; если вновь возникшее юридическое лицо в результате реорганизации путем разделения или выделения является
    плательщиком авансовых платежей – в налоговом периоде, в котором осуществлена реорганизация путем разделения или выделения, а также в течение двух
    последующих налоговых периодов; налогоплательщиками, осуществляющими деятельность в сфере цифровых активов.» Государственный текст
    (sources/nk2025_kaz.txt, строки 6314-6317): «мынадай жағдайларда ағымдағы салықтық кезеңде корпоративтік табыс салығының болжамды сомасын негізге
    ала отырып: ... егер бөлу немесе бөліну жолымен қайта ұйымдастыру нәтижесінде жаңадан пайда болған заңды тұлға аванстық төлемдерді төлеуші болып
    табылса – бөлу немесе бөліну жолымен қайта ұйымдастыру жүзеге асырылған салықтық кезеңде, сондай-ақ кейінгі екі салықтық кезеңде».
    Пример: КПН прошлого периода 1 200 000, предполагаемый КПН текущего 2 400 000: обычный плательщик 100 000 в месяц, вновь возникшее при выделении
    лицо 200 000 (до правки такого случая не было: 100 000). В случаях пп. 2) без предполагаемой суммы числа нет: ValueError (до правки: цифровые
    активы 100 000 по КПН прошлого периода, нулевой КПН прошлого периода 0)."""
    f = P.advance_after_declaration
    assert f(1_200_000, expected_kpn=2_400_000) == 100_000
    assert f(1_200_000, expected_kpn=2_400_000, new_person_reorg=True) == 200_000
    assert f(1_200_000, expected_kpn=2_400_000, new_person_reorg=P.new_person_advance_payer('spin_off', 2)) == 200_000
    assert f(1_200_000, expected_kpn=2_400_000, new_person_reorg=P.new_person_advance_payer('spin_off', 3)) == 100_000    # четвёртый период: пп. 1)
    assert f(1_200_000, expected_kpn=2_400_000, digital_assets=True) == 200_000
    assert f(0, expected_kpn=2_400_000) == 200_000 and f(0, expected_kpn=0) == 0
    assert f(1_200_000, expected_kpn=-5.0, new_person_reorg=True) == 0
    for kw in (dict(prev_year_kpn=1_200_000, new_person_reorg=True), dict(prev_year_kpn=1_200_000, digital_assets=True), dict(prev_year_kpn=0),
               dict(prev_year_kpn=1_200_000, prev_year_cfc_kpn=1_200_000, zero_after_cfc_exclusion=True)):
        with pytest.raises(ValueError):
            f(**kw)
        assert f(corrected_expected=600_000, **kw) == 50_000                          # п. 4: корректировка задаёт сумму сама
    assert f(1_200_000) == 100_000                                                     # пп. 1): предполагаемая сумма не нужна
    assert f(1_200_000, prev_year_cfc_kpn=1_200_000) == 0                              # Р3.7-7, вариант А: пп. 1), предполагаемая сумма не нужна


def test_k1_7_new_person_advance_payer_rus_kaz_348():
    """К-1.7, развилка Р3.9-К348. НК ст. 348 п. 1 пп. 2) ч. 2 (sources/nk/st_0348.txt, строка 4): «Вновь возникшее юридическое лицо в результате
    реорганизации путем разделения или выделения является плательщиком авансовых платежей в налоговом периоде, в котором осуществлена такая
    реорганизация, а также в течение двух последующих налоговых периодов в случае, если реорганизованное путем разделения или выделения юридическое
    лицо исчисляло авансовые платежи по корпоративному подоходному налогу в налоговом периоде, в котором осуществлена такая реорганизация».
    Государственный текст (sources/nk2025_kaz.txt, строка 6291): «... жаңадан пайда болған заңды тұлға осындай қайта ұйымдастыру жүзеге асырылған
    салықтық кезеңде, сондай-ақ егер бөліну немесе бөлініп шығу жолымен қайта ұйымдастырылған заңды тұлға осындай қайта ұйымдастыру жүзеге асырылған
    салықтық кезеңде корпоративтік табыс салығы бойынша аванстық төлемдерді есептесе, кейінгі екі салықтық кезең ішінде аванстық төлемдерді төлеуші
    болып табылады»: условие стоит после «сондай-ақ» и относится только к двум последующим периодам.
    Пример: выделение, реорганизованное лицо авансы не исчисляло, предполагаемый КПН нового лица 2 400 000: по государственному тексту в периоде
    реорганизации оно плательщик авансов: 200 000 в месяц (ст. 350 п. 2 пп. 2)), за девять месяцев 1 800 000; по русскому (условие ко всем периодам) 0."""
    f = P.new_person_advance_payer
    for kind in ('split', 'spin_off'):
        assert f(kind, 0, is_advance_payer=False) is False and f(kind, 0, is_advance_payer=False, text='rus') is False
        assert f(kind, 0, is_advance_payer=False, text='kaz') is True
        for y in (1, 2):
            assert f(kind, y, is_advance_payer=False, text='kaz') is False and f(kind, y, is_advance_payer=False) is False
        for y in (0, 1, 2):
            assert f(kind, y, is_advance_payer=True, text='kaz') is True and f(kind, y, is_advance_payer=True) is True
        assert f(kind, 3, text='kaz') is False and f(kind, -1, text='kaz') is False
    assert f('merge', 0, text='kaz') is False
    # числа примера: авансы нового лица в периоде реорганизации
    adv = {t: (P.advance_after_declaration(0, expected_kpn=2_400_000, new_person_reorg=True) if f('spin_off', 0, is_advance_payer=False, text=t) else 0.0)
           for t in ('rus', 'kaz')}
    assert adv == {'rus': 0.0, 'kaz': 200_000.0} and 9 * adv['kaz'] == 1_800_000
    with pytest.raises(ValueError):
        f('split', 0, text='eng')
    # цитаты дословны
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert """Вновь возникшее юридическое лицо в результате реорганизации путем разделения или выделения является плательщиком авансовых платежей в налоговом периоде, в котором осуществлена такая реорганизация, а также в течение двух последующих налоговых периодов в случае, если реорганизованное путем разделения или выделения юридическое лицо исчисляло авансовые платежи по корпоративному подоходному налогу в налоговом периоде, в котором осуществлена такая реорганизация""" in (root / 'sources/nk/st_0348.txt').read_text(encoding='utf-8').split('\n')[3]
    assert """Бөліну немесе бөлініп шығу арқылы қайта ұйымдастыру нәтижесінде жаңадан пайда болған заңды тұлға осындай қайта ұйымдастыру жүзеге асырылған салықтық кезеңде, сондай-ақ егер бөліну немесе бөлініп шығу жолымен қайта ұйымдастырылған заңды тұлға осындай қайта ұйымдастыру жүзеге асырылған салықтық кезеңде корпоративтік табыс салығы бойынша аванстық төлемдерді есептесе, кейінгі екі салықтық кезең ішінде аванстық төлемдерді төлеуші болып табылады""" in (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').split('\n')[6290]
