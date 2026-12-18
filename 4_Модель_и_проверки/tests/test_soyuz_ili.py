"""Б3-31: «(или)» / «(немесе)» без «и» / «және» перед скобкой (nk/analysis/soyuz_ili.py)."""
from nk.analysis import soyuz_ili as S


def test_orphan_or_known_set():
    got = set(S.orphan_or())
    assert got == {('рус', '65', 'зачета'), ('каз', '65', 'жатқызу'), ('рус', '91', 'приостановлении'), ('каз', '91', 'тұру'), ('рус', '117', 'приостановлении'),
                   ('рус', '554', 'ЕАЭС'), ('каз', '554', 'заңнамасында'), ('каз', '667', 'цифрлық')}, got


def test_b3_39_baseline_rows_and_other_acts():
    """Б3-39: 5 строк baseline (НК ст. 65, 91, 117, 554 рус; ст. 667 каз); в СК и ОСМС «(или)» без «и» нет."""
    from nk.analysis import tekst
    d = tekst.check_orphan_or()
    assert sorted(d['откуда']) == ['НК ст. 117 (рус)', 'НК ст. 554 (рус)', 'НК ст. 65 (рус)', 'НК ст. 667 (каз)', 'НК ст. 91 (рус)']
    assert not d['откуда'].str.startswith(('СК', 'ОСМС')).any()
