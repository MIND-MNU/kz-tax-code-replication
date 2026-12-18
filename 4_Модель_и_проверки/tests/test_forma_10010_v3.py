from nk.analysis.forma_10010 import npo_kpn_law, npo_kpn_form


def test_n37_48_penalties_in_form_100_10():
    """В3-62 п. 1, Н3.7-48: пени собственников (ст. 329 п. 1 ч. 2 абз. 8) в форме 100.10 облагаются."""
    assert npo_kpn_law(10_000_000, 200_000, 0) == 0
    assert npo_kpn_form(10_000_000, 200_000, 0) == 40_000          # 20% x 200 000
    assert round(npo_kpn_form(10_000_000, 200_000, 10_000_000)) == 784   # вычет 196 078 (200 000 / 10 200 000)
    assert npo_kpn_law(10_000_000, 200_000, 10_000_000) == 0


def test_n37_49_consumer_coop_form_wider_than_law():
    """В3-62 п. 2, Н3.7-49: п. 47 формы не воспроизводит ст. 329 п. 3: потребительский кооператив."""
    assert npo_kpn_law(5_000_000, 0, 0, form='consumer_coop') == 1_000_000
    assert npo_kpn_form(5_000_000, 0, 0, form='consumer_coop') == 0
