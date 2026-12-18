"""А4-60 (аудит 1): четыре принятые пометки 11.40м-хвост оформлены находками Н3.5-68 ... Н3.5-71 с сертификатами Lean и записями развилок.
Каждый тест считает пример находки каждой ветвью через функции ядра и сверяет числа с реестром находок, реестром развилок и сертификатом."""
import csv
import re

NAH = "docs/v3/nahodki.md"
RAZ = "docs/razvilki.md"
KAZ = "sources/nk2025_kaz.txt"


def _block(path, head):
    """Текст записи реестра от заголовка «## <номер>.» до следующего заголовка."""
    t = open(path, encoding="utf8").read()
    found = re.findall(r"(?ms)^## " + re.escape(head) + r"\. .*?(?=^## |\Z)", t)
    assert len(found) == 1, head
    return found[0]


def _st(n):
    return open(f"sources/nk/st_{n:04d}.txt", encoding="utf8").read()


def _reestry(fid, lean):
    """Находка стоит в списке сертификатов (исполнитель 18, готово), в срезе по ст. 27 и в масштабе; сертификат без sorry, axiom, native_decide."""
    row = [r for r in csv.DictReader(open("docs/v3/sertifikaty_spisok.csv", encoding="utf8")) if r["находка"] == fid]
    assert len(row) == 1 and row[0]["исполнитель"] == "18" and row[0]["файл сертификата"].endswith(lean) and row[0]["статус"].startswith("готово")
    src = open("lean/Certificates/nahodki/" + lean, encoding="utf8").read()
    assert f"Сертификат находки {fid} " in src and not re.findall(r"\b(sorry|axiom|native_decide)\b", src)
    srez = {r["номер"]: r for r in csv.DictReader(open("docs/v3/konstitucionnyi_srez_vse.csv", encoding="utf8"))}
    assert srez[fid]["затронуто"] == "определённость"
    mas = {r["id"]: r for r in csv.DictReader(open("data/results/v3_masshtab_vse.csv", encoding="utf8"))}
    assert mas[fid]["group"] == "В"
    return src


