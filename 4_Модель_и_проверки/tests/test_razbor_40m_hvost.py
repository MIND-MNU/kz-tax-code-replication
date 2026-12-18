"""11.40м-хвост: разбор «усмотрение органа» nk № 0-44; проверка Н3.5-48 по тексту ст. 82."""
import csv


def test_st82_pp5_text():
    t = open("sources/nk/st_0082.txt", encoding="utf8").read()
    assert "имеются сомнения в фактическом их совершении" in t
    assert "в течение тридцати рабочих дней, следующих за днем выявления операций" in t


def test_razbor_rows_present():
    rows = [r for r in csv.DictReader(open("docs/v3/opredelennost_model_razbor.csv", encoding="utf8"))
            if "11.40м-хвост, усмотрение, №" in r["сверка с реестрами"]]
    assert len(rows) == 45
    assert sum(r["итог (источник: модель, проверено по sources/nk)"].startswith("принято") for r in rows) == 1


def test_st141_142_text_n3548():
    t141 = open("sources/nk/st_0141.txt", encoding="utf8").read()
    t142 = open("sources/nk/st_0142.txt", encoding="utf8").read()
    assert "сведений банков второго уровня по банковским счетам" in t141
    assert "По результатам проведенного сопоставительного контроля" in t142
    assert "сомнения в фактическом их совершении" in t142


def test_n3548_label_not_nelogichnoe():
    s = open("docs/v3/nahodki.md", encoding="utf8").read()
    a = s.index("## Н3.5-48.")
    b = s.find("\n## ", a + 5)
    blk = s[a:b if b != -1 else None]
    assert "Ярлык: неопределённость (слабая)" in blk
    assert "нелогичное" not in blk
    assert "Расчёт:" not in blk


def test_ocenochnoe_zapusk11_rows():
    rows = [r for r in csv.DictReader(open("docs/v3/opredelennost_model_razbor.csv", encoding="utf8"))
            if r["сверка с реестрами"] == "11.40м-хвост, оценочное, запуск 11"]
    assert len(rows) == 28
    col = "итог (источник: модель, проверено по sources/nk)"
    assert all(r[col].startswith(("отклонено", "принято")) for r in rows)
    # принятое как неопределённость (А3-84) обязано нести цифры
    assert all(any(ch.isdigit() for ch in r[col]) for r in rows if r[col].startswith("принято"))


def test_st294_definition_long_contract():
    t = open("sources/nk/st_0294.txt", encoding="utf8").read()
    assert "срок действия которого составляет более 12 календарных месяцев" in t
    assert "долгосрочному контракту" in open("sources/nk/st_0129.txt", encoding="utf8").read()


def test_ocenochnoe_zapusk11_st202_298():
    rows = [r for r in csv.DictReader(open("docs/v3/opredelennost_model_razbor.csv", encoding="utf8"))
            if r["сверка с реестрами"] == "11.40м-хвост, оценочное, запуск 11 (ст. 202-298)"]
    assert len(rows) == 43
    col = "итог (источник: модель, проверено по sources/nk)"
    assert all(r[col].startswith(("отклонено", "принято")) for r in rows)
    # принятое как неопределённость (А3-84) обязано нести цифры
    assert all(any(ch.isdigit() for ch in r[col]) for r in rows if r[col].startswith("принято"))


def test_st20_defines_lgotnoe_gosudarstvo():
    t = open("sources/nk/st_0020.txt", encoding="utf8").read()
    assert "ставка налога на прибыль в размере менее 10 процентов" in t
    assert "Перечень государств с льготным налогообложением" in t
