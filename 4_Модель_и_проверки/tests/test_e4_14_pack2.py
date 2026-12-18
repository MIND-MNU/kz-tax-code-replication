"""Е4-14, пачка 2 (С-1 и С-6, доля исполнителя 4): развилки Р3.9-A139 (НК ст. 816), Р3.9-75 (ст. 314), Р3.9-19 (ст. 52 п. 7 ч. 2)
и строки сверки рус/каз по ст. 432 пп. 9), ст. 742 п. 2 пп. 4)."""
import csv
from datetime import date
from pathlib import Path

import pytest

from nk.core.calendar import add_workdays
from nk.kpn2.subsoil import unproductive_well_costs
from nk.subsoil.ant import payment_due, return_due

R = Path(__file__).resolve().parents[1]


def test_r_a139_ant_payment_due_both_readings():
    # НК ст. 816, 817, ст. 64 п. 2: 2026 год: 31.03.2027 среда, 10.04.2027 суббота: оба варианта 12.04.2027
    assert return_due(2026) == date(2027, 3, 31)
    assert payment_due(2026) == payment_due(2026, reading_a139='A') == payment_due(2026, reading_a139='B') == date(2027, 4, 12)
    # 2028 год: 31.03.2029 суббота: А 10.04.2029, Б 02.04.2029 + 10 дней = 12.04.2029
    assert date(2029, 3, 31).weekday() == 5
    assert payment_due(2028) == date(2029, 4, 10) and payment_due(2028, reading_a139='B') == date(2029, 4, 12)
    with pytest.raises(ValueError):
        payment_due(2026, reading_a139='C')


def test_r75_unproductive_well_day_of_production_start():
    # НК ст. 314 пп. 1), 2): расходы дня начала добычи (20 млн) по варианту А идут «до», по варианту Б «после»
    a = unproductive_well_costs(300_000_000 + 20_000_000, 80_000_000, True)
    b = unproductive_well_costs(300_000_000, 80_000_000 + 20_000_000, True)
    assert a == {'to_pre_production_group': 320_000_000.0, 'deduction_now': 80_000_000.0}
    assert b == {'to_pre_production_group': 300_000_000.0, 'deduction_now': 100_000_000.0}


def test_r19_ten_workdays_example():
    # НК ст. 52 п. 7 ч. 2: десять рабочих дней от истечения срока обжалования (01.06.2026) и от вступления в силу судебного акта (01.09.2026)
    assert add_workdays(date(2026, 6, 1), 10) == date(2026, 6, 15)
    assert add_workdays(date(2026, 9, 1), 10) == date(2026, 9, 15)


def test_rus_kaz_rows_quotes_verbatim():
    kaz = " ".join((R / "sources/nk2025_kaz.txt").read_text(encoding="utf-8").split())
    rows = [r for r in csv.DictReader(open(R / "docs/v4/rus_kaz_polnaya.csv", encoding="utf-8", newline=""))
            if (r["статья"], r["подпункт"]) in (("432", "пп. 9)"), ("742", "пп. 4)"))]
    assert len(rows) == 2 and all(r["класс"].startswith("стиль") for r in rows)
    for r in rows:
        ru = " ".join((R / "sources/nk" / f"st_{int(r['статья']):04d}.txt").read_text(encoding="utf-8").split())
        assert " ".join(r["рус дословно"].split()) in ru and " ".join(r["каз дословно"].split()) in kaz
    # постоянная пара перевода: ст. 380 «учреждаемая» / «тағайындалатын»; ст. 434 пп. 1): стипендии обучающимся по своему основанию
    assert "является сумма денег, учреждаемая:" in (R / "sources/nk/st_0380.txt").read_text(encoding="utf-8")
    assert "тағайындалатын ақша сомасы салық салуға жататын, стипендиялар түріндегі кіріс болып табылады" in kaz
    assert "государственные стипендии, выплачиваемые лицам, обучающимся в организациях образования" in (R / "sources/nk/st_0434.txt").read_text(encoding="utf-8")
    assert "мүлік салығын төлеуші болып табылмаған жағдайда" in kaz
