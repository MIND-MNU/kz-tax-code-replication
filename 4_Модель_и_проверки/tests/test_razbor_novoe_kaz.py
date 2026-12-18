"""Б3-50 п. 3: фрагменты 18 мест в lean/Certificates/rus_kaz_razbor_novoe.lean дословно есть в sources на указанной строке."""
import pathlib
from nk.analysis import razbor_novoe_kaz as Z

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_razbor_novoe_verbatim():
    b = Z.build()
    assert len(b) == 18
    files = {k: [(ROOT / "sources" / n).read_text(encoding="utf-8").split("\n") for n in v] for k, v in Z.FILES.items()}
    lean = (ROOT / "lean/Certificates/rus_kaz_razbor_novoe.lean").read_text(encoding="utf-8")
    for act, art, where, r, z in b:
        assert r[1] in files[act][0][r[0] - 1] and z[1] in files[act][1][z[0] - 1], (act, art, where)
        for t in (r[1], z[1]):
            assert t.replace("\\", "\\\\").replace('"', '\\"') in lean
    assert lean.count("⟨\"") == 18
