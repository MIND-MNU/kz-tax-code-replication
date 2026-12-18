"""В3-13: сверка indep и nk по модулям 11.44 входит в make test: 0 расхождений и ожидаемое число проверок."""
import contextlib
import importlib.util
import io
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _run(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with contextlib.redirect_stdout(io.StringIO()):
        return mod.run()


def test_gaming():
    assert _run("compare_indep_gaming") == (586, 0)


def test_excise():
    assert _run("compare_indep_excise") == (572, 0)  # В4-64: +32 проверки факта «акциз ранее уплачен» (ст. 535 п. 1 пп. 4), 5)); В4-64.1: +32 вида товара (пп. 5)-7) ст. 536)


def test_nonres():
    assert _run("compare_indep_nonres") == (6773, 0)


def test_social_grid():
    assert _run("compare_indep_social_grid") == (595 + 85, 0)


def test_v4_64_indep_excise_paid_before():
    """В4-64: НК ст. 535 п. 1 пп. 4), 5): плательщик только по товарам, по которым акциз ранее не был уплачен; условие есть в независимой реализации."""
    from indep.excise import is_payer
    src = open("sources/nk/st_0535.txt", encoding="utf8").read().split("\n")
    q = "и по которым акциз на территории Республики Казахстан ранее не был уплачен в соответствии с законодательством Республики Казахстан"
    assert src[5].startswith("4) ") and q in src[5] and src[6].startswith("5) ") and q in src[6]
    assert sum(q in line for line in src) == 2  # условие стоит только в пп. 4) и 5)
    kaz = open("sources/nk2025_kaz.txt", encoding="utf8").read().split("\n")
    assert "бұрын төленбеген" in kaz[9330] and "бұрын төленбеген" in kaz[9331]
    for kw in ({"confiscated_sale": True}, {"estate_mass_sale": True}):
        for ind in (False, True):
            assert is_payer(individual=ind, **kw) is True
            assert is_payer(individual=ind, excise_paid_before=False, **kw) is True
            assert is_payer(individual=ind, excise_paid_before=True, **kw) is False
    # на остальные основания факт не действует
    for kw in ({"producer": True}, {"importer": True}, {"fuel_seller": True}, {"assembly": True}):
        assert is_payer(excise_paid_before=True, **kw) is True
    assert is_payer(confiscated_sale=True, assembly=True, excise_paid_before=True) is True



def test_v4_64_1_indep_vid_tovara():
    """В4-64.1: НК ст. 535 п. 1 пп. 4): плательщик только по товарам пп. 5)-7) ч. 1 ст. 536; в пп. 5) (имущественная масса) ограничения видом нет."""
    from indep.excise import is_payer
    src = open("sources/nk/st_0535.txt", encoding="utf8").read().split("\n")
    assert src[5].startswith("4) ") and "указанных в подпунктах 5) – 7) части первой статьи 536 настоящего Кодекса" in src[5]
    assert src[6].startswith("5) ") and "указанных в статье 536 настоящего Кодекса" in src[6]
    kaz = open("sources/nk2025_kaz.txt", encoding="utf8").read().split("\n")
    assert "536-бабы бірінші бөлігінің 5) – 7) тармақшаларында көрсетілген" in kaz[9330]
    for ind in (False, True):
        assert is_payer(individual=ind, confiscated_sale=True) is True                       # умолчание: прежнее поведение
        assert is_payer(individual=ind, confiscated_sale=True, goods_536_pp5_7=False) is False
        assert is_payer(individual=ind, estate_mass_sale=True, goods_536_pp5_7=False) is True
    assert is_payer(assembly=True, goods_536_pp5_7=False) is True
