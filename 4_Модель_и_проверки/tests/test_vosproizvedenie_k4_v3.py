"""К-4 (PLAN4.md): генераторы отчётов публикации 1 дают закоммиченный текст.

Генераторы graf_akty, indexaciya_poln, regiony_poln, karta_obryvov, admin_hh пишут закоммиченный текст отчёта:
пунктуация П-3, замены Г4-55 и раздел Д3-16 перенесены в код (раньше правились руками после сборки).
Устойчивость graf.py к PYTHONHASHSEED: tests/test_graf_poryadok_k4.py.
Генераторы запускаются как модули, запись в файлы перехвачена: отслеживаемые файлы тест не трогает.
"""
import pathlib
import runpy

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run_captured(module, monkeypatch):
    """Запуск генератора как `python3 -m module` с перехватом записи: {имя файла: текст}."""
    written = {}

    def fake_write_text(self, data, *a, **kw):
        written[self.name] = data
        return len(data)

    def fake_to_csv(self, path_or_buf=None, *a, **kw):
        written[pathlib.Path(str(path_or_buf)).name] = None

    monkeypatch.setattr(pathlib.Path, 'write_text', fake_write_text)
    monkeypatch.setattr(pd.DataFrame, 'to_csv', fake_to_csv)
    runpy.run_module(module, run_name='__main__')
    return written


@pytest.mark.parametrize('module,report', [
    ('nk.analysis.graf_akty', 'graf_akty.md'),
    ('nk.analysis.indexaciya_poln', 'indexaciya_poln.md'),
    ('nk.analysis.regiony_poln', 'regiony_poln.md'),
    ('nk.analysis.karta_obryvov', 'karta_obryvov.md'),
    ('nk.analysis.admin_hh', 'admin.md'),
])
def test_generator_daet_zakommichennyi_otchet(module, report, monkeypatch, capsys):
    written = _run_captured(module, monkeypatch)
    capsys.readouterr()
    assert report in written
    assert written[report] == (ROOT / 'reports/v3' / report).read_text(encoding='utf-8')


def test_punkt_idempotentna_i_ne_menyaet_slov():
    from nk.analysis.punkt import punkt
    s = 'Код a.py; данные b.csv. Срок 5 дней; Затем 10 дней (ст. 1; ст. 2) и «цитата; внутри».\n'
    once = punkt(s)
    assert punkt(once) == once
    assert ';' not in once.replace('«цитата; внутри»', '')
    assert '«цитата; внутри»' in once


def test_d3_16_v_generatore_admin():
    from nk.analysis import admin_hh
    txt = (ROOT / 'reports/v3/admin.md').read_text(encoding='utf-8')
    assert admin_hh.D3_16[0] == '### Не вошло в таблицу событий: дополнение (Д3-16)'
    assert '\n'.join(admin_hh.D3_16) in txt


def test_reproduce_map_v3_sovpadaet_i_bez_lozhnogo_generatora(tmp_path, capsys):
    """К-4: карта публикации 1 пересобирается побайтно; tools/citaty_pravki_p1.py правит цитаты в готовом sankcii.md и генератором не считается."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('reproduce_map', ROOT / 'tools' / 'reproduce_map.py')
    rm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rm)
    rows = rm.main(tmp_path / 'reproduce_map.csv')
    capsys.readouterr()
    assert (tmp_path / 'reproduce_map.csv').read_bytes() == (ROOT / 'docs/v3/reproduce_map.csv').read_bytes()
    by = {r['выход']: r for r in rows}
    assert by['reports/v3/sankcii.md']['статус'] == 'вручную'
    assert by['reports/v3/graf.md']['модуль'] == 'nk/analysis/graf.py'
