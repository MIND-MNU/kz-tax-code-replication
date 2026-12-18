"""Правки ядра, пачка p06: nk/core/calendar.py, nk/core/sunset.py, nk/eaeu/vat.py, nk/eaeu/vat_docs.py."""
import datetime as dt

import pytest

from nk.core.calendar import non_working_days, is_workday


# --- nk/core/calendar.py::non_working_days ---

def test_old_constitution_day_until_july_2026():
    # закон о праздниках ст. 3 абзац девятый (День Конституции 30 августа) исключён законом № 306-VIII с 01.07.2026 (ст. 2 п. 1)
    assert dt.date(2025, 8, 30) in non_working_days(2025, 'two')
    assert dt.date(2026, 8, 30) not in non_working_days(2026, 'two')
    # 30.08.2025 суббота: по ст. 5 ч. 3 выходным становится следующий рабочий день 01.09.2025 (понедельник)
    assert dt.date(2025, 9, 1) in non_working_days(2025, 'two')
    assert not is_workday(dt.date(2025, 9, 1))
    assert is_workday(dt.date(2026, 8, 31))


def test_calendar_kept_2026():
    # совпадение: 15.03.2026 не праздник (до 01.07.2026), 15.03.2027 праздник
    assert dt.date(2026, 3, 15) not in non_working_days(2026)
    assert dt.date(2027, 3, 15) in non_working_days(2027)
    assert dt.date(2026, 3, 24) in non_working_days(2026, 'two') and dt.date(2026, 3, 25) in non_working_days(2026, 'two')


# --- nk/core/sunset.py::sunset_active ---
from nk.core.sunset import sunset_active


def test_sunset_fork_337_2_13():
    # НК ст. 848 п. 2: пп. 13) ч. 1 п. 2 ст. 337 в пп. 1) (до 01.01.2027) и в пп. 3) (до 01.01.2029); развилка Р-18
    assert sunset_active('337/2/13', 2028, reading='B') is True
    assert sunset_active('337/2/13', 2028) is False and sunset_active('337/2/13', 2028, 'A') is False
    assert sunset_active('337/2/13', 2029, reading='B') is False
    assert sunset_active('337/2/13', 2026) is True


def test_sunset_fork_681_13():
    # Р2-3-7: А бессрочно, Б до 01.01.2029 вместе со ст. 17 (ст. 848 п. 2 пп. 3))
    assert sunset_active('681/13', 2029) is True
    assert sunset_active('681/13', 2029, reading='B') is False
    assert sunset_active('681/13', 2028, reading='B') is True


def test_sunset_bad_key_and_reading():
    # ст. 848 последняя статья Кодекса: статьи 900 нет
    with pytest.raises(ValueError):
        sunset_active('900/1', 2026)
    with pytest.raises(ValueError):
        sunset_active('474/ 40', 2026)
    with pytest.raises(ValueError):
        sunset_active('17', 2026, reading='C')
    assert sunset_active('17', 2026) is True
    assert sunset_active('глава 82', 2028) is True and sunset_active('глава 82', 2029) is False


def test_sunset_code_in_force_848_1():
    # НК ст. 848 п. 1: Кодекс с 01.01.2026
    assert sunset_active('17', 2025) is False and sunset_active('17', 2026) is True
    # пп. 2): ст. 92 с 01.01.2027
    assert sunset_active('92', 2026) is False and sunset_active('92', 2027) is True
    # пп. 1): ст. 189 с 01.07.2026
    assert sunset_active('189', 2026, on=dt.date(2026, 6, 30)) is False
    assert sunset_active('189', 2026, on=dt.date(2026, 7, 1)) is True
    assert sunset_active('189', 2026) is True       # без даты: 31 декабря, норма в году действует (прежний результат)
    # совпало: сроки п. 2
    assert sunset_active('238/1/19', 2028) and not sunset_active('238/1/19', 2029)
    assert sunset_active('337/2/ч3', 2030) and not sunset_active('337/2/ч3', 2031)


