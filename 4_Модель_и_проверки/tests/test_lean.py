"""Проверка доказательств lean/Core.lean (если Lean установлен: scripts/setup_lean.sh)."""
import os, pathlib, subprocess
import pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
LEAN = ROOT / ".tools/elan/bin/lean"
pytestmark = pytest.mark.skipif(not LEAN.exists(), reason="Lean не установлен (scripts/setup_lean.sh)")


def test_lean_proofs():
    env = dict(os.environ, ELAN_HOME=str(ROOT / ".tools/elan"))
    r = subprocess.run([str(LEAN), str(ROOT / "lean/Core.lean")], capture_output=True, text=True, env=env, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:]
    assert "sorry" not in (ROOT / "lean/Core.lean").read_text(encoding="utf-8")
