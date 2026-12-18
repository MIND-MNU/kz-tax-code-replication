"""Тесты НК ст. 335 п. 5-8."""
import pytest
from nk.kpn2 import cfc_reductions as r


def test_reductions():
    assert r.reduction_by_income_share(1000, 200, 1000) == 200 and r.reduction_by_income_share(1000, 200, 0) == 0
    assert r.reduction_by_included_amount(300, 1000) == 300 and r.reduction_by_included_amount(3000, 1000) == 1000
    assert r.total_reduction(1000, [(200, 1000)], [100, 50]) == 350
    assert r.total_reduction(1000, [(600, 1000)], [900]) == 1000
    assert r.total_reduction(1000, [(200, 1000)], [100], haven_registered=True) == 0


def test_period_currency_coefficients():
    assert r.period_adjustment(1200, 2400, 6, 6, 12) == 1800
    with pytest.raises(ValueError):      # было 0 (прибыль двух периодов пропадала молча), по норме НП(СН)3 знаменатель и нулём не бывает (ст. 335 п. 6)
        r.period_adjustment(1, 1, 1, 1, 0)
    assert r.to_tenge_average(1000, [500, 520]) == 510_000 and r.to_tenge_average(1000, []) == 0
    assert r.direct_coefficient(30) == 0.3 and r.indirect_coefficient([50, 40]) == pytest.approx(0.2) and r.indirect_coefficient([]) == 1.0
    assert r.constructive_coefficient(0.3, 0.1) == pytest.approx(0.4)
    assert r.constructive_coefficient(0.3, 0.1, 0.2, True, 2) == pytest.approx(0.6) and r.constructive_coefficient(0.3, 0.1, 0.2, False, 2) == pytest.approx(0.4)
    with pytest.raises(ValueError):
        r.constructive_coefficient(0, 0, order=3)


def test_335_p5_pp1_and_p8_consent_b2_8():
    from nk.kpn2 import cfc_reductions as r
    assert r.reduction_by_branch_income(1000, 300, 1000, 200, 0.20) == 200
    assert r.reduction_by_branch_income(1000, 300, 1000, 200, 0.10) == 0
    assert r.constructive_coefficient(0.2, 0.0, 0.1, True, order=2, relative_adult=True, written_consent=False) == 0.2
    assert r.constructive_coefficient(0.2, 0.0, 0.1, True, order=2, relative_adult=True, written_consent=True) == pytest.approx(0.3)
    assert r.constructive_coefficient(0.2, 0.0, 0.1, True, order=2) == pytest.approx(0.3)      # несовершеннолетний


def test_group_dividends_p5_p10_no_double():
    """Ж2-27, Р2-3-27: Пдн 3 000 000, дивиденды группы 1 000 000."""
    f = r.group_dividends_reduction
    assert f(3_000_000, p5_amount=1_000_000, p10_amount=0) == 0
    assert f(3_000_000, p5_amount=1_000_000, p10_amount=1_000_000, same_dividends=True, p10_condition_met=True) == 1_000_000
    assert f(3_000_000, p5_amount=1_000_000, p10_amount=1_000_000, same_dividends=False, p10_condition_met=True) == 1_000_000
    assert f(3_000_000, p5_amount=1_000_000, p10_amount=1_000_000, reading="B", p5_condition_met=True, p10_condition_met=True) == 2_000_000
    assert f(3_000_000, p5_amount=1_000_000, reading="B", p5_condition_met=True) == 1_000_000
    assert f(3_000_000, p5_amount=1_000_000, reading="B", p5_condition_met=False) == 0
    assert f(3_000_000, 1_000_000, 1_000_000, reading="B", p5_condition_met=True, same_dividends=True) == 1_000_000
    assert (3_000_000 - f(3_000_000, p10_amount=1_000_000, p10_condition_met=True)) * 0.20 == 400_000
    # А2-65: вариант Б по умолчанию, условие выполнено (дивиденды из прибыли КИК, обложенной в РК, через члена группы не КИК): П = 2 000 000, КПН 400 000
    assert (3_000_000 - f(3_000_000, p5_amount=1_000_000, p5_condition_met=True)) * 0.20 == 400_000
    assert (3_000_000 - f(3_000_000, p5_amount=0)) * 0.20 == 600_000
    # А2-65 п. 3 (Р2-3-28): буквально пп. 5) и пп. 10) складываются (П = 1 000 000, КПН 200 000), по смыслу один раз (КПН 400 000)
    assert (3_000_000 - f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True, p10_condition_met=True)) * 0.20 == 200_000
    assert (3_000_000 - f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True, same_dividends=True)) * 0.20 == 400_000
    assert f(3_000_000, p5_amount=1_000_000, reading="A", p5_condition_met=True) == 0
    with pytest.raises(ValueError):
        f(1, reading="C")


