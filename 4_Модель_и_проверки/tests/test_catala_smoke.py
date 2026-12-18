"""Catala -> Python: ставка 10%, исключение 15% при доходе свыше 1000 (синтетика, не норма НК).
Интерпретатор Catala в облаке не работает (нет OCaml-объектов), поэтому проверяем вывод в Python.
Стандартная библиотека Catala не нужна: строки импорта stdlib из вывода убираются."""
import os, re, shutil, subprocess, sys, importlib, pathlib
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALA = ROOT / ".tools/catala/usr/bin/catala"
RT = ROOT / ".tools/catala/usr/lib/catala/runtime/python"
pytestmark = pytest.mark.skipif(not CATALA.exists(), reason="catala не установлен (make setup)")


def test_catala_exception(tmp_path):
    pkg = tmp_path / "cpk"; pkg.mkdir(); (pkg / "__init__.py").write_text("")
    env = dict(os.environ, PATH=f"{CATALA.parent}:{os.environ['PATH']}")
    subprocess.run(["clerk", "start"], check=True, cwd=tmp_path, env=env, capture_output=True)
    out = pkg / "Smoke.py"
    subprocess.run(["catala", "python", str(ROOT / "nk/catala_smoke/smoke.catala_en"), "-o", str(out)],
                   check=True, cwd=tmp_path, env=env)
    out.write_text(re.sub(r"^from \. import .*_en as .*\n", "", out.read_text(), flags=re.M))
    sys.path[:0] = [str(RT / "src/catala"), str(RT), str(tmp_path)]
    try:
        m = importlib.import_module("cpk.Smoke")
        assert str(m.t(m.TIn()).res) == "$300.00"   # 2000 * 15%
    finally:
        del sys.path[:3]