# --- nk/eaeu/vat_docs.py: сроки 20 числа (ст. 530 п. 2, 5, 10) с переносом по ст. 64 п. 2 ---
from nk.eaeu import vat_docs as VD


def test_day20_next_month_transfer_64():
    # НК ст. 64 п. 2 ч. 2: 20.06.2026 суббота -> понедельник 22.06.2026; 20.12.2026 воскресенье -> 21.12.2026
    assert VD._day20_next_month(dt.date(2026, 4, 1)) == dt.date(2026, 5, 20)
    assert VD._day20_next_month(dt.date(2026, 5, 1)) == dt.date(2026, 6, 22)
    assert VD._day20_next_month(dt.date(2027, 11, 1)) == dt.date(2027, 12, 20)
    assert VD._day20_next_month(dt.date(2026, 11, 1)) == dt.date(2026, 12, 21)
    assert VD._day20_next_month(dt.date(2026, 8, 1)) == dt.date(2026, 9, 21)     # 20.09.2026 воскресенье
    # вариант А развилки Р2-4-21: без переноса
    assert VD._day20_next_month(dt.date(2026, 5, 1), reading_64='A') == dt.date(2026, 6, 20)
    with pytest.raises(ValueError):
        VD._day20_next_month(dt.date(2026, 5, 1), reading_64='C')
    assert VD.import_notice_deadline(2026, 5) == dt.date(2026, 6, 22)
    assert VD.price_increase_notice_deadline(dt.date(2026, 11, 5)) == dt.date(2026, 12, 21)


def test_import_vat_payment_deadline():
    # НК ст. 530 п. 5 ч. 1 и ст. 64 п. 2
    assert VD.import_vat_payment_deadline(2026, 3) == dt.date(2026, 4, 20)
    assert VD.import_vat_payment_deadline(2026, 5) == dt.date(2026, 6, 22)
    assert VD.import_vat_payment_deadline(2026, 5, reading_64='A') == dt.date(2026, 6, 20)
    # ст. 530 п. 5 ч. 2, ст. 518 п. 8: цена увеличена в июне после месяца принятия (март): 20.07.2026
    assert VD.import_vat_payment_deadline(2026, 3, dt.date(2026, 6, 10)) == dt.date(2026, 7, 20)
    # цена увеличена 10.03 до принятия на учёт в апреле: случая п. 8 нет, срок по периоду апрель: 20.05.2026
    assert VD.import_vat_payment_deadline(2026, 4, dt.date(2026, 3, 10)) == dt.date(2026, 5, 20)
    assert VD.import_vat_payment_deadline(2026, 4, dt.date(2026, 4, 25)) == dt.date(2026, 5, 20)
    # ст. 509 п. 4: метод зачёта, без фактической уплаты
    assert VD.import_vat_payment_deadline(2026, 3, credit_method_509=True) is None


# --- nk/eaeu/vat.py::import_base ---
from nk.eaeu import vat as V


def test_import_base_min_price_compares_goods_value():
    # НК ст. 518 п. 2 ч. 3, 7: заявленная стоимость товара при расходах, указанных отдельно: 1 000 000 - 200 000 = 800 000
    assert V.import_base(1_000_000, 0, 200_000, 900_000, False)['extra_tax_on_min_price_gap'] == 0.0
    assert V.import_base(1_000_000, 0, 200_000, 900_000, True)['extra_tax_on_min_price_gap'] == 16_000.0     # (900 000 - 800 000) x 16%
    assert V.import_base(1_000_000, 0, 200_000, 1_100_000, False)['extra_tax_on_min_price_gap'] == 16_000.0  # (1 100 000 - 1 000 000) x 16%
    assert V.import_base(1_000_000, 0, 200_000, 1_100_000, True)['extra_tax_on_min_price_gap'] == 48_000.0   # (1 100 000 - 800 000) x 16%
    assert V.import_base(1_000_000, gap_reading='A')['extra_tax_on_min_price_gap'] == 0.0
    with pytest.raises(ValueError):
        V.import_base(1_000_000, gap_reading='C')