def test_k1_12_group_dividends_p10_condition():
    """К-1.12: НК ст. 335 п. 5 пп. 10) ч. 2: уменьшение по пп. 10) только если прибыль КИК включает такие дивиденды, полученные из источников в РК,
    обложенные КПН у источника выплаты и (или) не подлежавшие обложению по пп. 7) ст. 681 (оба текста). Пример находки Н2.3-37: числа прежние при названном факте."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    rus = (root / 'sources/nk/st_0335.txt').read_text(encoding='utf-8').splitlines()[70]
    assert rus.startswith('10) сумма дивидендов, полученных контролируемой иностранной компанией от иностранной компании, входящих в единую организационную структуру консолидированной группы.')
    assert ('При этом финансовая прибыль такой контролируемой иностранной компании должна включать такие дивиденды, полученные из источников Республики Казахстан, '
            'которые ранее обложены в Республике Казахстан корпоративным подоходным налогом у источника выплаты и (или) не подлежали налогообложению корпоративным '
            'подоходным налогом у источника выплаты согласно подпункту 7) статьи 681 настоящего Кодекса.') in rus
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()[5935]
    assert kaz.startswith('10) шоғырландырылған топтың біртұтас ұйымдық құрылымына кіретін бақыланатын шетелдік компания шетелдік компаниядан алған дивидендтердің сомасы.')
    assert ('Бұл ретте осындай бақыланатын шетелдік компанияның қаржылық пайдасы Қазақстан Республикасындағы көздерден алынған, бұрын Қазақстан Республикасында '
            'төлем көзінен корпоративтік табыс салығы салынған және (немесе) осы Кодекстің 681-бабының 7) тармақшасына сәйкес төлем көзінен корпоративтік табыс '
            'салығын салуға жатпаған дивидендтерді қамтуға тиіс.') in kaz
    f = r.group_dividends_reduction
    # факт не назван (умолчание): уменьшения по пп. 10) нет; раньше было 1 000 000 при любых дивидендах группы
    assert f(3_000_000, p10_amount=1_000_000) == 0 == f(3_000_000, p10_amount=1_000_000, p10_condition_met=False)
    assert f(3_000_000, p10_amount=1_000_000, p10_condition_met=True) == 1_000_000
    assert f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True) == 1_000_000                       # только пп. 5)
    assert f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True, same_dividends=True) == 1_000_000
    for rd in ('A', 'B'):
        assert f(3_000_000, 1_000_000, 1_000_000, reading=rd) == 0                                      # ни одно условие не названо
    # пример Н2.3-37 пересчётом ядром: 600 000 без уменьшений, 400 000 при одном, 200 000 при буквальном сложении (оба условия выполнены)
    kpn = lambda u: round((3_000_000 - u) * 0.20)
    assert kpn(f(3_000_000)) == 600_000
    assert kpn(f(3_000_000, p10_amount=1_000_000, p10_condition_met=True)) == 400_000 == kpn(f(3_000_000, p5_amount=1_000_000, p5_condition_met=True))
    assert kpn(f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True, p10_condition_met=True)) == 200_000
    assert kpn(f(3_000_000, 1_000_000, 1_000_000, p5_condition_met=True, p10_condition_met=True, same_dividends=True)) == 400_000
