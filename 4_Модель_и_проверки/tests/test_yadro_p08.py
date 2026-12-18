"""Правки ядра, пачка p08: nk/excise/tax.py (акцизы, НК ст. 534-554). Ожидаемые числа считаются по норме в комментариях."""
from datetime import date

import pytest

from nk.excise import tax as X


# --- is_excise_good ---

def test_is_excise_good_vid_ts():
    # НК ст. 536 пп. 6) абзац третий: ТС «на шасси легкового автомобиля с платформой для грузов» свыше 3000 куб. см подакцизно
    assert X.is_excise_good('vehicles_engine', engine_cc=3500, passengers=2, vehicle_type='pickup') is True
    # грузовик не на шасси легкового и не для перевозки людей: ни один абзац пп. 6) не подходит
    assert X.is_excise_good('vehicles_engine', engine_cc=3500, passengers=2, vehicle_type='truck') is False
    # опечатка в виде ТС: отказ
    with pytest.raises(ValueError):
        X.is_excise_good('vehicles_engine', engine_cc=3500, vehicle_type='xyz')
    # сохранение: легковой 3500 куб. см подакцизен, автобус на 20 мест нет, ручное управление для лиц с инвалидностью нет
    assert X.is_excise_good('vehicles_engine', engine_cc=3500) is True
    assert X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=20, vehicle_type='bus') is False
    assert X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=5, vehicle_type='pickup', disabled_adapted=True) is False
    assert X.is_excise_good('vehicles_engine', engine_cc=3000, vehicle_type='pickup') is False


def test_is_excise_good_medicinskaya_registraciya():
    # НК ст. 536 пп. 8): «спиртосодержащая продукция медицинского назначения, зарегистрированная ... в качестве лекарственного средства»
    assert X.is_excise_good('medical_spirit') is True
    assert X.is_excise_good('medical_spirit', registered_as_medicine=False) is False


def test_is_excise_good_luxury_bez_vida():
    # НК ст. 536 пп. 10): порог зависит от вида (легковой 18 000 МРП, судно и воздушное судно 24 000 МРП); вид 'luxury' без порога
    # раньше давал True при 1 000 000 тг; теперь вид обязателен
    with pytest.raises(ValueError):
        X.is_excise_good('luxury', purchase_value=1_000_000, mrp=4325)
    # 18 000 x 4 325 = 77 850 000: 1 000 000 ниже порога
    assert X.is_excise_good('car_luxury', purchase_value=1_000_000, mrp=4325) is False
    assert X.is_excise_good('car_luxury', purchase_value=77_850_000, mrp=4325) is True
    # 24 000 x 4 325 = 103 800 000
    assert X.is_excise_good('vessel_luxury', purchase_value=103_800_000 - 1, mrp=4325) is False


def test_is_excise_good_dopolnitelnyj_perechen():
    # НК ст. 536 ч. 2: дополнительный перечень импортируемых товаров уполномоченного органа (акта нет в sources): факт входом
    assert X.is_excise_good('bread') is False
    assert X.is_excise_good('bread', additional_import_list=True) is True
    assert X.is_excise_good('alcohol') is True


# --- fuel_sale_sphere ---

def test_fuel_sale_sphere_usloviya_postavshchika():
    # НК ст. 544 п. 1 пп. 2): сырьё, «принадлежащего ему на праве собственности», топливо получено «с целью их дальнейшей реализации»
    assert X.fuel_sale_sphere('tolling_owner', True, False, False, False, 'A') == 'wholesale'
    assert X.fuel_sale_sphere('tolling_owner', True, False, False, False, 'A', raw_owned=False) == 'none'
    assert X.fuel_sale_sphere('tolling_owner', True, False, False, False, 'A', supplier_for_resale=False) == 'none'
    # пп. 3): учёт по ст. 104, «собственных», «с целью их дальнейшей реализации»
    assert X.fuel_sale_sphere('importer_registered', True, False, False, False, 'A') == 'wholesale'
    assert X.fuel_sale_sphere('importer_registered', True, False, False, False, 'A', registered_104=False) == 'none'
    assert X.fuel_sale_sphere('importer_registered', True, False, False, False, 'A', own_fuel=False) == 'none'
    assert X.fuel_sale_sphere('importer_registered', True, False, False, False, 'A', supplier_for_resale=False) == 'none'
    # п. 2: розница только у поставщиков п. 1
    assert X.fuel_sale_sphere('importer_registered', False, True, False, False, 'A', registered_104=False) == 'none'
    # п. 1 ч. 1: «по договору купли-продажи (мены)»: комиссия не опт и не розница
    assert X.fuel_sale_sphere('producer', True, False, False, False, 'A') == 'wholesale'
    assert X.fuel_sale_sphere('producer', True, False, False, False, 'A', sale_contract=False) == 'none'


