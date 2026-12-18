"""М-1 часть 90 (исполнитель 5): варианты «неизвестно» для № 70 и № 79 обязательного списка аудитора 5:
nk/nds/credit_methods.py::additional_credit_mixed_split_3vl (НК ст. 490 п. 2 ч. 3) и nk/nds/exempt_list.py::agreement_use_condition_kept_3vl
(НК ст. 479 п. 1 пп. 16) абз. 4, ст. 65 п. 2-4). Полный перебор доопределений против исходных функций."""
import itertools
from datetime import date

import pytest

from nk.core.tri import UNKNOWN

U = [True, False, UNKNOWN]


def dom(v):
    return [True, False] if v is UNKNOWN or v is None else [v]


def test_m1_part90_examples_490():
    from nk.nds.credit_methods import additional_credit_mixed_split, additional_credit_mixed_split_3vl
    # пример докстроки исходной функции: НДС 1 000 000, оборот п. 1 6 000 000 из 10 000 000, иной 4 000 000, из них необлагаемый 1 000 000
    assert additional_credit_mixed_split(1_000_000, 6_000_000, 10_000_000) == (600_000, 400_000)                       # умолчание: необлагаемых оборотов нет
    assert additional_credit_mixed_split(1_000_000, 6_000_000, 10_000_000, 3_000_000) == (600_000, 300_000)
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000) == (600_000, UNKNOWN)                   # факт не задан: 400 000 или меньше
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000, False) == (600_000, 400_000)
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000, True) == (600_000, UNKNOWN)             # есть, но облагаемая часть иной деятельности не задана
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000, True, 3_000_000) == (600_000, 300_000)
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000, None, 3_000_000) == (600_000, UNKNOWN)  # 400 000 против 300 000
    assert additional_credit_mixed_split_3vl(1_000_000, 6_000_000, 10_000_000, None, 4_000_000) == (600_000, 400_000)  # оба ответа дают одну сумму
    assert additional_credit_mixed_split_3vl(0, 6_000_000, 10_000_000) == (0, 0)
    assert additional_credit_mixed_split_3vl(1_000_000, 0, 0, True) == (1_000_000, 0)                                  # Ооб = 0: исходная функция оборот иной деятельности не использует


def test_m1_part90_490_full():
    """НДСрз 1 всегда равен исходному; НДСрз 2 известен тогда и только тогда, когда все доопределения (факт: да или нет; облагаемый оборот иной
    деятельности при «да»: значения сетки) дают одну сумму, и равен ей."""
    from nk.nds.credit_methods import additional_credit_mixed_split, additional_credit_mixed_split_3vl
    grid = [0.0, 1_000_000.0, 3_000_000.0, 4_000_000.0]
    n = 0
    for credit, taxable, total in itertools.product([0.0, 1_000_000.0], [0.0, 6_000_000.0], [0.0, 10_000_000.0]):
        for has, other in itertools.product(U, [UNKNOWN, None] + grid):
            got1, got2 = additional_credit_mixed_split_3vl(credit, taxable, total, has, other)
            outs = set()
            for h in dom(has):
                if h is False:
                    outs.add(additional_credit_mixed_split(credit, taxable, total))
                else:
                    for o in (grid if other is UNKNOWN or other is None else [other]):
                        outs.add(additional_credit_mixed_split(credit, taxable, total, o))
            assert {a for a, _ in outs} == {got1}
            seconds = {b for _, b in outs}
            assert (got2 is UNKNOWN) == (len(seconds) > 1), (credit, taxable, total, has, other, seconds)
            if got2 is not UNKNOWN:
                assert seconds == {got2}
            n += 1
    assert n == 8 * 3 * 6


