from nk.verify.cliffs import first_cliff


def test_z3_finds_cliff():
    assert first_cliff(3_000_000) == 8650000        # 12 x 8 650 000 = 24 000 МРП ровно: следующий тенге включает вычет


def test_z3_no_cliff_without_wages():
    assert first_cliff(0) is None


def test_threshold_jumps_table():
    from nk.verify.thresholds import jump_table
    t = jump_table().set_index('threshold')
    assert abs(t.loc['ipn_scale_worker', 'jump_up'] - 0.15) < 1e-6          # шкала непрерывна: предельная ставка 15% выше порога
    assert abs(t.loc['ipn_scale_worker', 'jump_below_to_at'] - 0.10) < 1e-6
    assert abs(t.loc['social_tax_floor', 'jump_up']) < 1e-9                  # СН: на пороге 14 МРП скачка нет
    assert t.loc['self_employed_month', 'jump_up'] > 100_000                # Н-12: самозанятый -> упрощёнка, большой скачок


def test_z3_worker_payments_monotone_with_caps():
    from nk.verify.thresholds import prove_worker_payments_monotone_marginal
    r = prove_worker_payments_monotone_marginal()
    assert r['monotone_and_bounded'] and abs(r['marginal_max'] - 0.23) < 1e-12      # ОПВ, ВОСМС, ОПВР, СО, ООСМС вместе не более 23% на рубль


def test_z3_vat_split_benefit_exact():
    from nk.verify.thresholds import split_benefit_z3
    r = split_benefit_z3()
    assert abs(r['max_saving'] - 0.16 * 86_500_000) < 1e-3                   # предел выгоды: 16% оборота у верхней границы 2 порогов
    assert r['beneficial_iff_purchases_below_turnover']      # было: P < T/2 (двойной вычет зачёта, I11a п. 16)


def test_z3_unified_variants_ordered():
    from nk.verify.thresholds import unified_variants_z3
    assert unified_variants_z3()['ordered']
