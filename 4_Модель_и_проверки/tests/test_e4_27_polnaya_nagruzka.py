"""Е4-27: reports/polnaya_nagruzka.md собирается генератором nk/analysis/polnaya_nagruzka_otchet.py (таблицы из summary_*_all.csv,
границы развилки Р-7 и оговорка К-5 вызовами ядра). Отчёт в репозитории равен выводу генератора; числа границ проверены отдельно."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_otchet_raven_generatoru():
    from nk.analysis.polnaya_nagruzka_otchet import build
    assert (ROOT / "reports" / "polnaya_nagruzka.md").read_text(encoding="utf-8") == build()


def test_granicy_r7_i_k5():
    import pandas as pd
    from nk.analysis.polnaya_nagruzka_otchet import granicy_r7, k5
    s = pd.read_csv(ROOT / "data" / "results" / "summary_subjects_all.csv")
    g = granicy_r7(s)
    # было: КФХ a 17 133 106,85, b 153 572 599,55, ставки 0,0142 / 0,0812; ИП упрощёнка 0,0491 / 0,1155; К-5 ставки 0,025214 / 0,025135.
    # После правок ядра (docs/v5/yadro/w1b_platezhi_rabotodatelya.md: платежи работодателя с ФОТ в subject_burden; w1d_kfh.md; w_run.md) и
    # пересборки summary_subjects_all.csv (R1, docs/v5/yadro/r1_peresborka.md) стало (числа сняты с данных):
    assert round(g["farm"]["a"], 2) == 74_588_503.86 and round(g["farm"]["b"], 2) == 211_027_996.56
    assert round(g["farm"]["rate_a"], 4) == 0.0423 and round(g["farm"]["rate_b"], 4) == 0.1094
    assert round(g["ip_simplified"]["rate_a"], 4) == 0.0765 and round(g["ip_simplified"]["rate_b"], 4) == 0.1429
    k = k5(s)
    assert (k["n"], k["opv"], k["so"]) == (14, 1_428_000.0, 714_000.0)
    assert (round(k["rate"], 6), round(k["rate_alt"], 6)) == (0.052844, 0.052765)


def test_e4_29_sravnenie_form_obe_granicy_r7():
    """Е4-29 п. 1: ИП ОУР при варианте А Р-7 (своя граница, как у аудитора 5: 409 517 086,90 тг, 2,18 %); раздел «Сравнение форм» называет,
    какие выводы держатся при обоих вариантах, а какие только при Б; объяснения «за работников» в разделе больше нет."""
    import pandas as pd
    from nk.analysis.polnaya_nagruzka_otchet import granicy_r7, sravnenie
    s = pd.read_csv(ROOT / "data" / "results" / "summary_subjects_all.csv")
    g = granicy_r7(s)
    # было: ИП ОУР a 409 517 086,90, 2,18 %; «ИП на упрощёнке выше всех» при обоих вариантах; против ТОО малого в 2,93 / 1,24 раза; «ИП ОУР ниже
    # всех» только при Б (при А ниже всех КФХ 1,42 %). После правок ядра (docs/v5/yadro/w1b_platezhi_rabotodatelya.md: платежи работодателя
    # у ТОО и ИП; w1d_kfh.md; w_run.md) и пересборки summary_subjects_all.csv (R1, docs/v5/yadro/r1_peresborka.md) стало (снято с данных):
    assert round(g["ip_general"]["a"], 2) == 1_150_964_041.44 and round(g["ip_general"]["rate_a"], 4) == 0.0494
    t = sravnenie(s, g)
    assert "вывод «ИП на упрощёнке выше всех» держится только при варианте Б" in t
    assert "при варианте Б выше в 1,77 раза, при варианте А в 0,95 раза" in t
    assert "кратность «в 1,8 раза» держится только при варианте Б" in t
    assert "при варианте А у формы «самозанятый» (3,68%): вывод «ИП на общем режиме ниже всех» не держится ни при одном варианте" in t
    # было: «налоги за работников 0,00 тг» (генератор искал столбцы без пометки «(работодатель)»); после W1-B (docs/v5/yadro/w1b_platezhi_rabotodatelya.md)
    # платежи работодателя в subjects_burden_all.csv есть, генератор их называет (узкий перепрогон 10.12.2026; числа сняты с данных)
    assert "включает работников" not in t and "налоги за работников 0,00 тг" not in t
    assert "у 434 ИП на упрощёнке 709 181 122,47 тг, у ТОО 15 163 693 453,34 тг" in t
    assert "запись развилки заводит исполнитель 1" not in (ROOT / "reports" / "polnaya_nagruzka.md").read_text(encoding="utf-8")