def test_fuel_sale_sphere_vid_topliva_i_pereklyuchateli():
    # ст. 544: бензин «за исключением авиационного»; керосин и мазут статьёй не названы
    assert X.fuel_sale_sphere('producer', True, aviation=True) == 'none'
    assert X.fuel_sale_sphere('producer', True, aviation=True, fuel_type='diesel') == 'wholesale'
    assert X.fuel_sale_sphere('producer', True, fuel_type='other') == 'none'
    with pytest.raises(ValueError):
        X.fuel_sale_sphere('producer', True, fuel_type='kerosine')
    # переключатель Р2.2-55 вне ('A', 'B')
    assert X.fuel_sale_sphere('producer', True, True, False, False, 'B') == 'wholesale'
    with pytest.raises(ValueError):
        X.fuel_sale_sphere('producer', True, True, False, False, **{'reading': 'C'})   # словарём, как выше
    # п. 1 ч. 2: отгрузка подразделению поставщиком не из перечня: вариант Б (по умолчанию) 'none', вариант А 'wholesale'
    assert X.fuel_sale_sphere('other', False, False, False, True, 'A') == 'none'
    assert X.fuel_sale_sphere('other', False, False, False, True, 'A', branch_reading='B') == 'none'
    assert X.fuel_sale_sphere('other', False, False, False, True, 'A', branch_reading='A') == 'wholesale'
    assert X.fuel_sale_sphere('producer', False, False, False, True) == 'wholesale'


# --- import_alcohol_cigar_adv ---

def test_import_adv_vid_i_kod():
    # НК ст. 537 п. 6 пп. 1) строка 23: «Импорт табачных изделий (сигары) стоимостью свыше 10,0 тыс.»: 10% x 20 000 = 2 000
    assert X.import_alcohol_cigar_adv('cigar', 20_000, False, 'A', None, None) == pytest.approx(2_000)
    # сигареты (строка 14): адвалорной части нет
    assert X.import_alcohol_cigar_adv('cigarettes', 20_000, False, 'A', None, None) == 0.0
    with pytest.raises(ValueError):
        X.import_alcohol_cigar_adv('cigarr', 20_000)
    # строка 22 «из 2204, 2205, 2206 00 и 2208»: 10% x 600 000 = 60 000; пиво 2203 и спирт 2207 не входят: 0
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, False, 'A', None, None) == pytest.approx(60_000)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, tnved='2208') == pytest.approx(60_000)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, tnved='2203') == 0.0
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, tnved='2207') == 0.0
    with pytest.raises(ValueError):
        X.import_alcohol_cigar_adv('alcohol', 600_000, tnved='2202')
    # строка 22 только «Импорт»: реализация произведённого в РК: 0
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, imported=False) == 0.0


def test_import_adv_kombinirovannaya_stavka():
    # НК ст. 537 п. 2: адвалорная часть от максимальной розничной цены: 10% x 1 000 000 = 100 000 (порог к таможенной стоимости 600 000)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, max_retail_price=1_000_000) == pytest.approx(100_000)
    assert X.import_alcohol_cigar_adv('alcohol', 400_000, max_retail_price=1_000_000) == 0.0
    # п. 2: сумма твёрдой и адвалорной частей: 100 л x 40% x 2 805 (строка 8) = 112 200; + 60 000 = 172 200
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, quantity=100, specific_row=8, abv_share=0.4) == pytest.approx(172_200)
    # личное потребление: адвалорной части нет, твёрдая остаётся
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, True, quantity=100, specific_row=8, abv_share=0.4) == pytest.approx(112_200)
    # сохранение вариантов Р2-5-2
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, reading='B', quantity=1000) == 0
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, reading='C', value=1_200_000) == pytest.approx(120_000)


