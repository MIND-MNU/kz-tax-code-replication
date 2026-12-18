"""nk/analysis/mutants.py::run_status: «убит» только при коде pytest 1, ошибка сбора и тайм-аут не считаются убийством (В3-96 п. 1)."""
import os
import tempfile

from nk.analysis.mutants import run_status


def _run(src):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'test_x.py')
        open(p, 'w').write(src)
        return run_status([p])


def test_status_codes():
    assert _run('def test_a():\n    assert True\n') == 'выжил'
    assert _run('def test_a():\n    assert False\n') == 'убит'
    assert _run('import no_such_package_xyz\n') == 'ошибка прогона'
