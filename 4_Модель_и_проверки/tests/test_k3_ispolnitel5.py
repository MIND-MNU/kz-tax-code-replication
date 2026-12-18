"""К-3 (PLAN4.md): расхождения функций модулей вне первой волны с нормами, найденные при составлении таблицы обоснований М-1 (исполнитель 5).
У каждого теста дословная цитата нормы из sources/nk/st_NNNN.txt; тест проверяет и саму цитату по файлу."""
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _st(n: int) -> str:
    return (ROOT / 'sources' / 'nk' / f'st_{n:04d}.txt').read_text(encoding='utf-8')


def _kaz() -> str:
    return (ROOT / 'sources' / 'nk2025_kaz.txt').read_text(encoding='utf-8')


def test_k3_1_after_termination_onshore_gas():
    """К-3.1, НК ст. 756 п. 3. Первое и второе предложения относятся к сложным проектам «(за исключением газовых проектов на суше)», третье исключения не содержит."""
    from nk.subsoil.general import after_termination
    s = _st(756)
    q1 = ('В случае прекращения (в том числе в случае досрочного расторжения) контракта на разведку и добычу или добычу углеводородов по сложным проектам '
          '(за исключением газовых проектов на суше) применяются последствия, установленные соответствующим контрактом. При этом недропользователь по таким '
          'контрактам не уплачивает суммы налогов, платежей, не уплаченных в бюджет вследствие предоставленных по контракту освобождений, льгот или иных изъятий.')
    q3 = ('После прекращения (в том числе в случае досрочного расторжения) контракта на разведку и добычу или добычу углеводородов по сложным проектам '
          'исполнение налоговых обязательств осуществляется в соответствии с налоговым законодательством Республики Казахстан, действующим на дату '
          'возникновения налогового обязательства, начиная с налогового периода, следующего за датой прекращения действия такого контракта.')
    assert q1 in s and q3 in s
    k = _kaz()
    assert ('Күрделі жобалар бойынша (құрлықтағы газ жобаларын қоспағанда) көмірсутектерді барлау мен өндіруге немесе өндіруге арналған келісімшарт '
            'тоқтатылған жағдайда') in k
    assert ('Күрделі жобалар бойынша көмірсутектерді барлау мен өндіруге немесе өндіруге арналған келісімшарт тоқтатылғаннан кейін') in k
    # прочие сложные проекты: как раньше
    assert after_termination(2030, 2030) == {'clawback': False, 'current_law': False}
    assert after_termination(2030, 2031) == {'clawback': False, 'current_law': True}
    # газовый проект на суше: о доначислении п. 3 молчит, право после прекращения то же
    assert after_termination(2030, 2030, not_onshore_gas=False) == {'clawback': None, 'current_law': False}
    assert after_termination(2030, 2031, not_onshore_gas=False) == {'clawback': None, 'current_law': True}


def test_k3_2_zero_rate_60_months_perechen():
    """К-3.2, НК ст. 782 п. 1: перечень Правительства входит в условие ставки 0%; в ст. 781 п. 3 перечня нет."""
    from nk.subsoil.ndpi_min import zero_rate_60_months
    q782 = ('Налог на добычу полезных ископаемых по группе месторождений по одному контракту на недропользование, части месторождения, включенным в перечень, '
            'утвержденный Правительством Республики Казахстан, исчисляется по ставке 0 процентов в течение шестидесяти месяцев с даты начала промышленной добычи '
            'при одновременном соблюдении следующих условий:')
    q781 = ('3. Налог на добычу полезных ископаемых исчисляется по месторождению (группе месторождений по одному контракту на недропользование, части месторождения) '
            'по ставке 0 процентов в течение шестидесяти месяцев с момента начала промышленной добычи при одновременном соблюдении следующих условий:')
    assert q782 in _st(782) and q781 in _st(781)
    assert ('Қазақстан Республикасының Үкіметі бекіткен тізбеге енгізілген жер қойнауын пайдалануға арналған бір келісімшарт бойынша кен орындары тобы, кен орнының '
            'бір бөлігі бойынша пайдалы қазбаларды өндіру салығы өнеркәсіптік өндіру басталған күннен бастап алпыс ай ішінде 0 пайыз мөлшерлеме бойынша') in _kaz()
    s, m = date(2024, 1, 1), date(2026, 6, 1)
    # ст. 781 п. 3 (умолчание): перечень не нужен, значения прежние
    assert zero_rate_60_months(s, m, True, 12, True) is True
    assert zero_rate_60_months(s, m, True, 12, True, in_government_list=True) is True
    # ст. 782 п. 1: без перечня ставки 0% нет
    assert zero_rate_60_months(s, m, True, 12, True, article=782) is False
    assert zero_rate_60_months(s, m, True, 12, True, in_government_list=True, article=782) is True
    # прочие условия ст. 782 п. 1 пп. 1)-3) действуют и с перечнем
    assert zero_rate_60_months(s, m, True, 15.1, True, in_government_list=True, article=782) is False
    assert zero_rate_60_months(s, m, False, 12, True, in_government_list=True, article=782) is False
    assert zero_rate_60_months(s, m, True, 12, False, in_government_list=True, article=782) is False
    assert zero_rate_60_months(s, date(2029, 1, 1), True, 12, True, in_government_list=True, article=782) is False
    with pytest.raises(ValueError):
        zero_rate_60_months(s, m, True, 12, True, article=783)


