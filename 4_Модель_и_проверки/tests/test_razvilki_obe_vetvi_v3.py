"""В3-12: сверка реестра переключателей с тестами по альтернативной ветке (эвристика, нижняя оценка).

Проверяет, что скрипт scripts/razvilki_obe_vetvi_v3.py выдал таблицу по всем строкам реестра
docs/v3/perekljuchateli.csv, и что сводка согласована с самой таблицей. Закрытием В3-12 не является:
строки «нет» включают вызовы, записанные на нескольких строках или позиционно (см. docs/v3/razvilki_obe_vetvi.md)."""
import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _rows(path):
    with path.open(encoding='utf-8') as h:
        return list(csv.DictReader(h))


def test_tablica_pokryvaet_reestr():
    reg = _rows(ROOT / 'docs/v3/perekljuchateli.csv')
    tab = _rows(ROOT / 'docs/v3/razvilki_obe_vetvi.csv')
    assert len(tab) == len(reg) == 142
    assert [(r['функция'], r['переключатель']) for r in tab] == [(r['функция'], r['переключатель']) for r in reg]


def test_tablica_da_net_i_sootvetstvie_svodke():
    tab = _rows(ROOT / 'docs/v3/razvilki_obe_vetvi.csv')
    assert {r['альтернативная ветка'] for r in tab} <= {'да', 'нет'}
    da = sum(r['альтернативная ветка'] == 'да' for r in tab)
    assert da == 137
    for r in tab:
        if r['альтернативная ветка'] == 'да':
            # «да»: значение не по умолчанию в вызове, либо (позиционный вызов, В3-106) подмена переключателя на умолчание роняет тест
            assert any(v and v != r['умолчание'].strip("'\"") for v in r['значения в тестах'].split(';')) or r['мутация'].startswith('падает')


def test_tablica_sovpadaet_s_vyvodom_skripta():
    """В3-109: файл не правится вручную: столбцы «модуль, функция, переключатель, умолчание, значения в тестах»
    совпадают с выводом build без мутации (мутации долгие и проверяются отдельным прогоном скрипта)."""
    import sys
    sys.path.insert(0, str(ROOT / 'scripts'))
    import razvilki_obe_vetvi_v3 as sc
    built, n, _ = sc.build(False)
    tab = _rows(ROOT / 'docs/v3/razvilki_obe_vetvi.csv')
    assert n == len(tab)
    for b, r in zip(built, tab):
        assert [b[0], b[1], b[2], b[3], b[4]] == [r['модуль'], r['функция'], r['переключатель'], r['умолчание'], r['значения в тестах']], (b[1], b[2])
