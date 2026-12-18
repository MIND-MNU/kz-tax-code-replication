"""11.13: независимая реализация indep/ и nk/ совпадают до тенге на популяции (scripts/compare_indep_nk.py)."""
import importlib.util
import pathlib
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location('compare_indep_nk', ROOT / 'scripts/compare_indep_nk.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_no_divergence(tmp_path):
    m = _load()
    tot, ok = m.write_report(str(tmp_path / 'sravnenie.md'))
    assert tot == ok == 50633  # число сравнений в статье ред5 (разделы 5.3, аннотация); изменилось: обновить статью