def test_k3_3_rent_export_tax_bez_koefficienta():
    """К-3.3, НК ст. 748 п. 1 ч. 2: без коэффициента баррелизации стоимость не определить; налог 0 без ошибки был заглушкой."""
    from nk.subsoil.rent_export import rent_export_tax
    q = ('Для определения мировой цены сырой нефти в целях исчисления рентного налога на экспорт перевод единиц измерения из барреля в метрическую тонну '
         'осуществляется на основе средневзвешенного коэффициента баррелизации по следующей формуле:')
    assert q in _st(748)
    with pytest.raises(ValueError):
        rent_export_tax(1000, 75, 500)
    with pytest.raises(ValueError):
        rent_export_tax(1000, 75, 500, batches=[])
    with pytest.raises(ValueError):
        rent_export_tax(1000, 75, 500, k_barrel=0)
    r = rent_export_tax(1000, 75, 500, k_barrel=7.3)        # 1000 т x 7,3 x 75 долл. x 500 тг = 273 750 000; ставка 16% (до 80 долл.)
    assert r['value'] == pytest.approx(273_750_000) and r['rate'] == 0.16 and r['tax'] == pytest.approx(43_800_000)
    assert rent_export_tax(400, 60, 500, batches=[(100, 7.3), (300, 7.5)])['k'] == 7.45
    assert rent_export_tax(0, 75, 500)['tax'] == 0          # нет объёма: налога нет и без коэффициента


def test_k3_10_regime_year_bez_goda_prekrascheniya():
    """К-3.10, НК ст. 737 п. 4 ч. 3: при финансировании не менее 90% гарантия аннулируется с 1 января года прекращения; без года прекращения норму не применить."""
    from nk.prefs.invest import regime_year
    q = ('В случае, если на момент прекращения действия соглашения об инвестиционных обязательствах профинансировано не менее девяноста процентов суммы, '
         'предусмотренной Предпринимательским кодексом Республики Казахстан для таких соглашений, гарантия стабильности налогового законодательства '
         'Республики Казахстан, предусмотренная пунктом 2 настоящей статьи, аннулируется с 1 января года, в котором прекращено действие соглашения об '
         'инвестиционных обязательствах.')
    assert q in _st(737)
    assert ('кепілдік инвестициялық міндеттемелер туралы келісімнің қолданысы тоқтатылған жылдың 1 қаңтарынан бастап күшін жояды') in _kaz()
    # раньше: regime_year('property', 2026, 2030, True, None, 0.95) == 2026 для любого года, гарантия не аннулировалась
    with pytest.raises(ValueError):
        regime_year('property', 2026, 2030, early_terminated=True, financed_share=0.95)
    # с годом прекращения: до него режим заключения, с него текущий
    assert regime_year('property', 2026, 2028, True, 2029, 0.95) == 2026
    assert regime_year('property', 2026, 2029, True, 2029, 0.95) == 2029
    assert regime_year('property', 2026, 2030, True, 2029, 0.95) == 2030
    # меньше 90%: аннулируется с даты заключения, год прекращения не нужен (п. 4 ч. 1)
    assert regime_year('property', 2026, 2028, early_terminated=True) == 2028
    assert regime_year('property', 2026, 2028, early_terminated=True, financed_share=0.89) == 2028
    # налоги п. 3 и годы за пределами десяти лет: текущий режим без обращения к п. 4
    assert regime_year('vat', 2026, 2030, early_terminated=True, financed_share=0.95) == 2030
    assert regime_year('property', 2026, 2036, early_terminated=True, financed_share=0.95) == 2036


def test_k3_12_ip_reduction_obekty_stroitelstva():
    """К-3.12, НК ст. 735 п. 4 ч. 2: исключение объектов строительства распространено и на п. 5 (ИП в СЭЗ на границе ЕАЭС)."""
    from nk.prefs.sez import ip_reduction
    q = ('При этом положение части первой настоящего пункта и пункта 5 настоящей статьи не применяется по доходам от реализации следующих объектов строительства, '
         'за исключением случаев, когда такая реализация входит в перечень приоритетных видов деятельности на территории специальной экономической зоны, '
         'пределы которой полностью или частично совпадают с участками таможенной границы ЕАЭС:')
    assert q in _st(735)
    assert ('Бұл ретте осы баптың осы тармағы бірінші бөлігінің және 5-тармағының ережесі, мұндай өткізу шектері ЕАЭО кедендік шекарасының учаскелерімен толық '
            'немесе ішінара тұспа-тұс келетін арнайы экономикалық аймақтың аумағында қызметтің басым түрлерінің тізбесіне кіретін жағдайларды қоспағанда, '
            'мынадай құрылыс объектілерін:') in _kaz()
    # прежние значения (умолчания)
    assert ip_reduction(100, 50, True) == {'reduction': 100, 'to_pay': 50}
    assert ip_reduction(100, 50, False) == {'reduction': 0.0, 'to_pay': 150}
    # ИПН 1 000 000 по приоритетным видам, из них 400 000 с реализации школы; реализация в перечень входит: уменьшение на весь 1 000 000
    assert ip_reduction(1_000_000, 0, True, ipn_construction_social_infra=400_000) == {'reduction': 1_000_000, 'to_pay': 0}
    # реализация в перечень не входит: п. 5 по этой части не применяется, к уплате 400 000
    assert ip_reduction(1_000_000, 0, True, ipn_construction_social_infra=400_000, construction_sale_in_priority_list=False) == {'reduction': 600_000, 'to_pay': 400_000}
    # вне зоны на границе ЕАЭС уменьшения нет при любом значении
    assert ip_reduction(1_000_000, 0, False, ipn_construction_social_infra=400_000, construction_sale_in_priority_list=False)['to_pay'] == 1_000_000
    with pytest.raises(ValueError):
        ip_reduction(100, 0, True, ipn_construction_social_infra=101)


