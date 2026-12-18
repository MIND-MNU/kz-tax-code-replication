from nk.analysis.forma_150_12 import nsp_law, nsp_form

F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()


def test_n35_32_form_150_12_has_no_art337_row():
    """В3-68: ВГД 1 000 000 000, вычеты 600 000 000, уменьшение ст. 337 100 000 000, КПН 60 000 000: НСП 15 000 000 против 49 000 000."""
    assert round(nsp_law(1e9, 6e8, 1e8, 6e7)) == 15_000_000
    assert round(nsp_form(1e9, 6e8, 6e7)) == 49_000_000
    assert round(nsp_form(1e9, 6e8, 6e7) - nsp_law(1e9, 6e8, 1e8, 6e7)) == 34_000_000
    assert 'определяемого как разница строк 150.12.006 и 150.12.011 (150.12.006 – 150.12.011);' in F
    assert 'статьей 337' not in F[F.index('150.12.012'):F.index('150.12.013')]
    assert 'с учетом уменьшения на суммы доходов и расходов, предусмотренных статьей 337' in open('sources/nk/st_0802.txt', encoding='utf-8').read()
