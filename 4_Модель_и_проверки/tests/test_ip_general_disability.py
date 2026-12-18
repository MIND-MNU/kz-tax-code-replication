from nk import total
from nk.ipn.params import Params

P = Params()


def test_ip_general_social_deduction_inv12():
    # НК ст. 411 п. 2, ст. 401 п. 1 пп. 3), ст. 404 п. 1 пп. 1), 2): вычет 5000 МРП или 882 МРП уменьшает базу ИПН
    a = total.ip_general(40_000_000)['taxes']['ИПН']
    b = total.ip_general(40_000_000, disability='inv12')['taxes']['ИПН']
    c = total.ip_general(40_000_000, disability='inv3')['taxes']['ИПН']
    assert b < c < a
    assert total.ip_general(20_000_000, disability='inv12')['taxes']['ИПН'] == 0   # 5000 МРП = 21 625 000 перекрывает базу
