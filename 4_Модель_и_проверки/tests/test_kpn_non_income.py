import pytest
from nk.kpn.non_income import NON_INCOME_KPN, ad_goods_income, distribution_to_participant, not_income


def test_registry_size():
    assert len(NON_INCOME_KPN) == 38


@pytest.mark.parametrize('key', sorted(NON_INCOME_KPN))
def test_not_income(key):
    assert not_income(key, 123.0) == 0.0


def test_unknown_key():
    with pytest.raises(KeyError):
        not_income('238/1/20', 1)


def test_distribution_limit():
    assert distribution_to_participant(500, 800) == (500, 0)
    assert distribution_to_participant(1000, 800) == (800, 200)


def test_ad_goods():
    assert ad_goods_income(5 * 4325, 10) == 0.0
    assert ad_goods_income(5 * 4325 + 1, 10) == (5 * 4325 + 1) * 10


def test_insurance_payout_limit_238_10():
    from nk.kpn.non_income import insurance_payout_income
    assert insurance_payout_income(1000, 1000) == (1000, 0)
    assert insurance_payout_income(1000, 600) == (600, 400)                          # превышение над уменьшением баланса: доход
    assert insurance_payout_income(1000, 600, disposal_result_244_1=100, disposal_income_244_2=50) == (750, 250)
    assert insurance_payout_income(500, 900) == (500, 0)


def test_a60_distribution_original_cost_limit():
    assert distribution_to_participant(1_000_000, 1_000_000, original_cost=300_000, kind='stake') == (300_000, 700_000)


def test_a4_57_distribution_stake_needs_original_cost():
    """А4-57 п. 3: НК ст. 238 п. 1 пп. 2): у доли участия предел первоначальной стоимости есть всегда (оба текста), у акций его нет."""
    import pytest
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    rus = (root / 'sources/nk/st_0238.txt').read_text(encoding='utf-8').splitlines()
    assert rus[8].startswith('размера оплаченного уставного капитала, приходящегося на количество акций') and 'первоначальной стоимости' not in rus[8]
    assert 'приходящегося на долю участия' in rus[9]
    assert 'но не более первоначальной стоимости такой доли участия, определяемой в порядке, предусмотренном пунктом 3 статьи 251 настоящего Кодекса' in rus[9]
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()[4140]
    assert 'қатысу үлесіне тура келетін төленген жарғылық капиталдың мөлшері, бірақ' in kaz and '251-бабының 3-тармағында' in kaz and 'бастапқы құн' in kaz
    # акции (умолчание): предел только оплаченный капитал; прежние вызовы без первоначальной стоимости дают то же
    assert distribution_to_participant(10_000_000, 1_000_000) == (1_000_000, 9_000_000) == distribution_to_participant(10_000_000, 1_000_000, kind='shares')
    # доля: без первоначальной стоимости числа нет (было (1 000 000, 9 000 000) при любой стоимости)
    with pytest.raises(ValueError):
        distribution_to_participant(10_000_000, 1_000_000, kind='stake')
    assert distribution_to_participant(10_000_000, 1_000_000, original_cost=400_000, kind='stake') == (400_000, 9_600_000)
    assert distribution_to_participant(10_000_000, 1_000_000, original_cost=5_000_000, kind='stake') == (1_000_000, 9_000_000)   # предел не связывает
    with pytest.raises(ValueError):                    # первоначальная стоимость задана, а вид участия акции: предела стоимости у акций в норме нет
        distribution_to_participant(10_000_000, 1_000_000, original_cost=400_000)
    with pytest.raises(ValueError):
        distribution_to_participant(10_000_000, 1_000_000, kind='other')


def test_a60b_conditions_limits_outside():
    from nk.kpn.non_income import OUTSIDE_MODEL, CONDITIONS
    assert not_income('238/1/11', 100, condition_met=False) == 100
    assert not_income('238/1/11', 100) == 0
    assert not_income('238/2/3', 100, limit=60) == 40
    assert not_income('238/1/14', 100, condition_met=False) == 0 and '238/1/14' in OUTSIDE_MODEL
    assert set(CONDITIONS) <= set(NON_INCOME_KPN)


def test_not_income_sunset_2029():
    assert not_income('238/1/19', 500.0, year=2028) == 0.0
    assert not_income('238/1/19', 500.0, year=2029) == 500.0
    assert not_income('238/2/16', 500.0, year=2029) == 500.0