def test_n3_5_68_st331_p3():
    """Н3.5-68, Р3.9-331-1: НК ст. 331 п. 3, способ счёта численности за период не назван; КПН 2 000 000 тг: уменьшение 2 000 000 или 1 000 000 тг."""
    from nk.kpn.reduction_337 import disabled_org_kpn_reduction
    t = _st(331)
    assert "в зависимости от численности работников, являющихся лицами с инвалидностью, в течение отчетного налогового периода" in t
    assert t.count("среднегодов") == 1 and "среднегодовая численность лиц с инвалидностью составляет не менее 51 процента" in t
    months = [8] * 6 + [12] * 6
    vetvi = {"А": sum(months) // 12, "Б": min(months), "В": months[-1]}          # средняя за год, наименьшая, на конец периода
    assert vetvi == {"А": 10, "Б": 8, "В": 12}
    res = {k: disabled_org_kpn_reduction(2_000_000, n, 0.95) for k, n in vetvi.items()}
    assert res == {"А": 2_000_000, "Б": 1_000_000, "В": 2_000_000}
    assert disabled_org_kpn_reduction(2_000_000, months[0], 0.95) == 1_000_000      # число на начало года
    nah, raz = _block(NAH, "Н3.5-68"), _block(RAZ, "Р3.9-331-1")
    for b in (nah, raz):
        assert "2 000 000" in b and "1 000 000" in b and "в течение отчетного налогового периода" in b
    assert "Р3.9-331-1" in nah and "Н3.5-68" in raz and "переключателя нет" in raz and "disabled_count" in raz
    src = _reestry("Н3.5-68", "N3_5_68.lean")
    assert "umenshenie 2000000 (srednyaya mesyacy) = 2000000" in src and "umenshenie 2000000 (naimenshaya mesyacy) = 1000000" in src


def test_n3_5_69_st335_p6():
    """Н3.5-69, Р3.9-335-1: НК ст. 335 п. 6, один знаменатель на два периода разной длины; КПН 18 000 000, 36 000 000 или 24 000 000 тг."""
    from nk.kpn.core import rate
    from nk.kpn2.cfc_reductions import period_adjustment
    t = _st(335)
    for q in ("Пн × К1 + Пн+1 × К2", "К1 = НП (СН)1 / НП (СН)3", "К2 = НП (СН)2 / НП (СН)3",
              "НП (СН)3 – общее количество месяцев отчетного периода в иностранном государстве"):
        assert q in t
    assert "облагаемый доход контролируемых иностранных компаний и постоянных учреждений контролируемых иностранных компаний – 20 процентов" in _st(357)
    assert rate("other") == 0.20
    p1, p2 = 60_000_000, 120_000_000
    vetvi = {"А": period_adjustment(p1, p2, 6, 6, 12),                                    # знаменатель: длина следующего периода
             "Б": period_adjustment(p1, p2, 6, 6, 6),                                     # знаменатель: длина первого периода
             "В": period_adjustment(p1, 0, 6, 0, 6) + period_adjustment(0, p2, 0, 6, 12)}  # у каждого слагаемого длина своего периода
    assert vetvi == {"А": 90_000_000, "Б": 180_000_000, "В": 120_000_000}
    assert {k: round(v * 0.20) for k, v in vetvi.items()} == {"А": 18_000_000, "Б": 36_000_000, "В": 24_000_000}
    assert period_adjustment(p1, p2, 6, 6, 12) == p1 * 6 / 12 + p2 * 6 / 12                # при равной длине периодов чтения совпадают
    nah, raz = _block(NAH, "Н3.5-69"), _block(RAZ, "Р3.9-335-1")
    for b in (nah, raz):
        assert all(x in b for x in ("90 000 000", "180 000 000", "120 000 000", "18 000 000", "36 000 000", "24 000 000", "К1 = НП (СН)1 / НП (СН)3"))
    assert "Р3.9-335-1" in nah and "Н3.5-69" in raz and "переключателя нет" in raz and "foreign_period_months" in raz
    src = _reestry("Н3.5-69", "N3_5_69.lean")
    assert "pribyl 60000000 120000000 6 6 12 12 = 90000000" in src and "= 18000000" in src and "= 36000000" in src and "= 24000000" in src


def test_n3_5_70_st335_p8():
    """Н3.5-70, Р3.9-335-2: НК ст. 335 п. 8 ч. 1, доля контроля «в процентах» при контроле, определённом без процентов; КПН 2 000 000 или 20 000 000 тг."""
    from nk.kpn2.cfc_profit import total_cfc_profit
    from nk.kpn2.cfc_reductions import direct_coefficient
    t, t332 = _st(335), _st(332)
    assert "Х – доля прямого участия или прямого контроля резидента в каждой контролируемой иностранной компании, в процентах" in t
    kontrol = [ln for ln in t332.split("\n") if ln.startswith("4) контроль – ")][0]
    pryamoi = [ln for ln in t332.split("\n") if ln.startswith("20) прямой контроль – ")][0]
    assert "международными стандартами финансовой отчетности" in kontrol and "процент" not in kontrol and "процент" not in pryamoi
    assert "лицо связано с резидентом посредством контроля" in t332
    assert "тікелей қатысу немесе тікелей бақылау жасау үлесі, пайызбен" in open(KAZ, encoding="utf8").read()
    assert "контролируемых иностранных компаний – 20 процентов" in _st(357)
    vetvi = {"А": total_cfc_profit([100_000_000], [direct_coefficient(10)]),      # Х равно доле участия
             "Б": total_cfc_profit([100_000_000], [direct_coefficient(100)])}     # Х равно 100: контроль не делится
    assert {k: round(v) for k, v in vetvi.items()} == {"А": 10_000_000, "Б": 100_000_000}
    assert {k: round(v * 0.20) for k, v in vetvi.items()} == {"А": 2_000_000, "Б": 20_000_000}
    nah, raz = _block(NAH, "Н3.5-70"), _block(RAZ, "Р3.9-335-2")
    for b in (nah, raz):
        assert all(x in b for x in ("10 000 000", "100 000 000", "2 000 000", "20 000 000", "в процентах"))
    assert "Р3.9-335-2" in nah and "Н3.5-70" in raz and "переключателя нет" in raz and "share_percent" in raz
    src = _reestry("Н3.5-70", "N3_5_70.lean")
    assert "kpn (pribyl 100000000 10) = 2000000" in src and "kpn (pribyl 100000000 100) = 20000000" in src


def test_n3_5_71_st462_p9():
    """Н3.5-71, Р3.9-462-1: НК ст. 462 п. 9, «одной из следующих сумм» у комиссионера; переключатель reading_462, три ветки: НДС 1 760 000, 160 000, 1 600 000 тг."""
    import pytest
    from nk.nds.core import vat_rate
    from nk.nds.turnover_size import commission_size
    t = _st(462)
    assert "размер оборота по реализации комиссионера определяется в размере одной из следующих сумм" in t
    assert "размер оборота по реализации экспедитора определяется в размере следующих сумм" in t
    p7 = [ln for ln in t.split("\n") if ln.startswith("7. ")][0]
    p7_3 = [ln for ln in t.split("\n") if ln.startswith("3) договором поручения")][0]
    assert "в размере вознаграждения без включения в него налога на добавленную стоимость, предусмотренного" in p7 and "нерезидент" not in p7 + p7_3
    kaz = open(KAZ, encoding="utf8").read()
    assert "мынадай сомалардың бірінің" in kaz and "экспедитордың өткізу бойынша айналымының мөлшері мынадай сомалардың:" in kaz
    assert "ставка налога на добавленную стоимость составляет 16 процентов" in _st(503) and vat_rate() == 0.16
    fee, nonres = 1_000_000, 10_000_000
    oborot = {"A": commission_size(fee, nonres), "B": commission_size(fee, nonres, reading_462='B'), "C": commission_size(fee, nonres, reading_462='C')}
    assert oborot == {"A": 11_000_000, "B": 1_000_000, "C": 10_000_000}
    assert commission_size(fee, nonres, reading_462='A') == commission_size(fee, nonres) == fee + nonres      # умолчание прежнее
    assert {k: round(v * vat_rate()) for k, v in oborot.items()} == {"A": 1_760_000, "B": 160_000, "C": 1_600_000}
    # без услуг нерезидента (и у поверенного, п. 7 пп. 3)) все чтения дают вознаграждение
    assert commission_size(fee) == commission_size(fee, reading_462='B') == commission_size(fee, reading_462='C') == fee
    with pytest.raises(ValueError):
        commission_size(fee, nonres, reading_462='D')
    doc = commission_size.__doc__
    assert "Р3.9-462-1" in doc and "У поверенного (п. 7 пп. 3)) оборот определяется только" in doc and "у поверенного, комиссионера и экспедитора оборот равен" not in doc
    nah, raz = _block(NAH, "Н3.5-71"), _block(RAZ, "Р3.9-462-1")
    for b in (nah, raz):
        assert all(x in b for x in ("160 000", "1 600 000", "1 760 000", "одной из следующих сумм", "reading_462"))
    assert "Р3.9-462-1" in nah and "Н3.5-71" in raz
    tab = {r["развилка"]: r for r in csv.DictReader(open("data/results/v3_razvilki_tablica.csv", encoding="utf8"))}["Р3.9-462-1"]
    assert tab["переключатель"] == "есть" and "commission_size(reading_462)" in tab["функции"] and tab["оба_варианта_в_тесте"] == "True"
    src = _reestry("Н3.5-71", "N3_5_71.lean")
    assert "nds 1000000 = 160000" in src and "nds 10000000 = 1600000" in src and "nds (1000000 + 10000000) = 1760000" in src


def test_a4_60_razvilki_bez_pereklyuchatelya():
    """Три записи развилок А4-60 без нового переключателя стоят в таблице развилок с причиной; четвёртая (ст. 462 п. 9) с переключателем."""
    tab = {r["развилка"]: r for r in csv.DictReader(open("data/results/v3_razvilki_tablica.csv", encoding="utf8"))}
    # было: три записи «без переключателя»; правки ядра p21, p22 (docs/v5/yadro) добавили переключатели, таблица развилок обновлена (I4)
    for rid, fn in (("Р3.9-331-1", "disabled_org_kpn_reduction(count_reading)"), ("Р3.9-335-1", "period_adjustment(foreign_period_months_2)"),
                    ("Р3.9-335-2", "direct_coefficient(control_reading)")):
        assert tab[rid]["переключатель"] == "есть" and fn in tab[rid]["функции"] and not tab[rid]["причина"]
    assert tab["Р3.9-462-1"]["переключатель"] == "есть"
