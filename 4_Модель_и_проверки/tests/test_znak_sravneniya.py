"""Знаки сравнения рядом с числом в русском и казахском текстах НК (nk/analysis/znak_sravneniya.py; Н3.5-14)."""
from nk.analysis import znak_sravneniya as Z


def test_only_st400_differs():
    d = Z.compare()
    assert [(r.статья, r.число, r.рус, r.каз) for r in d.itertuples()] == [('400', '50', 'LE', 'LT')]
    assert Z.compare('СК').empty


def test_patterns():
    assert Z.pairs('не более 50 процентов', Z.RU)[('50', 'LE')] == 1
    assert Z.pairs('50 пайыздан аз болады', Z.KZ)[('50', 'LT')] == 1
    assert Z.pairs('размер не должен превышать 150 000-кратный', Z.RU)[('150000', 'LE')] == 1
