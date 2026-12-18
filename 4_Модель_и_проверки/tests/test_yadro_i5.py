"""Задание I5: разбор падений полного набора после правок ядра (запись docs/v5/yadro/i5.md)."""
from datetime import date


def test_i5_1_limitation_expiry_bez_perenosa_po_umolchaniyu():
    from nk.admin.obligation import limitation_expiry
    # НК ст. 65 п. 2 пп. 2), п. 6 пп. 1): ввод в эксплуатацию в 2030 году, три года после окончания периода: 31.12.2033 (суббота).
    # было (I5): по умолчанию без переноса 31.12.2033; теперь умолчание перенос (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9):
    # 01.01-02.01 праздники, 03.01 воскресенье: 04.01.2034; без переноса только с shift_nonworking=False.
    assert limitation_expiry(date(2030, 12, 31), 3) == date(2034, 1, 4)
    assert limitation_expiry(date(2030, 12, 31), 3, shift_nonworking=False) == date(2033, 12, 31)
    assert limitation_expiry(date(2030, 12, 31), 3, shift_nonworking=True) == date(2034, 1, 4)


def test_i5_1_retention_end_po_sroku_davnosti():
    from nk.admin.tax_accounting import retention_end
    from nk.admin.obligation import limitation_expiry
    # НК ст. 206 п. 3: хранение до истечения срока ст. 65, не менее пяти лет: 31.12.2033
    # (было по умолчанию; с I9 перенос по умолчанию, вариант без переноса задан явно)
    assert retention_end(2026, 3, limitation_expiry_date=limitation_expiry(date(2030, 12, 31), 3, shift_nonworking=False)) == date(2033, 12, 31)
    assert retention_end(2026, 3, limitation_expiry_date=limitation_expiry(date(2030, 12, 31), 3)) == date(2034, 1, 4)


def test_i5_3_mixed_year_bez_dvojnogo_scheta():
    import pytest
    from nk.analysis.mnogoletka import mixed_year_ip_simpl_to_gen
    lim = 600_000 * 4_325                       # НК ст. 723 п. 1 пп. 1): 2 595 000 000
    # Доход чуть выше предела: упрощёнка на 2 595 000 000 (ст. 726: 4 % = 103 800 000), взносы за себя за год: ОПВ 10 % x 50 МЗП x 12 = 5 100 000
    # (Соцкодекс ст. 249 п. 1 пп. 2)), СО 5 % x 7 МЗП x 12 = 357 000 (Соцкодекс ст. 244, 245), ВОСМС 5 % x 1,4 МЗП x 12 = 71 400 (Закон об ОСМС ст. 28):
    # 109 328 400; общеустановленный порядок с даты превышения на остаток около 260 тг (ст. 716 п. 11): скачка нет.
    assert mixed_year_ip_simpl_to_gen(lim * 1.0000001, 0.45) == pytest.approx(109_328_400, abs=1_000)
    assert mixed_year_ip_simpl_to_gen(lim, 0.45) == pytest.approx(109_328_400, abs=0.01)
