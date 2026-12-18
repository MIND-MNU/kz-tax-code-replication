"""М-1 часть 50 (исполнитель 16): «неизвестно» в НДС, обязательный список аудитора 5, строки 82-86: метод зачёта при импорте (НК ст. 508 п. 3-4, ст. 509 п. 4-5),
списание превышения при снятии с учёта (ст. 510 п. 3), оборот до постановки на учёт (ст. 101 п. 3, 6, ст. 99 п. 5)."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.nds import payment as P, registration_window as W

TB = (True, False)


def _freeze(x):
    return tuple(sorted(x.items())) if isinstance(x, dict) else x


def _check(fn3, fn, fixed: dict, facts: dict):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть. Возвращает число проверенных сочетаний."""
    names = list(facts)
    n = 0
    for vals in product(*[tuple(facts[k]) + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = {_freeze(fn(**fixed, **dict(given, **dict(zip(unknown, comp))))) for comp in product(*[facts[k] for k in unknown])}
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and _freeze(got) == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


def test_508_offset_violation_unknown_full_enumeration():
    """НК ст. 508 п. 3, ст. 509 п. 5: 6 фактов (выбытие, птица, четыре исключения), месяцы использования вокруг порогов 18 и 60."""
    facts = {k: TB for k in ('disposed', 'poultry', 'forced_slaughter_or_natural_loss', 'reexport', 'deregistered', 'accident_written_off')}
    n = sum(_check(P.offset_violation_3vl, P.offset_violation, {'months_used': m}, facts) for m in (0, 17, 18, 30, 59, 60, 61))
    assert n == 7 * 3 ** 6


def test_508_offset_violation_unknown_examples():
    """Пример по норме: обязательный период «пять лет – по импортированным товарам (за исключением сельскохозяйственной птицы); 18 месяцев – по сельскохозяйственной птице»."""
    f = P.offset_violation_3vl
    none = dict(forced_slaughter_or_natural_loss=False, reexport=False, deregistered=False, accident_written_off=False)
    assert f(30, True, **none) is UNKNOWN                      # 30 месяцев: для птицы период истёк (18), для остального нет (60)
    assert f(30, True, poultry=False, **none) is True
    assert f(30, True, poultry=True, **none) is False
    assert f(12, True, **none) is True                         # меньше 18 месяцев: нарушение при любом виде товара
    assert f(60, True) is False                                # пять лет прошли: исключения и вид товара не нужны
    assert f(12, False) is False                               # выбытия нет
    assert f(12, True) is UNKNOWN                              # исключения не заданы
    assert f(12, True, deregistered=True) is False             # п. 3 пп. 3) ст. 508: снятие с учёта по НДС после выпуска
    assert f(12, True, accident_written_off=True) is False     # пп. 4): списание при аварии с документом
    assert f(12, None, poultry=False, **none) is UNKNOWN       # не задано само выбытие
    assert f(12, True, poultry=UNKNOWN, **none) is True        # None и UNKNOWN равнозначны
    assert P.offset_violation(30, True) is True                # исходная функция: птица по умолчанию «нет», исключений нет


def test_508_p4_sale_after_period_unknown():
    """НК ст. 508 п. 4: реализация по истечении обязательного периода не облагается НДС на импорт."""
    n = sum(_check(P.import_vat_on_sale_after_period_3vl, P.import_vat_on_sale_after_period, {'months_since_release': m}, {'poultry': TB})
            for m in range(0, 73))
    assert n == 73 * 3
    f = P.import_vat_on_sale_after_period_3vl
    assert f(17) is True and f(18) is UNKNOWN and f(40) is UNKNOWN and f(59) is UNKNOWN and f(60) is False
    assert f(40, poultry=True) is False and f(40, poultry=False) is True
    assert P.import_vat_on_sale_after_period(40) is True      # исходная функция: по умолчанию не птица


def test_509_p4_excise_condition_unknown():
    """НК ст. 509 п. 4: без фактической уплаты НДС «при условии уплаты в установленном порядке акцизов по подакцизным товарам»."""
    assert _check(P.eaeu_offset_without_actual_payment_3vl, P.eaeu_offset_without_actual_payment, {}, {'excise_paid': TB}) == 3
    f = P.eaeu_offset_without_actual_payment_3vl
    assert f() is UNKNOWN and f(None) is UNKNOWN and f(True) is True and f(False) is False
    assert P.eaeu_offset_without_actual_payment() is True     # исходная функция: условие по умолчанию выполнено


def test_510_p3_writeoff_unknown():
    """НК ст. 510 п. 3, развилка Р-13: оба варианта чтения, два факта."""
    facts = {'art_496_p2_conditions_met': TB, 'art_439_p1_p3_done': TB}
    for reading in ('A', 'B'):
        assert _check(P.excess_written_off_on_deregistration_3vl, P.excess_written_off_on_deregistration, {'reading': reading}, facts) == 9
    f = P.excess_written_off_on_deregistration_3vl
    assert f() is UNKNOWN
    assert f(False) is True                                    # условия ст. 496 п. 2 не выполнены: списывается при любом втором факте
    assert f(True) is UNKNOWN                                  # вариант А: решает факт о ст. 439
    assert f(True, True) is True and f(True, False) is False
    assert f(None, True) is True                               # вариант А: требования ст. 439 выполнены
    assert f(True, reading='B') is False and f(False, reading='B') is True and f(None, True, reading='B') is UNKNOWN
    with pytest.raises(ValueError):
        f(True, True, reading='C')


def test_101_turnover_before_registration_unknown():
    """НК ст. 101 п. 3, 6, развилка Р3.5-12: оборот 10 000 000 до даты подачи заявления; НДС 16% (ст. 503 п. 1) = 1 600 000 либо штраф 1 500 000."""
    for reading in ('A', 'B'):
        for t in (0.0, 1.0, 10_000_000.0):
            assert _check(W.turnover_before_registration_3vl, W.turnover_before_registration, {'turnover': t, 'reading': reading}, {'filed_in_time': TB}) == 3
    f = W.turnover_before_registration_3vl
    assert f(10_000_000.0) == {'vat': 0.0, 'fine': 1_500_000.0}                   # вариант А: срок подачи не влияет
    assert f(10_000_000.0, reading='B') is UNKNOWN
    assert f(10_000_000.0, True, 'B') == {'vat': pytest.approx(1_600_000.0), 'fine': 0.0}
    assert f(10_000_000.0, False, 'B') == {'vat': 0.0, 'fine': 1_500_000.0}
    assert f(0.0, reading='B') == {'vat': 0.0, 'fine': 0.0}                       # нулевой оборот: исход один
    assert W.turnover_before_registration(10_000_000.0, reading='B')['vat'] == pytest.approx(1_600_000.0)   # исходная: по умолчанию подано в срок
