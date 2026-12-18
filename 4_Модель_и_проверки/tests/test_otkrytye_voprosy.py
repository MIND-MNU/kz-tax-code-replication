"""М-2: реестр открытых вопросов и проверка полноты."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import otkrytye_voprosy as ov  # noqa: E402
import polnota_check as pc  # noqa: E402

STATUSES = {"открыт", "решено по умолчанию", "снято", "оформлено"}


def rows():
    with open(ov.OUT, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_kolonki_i_statusy():
    r = rows()
    assert r and list(r[0].keys()) == ov.COLS
    assert {x["статус"] for x in r} <= STATUSES
    assert len(r) > 300


def test_reshenie_tolko_u_zakrytyh():
    for x in rows():
        if x["статус"] == "открыт":
            assert x["решение"] == "", x
        else:
            assert x["решение"].strip(), x


def test_statya_s_otkrytym_voprosom_ne_zakryta():
    op = pc.open_by_article()
    assert op, "в реестре нет открытых вопросов по НК: проверьте разбор"
    for art in list(op)[:20]:
        assert not pc.is_closed(art)
    # статья сверена рус/каз и вопросов нет
    for art in pc.sverennye():
        if op[art] == 0:
            assert pc.is_closed(art)
            break
    else:
        raise AssertionError("нет ни одной закрытой статьи")


def test_bez_sverki_ne_zakryta():
    assert not pc.is_closed("99999")


def test_razvilki_etapa12_v_reestre():
    """А4-36: развилки Р4.* и расхождения из docs/v3/rus_kaz.md читаются; ст. 474 не закрыта, пока открыты Р4.2в-1 и Р4.5-1."""
    r = rows()
    ids = {x["источник"] for x in r}
    assert "docs/v4/razvilki.md Р4.2в-1" in ids and "docs/v4/razvilki.md Р4.1.1-1" in ids
    assert any(x["источник"] == "docs/v3/rus_kaz.md" for x in r)
    op = [x for x in r if x["статус"] == "открыт" and x["статья"] == "474" and x["акт"] == "НК"]
    assert {x["источник"].split()[-1] for x in op} >= {"Р4.2в-1", "Р4.5-1"}
    assert not pc.is_closed("474")
    # Р4.1.1-1: «Вариант А (буква нормы, основной)» узнаётся как решённая
    assert all(x["статус"] != "открыт" for x in r if x["источник"].endswith("Р4.1.1-1"))
