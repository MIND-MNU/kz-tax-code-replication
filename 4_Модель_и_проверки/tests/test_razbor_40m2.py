"""11.40м2: разбор пометок модели № 69-135; проверка цифр Н3.6-42 и цитат."""
import csv

MRP = 4325


def _t(p):
    return open(p, encoding="utf8").read()


def test_st616_rows_and_numbers():
    t = _t("sources/nk/st_0616.txt")
    assert "Деятельность по перестрахованию как исключительный вид деятельности\n500" in t
    assert "Деятельность по перестрахованию\n200" in t
    assert 500 * MRP == 2_162_500 and 200 * MRP == 865_000
    assert 500 * MRP - 200 * MRP == 1_297_500 == 300 * MRP
    assert "4 325" in _t("sources/budget2026_rus.txt")


def test_jadro_69_135_all_done():
    rows = list(csv.DictReader(open("docs/v3/opredelennost_model_jadro.csv", encoding="utf8")))
    mine = [r for r in rows if 69 <= int(r["№"]) <= 135]
    assert len(mine) == 67 and all(r["разобрано"] == "да" for r in mine)
    rz = _t("docs/v3/opredelennost_model_razbor.csv")
    for n in (69, 83, 95, 126, 135):
        assert f"11.40м2, №{n}" in rz


def test_quotes():
    assert "в случае получения транспортного средства" in _t("sources/nk/st_0384.txt")
    assert "Подпункт 13) действует до 01.01.2029" in _t("sources/nk/st_0337.txt")
    assert "пунктом 4 настоящей статьи" in _t("sources/nk/st_0335.txt")