def test_import_base_deadlines():
    # НК ст. 518 п. 3: акциз в базе (лизинг: на дату принятия на учёт)
    r = V.import_base(1_000_000, 150_000, accepted_on=dt.date(2026, 3, 10), lease=True)
    assert r['base'] == 1_150_000 and r['excise_date'] == dt.date(2026, 3, 10)
    assert V.import_base(1_000_000, 150_000) == {'base': 1_150_000, 'extra_tax_on_min_price_gap': 0.0}
    # ст. 518 п. 2 ч. 7, ст. 530 п. 5, 6: принят на учёт в марте 2026: не позднее 20.04.2026
    r = V.import_base(1_000_000, minimum_price_value=1_100_000, accepted_on=dt.date(2026, 3, 15))
    assert r['extra_tax_on_min_price_gap'] == 16_000.0 and r['payment_deadline'] == dt.date(2026, 4, 20)
    # ст. 518 п. 8, ст. 530 п. 5 ч. 2: цену увеличили в мае 2026: 20.06.2026 суббота, по ст. 64 п. 2 22.06.2026
    r = V.import_base(1_100_000, accepted_on=dt.date(2026, 3, 15), price_increase_month=dt.date(2026, 5, 5))
    assert r['base'] == 1_100_000 and r['payment_deadline'] == dt.date(2026, 6, 22)
    r = V.import_base(1_100_000, accepted_on=dt.date(2026, 3, 15), price_increase_month=dt.date(2026, 5, 5), reading_64='A')
    assert r['payment_deadline'] == dt.date(2026, 6, 20)


# --- nk/eaeu/vat.py::is_payer_eaeu_import ---

def test_is_payer_eaeu_import():
    # НК ст. 512 пп. 1), ст. 447 п. 1 пп. 1): лицо на учёте по НДС плательщик независимо от цели ввоза
    assert V.is_payer_eaeu_import('individual', False, vat_registered=True) is True
    assert V.is_payer_eaeu_import('individual', False) is False
    # ст. 512 пп. 2) абзац пятый: нерезидент через ПУ, зарегистрированный в качестве налогоплательщика
    assert V.is_payer_eaeu_import('nonres_pe') is True
    assert V.is_payer_eaeu_import('nonres_pe', pe_registered=False) is False
    assert V.is_payer_eaeu_import('individual', True) is True
    with pytest.raises(ValueError):
        V.is_payer_eaeu_import('indvidual', True)


# --- nk/eaeu/vat.py::is_taxable_import ---

def test_is_taxable_import():
    # НК ст. 514 п. 4 пп. 1): перечень видов закрыт
    assert V.is_taxable_import('goods') is True
    with pytest.raises(ValueError):
        V.is_taxable_import('good')
    # п. 5 пп. 1): временный ввоз по аренде без изменения свойств не облагается; с изменением свойств облагается
    assert V.is_taxable_import('goods', temporary=True, temporary_purpose='lease') is False
    assert V.is_taxable_import('goods', temporary=True, temporary_purpose='lease', properties_changed=True) is True
    # п. 5 пп. 2): обратный ввоз ранее временно вывезенных товаров
    assert V.is_taxable_import('goods', reimport_after_temporary_export=True) is False
    assert V.is_taxable_import('goods', reimport_after_temporary_export=True, properties_changed=True) is True
    # ст. 525 п. 3: освобождённый товар использован в иных целях
    assert V.is_taxable_import('goods', exempt_525_p2=True) is False
    assert V.is_taxable_import('goods', exempt_525_p2=True, misused_525_p3=True) is True


# --- nk/eaeu/vat.py::tolling_work_rate ---

