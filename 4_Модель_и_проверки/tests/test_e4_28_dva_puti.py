"""Е4-28: два пути расчёта нагрузки исходной популяции дают одно и то же.

Путь 1: nk/run.py (person_burden, subject_burden) и nk/run2.py (hh_wave2, subj_wave2): data/results/households_burden.csv,
households_burden_all.csv, subjects_burden_all.csv, отчёт reports/polnaya_nagruzka.md.
Путь 2: nk/analysis/nagruzka.py (member_burden, household_row, subject_row): data/results/v3_nagruzka.csv, по нему децили,
индексы Какуани и Суитса (raspredelenie.py) и этап 12.

До шага 2 Е4-23 пути расходились на 21 216 546,75 тг по 59 домохозяйствам (льгота работника с инвалидностью была только во
втором пути), и ни один тест этого не видел. Требуется равенство по каждому из 2 000 домохозяйств (первая волна, вторая волна,
итог) с допуском 0,005 тг и по каждому из 1 000 субъектов там, где состав налогов один.

Намеренные различия состава (путь 2 шире пути 1), равенство по ним не требуется, а проверяется их полный перечень:
- домохозяйства, только путь 2: самозанятый с доходом выше 300 МРП в месяц переводится на упрощёнку ИП (НК ст. 718 п. 2
  пп. 3)), работник-нерезидент платит ИПН у источника (ст. 692 п. 3), побочный найм (side_income_month) даёт налоги «(найм)»;
  в исходной популяции таких членов нет (признаков resident и side_income_month в households.csv нет), поэтому итоги равны;
- субъекты, только путь 2: налоги нанимателя за работников ОПВР, СО, ООСМС, СН с пометкой «(работодатель)» (НК ст. 557,
  Соцкодекс ст. 244, 248, закон об ОСМС ст. 27), НДС к уплате у плательщиков НДС (ст. 510), ИПН с заданной выплаты
  дивидендов учредителю вместо допущения полной выплаты (архетип too_dividends_founder, Е4-23 шаг 3; в исходной популяции
  его нет); режим по закону (normalise_subject) у исходных 1 000 субъектов совпадает с заданным.
"""
import pathlib

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "data" / "results"
TOL = 0.005
EXTRA_SUBJ = {"tax:ОПВР (работодатель)", "tax:СО (работодатель)", "tax:ООСМС (работодатель)", "tax:СН (работодатель)",
              "tax:НДС к уплате", "tax:ИПН дивиденды учредителю"}


def _put1_hh(hh_all: pd.DataFrame) -> pd.DataFrame:
    return hh_all.groupby("hh_id").agg(w1=("w1_total", "sum"), w2=("w2_total", "sum"), total=("total_all", "sum"))


def _put2(v3: pd.DataFrame, kind: str) -> pd.DataFrame:
    return v3[(v3.kind == kind) & (v3.archetype == "base")].set_index("id")


def _sravnit_hh(p1: pd.DataFrame, p2: pd.DataFrame) -> dict:
    """Число домохозяйств с расхождением больше TOL по первой волне, второй волне и итогу."""
    assert len(p1) == 2000 and len(p2) == 2000
    p2 = p2.reindex(p1.index)
    return {k: int(((p1[a] - p2[b]).abs() > TOL).sum())
            for k, a, b in (("w1", "w1", "w1_total"), ("w2", "w2", "w2_total"), ("total", "total", "total_direct"))}


def test_domohozyaistva_zakommichennye_faily():
    """Закоммиченные households_burden_all.csv (путь 1) и v3_nagruzka.csv (путь 2): равенство по каждому из 2 000 домохозяйств."""
    hh_all = pd.read_csv(RES / "households_burden_all.csv")
    v3 = pd.read_csv(RES / "v3_nagruzka.csv", low_memory=False)
    assert _sravnit_hh(_put1_hh(hh_all), _put2(v3, "hh")) == {"w1": 0, "w2": 0, "total": 0}
    # households_burden.csv (nk/run.py, только первая волна) равен первой волне households_burden_all.csv построчно
    hh1 = pd.read_csv(RES / "households_burden.csv")
    assert len(hh1) == len(hh_all)
    assert ((hh1.total - hh_all.w1_total).abs() > TOL).sum() == 0


def test_subekty_zakommichennye_faily():
    """Субъекты: общие налоги равны по каждому из 1 000; разница первой волны равна сумме налогов, которые есть только в пути 2."""
    s1 = pd.read_csv(RES / "subjects_burden_all.csv").set_index("subject_id")
    v3 = pd.read_csv(RES / "v3_nagruzka.csv", low_memory=False)
    s2 = _put2(v3, "subj").reindex(s1.index)
    assert len(s1) == 1000 and s2.unit_type.notna().all()
    assert (s1.type == s2.unit_type).all()
    assert ((s1.turnover - s2.econ_income).abs() > TOL).sum() == 0
    assert ((s1.w2_total - s2.w2_total).abs() > TOL).sum() == 0
    t1 = {c for c in s1.columns if c.startswith("tax:")}
    t2 = {c for c in s2.columns if c.startswith("tax:") and s2[c].fillna(0).abs().sum() > 0}
    assert t1 >= t2 - EXTRA_SUBJ, sorted(t2 - EXTRA_SUBJ - t1)
    for c in sorted(t1):
        d = (s1[c].fillna(0) - s2[c].fillna(0) if c in s2 else s1[c].fillna(0)).abs()
        assert (d > TOL).sum() == 0, c
    # было: платежи работодателя (ОПВР, СО, ООСМС, СН) были только в пути 2 и входили в разницу; после W1-B (docs/v5/yadro/w1b_platezhi_rabotodatelya.md)
    # nk.run.subject_burden считает их сам, они есть в обоих путях и проверены по столбцам выше; в разницу идут только налоги, которых нет в пути 1
    # (НДС к уплате, ИПН дивиденды учредителю). Пересборка R1 (docs/v5/yadro/r1_peresborka.md)
    extra = s2[[c for c in EXTRA_SUBJ if c in s2 and c not in s1]].fillna(0).sum(axis=1)
    assert ((s2.w1_total - s1.w1_total - extra).abs() > TOL).sum() == 0


def test_domohozyaistva_pereschet():
    """Пересчёт обоими путями на текущем коде (около 10 с): равенство по каждому из 2 000 домохозяйств."""
    from nk import run as run1, run2
    from nk.analysis import nagruzka as ng
    h = run1.households()
    lp = run2.lonely_pensioner_hh_ids(h)
    hh = h.reset_index(drop=True).copy()
    hh["w1_total"] = [run1.person_burden(r)["total"] for r in hh.itertuples()]
    hh["w2_total"] = [sum(run2.hh_wave2(r, r.hh_id in lp).values()) for r in hh.itertuples()]
    hh["total_all"] = hh.w1_total + hh.w2_total
    p2 = pd.DataFrame([ng.household_row(hid, g) for hid, g in h.groupby("hh_id", sort=True)]).set_index("id")
    assert _sravnit_hh(_put1_hh(hh), p2) == {"w1": 0, "w2": 0, "total": 0}


@pytest.mark.parametrize("pole", ["resident", "side_income_month", "side_status"])
def test_v_ishodnoi_populyacii_net_priznakov_tolko_vtorogo_puti(pole):
    """Ветви member_burden, которых нет в пути 1 (нерезидент, побочный найм), в исходной популяции не срабатывают."""
    from nk import run as run1
    h = run1.households()
    assert pole not in h.columns
    assert not ((h.status == "self_employed") & (h.income_month > 300 * 4325)).any()
