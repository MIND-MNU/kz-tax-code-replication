"""W1-C: nk.total.osms_disability_exempt и other_has_benefits по норме (карточки docs/v5/pereprogon/1/nk.total__osms_disability_exempt.csv,
docs/v5/pereprogon/5/nk.total__other_has_benefits.csv)."""
import pytest
from nk import total


def test_osms_disability_known_groups_kept():
    # Закон об ОСМС ст. 26 п. 1 пп. 12), ст. 28 п. 7 пп. 1): лица с инвалидностью освобождены; без инвалидности нет (совпало в карточке)
    assert total.osms_disability_exempt('inv3') is True
    assert total.osms_disability_exempt('inv12') is True
    assert total.osms_disability_exempt(None) is False
    assert total.osms_disability_exempt('other') is False          # Р3.2-9 вариант А по умолчанию


def test_osms_disability_unknown_group_raises():
    # 'inv1' вне перечня групп: опечатка не должна молча давать «платит ВОСМС»
    with pytest.raises(ValueError):
        total.osms_disability_exempt('inv1')


def test_osms_other_reading_parameter():
    # Р3.2-9: вариант Б ('inv3') освобождает группу other (ст. 26 п. 1 пп. 1), 12)); А ('veteran') и В ('parent') нет
    assert total.osms_disability_exempt('other', reading='inv3') is True
    assert total.osms_disability_exempt('other', reading='veteran') is False
    assert total.osms_disability_exempt('other', reading='parent') is False
    with pytest.raises(ValueError):
        total.osms_disability_exempt('other', reading='vet')


def test_osms_other_grounds():
    # ст. 26 п. 1 пп. 7) получатель пенсионных выплат (в том числе ветеран ВОВ), пп. 1) ребёнок: освобождены по ст. 28 п. 7 пп. 1)
    assert total.osms_disability_exempt('other', ground='7') is True
    assert total.osms_disability_exempt(None, ground='1') is True
    with pytest.raises(ValueError):
        total.osms_disability_exempt(None, ground='2')               # пп. 2) исключён


def test_other_has_benefits_basis():
    # НК ст. 563 п. 3 пп. 5), 6), ст. 597 п. 2 пп. 2): ветеран боевых действий и лицо с инвалидностью 3 группы, ребёнок с инвалидностью: льготы есть;
    # родитель, усыновитель, опекун, приёмный родитель (ст. 404 п. 1 пп. 3)) в этих подпунктах не названы: льгот нет
    assert total.other_has_benefits() is True                       # по умолчанию прежний ответ (вариант А)
    assert total.other_has_benefits(basis='veteran') is True
    assert total.other_has_benefits(basis='inv3') is True
    assert total.other_has_benefits(basis='child_disabled') is True
    for b in ('parent', 'adopter', 'guardian', 'foster'):
        assert total.other_has_benefits(basis=b) is False
    assert total.other_has_benefits(reading='parent') is False
    with pytest.raises(ValueError):
        total.other_has_benefits(basis='uncle')
