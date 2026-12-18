import pytest
from nk.kpn import deduct_other as O


def test_basic():
    assert O.rnd_deduction(100, True, 30, science_notification=True) == 70 and O.rnd_deduction(100, False, science_notification=True) == 0
    assert O.wage_deduction(1000, 300, 50) == 750
    assert O.fx_loss_deduction(80, 30) == 50 and O.fx_loss_deduction(10, 30) == 0
    assert O.taxes_deduction(100, 80) == 80 and O.taxes_deduction(100, 150) == 100
    assert O.taxes_deduction(100, 150, 'windfall_tax') == 0 and O.taxes_deduction(1, 1, 'low_tax_jurisdiction_taxes') == 0


def test_reconstruction_and_subsequent():
    assert O.is_reconstruction(True, 3.1, True)
    assert not O.is_reconstruction(True, 3.0, True) and not O.is_reconstruction(False, 5, True) and not O.is_reconstruction(True, 5, False)
    assert O.subsequent_expense_deduction(100) == 100
    assert O.subsequent_expense_deduction(100, in_fixed_assets_group=True) == 0
    assert O.subsequent_expense_deduction(100, under_construction=True) == 0


def test_preferences():
    assert O.preferences_available()
    for flag in ('astana_hub', 'mfc', 'excise_alcohol_tobacco', 'special_regime'):
        assert not O.preferences_available(**{flag: True})
    assert not O.preferences_available(legal_entity_kz=False)
    assert O.preference_deduction(1000, 'after') == 1000 and O.preference_deduction(1000, 'before', 400) == 400
    assert O.preference_cancellation({2026: 100, 2027: 50}) == {2026: -100, 2027: -50}
    with pytest.raises(ValueError):
        O.preference_deduction(1, 'x')


def test_286_287_288():
    assert O.non_deductible('over_norm', 150, 100) == 50 and O.non_deductible('over_norm', 50, 100) == 0
    assert O.non_deductible('fictitious', 70) == 70
    assert O.exclusion_of_prior_expenses({'a': 5, 'b': 7}) == 12
    assert O.deduction_adjustment(100, -150) == -100 and O.deduction_adjustment(100, 20) == 20


def test_landfill():
    assert O.landfill_fund_deduction(100, 40, 0) == 140
    assert O.landfill_fund_deduction(100, 100, 60) == 140
    assert O.landfill_fund_deduction(100, 50, 50) == 100


def test_a72_preference_object():
    from nk.kpn.deduct_other import preference_object_eligible, control_period_end, preference_cancellation
    assert preference_object_eligible('building')
    assert not preference_object_eligible('land')
    assert not preference_object_eligible('building', in_kz=False)
    assert preference_object_eligible('machine', in_kz=False)
    assert not preference_object_eligible('equipment', subsoil_contract=True)
    assert control_period_end(2026) == 2029 and control_period_end(2026, 5) == 2031
    assert preference_cancellation({2026: 100}, violation_year=2030, recognition_year=2026) == {}
    assert preference_cancellation({2026: 100}, violation_year=2028, recognition_year=2026) == {2026: -100}


def test_a73_non_deductible_exceptions():
    assert O.non_deductible('budget_penalty', 500_000, public_procurement=True) == 0
    assert O.non_deductible('budget_penalty', 500_000) == 500_000
    assert O.non_deductible('reserve_fund', 10, reserve_per_268_301_323=True) == 0
    assert O.non_deductible('leased_out_assets_book', 7) == 7
    import pytest
    with pytest.raises(KeyError):
        O.non_deductible('x', 1)


def test_rnd_269_science_notification():
    """НК ст. 269 п. 1 ч. 1: вычет «при наличии уведомлений уполномоченного органа в области науки»; ч. 2: основание (отчёт, документы, акты)."""
    assert O.rnd_deduction(1_000_000, True, 200_000, science_notification=True) == 800_000
    assert O.rnd_deduction(1_000_000, True, 200_000, science_notification=False) == 0      # уведомления нет: вычета нет при любых документах
    assert O.rnd_deduction(1_000_000, False, science_notification=True) == 0               # уведомление есть, основания ч. 2 нет
    assert O.rnd_deduction(100, True, 150, science_notification=True) == 0                 # капитальные расходы больше суммы
    with pytest.raises(ValueError):
        O.rnd_deduction(1_000_000)                                                         # факт уведомления по умолчанию не подставляется
    for note in (True, False):
        for docs in (True, False):
            assert O.rnd_deduction(500, docs, 100, science_notification=note) == O.rnd_deduction_3vl(500, note, docs, fixed_asset_part=100)