# --- operation_date ---

D = dict(shipment=date(2026, 1, 10), to_branch=date(2026, 2, 10), tolling_transfer=date(2026, 3, 10), own_use=date(2026, 4, 10), moved=date(2026, 5, 10),
         written_off=date(2026, 6, 10), loss=date(2026, 7, 10), accepted_for_accounting=date(2026, 8, 10), imported=date(2026, 9, 10), registered=date(2026, 10, 10))


def test_operation_date_davalcheskij_produkt_i_porcha():
    # НК ст. 539 п. 3 ч. 1: давальческое сырьё: день передачи подрядчику
    assert X.operation_date('tolling', **D) == date(2026, 3, 10)
    # п. 3 ч. 2: продукт переработки (топливо пп. 5) ст. 536): день передачи изготовленных товаров заказчику
    assert X.operation_date('tolling_product', product_transferred=date(2026, 11, 10), **D) == date(2026, 11, 10)
    # п. 6: акт о списании или «день принятия решения об их дальнейшем использовании в производственном процессе»
    assert X.operation_date('spoilage', **D) == date(2026, 6, 10)
    assert X.operation_date('spoilage', use_decision=date(2026, 6, 5), **D) == date(2026, 6, 5)


def test_operation_date_import_eaeu_markirovannye():
    # НК ст. 539 п. 7: дата принятия на учёт для всех товаров; ст. 553 п. 2 ч. 2: ставка на дату импорта (for_rate)
    kw = dict(D, accepted_for_accounting=date(2027, 1, 5), imported=date(2026, 12, 28))
    assert X.operation_date('import_eaeu', marked=False, **kw) == date(2027, 1, 5)
    assert X.operation_date('import_eaeu', marked=True, **kw) == date(2027, 1, 5)
    assert X.operation_date('import_eaeu', marked=True, for_rate=True, **kw) == date(2026, 12, 28)


def test_operation_date_net_obekta():
    # НК ст. 538 п. 1 пп. 1): «за исключением импорта подакцизных товаров, по которым произведена уплата ..., а также при наличии соглашения о промышленной сборке»
    assert X.operation_date('shipment', **D) == date(2026, 1, 10)
    assert X.operation_date('shipment', import_excise_paid=True, **D) is None
    assert X.operation_date('shipment', assembly_agreement=True, **D) == date(2026, 1, 10)                       # Р2-5-1 вариант А
    assert X.operation_date('shipment', assembly_agreement=True, assembly_reading='B', **D) is None            # вариант Б
    with pytest.raises(ValueError):
        X.operation_date('shipment', **{'assembly_reading': 'C'}, **D)   # словарём: значение вне развилки не должно попасть в docs/v3/razvilki_obe_vetvi.csv
    # натуральная оплата «кроме случаев передачи ... в счёт уплаты налога на добычу полезных ископаемых, рентного налога на экспорт»
    assert X.operation_date('shipment', in_kind_for_met_rent=True, **D) is None
    # пп. 2): бензин «за исключением авиационного»
    assert X.operation_date('shipment', aviation_gasoline=True, **D) is None


# --- payment_deadline ---

def test_payment_deadline_perenos_s_nerabochego_dnya():
    # НК ст. 549 п. 1: не позднее 20 числа следующего месяца; ст. 64 п. 2 ч. 2: 20.06.2026 суббота -> понедельник 22.06.2026 (Р2-4-21, вариант Б)
    assert X.payment_deadline('monthly', date(2026, 5, 10)) == date(2026, 6, 22)
    assert X.payment_deadline('monthly', date(2026, 5, 10), calendar_transfer_reading='B') == date(2026, 6, 22)
    assert X.payment_deadline('monthly', date(2026, 5, 10), calendar_transfer_reading='A') == date(2026, 6, 20)
    assert X.payment_deadline('monthly', date(2026, 3, 31)) == date(2026, 4, 20)          # понедельник, без переноса
    # ст. 553 п. 3: импорт из ЕАЭС, принят на учёт 05.01.2027: 20.02.2027 суббота -> 22.02.2027
    assert X.payment_deadline('import_eaeu', date(2027, 1, 5)) == date(2027, 2, 22)
    with pytest.raises(ValueError):
        X.payment_deadline('monthly', date(2026, 5, 10), **{'calendar_transfer_reading': 'C'})   # словарём, как выше


