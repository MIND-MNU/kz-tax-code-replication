"""В3-12: обе ветки переключателей zerno.scenarios.run: reading (A/B) и d_variant (full/control)."""
from nk.applied.zerno import scenarios as s


def _tot(rows, key="затраты_бюджета_нетто_тг"):
    return sum(r[key] for r in rows)


def test_reading_b_differs_from_a():
    a, b = s.run(reading='A'), s.run(reading='B')
    assert a != b
    assert len(a) == len(b)


def test_d_variant_full_and_control_differ_only_on_measure_d():
    full, ctl = s.run(d_variant='full'), s.run(d_variant='control')
    assert full != ctl
    for rf, rc in zip(full, ctl):
        assert rf["маршрут"] == rc["маршрут"] and rf["меры"] == rc["меры"]
        if "D" not in rf["меры"]:
            assert rf == rc
    assert any(rf != rc for rf, rc in zip(full, ctl) if "D" in rf["меры"])


def test_d_variant_full_gain_is_larger_than_control():
    assert s.vat80_gain_per_t('full') > s.vat80_gain_per_t('control') > 0
