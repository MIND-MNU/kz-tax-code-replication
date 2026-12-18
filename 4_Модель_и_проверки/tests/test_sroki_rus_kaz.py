"""Сверка сроков в русском и казахском текстах НК (nk/analysis/sroki_rus_kaz.py; Н3.5-15)."""
from nk.analysis import sroki_rus_kaz as S


def test_st687_p7_five_days_only_in_russian():
    d = S.compare()
    r = d[(d['статья'] == '687') & (d['число'] == '5') & (d['единица'] == 'день')]
    assert len(r) == 1 and r.iloc[0]['вид'] == 'только в русском'


def test_number_words():
    assert '25 календарных дней' in S.number_words('двадцати пяти календарных дней', False)
    assert '30 рабочих' in S.number_words('тридцати рабочих', False) and '60 жұмыс' in S.number_words('алпыс жұмыс', True)


def test_st56_p13_thirty_vs_ten_and_no_163_artifact():
    d = S.compare()
    r = d[(d['статья'] == '56') & (d['число'] == '30')]
    assert len(r) == 1 and r.iloc[0]['вид'] == 'только в русском'
    assert d[d['статья'].isin(['148', '163'])].empty      # «бір жүз алпыс» = 160, а не 161
    assert '160 жұмыс' in S.number_words('бір жүз алпыс жұмыс', True)