def test_payment_deadline_vidy_st553():
    # ст. 553 п. 1: импорт из третьих стран: день уплаты таможенных платежей (event)
    assert X.payment_deadline('import_customs', date(2026, 3, 10)) == date(2026, 3, 10)
    # ст. 553 п. 3 ч. 3: физлицо ввезло автомобиль пп. 10) 10.09.2026: не позднее 20.10.2026 (вторник)
    assert X.payment_deadline('individual_luxury_import', date(2026, 9, 10)) == date(2026, 10, 20)
    # ст. 553 п. 2: маркируемые: до получения марок, без переноса
    assert X.payment_deadline('marked_import', date(2026, 9, 10)) == date(2026, 9, 10)
    assert X.payment_deadline('import_eaeu', date(2026, 3, 10)) == date(2026, 4, 20)
    with pytest.raises(ValueError):
        X.payment_deadline('import_custom', date(2026, 3, 10))


def test_payment_deadline_net_akciza():
    # ст. 538 п. 3 пп. 6): давальческое топливо на экспорт, подтверждённый по ст. 545: освобождено, срока нет
    assert X.payment_deadline('tolling', date(2026, 3, 10), tolling_for_export=True) == date(2026, 4, 20)
    assert X.payment_deadline('tolling', date(2026, 3, 10), tolling_for_export=True, export_confirmed=True) is None
    # ст. 538 п. 1 пп. 1), развилка Р2-5-1: соглашение о промышленной сборке: А срок есть, Б объекта нет
    assert X.payment_deadline('monthly', date(2026, 3, 10), assembly_agreement=True) == date(2026, 4, 20)
    assert X.payment_deadline('monthly', date(2026, 3, 10), assembly_agreement=True, assembly_reading='B') is None


# --- payment_deadline_alcohol_producer ---

def test_payment_deadline_alcohol_producer_vid_i_perenos():
    # НК ст. 549 п. 4: выбор только для алкогольной продукции пп. 2) ст. 536
    assert X.payment_deadline_alcohol_producer('marks', date(2026, 3, 10), date(2026, 3, 7), False, 'alcohol') == date(2026, 3, 10)
    # спирт (пп. 1)): общий срок п. 1, отгрузка 07.03.2026: 20.04.2026
    assert X.payment_deadline_alcohol_producer('marks', date(2026, 3, 10), date(2026, 3, 7), False, 'spirit') == date(2026, 4, 20)
    with pytest.raises(ValueError):
        X.payment_deadline_alcohol_producer('marks', date(2026, 3, 10), date(2026, 3, 7), False, 'alkohol')
    # пиво, отгрузка 15.05.2026: 20.06.2026 суббота -> 22.06.2026 (ст. 64 п. 2)
    assert X.payment_deadline_alcohol_producer('marks', None, date(2026, 5, 15), False, 'beer') == date(2026, 6, 22)
    assert X.payment_deadline_alcohol_producer('marks', None, date(2026, 5, 15), False, 'beer', calendar_transfer_reading='A') == date(2026, 6, 20)
    assert X.payment_deadline_alcohol_producer('marks', None, date(2026, 3, 7), False, 'beer') == date(2026, 4, 20)


# --- deduction ---

def test_deduction_usloviya_vycheta():
    # НК ст. 548: 1 000 - 300 = 700 при выполненных условиях
    assert X.deduction(1000, 300, 'other', 0) == 700
    # п. 2: основное сырьё для других подакцизных товаров; уплачено в РК
    assert X.deduction(1000, 300, 'other', 0, used_as_main_raw=False) == 1000
    assert X.deduction(1000, 300, 'other', 0, paid_in_kz=False) == 1000
    # п. 3 пп. 1): кроме товаров пп. 10) ст. 536; опечатка вида: ValueError
    assert X.deduction(1000, 300, 'luxury_car', 0) == 1000
    with pytest.raises(ValueError):
        X.deduction(1000, 300, 'spirt', 0)
    assert X.deduction(1000, 300, 'spirit', 0) == 1000
    # п. 4: использована половина сырья: вычет 300 x 0,5 = 150, к уплате 850
    assert X.deduction(1000, 300, 'other', 0, used_share=0.5) == 850
    # п. 5-8: без документов вычета нет
    assert X.deduction(1000, 300, 'other', 0, documents_complete=False) == 1000


