"""В3-17 п. 12: суммы шести признаков доходов домохозяйств вне нагрузки (числа аудита 3) и потолок ИПН 10%."""
from nk.analysis import dohody_vne_nagruzki as d


def test_summy(tmp_path):
    rows = {r['признак']: r for r in d.run(tmp_path / 'x.csv')}
    assert rows['in_kind_year']['сумма_положительная'] == 30_866_359
    assert rows['insurance_payout_year']['сумма_положительная'] == 71_987_326
    assert rows['securities_result_year']['сумма_положительная'] == 30_340_003
    assert rows['derivatives_result_year']['сумма_положительная'] == 2_789_910
    assert rows['digital_gain_year']['сумма_положительная'] == 22_197_142
    assert rows['fx_gain_year']['сумма_положительная'] == 18_612_166
    assert sum(r['верхняя_граница_ИПН'] for r in rows.values()) == 17_679_291
