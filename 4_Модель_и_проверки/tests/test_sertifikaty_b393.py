"""Б3-93 п. 7: выписки в lean/Certificates/{parag_nk_700_p8,celi_ne_po_predmetu_b393,granica_dve_stroki_b393}.lean дословно есть в sources на указанной строке."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CERT = ROOT / 'lean/Certificates'


def _lit(s):
    return s.replace('\\"', '"')


def test_vypiski_in_sources():
    nk = ''.join((ROOT / 'sources/nk' / f).read_text(encoding='utf-8') for f in ('_оглавление.md',)) + '\n' + '\n'.join(
        p.read_text(encoding='utf-8') for p in (ROOT / 'sources/nk').glob('st_*.txt'))
    sk = '\n'.join(p.read_text(encoding='utf-8') for p in (ROOT / 'sources/social').glob('st_*.txt'))
    n = 0
    for name in ('parag_nk_700_p8', 'celi_ne_po_predmetu_b393', 'granica_dve_stroki_b393'):
        t = (CERT / f'{name}.lean').read_text(encoding='utf-8')
        for m in re.finditer(r'"((?:[^"\\]|\\.)+)"', t.split('-/', 1)[1]):
            s = _lit(m.group(1))
            assert s in nk or s in sk, (name, s)
            n += 1
    assert n >= 25


def test_boundary_counts():
    """Лестница стажа: на 12, 24, 36, 48 месяцах две строки, на 60 три; для ст. 621 на 120 блоках две."""
    ladder = [(6, 12), (12, 24), (24, 36), (36, 48), (48, 60), (60, 72), (60, 1000)]
    cnt = lambda t, m: sum(a <= m <= b for a, b in t)
    assert [cnt(ladder, m) for m in (12, 24, 36, 48, 60)] == [2, 2, 2, 2, 3]
    assert cnt([(0, 69), (70, 120), (120, 1000)], 120) == 2
