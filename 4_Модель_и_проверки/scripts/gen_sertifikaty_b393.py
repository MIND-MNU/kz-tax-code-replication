"""Б3-93 п. 7: сертификаты Lean для дефектов текста, внесённых после Б3-48: параграф 1 главы 11 (ст. 700 п. 8), цели отсылок не по предмету
(ст. 362, 601, 826) и граничное значение в двух строках (СК ст. 118, 181, 240, НК ст. 621). Выписки берутся из sources по номеру строки."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'lean/Certificates'


def line(path, n):
    return (ROOT / path).read_text(encoding='utf-8').split('\n')[n - 1]


def lit(s, k=110):
    return '"' + s.strip()[:k].replace('\\', ' ').replace('"', '\\"') + '"'


def head(title, body):
    return f'/-! {title}\n{body}\nЧистый Lean 4, без Mathlib. Выписки: scripts/gen_sertifikaty_b393.py (строки sources/ по номеру строки). Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/\nset_option maxRecDepth 100000\n'


def parag_700():
    f = 'sources/nk/_оглавление.md'
    toc = [(n, line(f, n)) for n in (167, 169, 170, 171, 172)]
    s = head('Сертификат дефекта текста (Б3-93 п. 7): НК ст. 700 п. 8 отсылает к «параграфу 1 главы 11», а в главе 11 параграфов нет.',
             'Норма: sources/nk/st_0700.txt строка 26: «в порядке, определенном параграфом 1 главы 11 настоящего Кодекса». Глава 11 «Изменение сроков исполнения налогового обязательства» состоит из ст. 132-135 (sources/nk/_оглавление.md строки 167, 169-172); в файлах st_0131.txt (после строки 26 «Глава 11.», заголовок параграфа стоит в хвосте файла предыдущей статьи, Б3-91 п. 3) ... st_0134.txt строк «Параграф N.» нет (проверены также st_0130, st_0135, st_0136).')
    s += '/-- Выписка: заголовок главы 11 и её статьи по оглавлению (строки 167, 169-172). -/\ndef vypiska_gl11 : List String :=\n  [ ' + '\n  , '.join(lit(l, 100) for _, l in toc) + ' ]\n\n'
    heads = []
    for a in (130, 131, 132, 133, 134, 135, 136):
        t = (ROOT / f'sources/nk/st_{a:04d}.txt').read_text(encoding='utf-8').split('\n')
        heads += [(a, i + 1) for i, l in enumerate(t) if l.startswith('Параграф')]
    assert not heads
    s += '/-- Номера параграфов, объявленных в файлах st_0130 - st_0136 (заголовки «Параграф N.», с учётом хвоста файла): пусто. -/\ndef paragrafy_gl11 : List Nat := []\n/-- Параграфа 1 в главе 11 нет. -/\ntheorem net_paragrafa_1 : 1 ∉ paragrafy_gl11 := by decide\n'
    s += '/-- Для сравнения: в главе 13 «Контроль выписки электронных счетов-фактур» (sources/nk/st_0137.txt строка 40) параграф 1 есть (st_0138.txt строка 6), параграф 2 (st_0140.txt строка 19). -/\ndef paragrafy_gl13 : List Nat := [1, 2]\ntheorem est_paragraf_1_gl13 : 1 ∈ paragrafy_gl13 := by decide\n'
    assert line('sources/nk/st_0137.txt', 40).startswith('Глава 13.') and line('sources/nk/st_0138.txt', 6).startswith('Параграф 1.') and line('sources/nk/st_0140.txt', 19).startswith('Параграф 2.')
    (OUT / 'parag_nk_700_p8.lean').write_text(s, encoding='utf-8')


def celi():
    toc = 'sources/nk/_оглавление.md'
    s = head('Сертификат дефекта текста (Б3-93 п. 7, класс «цель отсылки не по предмету»): НК ст. 362 п. 2 пп. 1) (Н3.5-41), ст. 826 п. 4 пп. 2) (Н3.2-31), ст. 601 ч. 1 (Н3.7-30).',
             'Для каждого места: выписка отсылки, название цели по тексту и название цели по смыслу (sources/nk/_оглавление.md и первые строки статей), доказательство, что названия разные.')
    blocks = [
        ('362', 'sources/nk/st_0362.txt', 6, 'Глава 43 (по тексту)', line(toc, 556), 'Глава 41 (по смыслу)', line(toc, 530)),
        ('826', 'sources/nk/st_0826.txt', 12, 'Статья 509 (по тексту)', line('sources/nk/st_0509.txt', 1), 'Статья 518 (по смыслу)', line('sources/nk/st_0518.txt', 1)),
        ('601', 'sources/nk/st_0601.txt', 2, 'Глава 64 (по тексту)', line(toc, 777), 'Глава 66 (по смыслу)', line(toc, 788)),
    ]
    for a, f, n, t1, t2, m1, m2 in blocks:
        s += f'\n/-! НК ст. {a}: {f} строка {n}. -/\n'
        s += f'def otsylka_{a} : String := {lit(line(f, n), 140)}\n'
        s += f'def predmet_tekst_{a} : String := {lit(t2)}\n'
        s += f'def predmet_smysl_{a} : String := {lit(m2)}\n'
        s += f'/-- Предмет цели по тексту и по смыслу различны. -/\ntheorem celi_razlichny_{a} : predmet_tekst_{a} ≠ predmet_smysl_{a} := by decide\n'
    assert 'главами 39, 40 и 43' in line('sources/nk/st_0362.txt', 6) and 'статьей 509' in line('sources/nk/st_0826.txt', 12) and 'главами 64' in line('sources/nk/st_0601.txt', 2)
    (OUT / 'celi_ne_po_predmetu_b393.lean').write_text(s, encoding='utf-8')


def granica():
    s = head('Сертификат дефекта текста (Б3-93 п. 7, класс «граничное значение в двух строках таблицы»): СК ст. 118 п. 3, ст. 181 п. 1, ст. 240 п. 2 и НК ст. 621 п. 1.',
             'Строки таблицы читаются как замкнутые отрезки «от a до b» (так в тексте: «от двенадцати до двадцати четырех», «от двадцати четырех до тридцати шести»). Граничное значение попадает в две строки с разными значениями.')
    s += '/-- Строка таблицы: (нижняя граница, верхняя граница, значение в сотых). Верхняя граница «и более» записана числом 1000. -/\nabbrev Stroka := Nat × Nat × Nat\ndef pokryvaet (r : Stroka) (m : Nat) : Bool := r.1 ≤ m && m ≤ r.2.1\ndef chislo_strok (t : List Stroka) (m : Nat) : Nat := (t.filter (fun r => pokryvaet r m)).length\n\n'
    sk = [('sources/social/st_0118.txt', 16, 22), ('sources/social/st_0181.txt', 6, 12), ('sources/social/st_0240.txt', 9, 15)]
    ladder = '[(6, 12, 70), (12, 24, 75), (24, 36, 85), (36, 48, 90), (48, 60, 95), (60, 72, 100), (60, 1000, 100)]'
    for f, a, b in sk:
        n = f.split('_')[1][:4].lstrip('0')
        s += f'/-! СК ст. {n}: {f}, строки {a}-{b} (от шести до двенадцати ... от шестидесяти и более). -/\n'
        s += f'def vypiska_sk{n} : List String :=\n  [ ' + '\n  , '.join(lit(line(f, k), 70) for k in range(a, b + 1)) + ' ]\n'
        s += f'def lestnica_sk{n} : List Stroka := {ladder}\n'
        s += f'/-- Стаж 12, 24, 36, 48 месяцев попадает в две строки, 60 месяцев в три. -/\ntheorem na_granitsakh_sk{n} : chislo_strok lestnica_sk{n} 12 = 2 ∧ chislo_strok lestnica_sk{n} 24 = 2 ∧ chislo_strok lestnica_sk{n} 36 = 2 ∧ chislo_strok lestnica_sk{n} 48 = 2 ∧ chislo_strok lestnica_sk{n} 60 = 3 := by decide\n\n'
        assert 'от шестидесяти до семидесяти двух' in line(f, b - 1) and 'от шестидесяти и более' in line(f, b)
    f = 'sources/nk/st_0621.txt'
    s += f'/-! НК ст. 621 п. 1: {f}, строки 11-13 (количество блоков). -/\ndef vypiska_nk621 : List String :=\n  [ ' + '\n  , '.join(lit(line(f, k), 70) for k in (11, 12, 13)) + ' ]\n'
    s += 'def lestnica_nk621 : List Stroka := [(0, 69, 15), (70, 120, 30), (120, 1000, 40)]\n/-- 120 блоков: две строки (30 и 40). -/\ntheorem na_120_nk621 : chislo_strok lestnica_nk621 120 = 2 := by decide\n'
    assert 'от 70 до 120' in line(f, 12) and 'от 120 и больше' in line(f, 13)
    (OUT / 'granica_dve_stroki_b393.lean').write_text(s, encoding='utf-8')


if __name__ == '__main__':
    parag_700(); celi(); granica()
