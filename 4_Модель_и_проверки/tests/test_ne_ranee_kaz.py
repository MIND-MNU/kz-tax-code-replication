"""Б3-50 п. 2: казахские фрагменты места «не ранее» дословно есть в sources на указанной строке; слова и счёт."""
import re, pathlib
from collections import Counter
from nk.analysis import ne_ranee_kaz as K

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_kaz_fragments_verbatim_and_counts():
    o = K.build()
    assert len(o) == 70
    files = {"НК": ROOT / "sources/nk2025_kaz.txt", "СК": ROOT / "sources/social_kaz.txt"}
    lines = {a: p.read_text(encoding="utf-8").split("\n") for a, p in files.items()}
    for a, k, p, n, w, ln, fk, _ in o:
        assert fk in lines[a][ln - 1], (a, k, p)
        assert w in fk
    assert Counter(x[4] for x in o) == {"кейін": 64, "ерте": 3, "ерте емес": 2, "бұрын": 1}
    lean = (ROOT / "lean/Certificates/rus_kaz_ne_ranee.lean").read_text(encoding="utf-8")
    assert lean.count("⟨\"") == 70
    for a, k, p, n, w, ln, fk, _ in o:
        assert fk.replace("\\", "\\\\").replace('"', '\\"') in lean


def test_b3_54_lean_theorems_and_quotes():
    """Б3-54: теоремы о вхождении слова в текст и дословность кавычек пп. 11) ст. 479."""
    lean = (ROOT / "lean/Certificates/rus_kaz_ne_ranee.lean").read_text(encoding="utf-8")
    assert "theorem slovo_v_tekste" in lean and "theorem kejin_bez_erte_emes" in lean
    for x in K.build():
        if x[4] == "кейін":
            assert "ерте емес" not in x[6]
    smysl = (ROOT / "lean/Certificates/smysl_B3_3_479.lean").read_text(encoding="utf-8")
    src = (ROOT / "sources/nk/st_0479.txt").read_text(encoding="utf-8")
    assert '"Астана Хаб"' in src
    assert 'участниками \\"Астана Хаб\\"' in smysl and "Хаб«" not in smysl
