"""Т-26: пунктуация reports/v4/*.md. Тесты функций tools/punktuatsiya_t26.py и инварианты текста отчётов."""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import punktuatsiya_t26 as p  # noqa: E402


def test_tochka_s_zapyatoy_pered_zaglavnoy():
    assert p.fix_text("А 1; Б 2") == "А 1. Б 2"


def test_tochka_s_zapyatoy_pered_strochnoy_ili_chislom():
    assert p.fix_text("а 1; б 2") == "а 1, б 2"
    assert p.fix_text("а 1; 2026 год") == "а 1, 2026 год"


def test_tochka_s_zapyatoy_v_konce_stroki():
    assert p.fix_text("текст;") == "текст."


def test_kod_i_obratnye_kavychki_ne_menyayutsya():
    text = "см. `a;b` и далее\n```\nx;y\n```\nхвост;"
    assert p.fix_text(text) == "см. `a;b` и далее\n```\nx;y\n```\nхвост."


def test_tsitata_v_yolochkah_ne_menyaetsya():
    text = "НК: «п. 1; п. 2» и далее; Далее"
    assert p.fix_text(text) == "НК: «п. 1; п. 2» и далее. Далее"


def test_dlinnoe_tire_zamenyaetsya_defisom():
    assert p.fix_text("а — б") == "а - б"


def test_proverka_pary_ok_i_zamena_slov_otklonyaetsya():
    ok, _ = p.check_pair("а 1; б", "а 1, б")
    assert ok
    ok, _ = p.check_pair("а 1; б", "а 2, б")
    assert not ok


def test_v_otchetah_net_tochek_s_zapyatoy_vne_zashchishchennykh_uchastkov():
    paths = glob.glob(os.path.join(ROOT, "reports", "v4", "*.md"))
    assert paths, "нет reports/v4/*.md"
    left = 0
    for path in paths:
        with open(path, encoding="utf-8") as f:
            left += p.leftover(f.read())
    assert left == 0


def test_v_otchetah_net_dlinnogo_tire():
    for path in glob.glob(os.path.join(ROOT, "reports", "v4", "*.md")):
        with open(path, encoding="utf-8") as f:
            assert "—" not in f.read(), os.path.basename(path)
