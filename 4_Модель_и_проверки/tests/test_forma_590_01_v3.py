from nk.analysis.forma_590_01 import flare_tax_law, flare_tax_form

F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()


def test_n35_33_gas_flare_valued_at_world_price_in_form_590_01():
    """В3-70 (цены условные): факелы 10 000 000 куб. м, мировая 40 000 тг за 1 000 куб. м, предельная оптовая 25 000, 10%: 25 000 000 против 40 000 000."""
    assert round(flare_tax_law(10_000_000, 25_000)) == 25_000_000
    assert round(flare_tax_form(10_000_000, 40_000)) == 40_000_000
    i = F.index('16. В разделе "Исчисление НДПИ на природный газ"')
    sec = F[i:i + 6000]
    assert 'разница строк 590.01.038, 590.01.039 и 590.01.042' in sec
    assert 'факел' not in sec and 'сжиженн' not in sec and 'инновацион' not in sec
    T = open('sources/nk/st_0774.txt', encoding='utf-8').read()
    assert 'сжигаемый в факелах' in T and 'промышленно-инновационной' in T
