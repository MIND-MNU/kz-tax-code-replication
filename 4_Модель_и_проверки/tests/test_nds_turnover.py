import pytest
from nk.nds import turnover as T


def test_sale_kinds():
    assert T.is_sale_turnover('export') and T.is_sale_turnover('ip_rights') and T.is_sale_turnover('loan_remuneration') and not T.is_sale_turnover('gift_from_state')
    assert len(T.GOODS_SALE_KINDS) == 12 and len(T.SERVICE_KINDS) == 10
    assert T.claim_assignment_is_turnover(True, False) and not T.claim_assignment_is_turnover(True, True) and not T.claim_assignment_is_turnover(False, False)


def test_nonresident_purchase():
    assert T.nonresident_purchase_turnover(1000) == 1000
    assert T.nonresident_purchase_turnover(1000, place_in_kz=False) == 0
    for flag in ('excluded_474', 'in_customs_value', 'exempt_legal_art17', 'in_taxable_import', 'nonresident_branch_turnover', 'vat_included_by_foreign_company'):
        assert T.nonresident_purchase_turnover(1000, **{flag: True}) == 0


def test_attorney():
    for k in ('sale_for_principal', 'transfer_to_principal', 'third_party_for_principal'):
        assert not T.attorney_turnover(k)
    assert T.attorney_turnover('sale_for_principal', nonresident_principal_not_payer=True) and T.attorney_turnover('sale_for_principal', operator_art_507=True)
    with pytest.raises(ValueError):
        T.attorney_turnover('x')


def test_not_sale_453():
    assert len(T.NOT_SALE_453) == 33
    assert T.is_not_sale_453('ad_goods_gift', unit_value=21625) and not T.is_not_sale_453('ad_goods_gift', unit_value=21626)
    assert T.is_not_sale_453('returnable_container', container_months=6) and not T.is_not_sale_453('returnable_container', container_months=7)
    assert not T.is_not_sale_453('distribution_to_participant', amount=150, charter_capital_limit=100)
    assert T.excess_distribution_is_sale(150, 100) == 50 and T.is_not_sale_453('issue_of_securities')
    with pytest.raises(ValueError):
        T.is_not_sale_453('x')


def test_commission_forwarder_trustee():
    assert not T.commission_turnover('sale_for_principal') and T.commission_turnover('sale_for_principal', principal_nonresident_not_payer=True)
    assert T.commission_turnover('third_party_for_principal', nonresident_service_exception=True)
    assert not T.forwarder_turnover(True) and T.forwarder_turnover(False) and T.trustee_turnover()


def test_place_of_supply():
    assert T.place_of_goods_in_kz(True) and not T.place_of_goods_in_kz(False) and T.place_of_goods_in_kz(None, handed_over_in_kz=True)
    assert T.place_of_service_in_kz('real_estate', immovable_in_kz=True) and not T.place_of_service_in_kz('real_estate', seller_in_kz=True)
    assert T.place_of_service_in_kz('consulting', buyer_in_kz=True) and not T.place_of_service_in_kz('consulting', seller_in_kz=True)
    assert T.place_of_service_in_kz('cargo_transport', seller_in_kz=True, transport_links_kz=True) and not T.place_of_service_in_kz('cargo_transport', seller_in_kz=True)
    assert T.place_of_service_in_kz('other', seller_in_kz=True) and T.place_of_service_in_kz('consulting', nonresident_pe_to_kz_taxpayer=True)
    assert T.place_of_service_in_kz('consulting', ancillary_main_in_kz=True)


def test_turnover_dates():
    from datetime import date as D
    assert T.goods_turnover_date(True, handover_or_loading=D(2026, 3, 5)) == D(2026, 3, 5)
    assert T.goods_turnover_date(False, signed_doc=D(2026, 3, 9), made_available=D(2026, 3, 7)) == D(2026, 3, 9)
    assert T.goods_turnover_date(False, monthly_option=True, actual_transfer=D(2026, 2, 10)) == D(2026, 2, 28)
    assert T.service_turnover_date('general', signed_dates=[D(2026, 5, 1), D(2026, 5, 4)]) == D(2026, 5, 4)
    assert T.service_turnover_date('bank_like', first_payment=D(2026, 5, 2), accounting_date=D(2026, 5, 9)) == D(2026, 5, 2)
    assert T.service_turnover_date('monthly', performed=D(2026, 4, 3)) == D(2026, 4, 30)
    assert T.service_turnover_date('rail_docs', rail_dates=[D(2026, 1, 1), D(2026, 1, 8)]) == D(2026, 1, 8)
    assert T.service_turnover_date('nonresident', accounting_date=D(2026, 6, 6)) == D(2026, 6, 6)
    assert T.lease_remuneration_date(D(2026, 6, 30), D(2026, 6, 10)) == D(2026, 6, 10)
    assert T.lease_payment_date('prepaid_before_transfer', D(2026, 1, 1), transfer=D(2026, 2, 1)) == D(2026, 2, 1)
    assert T.other_turnover_date('deregistration', D(2026, 7, 10)) == D(2026, 7, 9)
    with pytest.raises(ValueError):
        T.service_turnover_date('x')