def test_k3_15_export_correction_base_usloviya():
    """К-3.15, НК ст. 547 п. 2: базу корректирует производитель и только если акциз ранее уплачен в связи с перемещением с адреса производства."""
    from nk.excise.tax import export_correction_base
    q = ('корректируется производителем подакцизного товара на объем подакцизного товара, реализованного на экспорт, в случае, если по такому подакцизному '
         'товару ранее уплачен акциз в связи с его перемещением, осуществленным производителем с указанного в лицензии адреса производства.')
    assert q in _st(547)
    assert ('егер осындай акцизделетін тауар бойынша лицензияда көрсетілген өндірістің мекенжайынан өндіруші жүзеге асырған оның орын ауыстырылуына байланысты '
            'бұрын акциз төленсе, акцизделетін тауарды өндіруші экспортқа өткізілген акцизделетін тауар көлеміне түзетеді') in _kaz()
    assert export_correction_base(100, 120) == -20                                   # прежнее значение: оба условия выполнены
    assert export_correction_base(100, 120, abv_over_15=True) == 100                 # крепче 15%: корректировки нет
    assert export_correction_base(100, 120, excise_paid_on_movement=False) == 100    # акциз при перемещении не уплачивался
    assert export_correction_base(100, 120, is_producer=False) == 100                # экспортирует не производитель


def test_k3_16_is_payer_akciz_ranee_uplachen():
    """К-3.16, НК ст. 535 п. 1 пп. 4), 5): плательщик только по товарам, по которым акциз ранее не был уплачен."""
    from nk.excise.tax import is_payer
    s = _st(535)
    q4 = ('подакцизных товаров, указанных в подпунктах 5) – 7) части первой статьи 536 настоящего Кодекса, и по которым акциз на территории Республики Казахстан '
          'ранее не был уплачен в соответствии с законодательством Республики Казахстан;')
    q5 = ('5) осуществляют реализацию имущественной массы подакцизных товаров, указанных в статье 536 настоящего Кодекса, и по которым акциз на территории '
          'Республики Казахстан ранее не был уплачен в соответствии с законодательством Республики Казахстан;')
    assert q4 in s and q5 in s
    assert 'олар бойынша акциз Қазақстан Республикасының аумағында Қазақстан Республикасының заңнамасына сәйкес бұрын төленбеген, акцизделетін тауарлардың мүліктік массасын' in _kaz()
    for act in ('confiscated', 'estate'):
        for ind in (False, True):
            assert is_payer(act, individual=ind) is True                               # прежнее значение: акциз ранее не уплачен
            assert is_payer(act, individual=ind, excise_paid_before=True) is False     # акциз уже уплачен: не плательщик
    # на прочие виды деятельности признак не влияет
    for act in ('produce', 'import', 'fuel_wholesale', 'fuel_retail', 'assembly'):
        assert is_payer(act, excise_paid_before=True) is True
    assert is_payer('confiscated', state_body_selling_confiscated=True) is False


def test_k3_17_payment_deadline_tolling_export():
    """К-3.17, НК ст. 549 п. 2: срок «в день передачи» не действует для давальческой продукции, реализуемой в дальнейшем на экспорт."""
    from nk.excise.tax import payment_deadline
    s = _st(549)
    q2 = ('2. По подакцизным товарам, произведенным из давальческих сырья и материалов, акциз уплачивается в день передачи продукции заказчику или лицу, '
          'указанному заказчиком, за исключением передачи продукции, реализуемой в дальнейшем на экспорт.')
    q1 = ('1. Если иное не предусмотрено настоящим Кодексом, акциз на подакцизные товары подлежит перечислению в бюджет не позднее 20 числа месяца, '
          'следующего за отчетным налоговым периодом.')
    assert q2 in s and q1 in s
    assert 'акциз одан әрі экспортқа өткізілетін өнімді беруді қоспағанда, өнім тапсырыс берушіге немесе тапсырыс беруші көрсеткен тұлғаға берілген күні төленеді' in _kaz()
    assert payment_deadline('tolling', date(2026, 3, 10)) == date(2026, 3, 10)                              # прежнее значение
    assert payment_deadline('tolling', date(2026, 3, 10), tolling_for_export=True) == date(2026, 4, 20)     # общий срок п. 1
    assert payment_deadline('tolling', date(2026, 12, 10), tolling_for_export=True) == date(2027, 1, 20)
    assert payment_deadline('crude', date(2026, 3, 10), tolling_for_export=True) == date(2026, 3, 10)       # на другие виды признак не влияет
    assert payment_deadline('monthly', date(2026, 3, 10)) == date(2026, 4, 20)