def test_ip_rights_269_p2():
    """НК ст. 269 п. 2 (sources/nk/st_0269.txt, строки 6-7): право приобретено «у высших учебных заведений, научных организаций, автономных организаций
    образования, стартап-компаний по лицензионному договору или договору уступки исключительного права, направленных на их дальнейшую
    коммерциализацию»; основание: договор, «зарегистрированный уполномоченным государственным органом»."""
    for seller in O.IP_SELLERS_269:
        for contract in O.IP_CONTRACTS_269:
            assert O.ip_rights_deduction(5_000_000, seller, contract, True, True) == 5_000_000
            assert O.ip_rights_deduction(5_000_000, seller, contract, False, True) == 0        # договор не зарегистрирован
            assert O.ip_rights_deduction(5_000_000, seller, contract, True, False) == 0        # не для коммерциализации
    assert O.ip_rights_deduction(5_000_000, 'other_company', 'license', True, True) == 0       # продавец не из перечня ч. 1
    assert O.ip_rights_deduction(5_000_000, 'startup', 'sale', True, True) == 0                # иной договор
    assert O.ip_rights_deduction(-1, 'startup', 'license', True, True) == 0
    with pytest.raises(TypeError):
        O.ip_rights_deduction(5_000_000, 'startup', 'license')                                  # факты по умолчанию не подставляются


def test_science_center_269_p3():
    """НК ст. 269 п. 3 (sources/nk/st_0269.txt, строка 8): «финансирование создания научных центров при исследовательских университетах относится на
    вычеты при наличии уведомления уполномоченного органа в области науки о создании научного центра»; оговорка «Если иное не предусмотрено
    статьей 302 настоящего Кодекса»."""
    assert O.science_center_financing_deduction(10_000_000, True, True, False) == 10_000_000
    assert O.science_center_financing_deduction(10_000_000, True, False, False) == 0            # уведомления о создании центра нет
    assert O.science_center_financing_deduction(10_000_000, False, True, False) == 0            # центр не при исследовательском университете
    assert O.science_center_financing_deduction(10_000_000, True, True, True) == 0              # расходы идут по ст. 302: по п. 3 ст. 269 не вычитаются
    with pytest.raises(TypeError):
        O.science_center_financing_deduction(10_000_000, True)


def test_a4_58_science_center_302_obe_vetki():
    """Развилка Р3.9-269-1 (А4-58), пример находки Н3.9-269-1. НК ст. 269 п. 3 (sources/nk/st_0269.txt, строка 8): «Если иное не предусмотрено
    статьей 302 настоящего Кодекса, финансирование создания научных центров при исследовательских университетах относится на вычеты»; ст. 302 п. 2
    (sources/nk/st_0302.txt, строки 6-8): «сумма, равная 1 проценту от совокупного годового дохода по контрактной деятельности по итогам налогового
    периода, предшествующего отчетному налоговому периоду,» «минус» «расходы, отнесенные на вычеты в соответствии со статьей 269 настоящего
    Кодекса, в отчетном налоговом периоде.» Чтение задаёт вызывающий признаком art302_applies; предел считает nk/kpn2/subsoil.py::research_deduction."""
    from nk.kpn2.subsoil import research_deduction
    sgd_prev, paid = 10_000_000_000, 150_000_000
    # вариант А: ст. 302 иного о научных центрах не предусматривает: вычет по ст. 269 п. 3 полностью, предел ст. 302 п. 2 для прочих расходов обнулён
    a_269 = O.science_center_financing_deduction(paid, True, True, art302_applies=False)
    assert a_269 == 150_000_000
    assert research_deduction(1_000_000_000, sgd_prev, a_269) == 0
    # вариант Б: для недропользователя действует ст. 302: по ст. 269 п. 3 ноль, по ст. 302 в пределе 1 процента
    b_269 = O.science_center_financing_deduction(paid, True, True, art302_applies=True)
    assert b_269 == 0
    b_302 = research_deduction(paid, sgd_prev, b_269)
    assert b_302 == 100_000_000
    assert a_269 - (b_269 + b_302) == 50_000_000 and round(0.20 * (a_269 - b_302)) == 10_000_000       # КПН 20% (ст. 357 п. 2 пп. 5))
