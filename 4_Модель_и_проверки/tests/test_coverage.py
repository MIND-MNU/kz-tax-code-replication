from nk.verify.coverage import find_uncovered, find_uncovered_person_with_staff, self_implies_simplified_possible


def test_uncovered_subject_is_non_ip_person_with_staff_or_over_limit():
    r = find_uncovered()
    assert r is not None and r['typ'] == 0          # единственный непокрытый: физлицо не ИП вне режима самозанятого


def test_person_with_staff_has_no_regime():
    assert find_uncovered_person_with_staff()       # пробел: физлицо без статуса ИП с работниками (ст. 718 п. 2 пп. 2))


def test_self_employed_fits_simplified_limit():
    assert self_implies_simplified_possible()