def test_k3_18_is_excise_good_aviacionnoe_toplivo():
    """К-3.18, НК ст. 536 пп. 5): исключение «авиационного» относится только к бензину."""
    from nk.excise.tax import is_excise_good, FUEL_TYPES_536_5
    q = '5) бензин (за исключением авиационного), дизельное топливо, газохол, бензанол, нефрас, смесь легких углеводородов, экологическое топливо;'
    assert q in _st(536)
    assert '5) бензин (авиациялық бензинді қоспағанда), дизель отыны, газохол, бензанол, мұнай еріткіші, жеңіл көмірсутек қоспасы, экологиялық отын;' in _kaz()
    assert is_excise_good('fuel') is True and is_excise_good('fuel', aviation=True) is False       # прежние значения (бензин)
    assert is_excise_good('fuel', aviation=True, fuel_type='gasoline') is False
    for ft in FUEL_TYPES_536_5:
        assert is_excise_good('fuel', fuel_type=ft) is True
        if ft != 'gasoline':
            assert is_excise_good('fuel', aviation=True, fuel_type=ft) is True                     # исключения для авиационного дизеля и прочих нет
    with pytest.raises(ValueError):
        is_excise_good('fuel', fuel_type='kerosene')


def test_k3_7_water_tax_variant_b_bez_vidov():
    """К-3.7, НК ст. 786 п. 3 (развилка Р2-4-23): вариант Б без перечня добываемых видов раньше молча считался как вариант А."""
    from nk.subsoil.ndpi_min import water_tax
    q = ('3. В случае отсутствия раздельного учета добытой подземной воды в целях применения ставок налога на добычу полезных ископаемых на подземные воды, '
         'установленных пунктом 2 настоящей статьи, применяется наибольший размер ставки.')
    assert q in _st(786)
    vol = {'natural_monopoly': 1_000_000.0}
    a = water_tax(vol, 4325, separate_accounting=False)
    b = water_tax(vol, 4325, separate_accounting=False, no_separate_reading='B', kinds_produced=['natural_monopoly', 'general'])
    assert a == pytest.approx(4_325_000_000) and b == pytest.approx(12_975_000)       # значения обеих веток прежние
    with pytest.raises(ValueError):
        water_tax(vol, 4325, separate_accounting=False, no_separate_reading='B')      # раньше 4 325 000 000, как вариант А
    with pytest.raises(ValueError):
        water_tax(vol, 4325, separate_accounting=False, no_separate_reading='B', kinds_produced=[])
    with pytest.raises(ValueError):
        water_tax(vol, 4325, separate_accounting=False, **{'no_separate_reading': 'C'})   # словарём: значение вне развилки не должно попасть в docs/v3/razvilki_obe_vetvi.csv
    # при раздельном учёте переключатель не действует и перечень не нужен
    assert water_tax(vol, 4325, no_separate_reading='B') == pytest.approx(1_000_000 * 0.001 * 4325)


def test_k3_14_pereklyuchatel_bez_vtorogo_vhoda():
    """К-3.14: три функции, где выбранный вариант без своего входа молча считался как вариант по умолчанию.
    НК ст. 740 п. 2 (Р2-4-19), ст. 537 п. 6 строки 22-23 (Р2-5-2), ст. 526 п. 2 ч. 2 (лизинг)."""
    from nk.prefs import hub
    from nk.excise.tax import import_alcohol_cigar_adv
    from nk.eaeu.vat import credit_eaeu_import
    assert 'Импорт алкогольной продукции стоимостью свыше 500,0 тыс. теңге от таможенной стоимости (кроме личного потребления)' in _st(537)
    q526 = ('Суммой налога на добавленную стоимость, относимого в зачет при импорте товаров по договору (контракту) лизинга, является сумма налога на добавленную '
            'стоимость, уплаченного в бюджет, но не превышающая сумму налога на добавленную стоимость, приходящегося на размер облагаемого импорта за налоговый '
            'период, определяемого в соответствии с пунктом 6 статьи 518 настоящего Кодекса.')
    assert q526 in _st(526)
    ok = {k: True for k in ('expenses_match', 'own_staff', 'no_related')}
    # hub_kpn: пример докстринга: валовой 1 000 000, облагаемый 600 000, K = 0,5: Б 60 000, А 100 000
    b = hub.hub_kpn(600_000, 0.5, {}, ok, 0, 2026)
    a = hub.hub_kpn(600_000, 0.5, {}, ok, 0, 2026, ip_base='A', ip_gross=1_000_000)
    assert b['reduction'] == pytest.approx(60_000) and a['reduction'] == pytest.approx(100_000)
    with pytest.raises(ValueError):
        hub.hub_kpn(600_000, 0.5, {}, ok, 0, 2026, ip_base='A')          # раньше 60 000, как вариант Б
    # import_alcohol_cigar_adv: вино 1 000 л, партия 600 000: А 60 000, Б 0
    assert import_alcohol_cigar_adv('alcohol', 600_000) == pytest.approx(60_000)
    assert import_alcohol_cigar_adv('alcohol', 600_000, reading='B', quantity=1000) == 0
    assert import_alcohol_cigar_adv('alcohol', 600_000, reading='C', value=1_200_000) == pytest.approx(120_000)
    with pytest.raises(ValueError):
        import_alcohol_cigar_adv('alcohol', 600_000, reading='B')         # раньше 60 000, как вариант А
    with pytest.raises(ValueError):
        import_alcohol_cigar_adv('alcohol', 600_000, reading='C')         # раньше всегда 0
    with pytest.raises(ValueError):
        import_alcohol_cigar_adv('alcohol', 600_000, **{'reading': 'D'})   # словарём: значение вне развилки не должно попасть в docs/v3/razvilki_obe_vetvi.csv
    assert import_alcohol_cigar_adv('alcohol', 600_000, personal_use=True, reading='B') == 0     # личное потребление: 0 при любом варианте
    # credit_eaeu_import: лизинг без предела периода
    assert credit_eaeu_import(100, 80) == 80
    assert credit_eaeu_import(100, 80, lease=True, vat_on_period_lease_base=30) == 30
    with pytest.raises(ValueError):
        credit_eaeu_import(100, 80, lease=True)                           # раньше 80, общий предел ч. 1