def test_tolling_work_rate_166_7_exception():
    # НК ст. 523 п. 3 пп. 8), ст. 166 п. 7 ч. 2 пп. 1), 2): выручка не требуется от участников СРП из ч. 2 (вариант А развилки Р2-2-39)
    assert V.tolling_work_rate('other_eaeu', True, True, 'A', False, False, currency_exempt_166_7=True) == 0.0
    assert V.tolling_work_rate('other_eaeu', True, True, 'A', False, False) == 0.16
    assert V.tolling_work_rate('other_eaeu', True, True, 'A', True, False) == 0.0
    assert V.tolling_work_rate('kz', True, True) == 0.16


# --- nk/eaeu/vat.py::is_exempt_in_eaeu ---

def test_is_exempt_in_eaeu():
    E = V.is_exempt_in_eaeu
    # НК ст. 525 п. 1 пп. 2): ремонт товара, ввезённого из ЕАЭС, услуга из перечня уполномоченного органа
    assert E('repair_imported', docs_ok=True) is True
    assert E('repair_imported', docs_ok=True, from_eaeu=False) is False
    assert E('repair_imported', docs_ok=True, in_repair_list=False) is False
    # п. 1: вид вне перечня
    assert E('intl_comm') is True
    with pytest.raises(ValueError):
        E('intl_communication')
    # п. 2 пп. 1): подпункты ст. 479 п. 1 только 1)-18)
    assert E('import_479', art479_item=2, in_art_479_list=False) is True
    with pytest.raises(ValueError):
        E('import_479', art479_item=19, in_art_479_list=True)
    # ст. 848 п. 2 пп. 3): ст. 479 п. 1 пп. 11) до 01.01.2029
    assert E('import_479', art479_item=11) is True and E('import_479', art479_item=11, year=2028) is True
    assert E('import_479', art479_item=11, year=2029) is False
    # ст. 479 п. 1 пп. 16): не более пяти лет с регистрации соглашения (соглашение на 10 лет)
    assert E('import_479', art479_item=16) is True
    assert E('import_479', art479_item=16, years_since_agreement_registration=5.0, agreement_term_years=10) is True
    assert E('import_479', art479_item=16, years_since_agreement_registration=5 + 1 / 365, agreement_term_years=10) is False
    # Р2-1-1 вариант Б: запасные части на срок соглашения
    assert E('import_479', art479_item=16, years_since_agreement_registration=7, agreement_term_years=10, item16_kind='spare_parts', reading_16='B') is True
    # ст. 479 п. 1 пп. 5), развилка Р4.5-1: вариант Б процедура освобождения не даёт
    assert E('import_479', art479_item=5) is True and E('import_479', art479_item=5, p5_procedure_frees_taxes=False) is False
    # п. 2 пп. 2): гарантийный импорт подтверждается договором, претензией и дефектным актом
    assert E('import_warranty', docs_ok=True) is True and E('import_warranty', docs_ok=False) is False
    # п. 1 пп. 3): получатель международной связи налогоплательщик другого государства ЕАЭС
    assert E('intl_comm', recipient_eaeu_taxpayer=False) is False
    # п. 4: лизингодатель другого государства ЕАЭС
    assert E('lease_remuneration') is True and E('lease_remuneration', lessor_eaeu=False) is False
    # п. 3: использование в иных целях
    assert E('import_479', art479_item=1) is True and E('import_479', art479_item=1, used_for_purpose=False) is False
    # совпало: глава 48 по месту реализации, СЭЗ
    assert E('chapter48_service') is True and E('chapter48_service', place_is_kz=False) is False
    assert E('import_sez_materials', free_warehouse_or_qyzyljar=True, sic_contract=True, assembly_agreement=True) is True


# --- nk/eaeu/vat.py::import_accept_date ---

