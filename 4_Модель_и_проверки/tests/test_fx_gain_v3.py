from nk.kpn.fx_gain import fx_gain_tenge


def test_fx_gain_variants_h35_25():
    """Н3.5-25, Р3.5-7: прирост 100 000 долларов, курс 450 в день реализации и 500 в последний день периода."""
    a = fx_gain_tenge(100_000, 450, 500, 'sale_day')
    b = fx_gain_tenge(100_000, 450, 500, 'period_end')
    assert (a, b) == (45_000_000, 50_000_000)
    assert (a * 0.2, b * 0.2) == (9_000_000, 10_000_000)
