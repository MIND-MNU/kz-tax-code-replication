"""12.13: цена отказа в возврате превышения НДС (nk/applied/vozvrat_otkaz): расчёт руками и свойства."""
from datetime import date

import pytest

from nk.applied.vozvrat_otkaz.model import (Params, decl_deadline, refusal_scenario, later_audit_scenario, prob_any, expected_delay,
                                            compare_2017, add_quarters)


def test_srok_deklaracii():
    # НК ст. 505 п. 1: 15 число второго месяца после квартала
    assert decl_deadline(2026, 1) == date(2026, 5, 15)
    assert decl_deadline(2026, 4) == date(2027, 2, 15)
    assert add_quarters(2026, 4, 1) == (2027, 1)


def test_bez_otkaza_80_dney():
    r = refusal_scenario(0)
    assert r['vozvrat_bez_otkaza'] == date(2026, 8, 3) and r['dney_bez_otkaza'] == 80 and r['zaderzhano_tg'] == 0


def test_otkaz_na_kvartal_rukami():
    r = refusal_scenario(1)                                    # чтение А: задержана вся сумма
    assert r['vozvrat_posle_otkaza'] == date(2026, 11, 3)      # 55 рабочих дней после 15.08.2026 (перенос с субботы на 17.08)
    assert r['lishnih_dney'] == (date(2026, 11, 3) - date(2026, 8, 3)).days == 92
    assert round(r['cena_otkaza_tg']) == round(48_000_000 * 0.16 * 92 / 365) == 1_935_781
    assert r['penya_byudzheta_tg'] == 0.0
    assert round(r['penya_esli_by_prosrochka_tg']) == round(48_000_000 * 1.25 * 0.1575 * 92 / 365) == 2_381_918


def test_chtenie_b_dolya():
    a = refusal_scenario(1, reading='A')
    b = refusal_scenario(1, reading='B', affected_share=0.10)
    assert b['zaderzhano_tg'] == pytest.approx(4_800_000)
    assert b['cena_otkaza_tg'] == pytest.approx(a['cena_otkaza_tg'] * 0.10)


def test_monotonno_po_dlitelnosti():
    c = [refusal_scenario(k, reason='criminal_case_216_245')['cena_otkaza_tg'] for k in (1, 2, 4, 8, 12)]
    assert c == sorted(c) and len(set(c)) == 5
    assert round(refusal_scenario(4)['cena_otkaza_tg']) == 7_680_000      # 365 дней: 48 млн x 16%


def test_pozdnyaya_proverka_penya():
    r = later_audit_scenario(12)
    assert r['vozvrat_uproshchennyy'] == date(2026, 6, 5) and r['dney'] == 365
    assert round(r['penya_platelshchika_tg']) == round(48_000_000 * 1.25 * 0.1575) == 9_450_000
    # асимметрия: при той же задержке бюджет пени не платит
    assert refusal_scenario(4)['penya_byudzheta_tg'] == 0.0


def test_veroyatnost_po_postavshchikam():
    assert prob_any(1, 0.03) == pytest.approx(0.03)
    ps = [prob_any(n, 0.03) for n in (1, 3, 10, 30, 100)]
    assert ps == sorted(ps)
    assert prob_any(10, 0.03) == pytest.approx(1 - 0.97 ** 10)
    e1, e2 = expected_delay(1, 0.03, 1e8, 92, 0.16), expected_delay(100, 0.03, 1e8, 92, 0.16)
    assert e1['cena_B_tg_god'] == pytest.approx(e2['cena_B_tg_god'])      # чтение Б не зависит от числа поставщиков
    assert e2['cena_A_tg_god'] > 30 * e1['cena_A_tg_god']


def test_sravnenie_2017():
    c = compare_2017()
    assert c['obshchiy_2017'] == date(2026, 8, 31) and c['dney_2017'] == 108 and c['dney_2025'] == 80 and c['raznica_dney'] == 28
    assert c['dney_uproshchennyy'] == 21


def test_stavka_monotonno():
    lo, hi = refusal_scenario(1, Params(rate=0.12)), refusal_scenario(1, Params(rate=0.25))
    assert lo['cena_otkaza_tg'] < refusal_scenario(1)['cena_otkaza_tg'] < hi['cena_otkaza_tg']


def test_zerno_i_run(tmp_path, monkeypatch):
    import nk.applied.vozvrat_otkaz.run as run
    monkeypatch.setattr(run, 'OUT', str(tmp_path))
    res = run.main()
    z = {r['k_kvartalov']: r for r in res['zerno']}
    assert z[4]['vozvrat_tg_na_t'] == pytest.approx(3200.0) and z[4]['cena_otkaza_tg_na_t'] == pytest.approx(512.0)
    assert (tmp_path / 'scenarii.csv').exists() and (tmp_path / 'sravnenie_2017_2025.csv').exists()


def test_razvilka_st30():
    from nk.applied.vozvrat_otkaz.model import effective_reasons
    assert refusal_scenario(1, reading_30='B')['zaderzhano_tg'] == 0          # недоимка поставщика одна: по чтению Б отказа нет
    assert refusal_scenario(1, reading_30='A')['zaderzhano_tg'] == 48_000_000
    assert refusal_scenario(4, reason='criminal_case_216_245', reading_30='B')['zaderzhano_tg'] == 48_000_000   # пп. 3) ст. 30 не касается
    assert effective_reasons(('supplier_arrears', 'esf_suspended'), 'B') == ('supplier_arrears', 'esf_suspended')
    with pytest.raises(ValueError):
        effective_reasons((), 'C')
