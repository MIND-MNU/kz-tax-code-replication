from nk import total
from indep.entrepreneur import ip_oyr_year


def test_ip_general_so_deductible_matches_indep():
    """Р3.4-1 (В3-1): переключатель СО за себя одинаков в nk и indep."""
    for sd in (False, True):
        a = total.ip_general(12_000_000, so_deductible=sd)['taxes']['ИПН']
        b = ip_oyr_year(12_000_000, [0] * 12, so_deductible=sd)['ipn']
        assert a == b
    assert total.ip_general(12_000_000)['taxes']['ИПН'] == 917_160
    assert total.ip_general(12_000_000, so_deductible=True)['taxes']['ИПН'] == 881_460
