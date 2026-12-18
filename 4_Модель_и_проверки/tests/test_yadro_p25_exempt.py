"""Правки ядра, пачка p25: nk/nds/exempt_list.py (НК ст. 475, 479, 848 п. 1)."""
import pytest

from nk.nds import exempt_list as E


# --- import_exempt ---
def test_import_exempt_848_p1_s_2026():
    # НК ст. 848 п. 1: кодекс действует с 01.01.2026; за 2025 год освобождения по ст. 479 НК 2025 нет
    assert E.import_exempt(1, 2026, True, False, True, False) is True
    assert E.import_exempt(1, 2025, True, False, True, False) is False


@pytest.mark.parametrize('sub', [2, 3, 4, 6, 7, 8, 10, 11, 12, 13, 14, 15, 17])
def test_import_exempt_uslovie_podpunkta(sub):
    # НК ст. 479 п. 1: условие подпункта о лице, предмете или перечне не выполнено: освобождения нет
    assert E.import_exempt(sub, 2026, True, False, True, False) is True
    assert E.import_exempt(sub, 2026, True, False, True, False, sub_condition_met=False) is False


def test_import_exempt_astana_hub_st17():
    # НК ст. 479 п. 1 пп. 11), ст. 17 п. 1: ввозящий не участник «Астана Хаб» (доля 80%, нет регистрации, не своё производство)
    from nk.kpn.status import astana_hub_participant
    part = astana_hub_participant(True, 1_000_000, 800_000)      # 80% < 90%
    assert part is False
    assert E.import_exempt(11, 2026, True, False, True, False, astana_hub_participant=part) is False
    assert E.import_exempt(11, 2026, True, False, True, False, astana_hub_participant=True) is True
    assert E.import_exempt(4, 2026, astana_hub_participant=False) is True      # к иным подпунктам не относится


def test_import_exempt_sohranenie():
    assert E.import_exempt(11, year=2028) and not E.import_exempt(11, year=2029)
    assert not E.import_exempt(13, excise_goods=True) and E.import_exempt(15, excise_goods=True)
    assert not E.import_exempt(1, cultural_historical_value=True)
    with pytest.raises(ValueError):
        E.import_exempt(9)