def test_k3_19_eaeu_bez_vhoda_oshibka():
    """К-3.19, НК ст. 515 п. 2 пп. 1)-3) и ст. 527 п. 6: без нужного входа функции возвращали значение-заглушку (None, конец периода)."""
    from nk.eaeu.vat import service_place
    from nk.eaeu.vat_docs import importer_resale_invoice_deadline
    q = ('В иных случаях счет-фактура при реализации импортером товаров, ввезенных с территории государств – членов ЕАЭС на территорию Республики Казахстан, '
         'выписывается в сроки, установленные параграфом 1 главы 20 настоящего Кодекса.')
    assert q in _st(527)
    assert '1) работы, услуги связаны непосредственно с недвижимым имуществом, находящимся на территории этого государства.' in _st(515)
    assert service_place('immovable', 'KZ', 'RU', 'AM') == 'AM'
    for kind in ('immovable', 'movable', 'culture_sport_edu'):
        with pytest.raises(ValueError):
            service_place(kind, 'KZ', 'RU')                               # раньше None
    assert service_place('b2b_list', 'KZ', 'RU') == 'RU' and service_place('other', 'KZ', 'RU') == 'KZ'
    assert service_place('immovable', 'KZ', 'RU', section21_applies=True) == 'section_21'
    assert importer_resale_invoice_deadline(date(2026, 3, 31), True) == date(2026, 4, 20)
    assert importer_resale_invoice_deadline(date(2026, 3, 31), False, date(2026, 5, 5)) == date(2026, 5, 5)
    with pytest.raises(ValueError):
        importer_resale_invoice_deadline(date(2026, 3, 31), False)       # раньше 31.03.2026, такого срока в п. 6 нет


def test_k3_20_sroki_zemlya_transport():
    """К-3.20, НК ст. 587 п. 1 пп. 3) (земельный налог) и ст. 569 п. 2 (налог на транспортные средства)."""
    from nk.land import tax as L
    from nk.transport import tax as T
    q587 = ('3) физическими лицами (в том числе лицами, занимающимися частной практикой) – по налоговым обязательствам, определенным по земельным участкам, '
            'используемым (подлежащим использованию) в предпринимательской деятельности и (или) в деятельности, связанной с такой частной практикой.')
    q569 = ('2. Налогоплательщики, применяющие специальный налоговый режим для крестьянских или фермерских хозяйств, налоговую отчетность по налогу на '
            'транспортные средства представляют в виде соответствующего приложения к декларации для налогоплательщиков, применяющих специальный налоговый '
            'режим для крестьянских или фермерских хозяйств.')
    assert q587 in _st(587) and q569 in _st(569)
    # земля: юрлицо, ИП и физлицо с участком в предпринимательстве: прежние сроки
    # было 10.04.2027, по норме 12.04.2027: 10.04.2027 суббота, перенос на рабочий день (НК ст. 64 п. 2 ч. 2)
    assert L.due(2026, True) == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 12)}
    assert L.due(2026, False, business_or_practice_parcel=True) == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 12)}
    # физлицо по участку вне предпринимательства: декларации нет (раньше 31.03.2027)
    assert L.due(2026, False) == {'declaration': None, 'payment': None}
    # транспорт: юрлицо прежнее; физлицо без спецрежима прежнее
    assert T.due_dates(2026, True)['form'] == 'декларация' and T.due_dates(2026, True, kfh_special_regime=True)['form'] == 'приложение к декларации КФХ'
    d = T.due_dates(2026, False)
    assert d['declaration'] is None and d['payment'] == date(2027, 4, 1) and d['form'].startswith('исчисляет орган')
    # глава КФХ на спецрежиме, не юрлицо: приложение к декларации КФХ (раньше «исчисляет орган»)
    # было declaration None, по норме 31.03.2027: приложение представляется с декларацией КФХ не позднее 31 марта (НК ст. 569 п. 2, ст. 733 п. 2)
    assert T.due_dates(2026, False, kfh_special_regime=True) == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 1), 'form': 'приложение к декларации КФХ'}


