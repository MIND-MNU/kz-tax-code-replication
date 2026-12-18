"""Г3-55: число в отчёте сравнения равно сумме ОПВР работников по коду."""
import re
from scripts.compare_indep_nk import opvr_all_workers_total


def test_opvr_upper_bound_in_report():
    tot = round(opvr_all_workers_total())
    assert tot == 612376453
    txt = open("reports/v3/sravnenie.md", encoding="utf-8").read()
    assert f"{tot:,}".replace(",", " ") + " тг в год" in txt


def test_opvr_upper_bound_in_population_readme():
    tot = round(opvr_all_workers_total())
    txt = open("data/population/README.md", encoding="utf-8").read()
    assert f"{tot:,}".replace(",", " ") + " тг в год" in txt