def test_deduction_predely_p9_p10():
    # п. 9: превышение над акцизом по товарам из этого сырья (500) не вычитается: 1 000 - 500 = 500
    assert X.deduction(1000, 800, 'other', 0) == 200
    assert X.deduction(1000, 800, 'other', 0, excise_on_goods_from_raw=500) == 500
    # п. 10: предела нет (вариант А): 1 000 - 1 200 = -200; вариант Б: не ниже 0
    assert X.deduction(1000, 0, 'other', 999) == 1
    assert X.deduction(1000, 0, 'other', 1200) == -200
    assert X.deduction(1000, 0, 'other', 1200, row21_reading='A') == -200
    assert X.deduction(1000, 0, 'other', 1200, row21_reading='B') == 0


# --- rate ---

def test_rate_god_do_kodeksa():
    # НК ст. 537 п. 6 пп. 1) строка 27: энергетические напитки 2026: 100 тг/л; ст. 848 п. 1: кодекс действует с 01.01.2026, ставки 2025 года в нём нет
    assert X.rate(27, 2026) == 100
    with pytest.raises(ValueError):
        X.rate(27, 2025)
    assert X.rate(27, 2035) == 240     # сохранение: с 2030 года и далее ставка 2030


# --- is_payer ---

def test_is_payer_perechni_i_rezerv():
    # НК ст. 535 п. 1 пп. 6), развилка Р2-5-1: вариант А соглашение не освобождает; значение вне ('A', 'B'): отказ
    assert X.is_payer('assembly', assembly_agreement=True, assembly_reading='A') is True
    with pytest.raises(ValueError):
        X.is_payer('assembly', assembly_agreement=True, **{'assembly_reading': 'C'})   # словарём, как выше
    # п. 1: вид деятельности вне перечня (опечатка): отказ
    assert X.is_payer('produce') is True
    with pytest.raises(ValueError):
        X.is_payer('produse')
    assert X.is_payer('other') is False
    # п. 4: уполномоченный госорган, выпускающий топливо (пп. 5) ст. 536) из государственного материального резерва, не плательщик
    assert X.is_payer('fuel_wholesale') is True
    assert X.is_payer('fuel_wholesale', state_body_state_reserve=True) is False
    assert X.is_payer('fuel_wholesale', state_body_state_reserve=True, good_in_536_5_7=False) is True


# --- misuse_recalc ---

def test_misuse_recalc_usloviya():
    # НК ст. 541 п. 2: спирт по ставке 0 использован не для алкоголя: (600 - 0) x 1 000 = 600 000
    assert X.misuse_recalc(1000, 600, 0) == 600_000
    assert X.misuse_recalc(1000, 600, 0, misused=False) == 0               # использован по назначению
    assert X.misuse_recalc(1000, 600, 0, buyer_alcohol_producer=False) == 0  # покупатель не производитель алкогольной продукции
    assert X.misuse_recalc(1000, 600, 0, recipient=False) == 0             # плательщик получатель, у продавца суммы нет
    # п. 3: виноматериал по 1 тг/л, базовая 187: (187 - 1) x 1 000 = 186 000
    assert X.misuse_recalc(1000, 187, 1) == 186_000
    assert X.misuse_recalc(1000, 187, 1, misused=False) == 0
    # п. 4: спирт для медицинских услуг: (600 - 0) x 100 = 60 000; плательщик только государственное медицинское учреждение
    assert X.misuse_recalc(100, 600, 0, acquired_for='medical_services') == 60_000
    assert X.misuse_recalc(100, 600, 0, acquired_for='medical_services', misused=False) == 0
    assert X.misuse_recalc(100, 600, 0, acquired_for='medical_services', state_medical_institution=False) == 0
    with pytest.raises(ValueError):
        X.misuse_recalc(100, 600, 0, acquired_for='medical')