def test_k3_8_ddu_srok_ot_daty_priobreteniya():
    """К-3.8, НК ст. 843 п. 3 (ст. 391 п. 3 в переходной редакции): по праву, приобретённому уступкой или полученному безвозмездно, срок идёт от даты приобретения
    (получения); в функции эта дата передаётся в contract_date, признаки acquired_by_assignment и gratuitous результата не меняют."""
    from nk.transition import ddu_gain_taxable, ddu_assignment_exempt
    s = _st(843)
    assert ('даты приобретения такого права до 1 января 2026 года путем уступки права требования по договору о долевом участии в жилищном строительстве до даты '
            'уступки такого права требования составляет менее двух лет, и (или)') in s
    assert 'даты получения такого права безвозмездно после 1 января 2026 года до даты уступки такого права требования составляет менее трех лет.' in s
    # право приобретено уступкой 01.06.2025, уступлено 01.03.2027: меньше двух лет, доход есть; уступлено 01.06.2027: ровно два года, дохода нет
    for flags in ({}, {'acquired_by_assignment': True}, {'acquired_by_assignment': True, 'gratuitous': True}):
        assert ddu_gain_taxable(date(2025, 6, 1), date(2027, 3, 1), **flags) is True
        assert ddu_gain_taxable(date(2025, 6, 1), date(2027, 6, 1), **flags) is False
    # право получено безвозмездно 01.03.2026 (после 1 января 2026 года): три года
    assert ddu_gain_taxable(date(2026, 3, 1), date(2029, 2, 28), gratuitous=True) is True
    assert ddu_gain_taxable(date(2026, 3, 1), date(2029, 3, 1), gratuitous=True) is False
    assert ddu_assignment_exempt(date(2025, 6, 1), date(2027, 6, 1), acquired_by_assignment=True) is True


def test_k3_11_solid_payable_arenda_obe_vetki():
    """К-3.11, развилка Р3.9-К745: в ст. 745 п. 1 пп. 2), 3) нет оговорки ст. 736 п. 2 ч. 2 о передаче объектов в аренду. Обе ветки."""
    from nk.prefs.invest import solid_payable
    s745, s736 = _st(745), _st(736)
    q2 = '2) применение коэффициента 0 при исчислении земельного налога по земельным участкам, используемым для реализации соглашения о переработке твердых полезных ископаемых;'
    q3 = ('3) применение ставки 0 процентов к налоговой базе при исчислении налога на имущество по объектам, используемым для реализации соглашения о переработке '
          'твердых полезных ископаемых;')
    q736 = ('Положения подпунктов 2) и 3) части первой настоящего пункта не применяются в случаях передачи объектов налогообложения в пользование, доверительное '
            'управление или аренду.')
    assert q2 in s745 and q3 in s745 and q736 in s736
    assert 'аренд' not in s745 and 'доверительное управление' not in s745
    k = _kaz()
    assert 'пайдалы қатты қазбаларды қайта өңдеу туралы келісімді іске асыру үшін пайдаланылатын жер учаскелері бойынша жер салығын есептеу кезінде 0 коэффициентін қолдану;' in k
    assert 'Осы тармақтың бірінші бөлігі 2) және 3) тармақшаларының ережелері салық салу объектілерін пайдалануға, сенімгерлік басқаруға немесе жалға беру жағдайларында қолданылмайды.' in k
    # без аренды обе ветки совпадают и равны прежним значениям
    for r in ('A', 'B'):
        assert solid_payable(1_200_000, 0, 2026, 2026, 4, lease_reading=r)['land_tax'] == pytest.approx(300_000)
        assert solid_payable(1_200_000, 800_000, 2028, 2026, 4, 2027, 9, lease_reading=r) == {'land_tax': 0.0, 'property_tax': 0.0}
    # участок и здание сданы в аренду: А льготы нет (прежнее поведение, умолчание), Б льгота сохраняется
    a = solid_payable(1_200_000, 800_000, 2028, 2026, 4, 2027, 9, leased_out=True)
    assert a == solid_payable(1_200_000, 800_000, 2028, 2026, 4, 2027, 9, leased_out=True, lease_reading='A') == {'land_tax': 1_200_000, 'property_tax': 800_000}
    b = solid_payable(1_200_000, 800_000, 2028, 2026, 4, 2027, 9, leased_out=True, lease_reading='B')
    assert b == {'land_tax': 0.0, 'property_tax': 0.0}
    assert solid_payable(1_200_000, 0, 2027, 2026, 4, leased_out=True)['land_tax'] == 1_200_000
    assert solid_payable(1_200_000, 0, 2027, 2026, 4, leased_out=True, lease_reading='B')['land_tax'] == 0
    with pytest.raises(ValueError):
        solid_payable(1, 1, 2027, 2026, 4, lease_reading='C')


