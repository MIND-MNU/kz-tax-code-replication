"""Задание w_run: nk/run.py::person_regime (НК ст. 718 п. 1, п. 2 пп. 1)-3), ст. 719 п. 4).
Карточка docs/v5/pereprogon/2/nk.run__person_regime.csv. Числа выписаны по норме."""
import pytest
from nk import run


def test_status_out_of_list_raises():
    """Значение status вне перечня популяции (опечатка 'pensioner') не возвращается как есть: ValueError; 'inactive' прежнее."""
    assert run.person_regime('inactive', 500_000) == 'inactive'
    with pytest.raises(ValueError):
        run.person_regime('pensioner', 500_000)


def test_limit_by_mrp_of_year():
    """НК ст. 718 п. 2 пп. 3): 300 МРП на 1 января соответствующего года. МРП 2026 4 325: предел 1 297 500, доход 1 400 000 выше: ИП;
    МРП 4 667: предел 300 x 4 667 = 1 400 100, доход 1 400 000 не выше: самозанятый."""
    assert run.person_regime('self_employed', 1_400_000) == 'ip_simplified'
    assert run.person_regime('self_employed', 1_400_000, mrp=4_667) == 'self_employed'
    assert run.person_regime('self_employed', 1_297_500) == 'self_employed'     # ровно 300 МРП: «не превышает»


@pytest.mark.parametrize('kw', [dict(person_eligible=False), dict(activity_allowed=False), dict(has_employees=True), dict(app_used=False)])
def test_regime_conditions(kw):
    """НК ст. 718 п. 2 (гражданин РК или кандас, не ИП), пп. 1) (вид деятельности из перечня Правительства), пп. 2) (без работников),
    п. 1 и ст. 719 п. 4 (порядок: специальное мобильное приложение или самостоятельный расчёт вне сети): не выполнено, режима нет,
    по допущению В3-8 лицо считается ИП на упрощёнке. По умолчанию условия выполнены: доход 500 000 самозанятый."""
    assert run.person_regime('self_employed', 500_000) == 'self_employed'
    assert run.person_regime('self_employed', 500_000, **kw) == 'ip_simplified'
    assert run.person_regime('worker', 500_000, **kw) == 'worker'     # условия касаются только самозанятого
