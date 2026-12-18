"""Пачка p29: nk/nonres/pe.py::preparatory_or_auxiliary (НК ст. 226 п. 2 пп. 1), sources/nk/st_0226.txt строка 11)."""
from nk.nonres.pe import preparatory_or_auxiliary as f


def test_tovar_prinadlezhit_nerezidentu():
    # «хранения и (или) демонстрации товара, принадлежащего нерезиденту, без его реализации»
    assert f(True, False, True, False) is True
    assert f(True, False, True, False, goods_owned_by_nonresident=False) is False
    # вторая форма (информация, реклама) от собственности товара не зависит
    assert f(False, True, True, False, goods_owned_by_nonresident=False) is True