def test_m1_part90_examples_479_16():
    from nk.nds.exempt_list import agreement_use_condition_kept, agreement_use_condition_kept_3vl
    pe, use = date(2026, 12, 31), date(2030, 6, 1)
    # строка № 79 списка: чтение Б, не крупный: срок до 31.12.2029, условие сохранено; крупный: до 31.12.2031, нарушено
    assert agreement_use_condition_kept(pe, use, reading='B') is True and agreement_use_condition_kept(pe, use, large_entrepreneur=True, reading='B') is False
    assert agreement_use_condition_kept_3vl(pe, use, reading='B') is UNKNOWN
    assert agreement_use_condition_kept_3vl(pe, use, False, False, False, reading='B') is True
    assert agreement_use_condition_kept_3vl(pe, use, None, True, reading='B') is False                                   # одного известного основания пяти лет достаточно
    assert agreement_use_condition_kept_3vl(pe, date(2029, 6, 1), reading='B') is False                                  # раньше трёх лет: нарушено при любом сроке
    assert agreement_use_condition_kept_3vl(pe, date(2032, 6, 1), reading='B') is True                                   # позже пяти лет: сохранено при любом сроке
    assert agreement_use_condition_kept_3vl(pe, None) is True                                                            # иного использования нет
    # чтение А (по умолчанию): пример докстроки исходной функции, соглашение до 31.12.2035, срок до 31.12.2040
    assert agreement_use_condition_kept(pe, use) is True and agreement_use_condition_kept_3vl(pe, use) is UNKNOWN        # срок соглашения не задан: исходная молча идёт по общему сроку
    assert agreement_use_condition_kept_3vl(pe, use, agreement_end=date(2035, 12, 31)) is False
    assert agreement_use_condition_kept_3vl(pe, date(2041, 6, 1), agreement_end=date(2035, 12, 31)) is True
    # прекращено 15.06.2035: при истечении срок до 15.06.2040, при ином прекращении до 31.12.2040; использование 01.09.2040 решается признаком
    assert agreement_use_condition_kept_3vl(pe, date(2040, 9, 1), agreement_end=date(2035, 6, 15)) is UNKNOWN
    assert agreement_use_condition_kept_3vl(pe, date(2040, 9, 1), agreement_end=date(2035, 6, 15), other_termination=False) is True
    assert agreement_use_condition_kept_3vl(pe, date(2040, 9, 1), agreement_end=date(2035, 6, 15), other_termination=True) is False
    with pytest.raises(TypeError):
        bool(agreement_use_condition_kept_3vl(pe, use))


def test_m1_part90_479_16_full():
    """Полный перебор: четыре булевых факта в трёх значениях, срок соглашения задан, не задан (None) или UNKNOWN, оба чтения, пять дат иного использования и его отсутствие.
    Исход известен тогда и только тогда, когда все доопределения дают один исход исходной функции. Доопределения незаданного срока соглашения при чтении А: сетка дат
    (исходная функция при None идёт по общему сроку, это и есть умолчание, которое вариант _3vl не подставляет)."""
    from nk.nds.exempt_list import agreement_use_condition_kept, agreement_use_condition_kept_3vl
    pe = date(2026, 12, 31)
    ends = [date(2020, 1, 1), date(2035, 6, 15), date(2035, 12, 31), date(2060, 1, 1)]
    uses = [None, date(2029, 6, 1), date(2030, 6, 1), date(2032, 6, 1), date(2040, 9, 1), date(2041, 6, 1)]
    n = 0
    for use, reading, end in itertools.product(uses, 'AB', [None, UNKNOWN, date(2035, 6, 15), date(2035, 12, 31)]):
        for large, subsoil, imp, other in itertools.product(U, repeat=4):
            got = agreement_use_condition_kept_3vl(pe, use, large, subsoil, imp, end, other, reading)
            end_unknown = end is None or end is UNKNOWN
            end_dom = (ends if reading == 'A' else [None]) if end_unknown else [end]
            outs = {agreement_use_condition_kept(pe, use, a, b, c, e, d, reading)
                    for a, b, c, d in itertools.product(dom(large), dom(subsoil), dom(imp), dom(other)) for e in end_dom}
            assert (got is UNKNOWN) == (len(outs) > 1), (use, reading, end, large, subsoil, imp, other, outs)
            if got is not UNKNOWN:
                assert outs == {got}
            n += 1
    assert n == 6 * 2 * 4 * 81
