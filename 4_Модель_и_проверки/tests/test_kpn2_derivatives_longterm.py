"""Тесты НК ст. 289-296."""
from datetime import date
import pytest
from nk.kpn2 import derivatives as d, longterm as l


def test_289_regimes():
    assert d.purpose_regime('hedging') == 'art292' and d.purpose_regime('delivery') == 'art293' and d.purpose_regime('other') == 'art289_p4'
    with pytest.raises(ValueError):
        d.purpose_regime('x')
    r = d.other_purpose_income([100, 50], [30], 20)
    assert r == {'income': 100.0, 'loss_carry': 0.0}
    assert d.other_purpose_income([10], [30], 5) == {'income': 0.0, 'loss_carry': 25.0}


def test_290_291():
    assert d.derivative_result(150, 100) == 50 and d.derivative_result(100, 150) == -50
    assert d.recognition_day('ordinary') == 'execution_termination_or_offsetting_deal' and d.recognition_day('long_term') == 'each_tax_period'
    assert d.is_long_term(13, False) and not d.is_long_term(12, False) and d.is_long_term(6, True) and not d.is_long_term(13, False, False)
    assert not d.is_long_term(6, True, swap_term_condition_applies=True) and d.is_long_term(13, True, swap_term_condition_applies=True)
    assert d.long_term_period_income(80, 50) == 30 and d.long_term_period_income(40, 50) == 0
    assert d.long_term_period_loss(40, 50) == 10 and d.long_term_period_loss(80, 50) == 0


def test_292_293():
    assert d.hedging_result_recognition(True, 2027, 2026) == 2027 and d.hedging_result_recognition(False, 2027, 2026) == 2026
    assert d.hedge_documented(True, True, True) and not d.hedge_documented(False, True, True) and not d.hedge_documented(True, False, True) and not d.hedge_documented(True, True, False)
    assert d.delivery_derivative_split(1000, 70, 20) == {'derivative_result': 50, 'underlying': 1000}


def test_294():
    assert l.is_long_term_contract(True, 13) and not l.is_long_term_contract(True, 12) and not l.is_long_term_contract(False, 24)
    assert l.contract_end_date(date(2027, 5, 1), date(2027, 7, 1)) == date(2027, 7, 1) and l.contract_end_date(None, None) is None
    assert l.chosen_method('completion') == 'completion' and l.chosen_method(None) == 'actual' and l.chosen_method('x') == 'actual'
    assert l.deductible_costs(500, 100) == 500
    assert l.apply_changes(10, 5) == (10, 5)


def test_295():
    r = l.actual_method_income(300, 400, 1000, 0)
    assert r == {'income': 400, 'capped': False}                      # не менее расходов
    assert l.actual_method_income(300, 100, 1000, 500) == {'income': 300, 'capped': False}
    assert l.actual_method_income(600, 100, 1000, 700) == {'income': 300, 'capped': True}     # превышение: разница 1000 - 700
    assert l.actual_method_income(600, 100, 1000, 1000) == {'income': 0, 'capped': True}      # последующие периоды: 0


def test_296():
    assert l.completion_share(400, 600) == pytest.approx(0.4) and l.completion_share(400, 600, last_period=True) == 1.0 and l.completion_share(0, 0) == 0
    assert l.completion_method_income(1_000_000_000, 0.4, 300_000_000) == 100_000_000
    assert l.completion_method_income(1_000_000_000, 1.0, 900_000_000) == 100_000_000
    assert l.completion_method_income(1_000_000_000, 0.3, 400_000_000) == -100_000_000


