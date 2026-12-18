from decimal import Decimal
from nk.analysis.forma_400 import (marks_base_litres, alcohol_tax_law, alcohol_tax_form, line_012_tobacco_form,
                                    vehicles_tax_law, vehicles_tax_form)

F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()


def test_n35_30_spoiled_marks_not_in_line_012():
    """В3-67 п. 1: вино, 2 000 марок x 0,75 л x 38 тг = 57 000 по закону, 0 по форме."""
    base = marks_base_litres(2000, Decimal('0.75'))
    assert base == 1500
    assert alcohol_tax_law(Decimal(0), base, Decimal(38)) == 57_000
    assert alcohol_tax_form(Decimal(0), base, Decimal(38)) == 0
    assert line_012_tobacco_form(Decimal(0), base) == 1500
    assert 'определяемая как сумма строк с 400.02.002 по 400.02.010;' in F
    assert 'определяется как сумма строк с 400.03.002 по 400.03.011)' in F
    T = open('sources/nk/st_0543.txt', encoding='utf-8').read()
    assert 'Исчисление акциза по испорченным или утерянным' in T
    assert 'рассматриваются как реализация подакцизных товаров' in open('sources/nk/st_0538.txt', encoding='utf-8').read()


def test_n35_31_overlap_400_00_008_and_013():
    """В3-67 п. 2: 10 ТС на 10 и более человек (не автобусы) x 3 500 куб. см x 100 тг: 3 500 000 по закону, 7 000 000 при двух строках."""
    assert vehicles_tax_law(10, 3500) == 3_500_000
    assert vehicles_tax_form(10, 3500) == 7_000_000
    assert vehicles_tax_form(10, 3500, fill_013=False) == 3_500_000
    assert 'подакцизным товарам, предусмотренным подпунктом 6) статьи 536' in F
    assert 'строка заполняется плательщиками, осуществляющими исчисление и уплату акциза на моторные транспортные средства' in F.replace('данная ', '')
    assert 'за исключением микроавтобусов, автобусов и троллейбусов' in open('sources/nk/st_0536.txt', encoding='utf-8').read()
