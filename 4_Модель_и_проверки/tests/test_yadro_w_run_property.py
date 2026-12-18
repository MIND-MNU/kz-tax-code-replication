"""Задание w_run: nk/run.py::property_gain_taxable (НК ст. 382 п. 5, ст. 383 п. 1, ст. 841 пп. 1)).
Карточка docs/v5/pereprogon/3/nk.run__property_gain_taxable.csv. Продажа по умолчанию 01.07.2026, регистрация = продажа минус срок."""
from datetime import date
import pytest
from nk import run


def test_defaults_unchanged():
    """Прежнее поведение (жильё в РК, продажа 01.07.2026): 0,5 года облагается, 1,0 и 1,5 года (регистрация до 2026, нужен год, ст. 841 пп. 1)) нет."""
    assert run.property_gain_taxable(0.5) is True
    assert run.property_gain_taxable(1.0) is False and run.property_gain_taxable(1.5) is False


def test_sale_after_suspension():
    """Ст. 841: приостановка до 01.01.2028; продажа 01.07.2028, срок 1,5 года (регистрация 2027): основная редакция ст. 382 п. 5 пп. 1)
    «два года и более»: облагается."""
    assert run.property_gain_taxable(1.5, sale_date=date(2028, 7, 1)) is True
    assert run.property_gain_taxable(2.5, sale_date=date(2028, 7, 1)) is False


def test_ddu_contract():
    """Ст. 841 пп. 1) в редакции пп. 2) ст. 382 п. 5 (sources/nk/st_0841.txt:12): договор ДДУ до 01.01.2026 и два года и более от договора до продажи:
    дохода нет, хотя регистрация полгода назад."""
    assert run.property_gain_taxable(0.5, ddu_contract_years=2.5) is False
    assert run.property_gain_taxable(0.5, ddu_contract_years=1.0) is True


def test_transport():
    """Ст. 382 п. 5 пп. 3): транспорт с регистрацией в РК, год и более: дохода нет; на иностранном учёте освобождения нет (облагается при любом сроке)."""
    assert run.property_gain_taxable(1.0, kind='transport') is False
    assert run.property_gain_taxable(0.5, kind='transport') is True
    assert run.property_gain_taxable(1.0, kind='transport', in_kz=False) is True
    assert run.property_gain_taxable(1.5, kind='transport', sale_date=date(2028, 7, 1)) is False   # с 2028 года у транспорта по-прежнему год


def test_land_purpose():
    """Ст. 841 пп. 1) в редакции пп. 4): земля, год при регистрации до 2026 и неизменном целевом назначении; назначение изменено: облагается при любом сроке
    (ст. 383 п. 1 пп. 3))."""
    assert run.property_gain_taxable(1.0, kind='land') is False
    assert run.property_gain_taxable(1.0, kind='land', purpose_ok=False) is True


def test_other_and_abroad():
    """Ст. 383 п. 1 пп. 3): прочее недвижимое (нежилое помещение) облагается независимо от срока; пп. 4): жильё за рубежом тоже."""
    assert run.property_gain_taxable(3.0, kind='other') is True
    assert run.property_gain_taxable(3.0, in_kz=False) is True


def test_spouses_joint():
    """Ст. 383 п. 1 ч. 3 (sources/nk/st_0383.txt:8-10): жильё получено при разводе в дар от супруга полгода назад, общая совместная собственность
    зарегистрирована три года назад: срок с даты общей собственности, дохода нет."""
    assert run.property_gain_taxable(0.5, joint_years=3.0) is False


def test_kind_out_of_list():
    with pytest.raises(ValueError):
        run.property_gain_taxable(1.0, kind='flat')
