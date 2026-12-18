"""В3-15, В3-18 п. 5: таблица развилка -> функция с переключателем охватывает все развилки трёх файлов, привязка только по модулю или функции из текста развилки."""
import re
from pathlib import Path

from nk.analysis.razvilki_tablica import FILES, HEAD, MANUAL, blocks, build, doc_index, modules_named

ROOT = Path(__file__).resolve().parents[1]


def test_tablica_polnaya():
    ids = []
    for f in FILES:
        for line in (ROOT / f).read_text(encoding='utf-8').splitlines():
            m = HEAD.match(line)
            if m:
                ids.append((m.group(1), f))
    rows = build()
    assert len(rows) == len(ids) >= 148
    assert len({(r[0], r[1]) for r in rows}) == len(rows)      # Р2-4-2а отдельно от Р2-4
    assert sum(1 for r in rows if r[2] == 'есть') >= 115
    assert all(r[5] for r in rows if r[2] != 'есть')            # у каждой не найденной указана причина


def test_privyazka_po_tekstu():
    text = {(rid, f): t for rid, f, t in blocks()}
    di = doc_index()
    for r in build():
        if r[2] == 'не найден':
            continue
        t = text[(r[0], r[1])]
        mods = modules_named(t)
        for item in r[3].split('; '):
            mod, rest = item.split('::')
            fn, _, par = rest.partition('(')
            par = par.rstrip(')')
            ok = mod in mods or re.search(r'(?<![\w.])' + re.escape(fn) + r'\b', t) or (par and re.search(r'\b' + re.escape(par) + r'\s*=', t))
            ok = ok or any(m == mod and f2 == fn for m, f2, _ in di.get(r[0], []))      # номер развилки назван в докстроке функции
            assert ok, (r[0], item)


def _row(rid):
    return [r for r in build() if r[0] == rid]


def test_v3_19_pyat_nazvannyh_sluchaev():
    """В3-19: функция берётся только с переключателем, имя которого стоит в тексте развилки."""
    assert 'legal.py::rate(p7_reading)' not in ' '.join(r[3] for r in _row('Р2-3-4'))
    assert 'sn.py::is_payer' not in _row('Р2-5-1')[0][3]
    assert 'plata_eco.py::rate_unit(bap_unit)' in _row('Р2-2-4')[0][3] and 'cat23_reading' not in _row('Р2-2-4')[0][3]
    assert 'director_compensation_limit(reading)' in _row('Р2-3-20')[0][3]   # В3-28 п. 2: текст называет `director_compensation_limit(reading='A')`
    assert 'tolling_work_rate(reading)' in _row('Р2-2-39')[0][3]
    assert 'excise/tax.py::rate(text)' in _row('Р3.4-4')[0][3]   # В3-28 п. 3
    assert 'director_compensation_limit(residence_reading)' in _row('Р2-3-21')[0][3]
    assert 'hub_kpn(literal)' not in _row('Р2-4-19')[0][3]


def test_v3_19_imya_pereklyuchatelya_v_tekste():
    text = {(rid, f): t for rid, f, t in blocks()}
    di = doc_index()
    for r in build():
        if r[2] != 'есть' or r[0] in MANUAL:
            continue
        t = text[(r[0], r[1])]
        for item in r[3].split('; '):
            mod, rest = item.split('::')
            fn, _, par = rest.partition('(')
            par = par.rstrip(')')
            doc = any(m == mod and f2 == fn for m, f2, _ in di.get(r[0], []))
            assert doc or re.search(r'(?<![\w])' + re.escape(par) + r'(?![\w])', t), (r[0], item)


def test_tablica_csv_sovpadaet_s_build():
    """В3-15: data/results/v3_razvilki_tablica.csv пересобрана по текущим docs: число строк и ключи те же, что у build()."""
    import csv
    rows = build()
    got = list(csv.DictReader((ROOT / 'data/results/v3_razvilki_tablica.csv').open(encoding='utf-8')))
    assert [(r['развилка'], r['файл']) for r in got] == [(r[0], r[1]) for r in rows]
    assert [r['переключатель'] for r in got] == [r[2] for r in rows]


def _zapisi_reestra():
    """Записи реестра развилок, найденные без выражения сборщика: заголовок `## Р....` (docs/razvilki.md, docs/v2/razvilki.md) или пункт списка `- Р...` (docs/v3/razvilki.md).
    Номер берётся до первого пробела, точка и двоеточие в конце отбрасываются. Возвращает [(номер, файл, текст записи)]."""
    out = []
    for f in FILES:
        cur = None
        for line in (ROOT / f).read_text(encoding='utf-8').splitlines():
            m = re.match(r'^(?:#{2,}\s*|-\s*)(Р[\d.]*-\S+)\s', line)
            if m:
                cur = [m.group(1).rstrip('.:'), f, line]
                out.append(cur)
            elif line.startswith('#'):
                cur = None
            elif cur is not None:
                cur[2] += '\n' + line
    return out