def test_a99_installment_pledge_460_p16():
    from datetime import date as D
    assert T.installment_pledge_turnover_date(D(2027, 3, 1), D(2027, 2, 15)) == D(2027, 2, 15)
    assert T.installment_pledge_turnover_date(D(2027, 3, 1), D(2027, 4, 1)) == D(2027, 3, 1)


def test_a100_sizes():
    from nk.nds import turnover_size as S
    assert S.reimport_size(10000000, 1000, 300) == 3000000
    assert S.gratuitous_works_size(100, 50) == 150 and S.gratuitous_works_size(100, 50, vat_credited=False) == 0
    assert S.islamic_bank_size(5, True, 100) == 100 and S.islamic_bank_size(5) == 5
    assert S.adjust_turnover(100, -30, 'return', is_reimport=True) == 0
    assert S.adjust_turnover(100, -30, 'return') == -30


def test_a101_doubtful_payment_465_p3():
    from nk.nds import turnover_size as S
    assert S.doubtful_claim_payment_received(1000000, 1000000, 0.16) == (1000000, 160000)
    assert S.doubtful_claim_payment_received(500000, 1000000, 0.16) == (500000, 80000)


def test_audit2_b1_b5():
    from nk.nds import payers as P
    assert not P.taxable_import(True, subject_to_customs_declaring=False) and P.taxable_import(True)
    assert P.turnover_class('remaining_goods', reorganized_into_payers=True, reorganization_form='merger') == 'non_taxable'
    assert P.turnover_class('remaining_goods', reorganized_into_payers=True, reorganization_form='division') == 'taxable'   # было 'split': значение вне перечня, по правке p26 ValueError (защита переключателя, ст. 449 п. 1)
    assert T.is_not_sale_453('tolling_shipment', exported_in_tolling_procedure=False, processing_outside_eaeu=False)
    assert not T.is_not_sale_453('tolling_shipment', exported_in_tolling_procedure=False)
    assert not T.is_not_sale_453('returnable_container', container_months=5, contract_months=3)
    assert T.is_not_sale_453('returnable_container', container_months=5, contract_months=8)
    assert not T.attorney_turnover('sale_for_principal', nonresident_principal_not_payer=True, is_goods=False)
    assert not T.commission_turnover('sale_for_principal', principal_nonresident_not_payer=True, is_goods=False)


def test_lease_early_repaid_two_readings_r35_11():
    """Р3.5-11 (Н3.5-39): досрочно погашенный платёж 10 000 000, срок 15.09.2026, получен 16.03.2026: А: I квартал (срок уплаты 25.05.2026), Б без ст. 213: III квартал (25.11.2026); пени на НДС 1 600 000 за 184 дня."""
    from nk.nds.payment import payment_due
    from nk.admin.obligation import penalty_amount
    from datetime import date as D
    a = T.lease_payment_date('early_repaid', D(2026, 9, 15), actual_payment=D(2026, 3, 16))
    b = T.lease_payment_date('early_repaid', D(2026, 9, 15), actual_payment=D(2026, 3, 16), reading='B')
    assert a == D(2026, 3, 16) and b == D(2026, 9, 15)
    assert T.lease_payment_date('early_repaid', D(2026, 9, 15), actual_payment=D(2026, 3, 16), reading='B', art213_met=True) == a
    da, db = payment_due((2026, 1)), payment_due((2026, 3))
    assert (da, db) == (D(2026, 5, 25), D(2026, 11, 25)) and (db - da).days == 184
    assert round(penalty_amount(1_600_000, [0.155] * 184)) == 156_274