def test_k3_5_ant_eligible_fizlico_obe_vetki():
    """К-3.5, развилка Р3.9-К812: ст. 812 п. 1 называет юридических лиц, ст. 754 п. 4 приравнивает к ним физических лиц с правом недропользования. Обе ветки."""
    from nk.subsoil.ant import eligible, ant
    q812 = ('альтернативный налог на недропользование вправе применить взамен платежа по возмещению исторических затрат, налога на добычу полезных ископаемых, '
            'налога на сверхприбыль юридические лица – недропользователи, заключившие')
    q754 = ('4. Физические лица, имеющие право недропользования, исполняют налоговые обязательства по деятельности, осуществляемой в рамках такого права, по '
            'специальным платежам и налогам недропользователей и ведению раздельного налогового учета в порядке, определенном для недропользователей – юридических лиц.')
    assert q812 in _st(812) and q754 in _st(754)
    k = _kaz()
    assert 'келісімшартты жасасқан жер қойнауын пайдаланушы-заңды тұлғалар тарихи шығындарды өтеу төлемінің' in k
    assert ('4. Жер қойнауын пайдалануға құқығы бар жеке тұлғалар жер қойнауын пайдаланушы заңды тұлғалар үшін айқындалған тәртіппен осындай құқықтың шеңберінде '
            'жүзеге асырылатын қызмет бойынша') in k
    # юридическое лицо: обе ветки совпадают, значения прежние
    for r in ('A', 'B'):
        assert eligible(caspian_fully=True, individual_reading=r) is True
        assert eligible(individual_reading=r) is False
        assert eligible(depleting_field=True, individual_reading=r) is True
    # физическое лицо с контрактом на участке полностью в казахстанском секторе Каспия: А не вправе (умолчание), Б вправе
    assert eligible(caspian_fully=True, is_legal_entity=False) is False
    assert eligible(caspian_fully=True, is_legal_entity=False, individual_reading='A') is False
    assert eligible(caspian_fully=True, is_legal_entity=False, individual_reading='B') is True
    assert eligible(complex_project=True, is_legal_entity=False) is False
    assert eligible(complex_project=True, is_legal_entity=False, individual_reading='B') is True
    # условия п. 1 в ветке Б проверяются так же: без подходящего контракта права нет
    assert eligible(is_legal_entity=False, individual_reading='B') is False
    assert ant(500_000_000, 65) == pytest.approx(60_000_000)       # число примера записи: 12% при 65 долл.
    with pytest.raises(ValueError):
        eligible(caspian_fully=True, individual_reading='C')


def test_v4_65_is_payer_confiscated_tolko_536_5_7():
    """В4-65 (остаток К-3.16), НК ст. 535 п. 1 пп. 4): плательщик при реализации конфискованных и т. п. товаров только по товарам пп. 5)-7) части первой ст. 536;
    пп. 5) (имущественная масса) ограничения видом товара не имеет."""
    from nk.excise.tax import is_payer
    s = _st(535)
    q4 = ('4) осуществляют реализацию конфискованных, бесхозяйных, перешедших по праву наследования к государству и безвозмездно переданных в собственность '
          'государства на территории Республики Казахстан подакцизных товаров, указанных в подпунктах 5) – 7) части первой статьи 536 настоящего Кодекса, '
          'и по которым акциз на территории Республики Казахстан ранее не был уплачен в соответствии с законодательством Республики Казахстан;')
    q5 = '5) осуществляют реализацию имущественной массы подакцизных товаров, указанных в статье 536 настоящего Кодекса,'
    assert q4 in s and q5 in s
    assert '4) осы Кодекстің 536-бабы бірінші бөлігінің 5) – 7) тармақшаларында көрсетілген және олар бойынша акциз' in _kaz()
    s536 = _st(536)
    assert '5) бензин (за исключением авиационного), дизельное топливо' in s536 and '7) сырая нефть, газовый конденсат;' in s536
    for ind in (False, True):
        assert is_payer('confiscated', individual=ind) is True                                   # умолчание: товар из пп. 5)-7), прежний результат
        assert is_payer('confiscated', individual=ind, good_in_536_5_7=False) is False           # конфискованный алкоголь, табак: не плательщик по пп. 4)
        assert is_payer('estate', individual=ind, good_in_536_5_7=False) is True                 # пп. 5): любые подакцизные товары ст. 536
    assert is_payer('confiscated', good_in_536_5_7=True, excise_paid_before=True) is False       # акциз уже уплачен
    assert is_payer('produce', good_in_536_5_7=False) is True                                    # на прочие виды деятельности признак не влияет


