"""ИПН: дивиденды, ИП, КФХ, частная практика. МРП 4325; порог 230 000 x 4325 = 994 750 000."""
import pytest
from nk.ipn.other import *

A = pytest.approx
T = 230000 * 4325


def test_threshold_value():
    assert T == 994750000


@pytest.mark.parametrize('x,exp', [
    (-1, 0), (0, 0), (1000000, 50000),            # 5%
    (T, 49737500),                                 # 5% x 994 750 000
    (T + 1000, 49737500 + 150),                    # +15% x 1000
    (T + 100000000, 49737500 + 15000000),
])
def test_dividends(x, exp):
    assert ipn_dividends(x) == A(exp)


@pytest.mark.parametrize('x,exp', [
    (0, 0), (10000000, 1000000),                   # 10%
    (T, 99475000), (T + 1000, 99475000 + 150),
])
def test_ip(x, exp):
    assert ipn_ip_general(x) == A(exp)


def test_farm_full_agri():
    # 10 000 000 с.-х. дохода: 10% = 1 000 000, уменьшение 70% -> 300 000
    assert ipn_ip_general(10000000, is_farm=True, farm_agri_share=1.0) == A(300000)


def test_farm_half():
    # налог 1 000 000, с.-х. доля 40%: 1 000 000 - 1 000 000 x 0,4 x 0,7 = 720 000
    assert ipn_ip_general(10000000, is_farm=True, farm_agri_share=0.4) == A(720000)


def test_farm_flag_off():
    assert ipn_ip_general(10000000, farm_agri_share=1.0) == A(1000000)


def test_practice():
    assert ipn_private_practice(10000000) == A(900000)
    assert ipn_private_practice(-5) == 0


def test_dividends_base():
    # 5 000 000 у источника + 2 000 000 самостоятельно - 500 000 - 0 = 6 500 000
    assert dividends_taxable(5000000, 2000000, 500000) == A(6500000)
    assert dividends_taxable(100, 0, 500) == 0


def test_claim_assignment_fork_r10():
    from nk.ipn.ip_income import claim_assignment_gain
    assert claim_assignment_gain(950_000, 1_000_000, 600_000) == 0
    assert claim_assignment_gain(950_000, 1_000_000, 600_000, variant='B') == 350_000


def test_distribution_dividend_art13_p4():
    from nk.ipn.other import distribution_dividend as d
    assert d(10_000_000, 1_000_000, 'stake', original_cost=1_000_000) == 9_000_000       # К-1.10: первоначальная стоимость доли обязательна
    assert d(10_000_000, 1_000_000, 'stake', additional_contributions=5_000_000, original_cost=2_000_000) == 8_000_000
    assert d(10_000_000, 1_000_000, 'shares', extra_paid_capital=500_000) == 8_500_000
    assert d(5_000_000, 0, 'advocate', advocate_transferred=2_000_000) == 3_000_000
    assert d(1_000_000, 3_000_000, 'shares') == 0


def test_private_practice_taxable_with_deductions():
    from nk.ipn.other import private_practice_taxable, ipn_private_practice
    assert private_practice_taxable(1_557_000.0) == 0.0                       # ниже базового вычета 360 МРП
    assert private_practice_taxable(3_114_000.0, 362_400.0) == 3_114_000.0 - 362_400.0 - 1_557_000.0
    assert ipn_private_practice(private_practice_taxable(3_114_000.0, 362_400.0)) == 107_514.0


def test_k1_10_distribution_dividend_stake_cap_13_p4():
    """К-1.10. НК ст. 13 п. 4 (sources/nk/st_0013.txt, строка 30), Су для доли участия: «размер оплаченного уставного капитала, приходящийся на долю
    участия, на которую осуществляется распределение имущества, с учетом дополнительных взносов участника юридического лица в имущество такого
    юридического лица и увеличения размера уставного капитала за счет собственного капитала юридического лица, но не более первоначальной стоимости
    такой доли участия, в порядке, определяемом настоящим Кодексом, у участника, в пользу которого осуществляется распределение имущества». Государственный
    текст (sources/nk2025_kaz.txt, строка 235): «... бірақ осы Кодексте айқындалатын тәртіппен осындай қатысу үлесінің бастапқы құнынан аспайтын мөлшері».
    Пример: при ликвидации участник получает имущество 10 000 000 (Сп), оплаченный капитал на долю 1 000 000, доля куплена за 400 000:
    Су = min(1 000 000; 400 000) = 400 000, Д = 9 600 000. До правки вызов без первоначальной стоимости молча давал 9 000 000 (предел не применялся);
    теперь для доли первоначальная стоимость обязательна."""
    import pytest
    from nk.ipn.other import distribution_dividend as d
    assert d(10_000_000, 1_000_000, 'stake', original_cost=400_000) == 9_600_000
    assert d(10_000_000, 1_000_000, 'stake', original_cost=1_000_000) == 9_000_000        # предел равен капиталу
    assert d(10_000_000, 1_000_000, 'stake', original_cost=5_000_000) == 9_000_000        # предел не связывает
    assert d(10_000_000, 1_000_000, 'stake', additional_contributions=200_000, capital_increase=300_000, original_cost=1_100_000) == 8_900_000
    with pytest.raises(ValueError):
        d(10_000_000, 1_000_000, 'stake')
    with pytest.raises(ValueError):
        d(10_000_000, 1_000_000, 'stake', additional_contributions=200_000, original_cost=None)
    # акции и партнёр адвокатской конторы: предела в тексте нет, первоначальная стоимость не нужна
    assert d(10_000_000, 1_000_000, 'shares') == 9_000_000 and d(10_000_000, 1_000_000) == 9_000_000
    assert d(5_000_000, 0, 'advocate', advocate_transferred=2_000_000) == 3_000_000