def test_kazhdaya_zapis_s_pereklyuchatelem_v_tablice():
    """Каждая запись реестра развилок (docs/razvilki.md и продолжения docs/v2, docs/v3), у которой назван переключатель (в тексте стоит `имя=значение` в обратных кавычках
    либо слово «переключатель» с именем в обратных кавычках), есть в таблице: и в build(), и в data/results/v3_razvilki_tablica.csv. Записи ищутся своим выражением, не HEAD сборщика:
    до правки HEAD не брал номера Р3.9-К4, Р3.9-К126, Р3.9-К242, Р3.9-К348 (кириллическая К), Р2-А2-2 и Р2-Б2-2 (кириллические А и Б), и тест полноты этого не видел."""
    import csv
    zapisi = _zapisi_reestra()
    assert len({(z[0], z[1]) for z in zapisi}) == len(zapisi) >= 288
    built = {(r[0], r[1]): r for r in build()}
    on_disk = {(r['развилка'], r['файл']): r for r in csv.DictReader((ROOT / 'data/results/v3_razvilki_tablica.csv').open(encoding='utf-8'))}
    named = [z for z in zapisi if re.search(r'`[^`\n]*\b[a-z_]\w*\s*=[^`\n]*`', z[2]) or re.search(r'[Пп]ереключател\w*:?\s*`', z[2])]
    assert len(named) >= 140                                    # признак «назван переключатель» не пустой
    for rid, f, _ in named:
        assert (rid, f) in built, (rid, f)
        assert (rid, f) in on_disk, (rid, f)
    assert set(built) == {(z[0], z[1]) for z in zapisi} == set(on_disk)      # и вообще каждая запись реестра есть в таблице, лишних строк нет
    for rid, f in (('Р3.9-К4', 'docs/razvilki.md'), ('Р3.9-К242', 'docs/razvilki.md'), ('Р3.9-К348', 'docs/razvilki.md'), ('Р2-А2-2', 'docs/v2/razvilki.md'),
                   ('Р2-Б2-2', 'docs/v2/razvilki.md')):
        assert built[(rid, f)][2] == 'есть' and on_disk[(rid, f)]['переключатель'] == 'есть', rid
    # было: запись говорила, что переключателя нет ('без переключателя: '); правка ядра p04 добавила refundable_excess(reading_k126) (НК ст. 126 п. 2 ч. 3)
    assert built[('Р3.9-К126', 'docs/razvilki.md')][2] == 'есть' and 'refundable_excess(reading_k126)' in built[('Р3.9-К126', 'docs/razvilki.md')][3]


def test_manual_funkcii_sushchestvuyut():
    """каждая функция и модуль в MANUAL реально есть в nk/ (параметр проверяется для функций, не констант)"""
    import ast
    from nk.analysis.razvilki_tablica import ROOT
    for rid, (kind, val) in MANUAL.items():
        if kind != 'sw':
            assert len(val) > 20, rid
            continue
        for mod, fn, par in val:
            tree = ast.parse((ROOT / mod).read_text(encoding='utf-8'))
            names = {n.name: [a.arg for a in n.args.args + n.args.kwonlyargs] + (['**'] if n.args.kwarg else []) for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
            consts = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
            assert fn in names or fn in consts, (rid, mod, fn)
            if fn in names and par.isidentifier() and par not in names:
                assert par in names[fn] or '**' in names[fn] or par in consts or par == fn, (rid, fn, par)


def test_manual_net_vrucnuyu():
    assert not [r for r in build() if 'вручную' in r[5]]


def test_poryadok_ustoychiv(tmp_path):
    """Два запуска сборки дают побайтно одинаковые файлы. Запуски идут отдельными процессами с разным PYTHONHASHSEED: порядок обхода
    множества строк зависит от него, и до сортировки функции в ячейке (Р3.9-163) менялись местами от запуска к запуску.
    Процессы запускаются одновременно только ради времени теста, друг от друга они не зависят."""
    import os
    import subprocess
    import sys
    names = ('v3_razvilki_tablica.csv', 'v3_razvilki_bez_pereklyuchatelya.csv')
    procs = []
    for seed in ('1', '2'):
        d = tmp_path / seed
        d.mkdir()
        env = dict(os.environ, PYTHONHASHSEED=seed)
        procs.append((d, subprocess.Popen([sys.executable, '-c', 'import sys; from nk.analysis.razvilki_tablica import run; run(sys.argv[1])', str(d)], cwd=ROOT, env=env)))
    out = []
    for d, pr in procs:
        assert pr.wait() == 0
        out.append([(d / n).read_bytes() for n in names])
    assert out[0] == out[1]
    assert len(out[0][0]) > 1000 and b'\n' in out[0][1]
