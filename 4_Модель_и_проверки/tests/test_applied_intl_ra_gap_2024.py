from nk.applied.intl import ra_gap as r


def test_consumption_base_from_bns_2024():
    # БНС: 133 157 833,5 млн тг x 66,3%
    assert round(r.consumption_base_2024_mln()) == 88_283_644


def test_vat_needed_is_inverse_of_c():
    c = 0.4
    v = r.vat_needed_for_c(c)
    assert abs(r.c_efficiency(v, r.RATE_2024, r.consumption_base_2024_mln()) - c) < 1e-9


def test_potential_is_c_one():
    assert abs(r.vat_needed_for_c(1.0) - r.potential_vat_2024_mln()) < 1e-6


def test_stat_discrepancy_matches_bns_page():
    # 136 693 318,3 - 133 157 833,5 = 3 535 484,8 (стр. БНС 279594)
    assert round(136_693_318.3 - r.GDP_USE_2024_MLN, 1) == 3_535_484.8


def test_grid_rows():
    g = r.c_grid_2024()
    assert [x['C'] for x in g] == [0.3, 0.4, 0.5, 0.6]
    assert g[1]['поступления_трлн'] == 4.238


def test_c_2025_from_fact_and_bns_base():
    # 6 112 млрд / (12% x 155 236 223,7 млн x 67,7%) = 0,4846 (нижняя оценка, база шире налоговой)
    assert round(r.c_efficiency_2025(), 4) == 0.4846


def test_c_2025_plan_is_higher():
    # план 6 510 млрд даёт 0,5162; факт ниже плана на 398 млрд
    assert round(r.c_efficiency_2025(6_510_000), 4) == 0.5162


def test_c_2024_from_eec_vat_and_bns_base():
    # ЕЭК, экспресс-информация за 2024 (12.03.2025): НДС РК 5 179 млрд тг; база БНС 2024 x 12%
    assert round(r.c_efficiency_2024(), 4) == 0.4889


def test_c_2024_is_close_to_2025_lower_bound():
    # 2024 и 2025 (вторичный 6 112 млрд) дают C около 0,49 и 0,48: база разная по бюджету, сравнение предварительное
    assert abs(r.c_efficiency_2024() - r.c_efficiency_2025()) < 0.01


def test_vat_2024_fall_matches_eec_text():
    # ЕЭК: 5 179 против 5 674 млрд, -8,7% (текст отчёта: «-9%»)
    assert round((5_179 / 5_674 - 1) * 100, 1) == -8.7


def test_net_check_2024_within_rounding():
    # валовые 6,4 трлн (министр, вторичный) - возврат 1 216 млрд (Минфин) = 5 184 млрд; ЕЭК нетто 5 179 млрд; разница 5 млрд
    # (округление «6,4» даёт ±50 млрд, поэтому совпадение в пределах округления)
    d = r.vat_net_check_2024()
    assert d['нетто_из_валовых'] == 5_184_000
    assert abs(d['разность']) < 50_000


def test_c_2024_gross_is_higher_than_net():
    # валовой C выше нетто на долю возвратов: 0,604 против 0,489
    assert round(r.c_efficiency_2024_gross(), 3) == 0.604
    assert r.c_efficiency_2024_gross() > r.c_efficiency_2024()


def test_household_consumption_2025_bns_shares():
    # БНС, публикация 279592: домохозяйства 56,8%, госуправление 10,7%, НКОДХ 0,2%; сумма 67,7% = CONSUM_SHARE_2025
    assert round(r.HH_CONSUM_2025_MLN / r.GDP_USE_2025_MLN, 3) == 0.568
    assert round((r.HH_CONSUM_2025_MLN + 16_498_041.7 + 385_070.7) / r.GDP_USE_2025_MLN, 3) == r.CONSUM_SHARE_2025


def test_c_2025_household_base_is_higher():
    # 6 112 / (12% x 88 162 257,5) = 0,578 против 0,485 по всему конечному потреблению
    assert round(r.c_efficiency_2025_household(), 3) == 0.578
    assert r.c_efficiency_2025_household() > r.c_efficiency_2025()


def test_imf_reverse_method_worked_example_reproduced():
    # IMF TNM 2025/015 (Barra, Prokofyeva, 23.12.2025), стр. 6 (PDF стр. 10): C-efficiency 32,14%,
    # политический разрыв 24,55%, разрыв соответствия 57,40% = 1 - 0,3214/(1 - 0,2455).
    from nk.applied.intl import ra_gap as r
    g = r.compliance_gap(0.3214, 0.2455)
    assert round(g * 100, 2) == 57.40
    # формула (2) через обратную связь: 1 - G = Ec / (1 - P)
    assert abs((1 - g) * (1 - 0.2455) - 0.3214) < 1e-12
