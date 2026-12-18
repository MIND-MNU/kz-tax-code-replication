from nk.analysis.forma_880 import fee_law, fee_form_880_01, fee_form_880_02

F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()


def test_n35_34_mining_without_meter_rate_25_missing_in_forms_880():
    """В3-72: 1 000 кВт, 2 184 часа: закон 54 600 000, форма 880.01 4 368 000, форма 880.02 2 184 000."""
    assert fee_law(1000, 2184) == 54_600_000
    assert fee_form_880_01(1000, 2184) == 4_368_000
    assert fee_form_880_02(1000, 2184) == 2_184_000
    assert fee_law(1000, 2184, renewable=True) == 54_600_000   # Р2-3-8, вариант А: ч. 2 п. 2 приоритет
    assert 'предусмотренная пунктом 1 статьи 659' in F and 'предусмотренная пунктом 2 статьи 659' in F
    assert '25 теңге' not in F[F.index('Расчет платы за цифровой майнинг, исчисленной цифровым майнером, при осуществлении'):][:4000]
    T = open('sources/nk/st_0659.txt', encoding='utf-8').read()
    assert 'ставке 25 теңге' in T and 'круглосуточного потребления максимальной мощности' in T
