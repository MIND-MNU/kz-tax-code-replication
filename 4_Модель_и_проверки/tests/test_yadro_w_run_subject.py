"""Задание w_run: nk/run.py::subject_burden. Карточка docs/v5/pereprogon/5/nk.run__subject_burden.csv.
МРП 4 325, МЗП 85 000 (sources/budget2026_rus.txt ст. 8). Числа выписаны по норме."""
from types import SimpleNamespace as NS
import pytest
from nk import run

MRP, MZP = 4325, 85_000


def _row(**k):
    d = dict(subject_id=1, type='ip_simplified', turnover=12_000_000.0, wage_bill=0.0, employees=0, profit_before_tax=0.0, loss_prior_periods=0.0,
             vat_registered=False)
    d.update(k)
    return NS(**d)


def test_ip_base_reaches_ip_simplified():
    """Р-7 (docs/razvilki.md): вариант А ip_base='min': ОПВ за себя 10 % x 1 МЗП x 12 = 102 000 (Соцкодекс ст. 249 п. 1 пп. 2)); Б 'full': 10 % x 1 000 000 x 12."""
    assert run.subject_burden(_row(), 'full')['tax:ОПВ за себя'] == pytest.approx(1_200_000)
    assert run.subject_burden(_row(), 'min')['tax:ОПВ за себя'] == pytest.approx(102_000)


def test_ip_base_reaches_ip_general():
    """ИП общего режима, прибыль 3 000 000: 'full' ОПВ 10 % x 250 000 x 12 = 300 000; 'min' 10 % x 85 000 x 12 = 102 000."""
    r = _row(type='ip_general', profit_before_tax=3_000_000.0)
    assert run.subject_burden(r, 'full')['tax:ОПВ за себя'] == pytest.approx(300_000)
    assert run.subject_burden(r, 'min')['tax:ОПВ за себя'] == pytest.approx(102_000)


def test_self_employed_with_employees_raises():
    """НК ст. 718 п. 2 пп. 2): самозанятый «не использующий труд работников»; строка с работником режим не допускает: ValueError.
    Без работников прежний расчёт (ожидаемое карточки при выполненном условии: 480 000 - 48 600 = 431 400)."""
    assert run.subject_burden(_row(type='self_employed'))['total'] == pytest.approx(431_400)
    with pytest.raises(ValueError):
        run.subject_burden(_row(type='self_employed', wage_bill=1_200_000.0, employees=1))


def test_type_out_of_list_raises():
    """Вид субъекта вне перечня ('ip_patent': режима патента в НК 2025 нет) раньше молча шёл в ветку упрощёнки ТОО (4 %): ValueError."""
    assert run.subject_burden(_row(type='too_simplified'))['total'] == pytest.approx(480_000)
    with pytest.raises(ValueError):
        run.subject_burden(_row(type='ip_patent'))


@pytest.mark.parametrize('t', ['farm', 'ip_simplified'])
def test_opv_min_mzp_is_a_right(t):
    """Соцкодекс ст. 249 п. 1 пп. 2) ч. 4: при доходе меньше 1 МЗП ИП «вправе уплачивать» ОПВ с 1 МЗП. Дохода нет: по умолчанию право используется
    (10 % x 85 000 x 12 = 102 000, прежнее), opv_min_mzp=False: 0."""
    r = _row(type=t, turnover=0.0)
    assert run.subject_burden(r)['tax:ОПВ за себя'] == pytest.approx(102_000)
    assert run.subject_burden(r, opv_min_mzp=False)['tax:ОПВ за себя'] == pytest.approx(0.0)


def test_simplified_rate_of_maslikhat():
    """НК ст. 726 ч. 2: маслихат меняет ставку 4 % не более чем на 50 %: 6 % x 12 000 000 = 720 000, 2 % = 240 000."""
    assert run.subject_burden(_row(), simpl_rate=0.06)['tax:ИПН (упрощёнка)'] == pytest.approx(720_000)
    assert run.subject_burden(_row(type='too_simplified'), simpl_rate=0.02)['tax:КПН упрощёнка 4%'] == pytest.approx(240_000)
    assert run.subject_burden(_row())['tax:ИПН (упрощёнка)'] == pytest.approx(480_000)


def test_monthly_turnover_profile():
    """НК ст. 724 п. 1 ч. 2: доход уменьшается на оплату труда после превышения 24 000 МРП (103 800 000). Оборот 120 000 000, фонд 12 000 000:
    равными месяцами порог превышен в ноябре, вычет зарплат 2 месяцев: 4 % x (120 000 000 - 2 000 000) = 4 720 000. Вся выручка в январе: порог превышен
    в январе, но налоговый период полугодие (ст. 722 п. 3) и объект периода не меньше 0: первое полугодие 4 % x (120 000 000 - 6 000 000) = 4 560 000,
    второе (дохода 0, зарплаты 6 000 000) 0; итого 4 560 000 (карточка ждала 4 320 000 без деления на полугодия, см. docs/v5/yadro/w_run.md)."""
    r = _row(turnover=120_000_000.0, wage_bill=12_000_000.0, employees=10)
    assert run.subject_burden(r)['tax:ИПН (упрощёнка)'] == pytest.approx(4_720_000)
    assert run.subject_burden(r, monthly_turnover=[120_000_000.0] + [0.0] * 11)['tax:ИПН (упрощёнка)'] == pytest.approx(4_560_000)


def test_vat_switch():
    """НК ст. 503 п. 1 (16 %), ст. 101 п. 1 (обязательная постановка выше 10 000 МРП = 43 250 000), ст. 722 п. 4 пп. 2) (на упрощёнке НДС нет).
    ТОО общего режима, оборот 60 000 000, прибыль 60 000 000, входящего НДС нет: по умолчанию НДС в нагрузку не входит (прежнее, 14 400 000),
    vat=True: плюс 16 % x 60 000 000 = 9 600 000."""
    r = _row(type='too_general_small', turnover=60_000_000.0, profit_before_tax=60_000_000.0)
    base = 0.2 * 60_000_000 + (60_000_000 - 0.2 * 60_000_000) * 0.05
    assert run.subject_burden(r)['total'] == pytest.approx(base)
    b = run.subject_burden(r, vat=True)
    assert b['tax:НДС к уплате'] == pytest.approx(9_600_000) and b['total'] == pytest.approx(base + 9_600_000)
    assert run.subject_burden(r, vat=True, vat_credit=1_600_000.0)['tax:НДС к уплате'] == pytest.approx(8_000_000)
    assert 'tax:НДС к уплате' not in run.subject_burden(_row(turnover=60_000_000.0), vat=True)          # упрощёнка: не плательщик НДС
    assert 'tax:НДС к уплате' not in run.subject_burden(_row(type='too_general_small', turnover=40_000_000.0, profit_before_tax=1.0), vat=True)   # ниже порога, не на учёте


def test_employer_payments_kept():
    """Закрыто задачей W1-B (сохранение): ТОО общего режима, 2 работника по 100 000: КПН 20 % x 3 000 000 + ИПН с дивидендов 5 % x 2 400 000 = 720 000
    плюс 2 x 12 x (ОПВР 3 500 + СО 4 500 + ООСМС 3 000 + СН 5 280) = 390 720."""
    r = _row(type='too_general_small', turnover=12_000_000.0, wage_bill=2_400_000.0, profit_before_tax=3_000_000.0, employees=2)
    assert run.subject_burden(r)['total'] == pytest.approx(720_000 + 2 * 12 * (3_500 + 4_500 + 3_000 + 5_280))