def test_import_accept_date():
    D = dt.date
    # НК ст. 516 п. 2 ч. 8: иные случаи (нет дат бухучёта и ввоза), документы о доставке: дата передачи перевозчиком
    assert V.import_accept_date(None, None, D(2026, 3, 7), False, D(2026, 3, 10)) == D(2026, 3, 10)
    assert V.import_accept_date(None, None, D(2026, 3, 7), False, None) == D(2026, 3, 7)
    # ч. 2 пп. 1): наиболее ранняя из дат отражения в бухучёте (01.03 в пути, 05.03 оприходование); ч. 3: поздняя из бухучёта и ввоза 20.02
    assert V.import_accept_date(D(2026, 3, 5), D(2026, 2, 20)) == D(2026, 3, 5)
    assert V.import_accept_date(D(2026, 3, 5), D(2026, 2, 20), accounting_dates=(D(2026, 3, 1),)) == D(2026, 3, 1)
    # ч. 4-6: автомобиль: дата пересечения границы по талону 04.03, а не дата разгрузки 05.03
    assert V.import_accept_date(D(2026, 3, 1), D(2026, 3, 5)) == D(2026, 3, 5)
    assert V.import_accept_date(D(2026, 3, 1), D(2026, 3, 5), transport_mode='road', transport_event_date=D(2026, 3, 4)) == D(2026, 3, 4)


# --- nk/eaeu/vat.py::service_place ---

def test_service_place():
    # НК ст. 515 п. 2 пп. 4): покупатель налогоплательщик государства ЕАЭС
    assert V.service_place('b2b_list', 'RU', 'KZ') == 'KZ'
    # персонал работает не в месте деятельности покупателя: пп. 5), место поставщика
    assert V.service_place('b2b_list', 'RU', 'KZ', personnel_at_buyer_site=False) == 'RU'
    # покупатель не из ЕАЭС: пп. 4) не применяется, пп. 5) место поставщика (не 'CN')
    assert V.service_place('b2b_list', 'RU', 'CN') == 'RU'
    # вид вне перечня
    assert V.service_place('other', 'RU', 'KZ') == 'RU'
    with pytest.raises(ValueError):
        V.service_place('othr', 'RU', 'KZ')
    with pytest.raises(ValueError):
        V.service_place('other', 'Russia', 'KZ')
    # п. 4: вспомогательная услуга к основной с недвижимостью в Беларуси
    assert V.service_place('other', 'RU', 'KZ', main_service_place='BY') == 'BY'
    assert V.service_place('immovable', 'KZ', 'RU', 'AM') == 'AM'


# --- nk/eaeu/vat.py::sic_exemption_conditions ---

def test_sic_exemption_conditions():
    # НК ст. 525 п. 5: импорт товаров в составе готовой продукции, произведённой в СЭЗ или на свободном складе
    assert V.sic_exemption_conditions(True, True, True, True) is True
    assert V.sic_exemption_conditions(True, True, True, True, produced_in_sez_or_warehouse=False) is False
    assert V.sic_exemption_conditions(True, True, True, True, in_finished_product=False) is False
    assert V.sic_exemption_conditions(True, True, True, False) is False


# --- nk/eaeu/vat_docs.py::commission_turnover ---

def test_commission_turnover_456():
    # НК ст. 529 п. 6: оборот по вознаграждению
    assert VD.commission_turnover(500_000, True, None) == 500_000
    # ст. 456 п. 1 пп. 3): работы нерезидента для комитента 2 000 000 с местом реализации в РК: оборот комиссионера по приобретению
    assert VD.commission_turnover(500_000, True, None, nonresident_works_value=2_000_000) == 2_500_000
    # ст. 456 п. 2: комитент-нерезидент не плательщик НДС в РК: реализация товара оборот комиссионера
    assert VD.commission_turnover(500_000, True, 10_000_000) == 500_000
    assert VD.commission_turnover(500_000, True, 10_000_000, principal_nonresident_not_payer=True) == 10_000_000
    with pytest.raises(ValueError):
        VD.commission_turnover(500_000, True, None, principal_nonresident_not_payer=True)
    assert VD.commission_turnover(500_000, False, sale_value=10_000_000) == 10_000_000


# --- nk/eaeu/vat_docs.py::lease_import_value ---

