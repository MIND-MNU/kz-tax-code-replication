"""Пачка p29: nk/nonres/pe_tax.py (НК ст. 690 п. 2, 3; ст. 65 п. 3, 4, 8; ст. 357 п. 2; ст. 689; ст. 713)."""
from datetime import date
import pytest
from nk.nonres.pe_tax import pe_credit_for_withheld as c


def test_perenos_bez_goda_ne_zachityvaetsya():
    # ст. 690 п. 2 пп. 4): перенос «в пределах срока исковой давности»: разница 2023 года в 2027 году вне трёхлетнего срока (ст. 65 п. 2 пп. 2), п. 3)
    assert c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2027, 3)['to_pay'] == 1_000_000
    assert c(1_000_000, 0, True, 4_000_000, None, 2027, 3)['to_pay'] == 1_000_000
    # с годом возникновения 2025 перенос действует: 1 000 000 - 4 000 000 < 0, к уплате 0
    assert c(1_000_000, 0, True, 4_000_000, None, 2027, 3, carry_forward_in_year=2025)['to_pay'] == 0
    # остаток переноса сохраняет год: из 5 000 000 2023 года зачтено 1 000 000, осталось 4 000 000 года 2023
    r = c(1_000_000, 0, True, 0, {2023: 5_000_000}, 2026, 3)
    assert r['to_pay'] == 0 and r['carry_forward'] == 4_000_000 and r['carry_forward_by_year'] == {2023: 4_000_000}


def test_r29_limitation_start():
    assert c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2027, 3)['to_pay'] == 1_000_000
    assert c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2027, 3, limitation_start='B')['to_pay'] == 0
    with pytest.raises(ValueError):
        c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2027, 3, limitation_start='Б')


def test_r2_4_15_so_dnya_uderzhaniya():
    # А: от конца 2023 года до 31.12.2026: в 2026 зачитывается; Б: удержание 15.01.2023 + 3 года = 15.01.2026 < 31.12.2026: не зачитывается
    assert c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2026, 3)['to_pay'] == 0
    assert c(1_000_000, 0, True, 0, {2023: 4_000_000}, 2026, 3, withholding_dates={2023: date(2023, 1, 15)})['to_pay'] == 1_000_000


def test_st65_p4_pp2_soglashenie():
    # соглашение до 2025 года: срок до 31.12.2030 (ст. 65 п. 4 пп. 2)), разница 2020 года в 2026 году зачитывается
    assert c(1_000_000, 0, True, 0, {2020: 4_000_000}, 2026, 3)['to_pay'] == 1_000_000
    assert c(1_000_000, 0, True, 0, {2020: 4_000_000}, 2026, 3, agreement_end_year=2025)['to_pay'] == 0
    assert c(1_000_000, 0, True, 0, {2020: 4_000_000}, 2026, 3, agreement_end_year=2025, agreement_reading='B')['to_pay'] == 1_000_000


def test_st65_p8_prodlenie():
    # ст. 65 п. 8 пп. 3), 4): срок продлевается до исполнения решения
    assert c(1_000_000, 0, True, 0, {2022: 4_000_000}, 2026, 3)['to_pay'] == 1_000_000
    assert c(1_000_000, 0, True, 0, {2022: 4_000_000}, 2026, 3, extended_years={2022})['to_pay'] == 0


def test_st690_dohod_ne_svyazan_s_pu():
    # ст. 690 п. 2 пп. 4), п. 3: удержанное с доходов, не связанных с ПУ, не зачитывается и не переносится
    assert c(12_000_000, 5_000_000, True)['to_pay'] == 7_000_000
    assert c(12_000_000, 5_000_000, True, income_related_to_pe=False)['to_pay'] == 12_000_000
    assert c(12_000_000, 20_000_000, True)['carry_forward'] == 8_000_000
    assert c(12_000_000, 20_000_000, True, income_related_to_pe=False)['carry_forward'] == 0


from nk.nonres.pe_tax import pe_total_burden as b


def test_burden_dolya_vidov():
    # ст. 357 п. 2 пп. 1), 5): 50 000 000 x 3% + 50 000 000 x 20% = 11 500 000; чистый доход 88 500 000 x 15% = 13 275 000; всего 24 775 000
    assert b(100_000_000, 'agri', 2026) == pytest.approx(3_000_000 + 97_000_000 * 0.15)    # 17 550 000
    assert b(100_000_000, 'agri', 2026, shares={'agri': 0.5, 'other': 0.5}) == pytest.approx(24_775_000)
    with pytest.raises(ValueError):
        b(100_000_000, 'agri', 2026, shares={'agri': 0.5})


def test_burden_nko_330():
    # ст. 330: КПН 0; ст. 689 п. 1: чистый доход 100 000 000 - 20 000 000 (ставка пп. 5)) = 80 000 000, налог 12 000 000; вариант Б: 15 000 000
    assert b(100_000_000, 'social', 2026) == pytest.approx(5_000_000 + 95_000_000 * 0.15)    # 19 250 000
    assert b(100_000_000, 'social', 2026, npo_art330=True) == pytest.approx(12_000_000)
    assert b(100_000_000, 'social', 2026, npo_art330=True, art330_net_reading='B') == pytest.approx(15_000_000)


def test_burden_r3_2_11():
    # А: 54 000 000 x 5% + 6 000 000 x 20% = 3 900 000; чистый доход 56 100 000 x 15% = 8 415 000; всего 12 315 000
    assert b(60_000_000, 'social', 2026, social_reading='A', social_share=0.9) == pytest.approx(12_315_000)
    assert b(60_000_000, 'social', 2026) == pytest.approx(3_000_000 + 57_000_000 * 0.15)    # Б: 11 550 000


def test_burden_bank_msb():
    # ст. 357 п. 2 пп. 4): 25%: 25 000 000 + 75 000 000 x 15% = 36 250 000; кредитование МСБ по пп. 5): 20 000 000 + 12 000 000 = 32 000 000
    assert b(100_000_000, 'bank', 2026) == pytest.approx(36_250_000)
    assert b(100_000_000, 'bank', 2026, bank_sme_lending=True) == pytest.approx(32_000_000)


def test_burden_stavka_dogovora():
    # ст. 713 п. 1: 20 000 000 + 80 000 000 x 5% = 24 000 000
    assert b(100_000_000, 'other', 2026) == pytest.approx(32_000_000)
    assert b(100_000_000, 'other', 2026, treaty_net_rate=0.05) == pytest.approx(24_000_000)
