"""М-1 часть 31 (исполнитель 5): варианты «неизвестно» для освобождений от НДС, НК ст. 475-479 (nk/nds/exempt_list.py), № 72-78 и 80 обязательного списка аудитора 5."""
import pytest

from nk.core.tri import UNKNOWN


def test_475_479_unknown_part31():
    """М-1 часть 31 (исполнитель 5): НК ст. 475-479, nk/nds/exempt_list.py. Полный перебор: при всех заданных фактах вариант _3vl совпадает со старой
    функцией; известный исход устойчив ко всем доопределениям неизвестных фактов; UNKNOWN только там, где доопределения дают разные исходы."""
    import itertools
    from datetime import date
    from nk.nds import exempt_list as E
    U = [True, False, UNKNOWN]

    def dom(v, values=(True, False)):
        return list(values) if v is UNKNOWN else [v]

    def check(got, outs):
        assert (got is UNKNOWN) == (len(outs) > 1) and (got is UNKNOWN or outs == {got})

    # примеры: значение по умолчанию больше не решает
    assert E.financial_op_exempt(4) is True and E.financial_op_exempt_3vl(4) is UNKNOWN            # место реализации не задано
    assert E.financial_op_exempt_3vl(4, place_in_kz=False) is False
    assert E.import_exempt(13) is True and E.import_exempt_3vl(13) is UNKNOWN                     # документы, подакцизность, целевое использование
    assert E.import_exempt_3vl(13, excise_goods=True) is False
    assert E.import_exempt_3vl(11, year=2029) is False                                            # срок пп. 11) истёк: «нет» при любых фактах
    assert E.import_exempt_3vl(5, documents_ok=True, used_for_purpose=True) is True               # подакцизность и ценность к пп. 5) не относятся
    assert E.land_transfer_exempt() is True and E.land_transfer_exempt_3vl() is UNKNOWN
    assert E.land_transfer_exempt_3vl(parking=True) is False
    assert E.housing_sale_exempt_3vl(date(2025, 6, 1)) is UNKNOWN                                 # застройщик ли продавец, не задано
    assert E.housing_sale_exempt_3vl(date(2026, 6, 1), None) is False                             # обе даты не раньше 2026 года
    assert E.housing_sale_exempt_3vl(UNKNOWN, date(2026, 6, 1), False, True) is UNKNOWN           # дата начала строительства не известна
    assert E.islamic_markup_exempt_3vl('resale') is UNKNOWN and E.islamic_markup_exempt_3vl('other') is False
    assert E.intl_transport_service_exempt_3vl(1, True) is UNKNOWN and E.intl_transport_service_exempt_3vl(2, True, True, False) is False
    assert E.import_exempt_9_3vl(True, True, False) is False and E.import_exempt_9_3vl(True, True, True) is UNKNOWN
    assert E.import_exempt_16_3vl(6, 10) is False and E.import_exempt_16_3vl(3, 10, True, True, True) is UNKNOWN
    with pytest.raises(ValueError):
        E.financial_op_exempt_3vl(99)
    n = 0
    for sub in E.INTL_TRANSPORT_SERVICES:
        for vals in itertools.product(U, repeat=4):
            check(E.intl_transport_service_exempt_3vl(sub, *vals), {E.intl_transport_service_exempt(sub, *c) for c in itertools.product(*map(dom, vals))})
            n += 1
    dates = [date(2025, 6, 1), date(2026, 6, 1), None, UNKNOWN]
    for cs, ac in itertools.product(dates, dates):
        for vals in itertools.product(U, repeat=2):
            outs = {E.housing_sale_exempt(c, a, *b) for c in dom(cs, (date(2025, 12, 31), date(2026, 1, 1))) for a in dom(ac, (date(2025, 12, 31), date(2026, 1, 1)))
                    for b in itertools.product(*map(dom, vals))}
            check(E.housing_sale_exempt_3vl(cs, ac, *vals), outs)
            n += 1
    for vals in itertools.product(U, repeat=3):
        check(E.land_transfer_exempt_3vl(*vals), {E.land_transfer_exempt(*c) for c in itertools.product(*map(dom, vals))})
        n += 1
    for sub in E.FINANCIAL_OPS:
        for v in U:
            check(E.financial_op_exempt_3vl(sub, v), {E.financial_op_exempt(sub, c) for c in dom(v)})
            n += 1
    for scheme in ('no_resale', 'resale', 'other'):
        for v in U:
            check(E.islamic_markup_exempt_3vl(scheme, v), {E.islamic_markup_exempt(scheme, c) for c in dom(v)})
            n += 1
    for sub in E.IMPORT_EXEMPT:
        for year in (2026, 2028, 2029):
            for vals in itertools.product(U, repeat=4):
                check(E.import_exempt_3vl(sub, year, *vals), {E.import_exempt(sub, year, *c) for c in itertools.product(*map(dom, vals))})
                n += 1
    for vals in itertools.product(U, repeat=5):
        check(E.import_exempt_9_3vl(*vals), {E.import_exempt_9(*c) for c in itertools.product(*map(dom, vals))})
        n += 1
    kinds = ('equipment', 'components', 'spare_parts')
    # Е4-22 п. 2: вид товара по умолчанию неизвестен; при чтении Б развилки Р2-1-1 он решает исход на 7-м году соглашения на 10 лет
    assert E.import_exempt_16_3vl(7, 10, True, True, True, True, reading='B') is UNKNOWN
    assert E.import_exempt_16_3vl(7, 10, True, True, True, True, 'spare_parts', 'B') is True and E.import_exempt_16_3vl(7, 10, True, True, True, True, 'equipment', 'B') is False
    assert E.import_exempt_16_3vl(7, 10, True, True, True, True) is False and E.import_exempt_16_3vl(3, 10, True, True, True, True, reading='B') is True
    for years, term, kind, reading in itertools.product((3, 5, 6, 7, 11), (4, 10), kinds + (None, UNKNOWN), ('A', 'B')):
        for l, d, u, p in itertools.product(U, repeat=4):
            outs = {E.import_exempt_16(cl, cd, cu, years, term, cp, ck, reading) for cl in dom(l) for cd in dom(d) for cu in dom(u) for cp in dom(p)
                    for ck in (kinds if kind is None or kind is UNKNOWN else (kind,))}
            check(E.import_exempt_16_3vl(years, term, l, d, u, p, kind, reading), outs)
            n += 1
    assert n > 9000
