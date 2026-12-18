"""В3-12 (исполнитель 7, запуск 8.12.2026): тесты на развилки из docs/v3/perekljuchateli.csv,
у которых имя функции не встречалось в tests/. Проверяются свойства, которые видны по коду; значения норм не выбираются.

- nk/analysis/povedenie.py::mechanism (Р-ведение: вид изменения при смене формы);
- nk/applied/arenda/potok.py::forms_for (Р3.4-3 чтение A/B, ip_property, vat_payer);
- nk/applied/zerno/scenarios.py::measure_set (чтение возврата reading, вариант меры D d_variant);
- nk/applied/intl/emtr.py::kz_allowance (переключатель reading: в теле функции не используется, см. тест ниже).
"""
import pytest

from nk.analysis.povedenie import mechanism
from nk.applied.arenda.potok import forms_for
from nk.applied.zerno.scenarios import measure_set, vat80_gain_per_t, avg_refund_per_t
from nk.applied.zerno.transport import ROUTES
from nk.applied.intl.emtr import kz_allowance


# --- nk/analysis/povedenie.py::mechanism -------------------------------------------------

def test_mechanism_each_branch():
    assert mechanism('ИП', 'ИП') == 'без изменения'
    assert mechanism('ИП', 'ТОО ОУР') == 'смена режима или формы'
    assert mechanism('ТОО ОУР вариант', 'ТОО ОУР') == 'зарплата и дивиденды ТОО'


def test_mechanism_splitting_has_priority_over_no_change():
    # дробление распознаётся раньше проверки «без изменения»: строка с дроблением и базовой формой
    # относится к дроблению, а не к «без изменения»
    assert mechanism('ТОО ОУР дробление', 'ТОО ОУР дробление') == 'дробление'
    assert mechanism('дробление ИП', 'ИП') == 'дробление'


def test_mechanism_salary_branch_needs_toо_baseline():
    # ветка «зарплата и дивиденды ТОО» только когда базовая форма тоже ТОО ОУР
    assert mechanism('ТОО ОУР вариант', 'ИП') == 'смена режима или формы'


# --- nk/applied/arenda/potok.py::forms_for ----------------------------------------------

def test_forms_for_reading_A_adds_200_only_for_ip_forms():
    assert forms_for('ip_simpl', reading='A')['200'] == 4
    assert forms_for('ip_gen', reading='A')['200'] == 4
    assert '200' not in forms_for('ip_simpl', reading='B')
    assert '200' not in forms_for('fiz', reading='A')


def test_forms_for_reading_default_is_A():
    assert forms_for('ip_simpl')['200'] == 4


def test_forms_for_ip_property_B_adds_700_for_ip_only():
    assert forms_for('ip_gen', reading='B', ip_property='B')['700'] == 1
    assert '700' not in forms_for('ip_gen', reading='B', ip_property='A')
    assert forms_for('too_gen', reading='B', ip_property='B')['700'] == 1   # базовая форма ТОО уже с 700


def test_forms_for_current_payments_add_701():
    assert forms_for('fiz', current=True)['701'] == 1
    assert '701' not in forms_for('fiz', current=False)


def test_forms_for_vat_payer_only_for_gen_forms():
    assert forms_for('ip_gen', reading='B', vat_payer=True)['300'] == 4
    assert forms_for('too_gen', reading='B', vat_payer=True)['300'] == 4
    assert '300' not in forms_for('ip_simpl', reading='B', vat_payer=True)


# --- nk/applied/zerno/scenarios.py::measure_set ------------------------------------------

@pytest.mark.parametrize('reading', ['A', 'B'])
def test_measure_set_reading_goes_to_refund_per_tonne(reading):
    m = measure_set(ROUTES[0], '', reading=reading)
    assert m.vat_refund_tg_t == pytest.approx(avg_refund_per_t(reading))


def test_measure_set_D_variant_only_when_D_in_combo():
    r = ROUTES[0]
    assert measure_set(r, 'D', d_variant='full').vat_gain_tg_t == pytest.approx(vat80_gain_per_t('full'))
    assert measure_set(r, 'D', d_variant='control').vat_gain_tg_t == pytest.approx(vat80_gain_per_t('control'))
    assert measure_set(r, 'A', d_variant='full').vat_gain_tg_t == 0.0


def test_vat80_full_is_not_below_control():
    # вариант «full» (снятие уменьшения 80%) не может давать меньший выигрыш, чем «control» (зачёт ст. 490 п. 4)
    assert vat80_gain_per_t('full') >= vat80_gain_per_t('control') > 0


# --- nk/applied/intl/emtr.py::kz_allowance -----------------------------------------------

def test_kz_allowance_has_no_reading_parameter():
    # В3-106: мёртвый переключатель reading убран; развилки за ним в нормах не было (ст. 280 п. 2 задаёт одну формулу)
    import inspect
    assert 'reading' not in inspect.signature(kz_allowance).parameters
    with pytest.raises(TypeError):
        kz_allowance('MAE', 0.2, reading='cap')
