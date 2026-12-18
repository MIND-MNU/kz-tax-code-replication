"""Тест рисунков этапа 12: tools/fig_v4.py собирает PNG из CSV в reports/v4/fig."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "reports", "v4", "fig")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _build(out):
    # вывод во временную папку (NK_FIG_V4_OUT): тест не переписывает закоммиченные reports/v4/fig/*.png (К-4, шум)
    env = dict(os.environ, NK_FIG_V4_OUT=str(out))
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "fig_v4.py")], check=True,
                   stdout=subprocess.DEVNULL, env=env)


def test_figures_are_valid_png_and_nonempty(tmp_path):
    _build(tmp_path)
    names = ["ndsimport_dolya_importa.png", "zoloto_nalogi_po_cene.png",
             "medicina_nds_2026.png", "emtr_ip_scenarii.png",
             "arenda_nagruzka_formy.png", "ithub_nagruzka_formy.png",
             "construction_pik_razriva.png", "avtoperevozchik_nds.png", "selhoz_zerno_formy.png",
             "zerno_zagranica_npv.png", "vozvrat_otrasli_cena_deneg.png",
             "fari_aetr_po_cene.png"]
    for name in names:
        assert os.path.exists(os.path.join(FIG_DIR, name)), name   # закоммиченный рисунок есть
        path = os.path.join(str(tmp_path), name)
        assert os.path.exists(path), name
        with open(path, "rb") as f:
            head = f.read(8)
        assert head == PNG_SIGNATURE, name
        assert os.path.getsize(path) > 10_000, name


def test_script_has_no_long_dash():
    with open(os.path.join(ROOT, "tools", "fig_v4.py"), encoding="utf-8") as f:
        text = f.read()
    assert "—" not in text
