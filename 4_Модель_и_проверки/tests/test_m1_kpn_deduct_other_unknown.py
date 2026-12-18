"""М-1 часть 28: «неизвестно» в прочих вычетах КПН (НК ст. 269 п. 1, ст. 283 п. 1, п. 3), nk/kpn/deduct_other.py."""
import pytest
from nk.core.tri import UNKNOWN
from nk.kpn import deduct_other as D


def test_269_rnd_unknown_part28():
    assert D.rnd_deduction_3vl(1_000_000, True, True, fixed_asset_part=200_000) == 800_000
    assert D.rnd_deduction_3vl(1_000_000, False, UNKNOWN) == 0.0          # нет уведомления органа в области науки
    assert D.rnd_deduction_3vl(1_000_000, UNKNOWN, True) is UNKNOWN
    assert D.rnd_deduction_3vl(1_000_000) is UNKNOWN                      # основная функция без факта уведомления: ValueError
    with pytest.raises(ValueError):
        D.rnd_deduction(1_000_000)
    assert D.rnd_deduction_3vl(100_000, fixed_asset_part=100_000) == 0.0  # вычет нулевой при любом исходе
    assert D.rnd_deduction_3vl(None, True, True) is UNKNOWN


def test_283_preferences_available_unknown_part28():
    assert D.preferences_available_3vl(True, False, False, False, False) is True
    assert D.preferences_available_3vl(True, astana_hub=True) is False
    assert D.preferences_available_3vl(UNKNOWN, special_regime=True) is False
    assert D.preferences_available_3vl(True) is UNKNOWN                   # исключения не заданы
    assert D.preferences_available_3vl(False, False, False, False, False) is False
    for args in [(True, False, False, False, False), (True, True, False, False, False), (False, False, False, False, False)]:
        assert D.preferences_available_3vl(*args) == D.preferences_available(legal_entity_kz=args[0], astana_hub=args[1], mfc=args[2],
                                                                            excise_alcohol_tobacco=args[3], special_regime=args[4])


def test_283_object_eligible_unknown_part28():
    full = dict(recognized_in_accounts=True, in_kz=True, used_for_income=True, subsoil_contract=False, priority_investment_project=False,
                sez_priority_activity=False)
    assert D.preference_object_eligible_3vl('building', **full) is True
    assert D.preference_object_eligible_3vl('vehicle', **full) is False
    assert D.preference_object_eligible_3vl(None, **full) is UNKNOWN
    assert D.preference_object_eligible_3vl('building', **dict(full, in_kz=UNKNOWN)) is UNKNOWN
    assert D.preference_object_eligible_3vl('machine', **dict(full, in_kz=UNKNOWN)) is True     # пп. 2) к машинам не применяется
    assert D.preference_object_eligible_3vl('building', **dict(full, subsoil_contract=True)) is UNKNOWN   # Е4-17: про подземные воды не известно
    assert D.preference_object_eligible_3vl('building', **dict(full, subsoil_contract=True), subsoil_only_groundwater=False) is False
    assert D.preference_object_eligible_3vl('building', **dict(full, subsoil_contract=True), subsoil_only_groundwater=True) is True
    assert D.preference_object_eligible_3vl('building') is UNKNOWN
    assert D.preference_object_eligible_3vl('building', used_for_income=False) is False
    assert D.preference_object_eligible_3vl('building', **full) == D.preference_object_eligible('building')


def test_283_object_eligible_e4_17():
    """Е4-17: НК ст. 283 п. 3 пп. 1) (альтернативы: аренда не по лизингу, концессия) и пп. 4) (исключение для добычи подземных вод) без подстановки."""
    from itertools import product
    rest = dict(in_kz=True, used_for_income=True, priority_investment_project=False, sez_priority_activity=False)
    # пример аудитора (1): контракт на недропользование есть, про подземные воды не известно
    assert D.preference_object_eligible_3vl('building', True, subsoil_contract=True, **rest) is UNKNOWN
    assert D.preference_object_eligible_3vl('building', True, subsoil_contract=True, subsoil_only_groundwater=UNKNOWN, **rest) is UNKNOWN   # без TypeError
    assert D.preference_object_eligible_3vl('building', True, subsoil_contract=True, subsoil_only_groundwater=True, **rest) is True
    assert D.preference_object_eligible_3vl('building', True, subsoil_contract=False, **rest) is True        # контракта нет: подземные воды не нужны
    # пример аудитора (2): в бухучёте не признан, про аренду и концессию не известно
    assert D.preference_object_eligible_3vl('building', False, subsoil_contract=False, **rest) is UNKNOWN
    assert D.preference_object_eligible_3vl('building', False, concessionaire=True, subsoil_contract=False, **rest) is True
    assert D.preference_object_eligible_3vl('building', False, lessor_non_leasing=False, concessionaire=False, subsoil_contract=False, **rest) is False
    # полный перебор: известный исход тогда и только тогда, когда основная функция даёт один исход на всех доопределениях, и он совпадает
    names = ['recognized_in_accounts', 'lessor_non_leasing', 'concessionaire', 'in_kz', 'used_for_income', 'subsoil_contract', 'subsoil_only_groundwater',
             'priority_investment_project', 'sez_priority_activity']
    n = 0
    for cls in ('building', 'machine', 'vehicle'):
        for vals in product((True, False, UNKNOWN), repeat=len(names)):
            given = dict(zip(names, vals))
            unknown = [k for k in names if given[k] is UNKNOWN]
            if len(unknown) > 5:
                continue
            outs = {D.preference_object_eligible(cls, **dict(given, **dict(zip(unknown, comp)))) for comp in product((True, False), repeat=len(unknown))}
            got = D.preference_object_eligible_3vl(cls, **given)
            assert (got is UNKNOWN) == (len(outs) > 1), (cls, given, got, outs)
            if len(outs) == 1:
                assert got == next(iter(outs)), (cls, given)
            n += 1
    assert n > 50_000

