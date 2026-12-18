"""ИПН на Catala (nk/ipn/ipn_rules.catala_en) -> Python, сверка с nk/ipn/worker.py."""
import os, re, subprocess, sys, importlib, pathlib
import pytest
from decimal import Decimal
from nk.ipn.worker import opv, vosms, ipn_scale

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALA = ROOT / ".tools/catala/usr/bin/catala"
RT = ROOT / ".tools/catala/usr/lib/catala/runtime/python"
pytestmark = pytest.mark.skipif(not CATALA.exists(), reason="catala не установлен (make setup)")


@pytest.fixture(scope="module")
def m(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c")
    pkg = tmp / "cpk_ipn"; pkg.mkdir(); (pkg / "__init__.py").write_text("")
    env = dict(os.environ, PATH=f"{CATALA.parent}:{os.environ['PATH']}")
    subprocess.run(["clerk", "start"], check=True, cwd=tmp, env=env, capture_output=True)
    out = pkg / "Ipn.py"
    subprocess.run(["catala", "python", str(ROOT / "nk/ipn/ipn_rules.catala_en"), "-o", str(out)],
                   check=True, cwd=tmp, env=env)
    out.write_text(re.sub(r"^from \. import .*_en as .*\n", "", out.read_text(), flags=re.M))
    sys.path[:0] = [str(RT / "src/catala"), str(RT), str(tmp)]
    yield importlib.import_module("cpk_ipn.Ipn")
    del sys.path[:3]


def money(x):
    return Decimal(str(x))


def val(x):
    return Decimal(str(x).replace("$", "").replace(",", ""))


@pytest.mark.parametrize("g", [0, 100000, 4250000, 5000000])
def test_opv(m, g):
    r = m.opv(m.OpvIn(gross_in=m.Money(str(g) + ".00")))
    assert abs(val(r.amount) - Decimal(str(opv(g)))) < Decimal("0.01")


@pytest.mark.parametrize("g", [0, 100000, 1700000, 1700001, 5000000])
def test_vosms(m, g):
    r = m.vosms(m.VosmsIn(gross_in=m.Money(str(g) + ".00")))
    assert abs(val(r.amount) - Decimal(str(vosms(g)))) < Decimal("0.01")


@pytest.mark.parametrize("t", [-5, 0, 1000000, 36762500, 36762501, 40000000])
def test_scale(m, t):
    r = m.scale(m.ScaleIn(taxable_in=m.Money(str(t) + ".00")))
    assert abs(val(r.tax) - Decimal(str(ipn_scale(t)))) < Decimal("0.01")