def test_k1_1_not_income_sunset_2030():
    """К-1.1. НК ст. 848 п. 2 пп. 4) (sources/nk/st_0848.txt, строка 9): «подпункт 18) пункта 1 статьи 238, пункты 3, 4 и 5 статьи 320, часть шестая
    пункта 1 статьи 323, подпункт 32) статьи 668 действуют до 1 января 2030 года». Государственный текст (sources/nk2025_kaz.txt, строка 17918):
    «238-баптың 1-тармағының 18) тармақшасы ... 2030 жылғы 1 қаңтарға дейін қолданылады». Неустойка 1 000 000 тг, присуждённая бывшему банку
    (ст. 238 п. 1 пп. 18)): за 2029 год не доход, за 2030 год доход 1 000 000 (КПН 20%: 200 000). До правки за 2030 год функция давала 0."""
    from nk.core.sunset import SUNSET
    assert SUNSET['238/1/18'] == 2030
    assert not_income('238/1/18', 1_000_000.0, year=2029) == 0.0
    assert not_income('238/1/18', 1_000_000.0, year=2030) == 1_000_000.0
    assert not_income('238/1/18', 1_000_000.0, year=2031) == 1_000_000.0
    assert not_income('238/1/18', 1_000_000.0, condition_met=False, year=2029) == 1_000_000.0
    assert not_income('238/1/19', 500.0, year=2029) == 500.0 and not_income('238/1/17', 500.0, year=2035) == 0.0     # прочие виды не задеты
    # все ключи ст. 238 из таблицы сроков подключены: после срока вся сумма доход
    for k, until in SUNSET.items():
        if k in NON_INCOME_KPN:
            assert not_income(k, 100.0, year=until - 1) == 0.0 and not_income(k, 100.0, year=until) == 100.0


def test_ifrs_value_change_text_fork():
    """Н3.2-18, Р3.2-2 (Б3-40): построенное здание, купленный актив, дебиторская задолженность по 10 000 000 тг; КПН 20%."""
    from nk.kpn.non_income import ifrs_value_change_income as f
    A = 10_000_000
    assert f(A, 'rus') == 0 and f(A, 'kaz') == A                                                       # актив, созданный ТОО
    assert f(A, 'rus', asset_from_other_person=True) == 0 and f(A, 'kaz', asset_from_other_person=True) == 0   # купленный актив: расхождения нет
    both = dict(income_from_other_person=True, asset_from_other_person=True)                          # дебиторская задолженность
    assert f(A, 'rus', **both) == A and f(A, 'kaz', **both) == 0
    assert 0.20 * (f(A, 'kaz') - f(A, 'rus')) == 2_000_000 and 0.20 * (f(A, 'rus', **both) - f(A, 'kaz', **both)) == 2_000_000


def test_e4_22_not_income_limits_238_p1_pp2_6_10():
    """Е4-22 п. 1 (аудитор 5). НК ст. 238 п. 1 (sources/nk/st_0238.txt): пп. 2) (строка 8): «Положение настоящего подпункта применяется в пределах:»
    (строка 9: «размера оплаченного уставного капитала, приходящегося на количество акций, на которые осуществляется распределение имущества, ...»);
    пп. 6) (строка 14): «стоимость безвозмездно полученного в рекламных целях товара (в том числе в виде дарения), если стоимость единицы такого товара
    не превышает 5-кратный размер месячного расчетного показателя, действующего на дату такого получения товара»; пп. 10) (строка 21): «полученная
    страховая выплата в пределах суммы, на которую произведено уменьшение стоимостного баланса группы в соответствии с пунктом 12 статьи 279 настоящего
    Кодекса, ...». Государственный текст (sources/nk2025_kaz.txt): пп. 2) строки 4139-4141 («Осы тармақшаның ережесі: ... шегінде қолданылады»), пп. 6)
    строка 4145 («... 5 еселенген мөлшерінен аспаса»), пп. 10) строка 4152 («... топтың құндық балансын азайту жүргізілген сома шегінде алынған
    сақтандыру төлемі»). Пример аудитора: страховая выплата 1 000 000, уменьшение стоимостного баланса 400 000: доход 600 000 (до правки 0)."""
    from nk.kpn.non_income import CONDITIONS, LIMIT_KEYS_238, insurance_payout_income
    assert {'238/1/2', '238/1/6', '238/1/10'} <= set(CONDITIONS) and {'238/1/2', '238/1/10'} <= set(LIMIT_KEYS_238)
    assert not_income('238/1/10', 1_000_000, limit=400_000) == 600_000 == insurance_payout_income(1_000_000, 400_000)[1]
    assert not_income('238/1/10', 1_000_000, limit=1_000_000) == 0 and not_income('238/1/10', 1_000_000) == 0     # предел не задан: прежнее умолчание
    # пп. 2): имущество 1 000 000 при оплаченном капитале на долю 800 000: превышение 200 000 доход, как distribution_to_participant
    assert not_income('238/1/2', 1_000_000, limit=800_000) == 200_000 == distribution_to_participant(1_000_000, 800_000)[1]
    # пп. 6): единица рекламного товара дороже 5 МРП (5 x 4 325 = 21 625): вся стоимость доход, как ad_goods_income
    assert not_income('238/1/6', 216_260, condition_met=False) == 216_260 == ad_goods_income(21_626, 10)
    assert not_income('238/1/6', 216_250, condition_met=True) == 0 == ad_goods_income(21_625, 10)
