"""В3-34: выжившие мутанты nk/social/contrib.py (полный прогон 07.12.2026: 19 из 134), закрыты те, что не эквивалентны."""
import pytest
from nk.social import contrib as C

MZP = C.P.mzp


def test_osms_object_vychet_ст400():
    """Закон об ОСМС ст. 29 п. 1: объект = доход минус уменьшения: 1 000 000 - 200 000 = 800 000 (знак строки 112)."""
    assert C.osms_object_worker(1_000_000, 200_000) == 800_000


def test_so_object_vychet_ст400():
    """Соцкодекс ст. 245 п. 1: 1 000 000 - ОПВ 100 000 - 200 000 = 700 000, предел 7 МЗП = 595 000 (при 300 000 уменьшениях 600 000 > 595 000, при 400 000 уменьшениях 500 000)."""
    assert C.so_object_worker(1_000_000, 400_000) == pytest.approx(500_000)
    assert C.so_object_worker(1_000_000, 0) == 7 * MZP


def test_osms_employer_potolok_40_mzp():
    """Закон об ОСМС ст. 27 п. 2-2: объект выше 40 МЗП не растёт: 3% x 40 x МЗП."""
    assert C.osms_employer_worker(100_000_000) == pytest.approx(0.03 * 40 * MZP)
    assert C.osms_employer_worker(40 * MZP + 1) == pytest.approx(0.03 * 40 * MZP)
    assert C.osms_employer_worker(40 * MZP - 1000) == pytest.approx(0.03 * (40 * MZP - 1000))


def test_vosms_potolok():
    assert C.vosms_worker(100_000_000) == pytest.approx(C.P.vosms_rate * C.P.vosms_cap_mzp * MZP)


def test_so_contrib_worker_umnozhenie():
    assert C.so_contrib_worker(1_000_000, 400_000) == pytest.approx(0.05 * 500_000)


def test_v3_96_п2_so_429_вычет_и_ставка_при_нуле():
    """В3-96 п. 2 (social/contrib место 15: вычет reductions_429 в so_object_worker не проверялся; место 83: rate при gross 0).
    Соцкодекс ст. 245 п. 1: подпункт 5) ст. 429 уменьшает объект СО (не входит в список 1), 2), 3), 7)). Доход 500 000 с вычетом 100 000
    по 429 пп. 5) даёт объект на 100 000 меньше (оба объекта выше минимума и ниже 7 МЗП, поэтому ограничения не действуют).
    Ставка при доходе 0 равна 0, без деления на ноль."""
    base = C.so_object_worker(500_000)
    reduced = C.so_object_worker(500_000, reductions_429={5: 100_000})
    assert base - reduced == pytest.approx(100_000)
    assert C.EmployerCost(gross=0, opvr=0, so=0, osms=0, sn=0).rate == 0.0
