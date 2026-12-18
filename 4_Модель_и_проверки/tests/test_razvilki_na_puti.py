"""Развилки на пути расчёта нагрузки популяции (tools/razvilki_na_puti.py): переключатель прочтения, который расчёт
nk/run.py и nk/run2.py ни разу не меняет, даёт число только при значении по умолчанию; такая развилка должна быть
названа в отчёте reports/polnaya_nagruzka.md (как Р-7 и Р-37 после Е4-27, Е4-29, К-5)."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import razvilki_na_puti as rp  # noqa: E402


def test_izvestnye_pereklyuchateli_na_puti():
    rows, n_seen, n_all = rp.on_path()
    keys = {(f, fn, p): varied for f, fn, p, varied, _ in rows}
    assert ('nk/total.py', 'ip_simplified', 'ip_base') in keys            # Р-7
    assert ('nk/social/contrib.py', 'ip_self_contrib', 'so_zero_reading') in keys   # Р-37, К-5.2
    assert 0 < n_seen < n_all


def test_nazvannye_v_otchete_ne_schitayutsya_propuskom():
    bad = {(f, fn, p) for f, fn, p, _ in rp.not_named()}
    assert ('nk/social/contrib.py', 'ip_self_contrib', 'so_zero_reading') not in bad


@pytest.mark.xfail(strict=False, reason='найдено при пробах 10.12.2026 (docs/v4/metodika_predlozheniya_2026-12-10.md, '
                   'раздел «Найдено при пробах», строка П-2): 14 переключателей на пути расчёта не меняются и не названы в '
                   'отчёте, из них влияют на сумму Р3.4-1, Р2-2, Р2-14; отчёт не правится до перепрогона')
def test_kazhdaya_razvilka_na_puti_nazvana_v_otchete():
    assert rp.not_named() == []
