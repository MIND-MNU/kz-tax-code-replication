"""Б3-34: «не ранее» в русском тексте и его передача в казахском (nk/analysis/ne_ranee.py)."""
from nk.analysis import ne_ranee as N


def test_ne_ranee_nk_classes():
    d = N.occurrences()
    nk = d[d.акт == 'НК']
    after = set(zip(nk[nk.класс.str.startswith('каз «кейін')].статья, nk[nk.класс.str.startswith('каз «кейін')].пункт))
    assert after == {('23', '2'), ('133', '5'), ('144', '3'), ('493', '1'), ('493', '7'), ('505', '1'), ('716', '7'), ('735', '1')}, after
    assert list(nk[nk.класс.str.startswith('каз «ерте')].статья) == ['481'] and list(nk[nk.класс.str.startswith('каз без')].статья) == ['181']
    assert len(d[d.акт == 'СК']) == 60 and d[d.акт == 'СК'].статья.nunique() == 21


def test_ne_ranee_every_row_has_group_and_conclusion():
    d = N.table()
    assert len(d) == 70 and d.группа.notna().all() and d.вывод.notna().all() and (d.вывод.str.len() > 20).all()
    assert (d.группа != 'проверить вручную').all()
    def grp(a, st, pk):
        return list(d[(d.акт == a) & (d.статья.astype(str) == st) & (d.пункт.astype(str) == pk)].группа)
    assert grp('НК', '735', '1') == ['дефект текста (Н3.2-21)'] and grp('НК', '181', '6') == ['дефект текста (Н3.2-23)']
    assert round(1e9 / 13 * 0.015) == 1153846
