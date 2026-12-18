from datetime import date
from nk.admin.np_invoice import *


def test_required():
    assert invoice_required('simplified_regime')
    assert not invoice_required('simplified_regime', 'cash_register_receipt')
    assert invoice_required('simplified_regime', 'cash_register_receipt', buyer_art_131_p1=True)
    assert not invoice_required('simplified_regime', 'passenger_ticket') and not invoice_required('medical_services_and_aids', 'financial_ops_art_477')
    assert not invoice_required('imported_goods_sale', buyer_consumer=True) and not invoice_required('virtual_warehouse_goods', buyer_micro=True)
    assert invoice_required('imported_goods_sale', 'cash_register_receipt')          # п. 2 к пп. 8)-10) не применяется
    assert not invoice_required('simplified_regime', personal_property_sale=True) and not invoice_required('other_case')
    assert invoice_required('bar_association') and invoice_required('state_reserve', 'e_money_individual', buyer_art_131_p1=True)


def test_request():
    d = date(2026, 3, 1)
    assert buyer_request_in_time(d, date(2026, 3, 16), 'simplified_regime', 'cash_register_receipt')
    assert not buyer_request_in_time(d, date(2026, 3, 17), 'simplified_regime', 'cash_register_receipt')
    assert buyer_request_in_time(d, date(2026, 3, 10), 'imported_goods_sale', buyer_consumer=True)
    assert not buyer_request_in_time(d, date(2026, 3, 10), 'imported_goods_sale')
    assert buyer_request_in_time(d, date(2026, 3, 10), 'intl_cargo_transport', 'passenger_ticket')
    assert not buyer_request_in_time(d, date(2026, 3, 10), 'simplified_regime', 'utilities_bank_post_individual')


def test_k1_13_passenger_ticket_needs_case_of_p2():
    """К-1.13: НК ст. 208 п. 5 отсылает к пп. 4) п. 2, а п. 2 действует только в случаях пп. 1)-7) и 11) п. 1 (оба текста)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    rus = (root / 'sources/nk/st_0208.txt').read_text(encoding='utf-8').splitlines()
    assert rus[16].startswith('2. В случаях, предусмотренных подпунктами 1) – 7) и 11) пункта 1 настоящей статьи, не требуется выписка счета-фактуры в случаях')
    assert rus[33].startswith('5. Получатель услуг вправе') and 'в случае, предусмотренном подпунктом 4) пункта 2 настоящей статьи' in rus[33]
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()
    assert kaz[3676].lstrip().startswith('2. Осы баптың 1-тармағының 1) – 7) және 11) тармақшаларында көзделген жағдайларда')
    assert kaz[3693].lstrip().startswith('5. ') and 'осы баптың 2-тармағының 4) тармақшасында көзделген жағдайда' in kaz[3693]
    d, r = date(2026, 3, 1), date(2026, 3, 10)
    p2 = ('commission_art_495', 'forwarder_art_494', 'state_reserve', 'intl_cargo_transport', 'conformity_assessment', 'customs_actors', 'simplified_regime',
          'medical_services_and_aids')
    for case in CASES_1:
        assert buyer_request_in_time(d, r, case, 'passenger_ticket') == (case in p2), case      # пп. 8)-10) и 12): было True
    assert not buyer_request_in_time(d, r, 'other', 'passenger_ticket')                         # поставщик вне п. 1: было True
    assert not buyer_request_in_time(d, date(2026, 3, 17), 'simplified_regime', 'passenger_ticket')      # шестнадцатый день
    assert buyer_request_in_time(d, r, 'imported_goods_sale', 'passenger_ticket', buyer_consumer=True)  # право по п. 4 (случай п. 3) от билета не зависит


def test_form():
    assert electronic_form_required(None) and not electronic_form_required('emergency') and electronic_form_required('other')
    assert paper_entry_deadline('technical_errors', date(2026, 3, 1)) == date(2026, 3, 16)
    assert paper_entry_deadline('emergency', date(2026, 3, 1)) == date(2026, 3, 31) and paper_entry_deadline('no_telecom', date(2026, 3, 1)) is None
    assert paper_copies() == 2 and currency_ok('KZT') and not currency_ok('USD')
    assert authenticated_by('electronic', True) == ['ЭЦП', 'биометрия'] and authenticated_by('electronic') == ['ЭЦП']
    assert authenticated_by('paper')[1] == 'подпись главного бухгалтера' and authenticated_by('paper', accountant_absent_manager_keeps_books=True)[1] == 'не предусмотрен'
    assert authenticated_by('paper', legal_entity=False) == ['печать (при наличии)', 'подпись ИП']
    assert order_copy_due(date(2026, 3, 1)) == date(2026, 3, 1)


def test_paper_entry_deadline_shift():
    from datetime import date
    from nk.admin.np_invoice import paper_entry_deadline
    wd = lambda d: d.weekday() < 5
    # календарь «только выходные»; даты без праздников (21-23 марта 2026 Наурыз мейрамы)
    # было: умолчание А, 22.02.2026; по заданию I7 умолчание Б (одно с nk/nds/invoice.py::paper_entry_deadline, ст. 492 п. 1), А явно
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7), reading='A') == date(2026, 2, 22)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7), wd, 'B') == date(2026, 2, 23)


def test_a2_68_nds_paper_entry_deadline_shift():
    from datetime import date
    from nk.nds.invoice import paper_entry_deadline
    wd = lambda d: d.weekday() < 5
    # было 22.02.2026 (вариант А по умолчанию), по норме 22.02.2026 воскресенье -> 23.02.2026 по умолчанию (ст. 64 п. 2)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7), wd, 'A') == date(2026, 2, 22)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 7), wd, 'B') == date(2026, 2, 23)
    assert paper_entry_deadline('technical_errors', date(2026, 2, 9), wd, 'B') == date(2026, 2, 24)