def test_lease_import_value():
    L = VD.lease_import_value
    # НК ст. 518 п. 6 ч. 2: срок оплаты до ввоза: сумма платежей со сроком до передачи
    assert L(100_000, 300_000.0, True, None, 0.0, False, 0.0, 0.0, 0.0, 0.0) == 300_000
    # срок после ввоза, но до передачи: ч. 2 не применяется, часть стоимости
    assert L(100_000, 300_000.0, True, None, 0.0, False, 0.0, 0.0, 0.0, 0.0, due_before_import=False) == 100_000
    # п. 3 ч. 2: акциз; 'A' на первую дату 150 000, 'B' ни в одну дату
    assert L(100_000, 0.0, True, None, 0.0, False, 0.0, 0.0, 0.0, 50_000.0) == 150_000
    assert L(100_000, 0.0, True, None, 0.0, False, 0.0, 0.0, 0.0, 50_000.0, excise_reading='B') == 100_000
    # досрочное погашение после трёх лет: 1 000 000 - 400 000; до трёх лет: не лизинг (ст. 511 п. 2 ч. 3), п. 6 ч. 4: 1 200 000 - 300 000 + 80 000
    args = (100_000, 0.0, False, 1_000_000.0, 400_000.0, False, 1_200_000.0, 300_000.0, 80_000.0, 0.0)
    assert L(*args) == 600_000
    assert L(*args, early_repayment_after_3y=False) == 980_000
    # ст. 511 п. 2: срок ровно три года; пп. 1)-3) не выполнены: не лизинг, п. 6 ч. 4
    args = (100_000, 0.0, False, None, 0.0, False, 1_200_000.0, 300_000.0, 80_000.0, 0.0)
    assert L(*args) == 100_000
    assert L(*args, term_years=3, fixed_price_transfer=True) == 980_000
    assert L(*args, term_years=5, fixed_price_transfer=False) == 980_000
    assert L(*args, term_years=5, term_share_of_useful_life=0.75) == 980_000
    assert L(*args, term_years=5, pv_share_of_value=0.90) == 980_000
    assert L(*args, term_years=5, fixed_price_transfer=True) == 100_000
    # п. 6 только для лизинга с переходом собственности; без перехода база п. 1, 2: стоимость товаров 1 200 000 на дату принятия
    assert L(100_000, 0.0, True, None, 0.0, False, 1_200_000.0, 0.0, 0.0, 0.0) == 100_000
    assert L(100_000, 0.0, True, None, 0.0, False, 1_200_000.0, 0.0, 0.0, 0.0, ownership_transfer=False) == 1_200_000
    # Р3.2-13: часть стоимости 100 000 ниже минимального уровня 120 000: А 120 000, Б 100 000
    assert L(100_000, 0.0, False, None, 0.0, False, 0.0, 0.0, 0.0, 0.0, minimum_price_value=120_000) == 120_000
    assert L(100_000, 0.0, False, None, 0.0, False, 0.0, 0.0, 0.0, 0.0, minimum_price_value=120_000, gap_reading='B') == 100_000


# --- nk/eaeu/vat_docs.py::leasing_invoice_amounts ---

def test_leasing_invoice_amounts():
    # НК ст. 527 п. 5: лизингодатель РК, лизингополучатель из ЕАЭС: часть стоимости 900 на дату каждого платежа
    assert VD.leasing_invoice_amounts(1000, 900, 100, 'A')['invoice_amount'] == 900
    assert VD.leasing_invoice_amounts(1000, 900, 100, 'A', lessee_eaeu=False)['invoice_amount'] is None
    assert VD.leasing_invoice_amounts(1000, 900, 100, 'A', lessor_kz=False)['invoice_amount'] is None
    r = VD.leasing_invoice_amounts(1000, 900, 100, 'A', payment_date=dt.date(2026, 4, 15))
    assert r['invoice_amount'] == 900 and r['invoice_date'] == dt.date(2026, 4, 15)
    assert VD.leasing_invoice_amounts(1000, 900, 100) == {'invoice_amount': 900, 'reward_line': 100}