def test_k1_8_nonresident_purchase_buyer_vat_payer_454():
    """К-1.8. НК ст. 454 п. 1 (sources/nk/st_0454.txt, строка 2): «Если иное не предусмотрено пунктом 3 настоящей статьи, выполненные работы,
    оказанные услуги нерезидентом на возмездной основе, местом реализации которых признается Республика Казахстан, при приобретении их плательщиком
    налога на добавленную стоимость являются оборотом такого плательщика налога на добавленную стоимость по приобретению работ, услуг от нерезидента,
    который подлежит обложению налогом на добавленную стоимость в соответствии с настоящим Кодексом.» Государственный текст (sources/nk2025_kaz.txt,
    строка 7813): «... бейрезидент өтеулі негізде орындаған жұмыстарды, көрсеткен қызметтерді қосылған құн салығын төлеуші сатып алған кезде олар
    ... қосылған құн салығын осындай төлеушінің бейрезиденттен жұмыстарды, көрсетілетін қызметтерді сатып алу бойынша айналымы болып табылады.»
    Плательщик НДС (ст. 447 п. 1 пп. 1), sources/nk/st_0447.txt, строка 3): «лица, по которым произведена постановка на регистрационный учет по
    налогу на добавленную стоимость в Республике Казахстан в базе налогоплательщиков».
    Пример: услуги нерезидента на 1 000 000 тг, место реализации РК: покупатель на учёте по НДС: оборот 1 000 000, НДС за нерезидента 16%
    (ст. 502 п. 4, ст. 503 п. 1) 160 000; покупатель не на учёте по НДС или услуги безвозмездны: оборота нет, 0. До правки этих фактов у функции не
    было, и 1 000 000 получалось для любого покупателя."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000) == 1_000_000 and round(f(1_000_000) * 0.16) == 160_000          # умолчание прежнее: покупатель плательщик НДС, возмездно
    assert f(1_000_000, buyer_vat_payer=False) == 0
    assert f(1_000_000, for_consideration=False) == 0
    assert f(1_000_000, buyer_vat_payer=True, for_consideration=True) == 1_000_000
    assert f(1_000_000, buyer_vat_payer=True, for_consideration=True, excluded_474=True) == 0
    assert f(1_000_000, buyer_vat_payer=False, exempt_legal_art17=True, year=2029) == 0


def test_a4_57_p2_nonresident_purchase_importer_without_registration():
    """А4-57 п. 2, развилка Р3.9-К454: НК ст. 454 п. 1 называет «плательщика налога на добавленную стоимость» без подпункта ст. 447 п. 1 (оба текста);
    лицо пп. 2) без регистрации: вариант А оборота нет, вариант Б оборот есть. Функция чтение не выбирает, признак задаёт вызывающий."""
    from pathlib import Path
    from nk.nds.turnover import nonresident_purchase_turnover as f
    root = Path(__file__).resolve().parents[1]
    r454 = (root / 'sources/nk/st_0454.txt').read_text(encoding='utf-8').splitlines()[1]
    assert 'при приобретении их плательщиком налога на добавленную стоимость являются оборотом такого плательщика' in r454 and 'статьи 447' not in r454
    r447 = (root / 'sources/nk/st_0447.txt').read_text(encoding='utf-8').splitlines()
    assert r447[2].startswith('1) лица, по которым произведена постановка на регистрационный учет по налогу на добавленную стоимость')
    assert r447[3].startswith('2) лица, импортирующие товары на территорию Республики Казахстан')
    r505 = (root / 'sources/nk/st_0505.txt').read_text(encoding='utf-8').splitlines()
    assert r505[1].startswith('1. Плательщик налога на добавленную стоимость, указанный в подпункте 1) пункта 1 статьи 447 настоящего Кодекса, обязан представить декларацию')
    assert 'не распространяется на лиц, указанных в подпункте 2) пункта 1 статьи 447 настоящего Кодекса, по которым не произведена постановка' in r505[2]
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()
    assert 'қосылған құн салығын төлеуші сатып алған кезде' in kaz[7812] and '447-бап' not in kaz[7812]
    assert 'тіркеу есебіне қою жүргізілген тұлғалар' in kaz[7706] and 'тауарларды импорттайтын тұлғалар' in kaz[7707]
    assert '447-бабы 1-тармағының 2) тармақшасында көрсетілген, қосылған құн салығы бойынша тіркеу есебіне қою жүргізілмеген тұлғаларға қолданылмайды' in kaz[8831]
    # импортёр без регистрации покупает услугу нерезидента на 1 000 000 тг с местом реализации в РК
    a = f(1_000_000, buyer_vat_payer=False)       # вариант А: плательщик в смысле ст. 454 п. 1 только лицо на учёте
    b = f(1_000_000, buyer_vat_payer=True)        # вариант Б: буквально, лицо пп. 2) тоже плательщик
    assert (a, b) == (0.0, 1_000_000) and round((b - a) * 0.16) == 160_000
    text = (root / 'docs/razvilki.md').read_text(encoding='utf-8')
    assert '## Р3.9-К454.' in text and '160 000 тг' in text.split('## Р3.9-К454.')[1]
