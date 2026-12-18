from datetime import date
import pytest
from nk.kpn import rates as R


def test_object_rates():
    assert R.object_rate('source') == 0.15 and R.object_rate('nonresident_pe') == 0.15 and R.object_rate('cfc') == 0.20


def test_activity_rates():
    assert R.kpn_by_activity(1000, 'agri') == 30 and R.kpn_by_activity(1000, 'agri_coop') == 60
    assert R.kpn_by_activity(1000, 'social', 2026) == 50 and R.kpn_by_activity(1000, 'social', 2027) == 100
    assert R.kpn_by_activity(1000, 'bank') == 250 and R.kpn_by_activity(1000, 'casino') == 250 and R.kpn_by_activity(1000, 'other') == 200
    assert R.kpn_by_activity(-5, 'other') == 0


def test_bank_split():
    assert R.bank_kpn(1000, 400) == pytest.approx(600 * 0.25 + 400 * 0.20)
    assert R.bank_kpn(1000, 0) == 250 and R.bank_kpn(1000, 5000) == 200


def test_period_and_declaration():
    assert R.tax_period() == (date(2026, 1, 1), date(2026, 12, 31), 0)
    assert R.tax_period(created=date(2026, 4, 1), liquidated=date(2026, 9, 30), simplified_months=2) == (date(2026, 4, 1), date(2026, 9, 30), 2)
    assert R.declaration_required(False) and not R.declaration_required(True) and not R.declaration_required(False, payer=False)


def test_a80_agri_subsidies():
    assert R.agri_with_subsidies(0, 1_000_000, 'agri_coop') == 60_000
    assert R.agri_with_subsidies(1000, 1000) == 60


def test_social_org_share_by_gross_income_b391():
    """Б3-91 п. 4: доля 90% по НК ст. 15 п. 1 от СГД: СГД 100 млн, соцдоход 90 млн (затраты 80 млн), иной 10 млн без затрат: налогооблагаемый 20 млн (10 соц + 10 иной).
    По налогооблагаемому 10 / 20 = 50%: общая ставка 20% = 4 000 000; по СГД 90%: вариант B 5% (2026) = 1 000 000, вариант A 10 x 5% + 10 x 20% = 2 500 000."""
    assert R.social_org_kpn(20e6, 10e6) == 4_000_000
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=90e6, reading='B') == 1_000_000
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=90e6) == 2_500_000


def test_social_org_kpn_art15_p3_p4_b393():
    """Б3-93 п. 1: НК ст. 15 п. 3 (депозиты, безвозмездное имущество) входят в долю 90%, п. 4 (подакциз) исключает."""
    # СГД 100 млн, соцдоход 85 млн, депозиты 6 млн: 91%, соцсфера
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=85e6, art15_p3_income=6e6) == 2_500_000
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=85e6, art15_p3_income=6e6, reading='B') == 1_000_000
    # без п. 3 доля 85%: общая ставка
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=85e6) == 4_000_000
    # подакцизный доход 1 тг исключает (п. 4)
    assert R.social_org_kpn(20e6, 10e6, gross_income=100e6, social_gross=85e6, art15_p3_income=6e6, excise_income=1, reading='B') == 4_000_000


def test_k1_2_social_org_excise_without_gross_income():
    """К-1.2. НК ст. 15 п. 4 (sources/nk/st_0015.txt, строка 25): «К организациям, осуществляющим деятельность в социальной сфере, не относятся
    организации, получающие доходы от деятельности по производству и реализации подакцизных товаров.» Государственный текст (sources/nk2025_kaz.txt,
    строка 275): «Әлеуметтік саладағы қызметті жүзеге асыратын ұйымдарға акцизделетін тауарларды өндіру және өткізу жөніндегі қызметтен кірістер
    алатын ұйымдар жатпайды.» Налогооблагаемый доход 20 000 000, весь от социальных видов, доход от подакцизных товаров 1 тг: ставка ст. 357 п. 2
    пп. 5) 20%, КПН 4 000 000 при любом способе расчёта доли. До правки без gross_income функция давала 1 000 000 (5%)."""
    for kw in ({'reading': 'A'}, {'reading': 'B'}):       # оба варианта развилки Р3.2-11
        assert R.social_org_kpn(20e6, 20e6, excise_income=1.0, **kw) == 4_000_000
        assert R.social_org_kpn(20e6, 20e6, excise_income=1.0, gross_income=20e6, social_gross=20e6, **kw) == 4_000_000
        assert R.social_org_kpn(20e6, 20e6, **kw) == 1_000_000                                  # без подакцизного дохода ставка 5% (2026), как раньше
        assert R.social_org_kpn(20e6, 20e6, year=2027, excise_income=1.0, **kw) == 4_000_000
    assert R.social_org_kpn(-5.0, 0.0, excise_income=1.0) == 0.0
