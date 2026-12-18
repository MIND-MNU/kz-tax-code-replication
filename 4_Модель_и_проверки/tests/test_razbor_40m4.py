"""11.40м4: разбор пометок модели № 203-269; проверка цифр Н3.8-11...13 и цитат норм."""
import pytest

from nk.social.contrib import platform_executor_net


def _t(path):
    return open(path, encoding="utf8").read()


def test_platform_burden_variants():
    a = platform_executor_net(1_000_000, 'A')
    b = platform_executor_net(1_000_000, 'B')
    assert a == {'executor_net': pytest.approx(974_050), 'operator_cost': 0.0}
    assert b['executor_net'] == pytest.approx(990_000)
    assert b['operator_cost'] == pytest.approx(15_950)
    assert b['executor_net'] - a['executor_net'] == pytest.approx(15_950)
    with pytest.raises(ValueError):
        platform_executor_net(1, 'C')


def test_st237_arithmetic():
    pm = 50_851
    assigned = round(0.92 * pm, 2)
    assert assigned == 46_782.92
    assert round(0.3 * assigned, 2) == 14_034.88
    assert round(pm - assigned, 2) == 4_068.08
    assert "50 851" in _t("sources/budget2026_rus.txt")
    # Г3-49, А3-69: получатель и центр вместе (психоневрологический центр и обычный центр)
    assert round(pm + 0.7 * assigned, 2) == 83_599.04
    assert round((pm + 0.7 * assigned) / assigned, 3) == 1.787
    a2 = round(1.70 * pm, 2)
    assert a2 == 86_446.70 and round(0.7 * a2, 2) == 60_512.69
    assert round(pm + 0.7 * a2, 2) == 111_363.69 and round((pm + 0.7 * a2) / a2, 3) == 1.288


def test_st840_two_dates():
    t = _t("sources/nk/st_0840.txt")
    assert "автоматически 1 марта 2026 года" in t
    assert "является дата введения в действие настоящего Кодекса" in t
    assert "вводится в действие с 1 января 2026 года" in _t("sources/nk/st_0848.txt")
    assert 31 + 28 == 59


def test_st102_1_wording():
    t = _t("sources/social/st_102_1.txt")
    assert "удержание и перечисление удержанных сумм" in t
    assert "подлежащих уплате Оператором за исполнителей" in t


def test_st236_p5_cap_vs_p2():
    """Н3.8-14 (А3-68): предел п. 5 (2,92 ПМ) ниже предела п. 2 (3,00 ПМ) при шести и более членах."""
    pm = 50_851
    assert "не более 2,92 прожиточного минимума на всех членов семьи" in _t("sources/social/st_0236.txt")
    assert round(3.00 * pm, 2) == 152_553.0
    assert round(2.92 * pm, 2) == 148_484.92
    assert round(3.00 * pm - 2.92 * pm, 2) == 4_068.08
    assert round(2.25 + 3 * 0.29, 2) == 3.12


def test_st840_not_two_dates():
    """Н3.8-11 снята (А3-68): ч. 1 день действия органа, ч. 2 дата, с которой снятие действует."""
    n = _t("docs/v3/nahodki.md")
    assert "## Н3.8-11. СНЯТА" in n