def test_k3_22_kpn_reduction_realizaciya_vne_perechnya():
    """К-3.22, НК ст. 735 п. 4 ч. 2: исключение для зоны на границе ЕАЭС действует только когда реализация объекта строительства входит в перечень приоритетных видов."""
    from nk.prefs.sez import kpn_reduction
    q = ('При этом положение части первой настоящего пункта и пункта 5 настоящей статьи не применяется по доходам от реализации следующих объектов строительства, '
         'за исключением случаев, когда такая реализация входит в перечень приоритетных видов деятельности на территории специальной экономической зоны, '
         'пределы которой полностью или частично совпадают с участками таможенной границы ЕАЭС:')
    assert q in _st(735)
    assert ('Бұл ретте осы баптың осы тармағы бірінші бөлігінің және 5-тармағының ережесі, мұндай өткізу шектері ЕАЭО кедендік шекарасының учаскелерімен толық '
            'немесе ішінара тұспа-тұс келетін арнайы экономикалық аймақтың аумағында қызметтің басым түрлерінің тізбесіне кіретін жағдайларды қоспағанда, '
            'мынадай құрылыс объектілерін:') in _kaz()
    # прежние значения (умолчание: реализация входит в перечень)
    assert kpn_reduction(1_000_000, 0, construction_social_infra=400_000, eaeu_sez=True) == {'assessed': 200_000, 'reduction': 200_000, 'to_pay': 0}
    assert kpn_reduction(1_000_000, 0, construction_social_infra=400_000) == {'assessed': 200_000, 'reduction': 120_000, 'to_pay': 80_000}
    # зона на границе ЕАЭС, реализация школы в перечень не входит: часть первая п. 4 по этим 400 000 не применяется
    assert kpn_reduction(1_000_000, 0, construction_social_infra=400_000, eaeu_sez=True, construction_sale_in_priority_list=False) == {
        'assessed': 200_000, 'reduction': 120_000, 'to_pay': 80_000}
    # вне зоны на границе ЕАЭС исключения из исключения нет при любом значении входа
    assert kpn_reduction(1_000_000, 0, construction_social_infra=400_000, construction_sale_in_priority_list=True)['to_pay'] == 80_000
    assert kpn_reduction(1_000_000, 0, construction_social_infra=400_000, construction_sale_in_priority_list=False)['to_pay'] == 80_000
    # без объектов строительства вход ничего не меняет
    assert kpn_reduction(1_000_000, 500_000, eaeu_sez=True, construction_sale_in_priority_list=False) == kpn_reduction(1_000_000, 500_000, eaeu_sez=True)


def test_k1_18_osms_samozanyatogo_predel_20_mzp():
    """К-1.18, закон об ОСМС ст. 28 п. 3 ч. 2, п. 5-2: взнос самозанятого 1% от дохода месяца, доход для исчисления не более 20 МЗП."""
    from nk.social.rules import self_employed_contrib, P
    rus = (ROOT / 'sources' / 'osms' / 'st_0028.txt').read_text(encoding='utf-8')
    kaz = (ROOT / 'sources' / 'osms_kaz.txt').read_text(encoding='utf-8')
    st14 = (ROOT / 'sources' / 'osms' / 'st_0014.txt').read_text(encoding='utf-8')
    assert 'Взносы лиц, указанных в подпункте 3-1) пункта 2 статьи 14 настоящего Закона, определяются в размере одного процента от объекта исчислений взносов.' in rus
    assert ('5-2. Ежемесячный доход, принимаемый для исчисления взносов, должен исчисляться по сумме всех видов начисленных доходов и не должен превышать '
            '20-кратный минимальный размер заработной платы, установленный на соответствующий финансовый год законом о республиканском бюджете.') in rus
    assert 'Требования настоящего пункта не распространяются на физических лиц, являющихся самостоятельными плательщиками.' in rus
    assert ('5-2. Жарналарды есептеу үшін қабылданатын ай сайынғы кіріс барлық есепке жазылған кіріс түрлерінің сомасы бойынша есептелуге тиіс және '
            'республикалық бюджет туралы заңда тиісті қаржы жылына белгіленген ең төмен жалақының 20 еселенген мөлшерінен аспауға тиіс.') in kaz
    assert 'Осы тармақтың талаптары дербес төлеушілер болып табылатын жеке тұлғаларға қолданылмайды.' in kaz
    # самозанятые это пп. 3-1), самостоятельные плательщики пп. 9): исключение п. 5-2 на самозанятых не распространяется
    assert '3-1) физические лица, применяющие специальный налоговый режим для самозанятых в соответствии с Налоговым кодексом Республики Казахстан;' in st14
    assert '9) лица, самостоятельно уплачивающие взносы, в том числе граждане Республики Казахстан, выехавшие за пределы Республики Казахстан (далее – самостоятельные плательщики)' in st14
    assert P.mzp == 85_000
    # доход выше порога 1 297 500: было считался молча, теперь ValueError по НК ст. 718 п. 2 пп. 3); предел 20 МЗП проверяется в режиме 'cap'
    assert self_employed_contrib(2_000_000, above_threshold='cap')['osms'] == pytest.approx(17_000)        # было 20 000
    assert self_employed_contrib(1_700_000, above_threshold='cap')['osms'] == pytest.approx(17_000)        # ровно 20 МЗП
    assert self_employed_contrib(1_700_001, above_threshold='cap')['osms'] == pytest.approx(17_000)
    assert self_employed_contrib(1_500_000, above_threshold='cap')['osms'] == pytest.approx(15_000)        # ниже предела без изменений
    assert self_employed_contrib(1_297_500)['osms'] == pytest.approx(12_975)
    e = self_employed_contrib(2_000_000, above_threshold='cap')                                         # остальные платежи прежние
    assert e['opv'] == e['opvr'] == pytest.approx(12_975) and e['so'] == pytest.approx(5_950)