def test_k1_15_swap_291_obe_vetki():
    """К-1.15, развилка Р2-3-5. НК ст. 291 п. 1 (sources/nk/st_0291.txt, строка 2): два определения соединены союзом «и» и относятся к одному слову:
    либо оба только к «иному» инструменту (вариант А, так в государственном тексте, sources/nk2025_kaz.txt, строка 5186), либо оба и к свопу (вариант Б)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    rus = (root / 'sources/nk/st_0291.txt').read_text(encoding='utf-8').splitlines()[1]
    q_rus = ('Доход по свопу, а также иному производному финансовому инструменту, срок действия которого превышает двенадцать месяцев со дня его заключения '
             'и исполнение которого предусматривает осуществление платежей до окончания срока действия финансового инструмента, размер которых зависит от '
             'изменения цены, курса валюты, показателей процентных ставок, индексов и иного установленного таким производным финансовым инструментом показателя, '
             'определяется как превышение поступлений над расходами с учетом положений, установленных настоящей статьей.')
    assert rus == '1. ' + q_rus
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()[5185]
    q_kaz = ('Своп бойынша, сондай-ақ қолданылу мерзімі жасалған күнінен бастап он екі айдан асатын және орындалуы қаржы құралының қолданылу мерзімі '
             'аяқталғанға дейін мөлшерлері бағаның, валюта бағамының, пайыздық мөлшерлемелер көрсеткіштерінің, индекстердің және осындай туынды қаржы құралы '
             'белгілеген өзге де көрсеткіштің өзгеруіне байланысты болатын төлемдерді жүзеге асыруды көздейтін өзге туынды қаржы құралы бойынша кіріс')
    assert kaz.startswith('1. ' + q_kaz)
    # в государственном тексте оба оборота стоят между «сондай-ақ» и «өзге туынды қаржы құралы»: к свопу не относятся
    assert q_kaz.index('сондай-ақ') < q_kaz.index('он екі айдан асатын және') < q_kaz.index('төлемдерді жүзеге асыруды көздейтін өзге туынды қаржы құралы')
    f = d.is_long_term
    # вариант А (по умолчанию): своп длительный без условий; было False для свопа без платежей до окончания срока
    assert f(6, True, False) and f(13, True, False) and f(6, True, True) and f(13, True, True)
    # вариант Б: оба определения относятся и к свопу
    b = dict(swap_term_condition_applies=True)
    assert not f(6, True, False, **b) and not f(13, True, False, **b) and not f(6, True, True, **b) and f(13, True, True, **b)
    # иной инструмент: оба условия в обоих вариантах, значения прежние
    for kw in ({}, b):
        assert f(13, False, True, **kw) and not f(13, False, False, **kw) and not f(6, False, True, **kw) and not f(12, False, True, **kw)
    # пример находки Н2.3-15 (валютный своп на 6 месяцев с промежуточными платежами) и сертификат N2_3_15.lean не меняются
    nah = (root / 'docs/v2/nahodki.md').read_text(encoding='utf-8')
    blok = nah[nah.index('## Н2.3-15.'):]
    blok = blok[:blok.index('\n## ', 5)]
    assert 'валютный своп на 6 месяцев с промежуточными платежами' in blok
    assert f(6, True, True) and not f(6, True, True, **b)
    cert = (root / 'lean/Certificates/nahodki/N2_3_15.lean').read_text(encoding='utf-8')
    assert 'def dlitelnyi_A (svop : Bool) (mes : Nat) : Bool := svop || decide (mes > 12)' in cert
    assert 'def dlitelnyi_B (_svop : Bool) (mes : Nat) : Bool := decide (mes > 12)' in cert
    for svop in (True, False):
        for mes in (6, 12, 13, 24):
            assert f(mes, svop, True) == (svop or mes > 12) and f(mes, svop, True, **b) == (mes > 12)       # определения сертификата (платежи есть)
    assert all(f(mes, True, False) for mes in (6, 12, 13, 24))          # своп без платежей: как чтение А сертификата («своп длительный всегда»)
    rec = (root / 'docs/v2/razvilki.md').read_text(encoding='utf-8')
    rec = rec[rec.index('## Р2-3-5.'):]
    rec = rec[:rec.index('\n## ', 5)]
    assert 'Уточнено 10.12.2026 по К-1.15' in rec and q_rus in rec and q_kaz in rec and 'при платежах до конца срока, зависящих от показателя' in rec

