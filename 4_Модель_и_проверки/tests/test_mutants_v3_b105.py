"""В3-105 п. 1: тесты, добивающие выживших мутантов по норме (не эквивалентных). Нормы: НК ст. 263-267."""
from datetime import date
import pytest
from nk.kpn import deduct_interest as di


def test_ст265_выплата_без_корректировки_НДС_целиком():
    """НК ст. 265 п. 1: корректировка НДС по умолчанию ноль, вычет равен выплате."""
    assert di.paid_obligation_deduction(1000.0) == 1000.0


def test_ст265_корректировка_больше_выплаты_даёт_ноль():
    """Вычет не бывает отрицательным и не бывает положительным при корректировке сверх выплаты."""
    assert di.paid_obligation_deduction(100.0, 200.0) == 0.0


def test_ст265_отрицательный_ранее_признанный_доход_даёт_ноль():
    assert di.paid_obligation_deduction(100.0, 0.0, -50.0) == 0.0


def test_ст263_п3_уплаченное_вознаграждение_нулевой_предел_даёт_ноль():
    assert di.interest_paid_basis(0.0, 100.0) == 0.0
    assert di.interest_paid_basis(-10.0, 100.0) == 0.0


def test_ст264_п1_отрицательный_доход_или_ноль_услуг_даёт_ноль():
    assert di.related_nonresident_services_deduction(100.0, -5.0) == 0.0
    assert di.related_nonresident_services_deduction(-1.0, 1000.0) == 0.0


def test_ст266_без_документов_вычета_нет():
    assert di.written_off_claim_deduction('court', 100.0, 100.0, documented=False) == 0.0


def test_ст263_п5_предел_каждое_слагаемое_со_своим_знаком():
    """a + d без коэффициента, b + v + g с коэффициентом СК/обязательства x 4: a=10, d=20, b=1, v=2, g=4, СК 50, обязательства 100: 30 + 0,5 x 4 x 7 = 44."""
    assert di.interest_limit(10.0, 1.0, 2.0, 4.0, 20.0, 50.0, 100.0) == 44.0
    assert di.interest_limit(10.0, 1.0, 2.0, 4.0, 20.0, 50.0, 100.0, True) == 30.0 + 0.5 * 7 * 7


def test_ст263_п5_обязательства_ровно_один_тенге_дают_коэффициент():
    """Граница: при обязательствах 1 тг коэффициент считается (СК/1), не ноль."""
    assert di.interest_limit(0.0, 1.0, 0.0, 0.0, 0.0, 3.0, 1.0) == 3.0 * 4 * 1.0


def test_ст267_роли_по_умолчанию_без_стоимости_приобретения():
    """Роль 2 без стоимости приобретения: вычет равен требованию; роль 4 без пеней: ноль."""
    assert di.doubtful_claim_deduction(2, 1000.0, 3.0) == 1000.0
    assert di.doubtful_claim_deduction(4, 1000.0, 3.0) == 0.0


def test_ст267_роль2_стоимость_уступки_больше_требования_даёт_ноль():
    assert di.doubtful_claim_deduction(2, 100.0, 3.0, acquisition_cost=200.0) == 0.0


def test_ст263_п5_пп2_исключаемые_категории_больше_максимума_дают_ноль():
    assert di.avg_liabilities([{'total': 5.0, 'excluded': 10.0}]) == 0.0


def test_ст267_п4_приобретатель_начало_срока_поздняя_дата_плюс_один_день():
    """Срок исполнения 10.01.2024, уступка 01.01.2024: начало на следующий день после срока, 11.01.2024."""
    assert di.doubtful_claim_start('assignee', 'other', due_date=date(2024, 1, 10), assignment_date=date(2024, 1, 1)) == date(2024, 1, 11)


def test_ст263_п5_пп2_пустой_список_месяцев_даёт_ноль():
    assert di.avg_liabilities([]) == 0.0


# ---- В3-105 п. 1, часть 3: income_items (НК ст. 239-247) ----
from nk.kpn import income_items as ii


def test_ст239_п2_доход_без_НДС_и_акциза_по_умолчанию_и_по_отдельности():
    """НК ст. 239 п. 2: по умолчанию НДС и акциз ноль; 1 160 000 с НДС 160 000 даёт 1 000 000; 1 000 000 с акцизом 50 000 даёт 950 000."""
    assert ii.revenue(1000.0) == 1000.0
    assert ii.revenue(1160.0, 160.0) == 1000.0
    assert ii.revenue(1000.0, 0.0, 50.0) == 950.0
    assert ii.revenue(1210.0, 160.0, 50.0) == 1000.0


def test_ст241_п2_срок_по_иному_обязательству_день_после_срока_исполнения():
    """НК ст. 241 п. 2 пп. 4): срок исполнения 10.01.2024, трёхлетний срок идёт с 11.01.2024 (ровно один день, не два и не минус один)."""
    assert ii.doubtful_start('other', date(2024, 1, 10)) == date(2024, 1, 11)
    assert ii.doubtful_start('loan', date(2024, 1, 10)) == date(2024, 1, 11)


def test_ст242_п1_без_обязательств_к_удовлетворению_по_умолчанию_и_с_ними():
    """НК ст. 242 п. 1: при ликвидации долг 1 000 за вычетом 300 к удовлетворению даёт 700; без суммы к удовлетворению 1 000; отрицательной базы нет."""
    assert ii.writeoff_income(1000.0, unclaimed_at_liquidation=True) == 1000.0
    assert ii.writeoff_income(1000.0, unclaimed_at_liquidation=True, to_be_satisfied=300.0) == 700.0
    assert ii.writeoff_income(100.0, vat=150.0, limitation_expired=True) == 0.0
    assert ii.writeoff_income(100.0, unclaimed_at_liquidation=True, to_be_satisfied=500.0) == 0.0


def test_ст243_покупатель_права_требования_без_убытка_в_доход():
    """НК ст. 243: цена приобретения выше суммы к получению: дохода нет (ноль, не отрицательное и не 0,001)."""
    assert ii.claim_assignment_income('buyer', 120.0, 100.0) == 0.0
    assert ii.claim_assignment_income('buyer', 80.0, 100.0) == 20.0
    assert ii.claim_assignment_income('seller', 80.0, 100.0) == 0.0
    assert ii.claim_assignment_income('seller', 130.0, 100.0) == 30.0


def test_ст244_п1_малый_положительный_итог_это_доход_а_не_убыток():
    """НК ст. 244 п. 1: итог 0,5 тг даёт доход 0,5 и убытка нет; итог -0,5 даёт убыток 0,5; итог 0 даёт (0, 0)."""
    assert ii.fixed_assets_group1([(10.5, 10.0, 0.0)]) == (0.5, 0.0)
    assert ii.fixed_assets_group1([(9.5, 10.0, 0.0)]) == (0.0, 0.5)
    assert ii.fixed_assets_group1([(10.0, 10.0, 0.0)]) == (0.0, 0.0)


def test_ст247_малый_положительный_результат_продажи_предприятия_доход():
    """НК ст. 247: результат 0,5 тг: доход 0,5, вычета нет; результат -0,5: вычет 0,5; ноль: (0, 0)."""
    assert ii.business_sale_result(100.5, 100.0, 0.0) == (0.5, 0.0)
    assert ii.business_sale_result(99.5, 100.0, 0.0) == (0.0, 0.5)
    assert ii.business_sale_result(100.0, 100.0, 0.0) == (0.0, 0.0)


# ---- В3-105 п. 1, часть 3: deduct_general (НК ст. 257-262) ----
from nk.kpn import deduct_general as dg


def test_ст259_неамортизируемый_и_неизвестный_вид_НДС():
    """НК ст. 259 п. 5: вид nondepreciable даёт initial_cost; неизвестный вид это ошибка, а не молчаливый ответ."""
    assert dg.vat_in_cost_kind('nondepreciable') == 'initial_cost'
    with pytest.raises(ValueError):
        dg.vat_in_cost_kind('неизвестный')


def test_ст258_п5_пп2_предел_НПП_по_умолчанию_МРП_4325():
    """НК ст. 258 п. 5 пп. 2): МРП 2026 4 325: доход 2025 года 1 млрд при МРП 3 932 даёт 254 323 МРП, предел 160 x 4 325 = 692 000; свыше 1 500 000 МРП 4 400 x 4 325 = 19 030 000."""
    assert dg.npp_limit(1_000_000_000.0, 3932.0) == 160 * 4325
    assert dg.npp_limit(1_600_000 * 3932.0, 3932.0) == 4400 * 4325


def test_ст258_п5_пп1_предел_1_МРП_на_работника_по_умолчанию_4325():
    """НК ст. 258 п. 5 пп. 1): 3 работника, уплачено 100 000: предел 3 x 4 325 = 12 975."""
    assert dg.membership_fees_deduction(100_000.0, 3) == 3 * 4325
    assert dg.membership_fees_deduction(-5.0, 3) == 0.0
    assert dg.membership_fees_deduction(-5.0, 3, nap_limit=1000.0) == 0.0


def test_ст258_п5_пп1_и_пп2_складываются_без_лишнего():
    """НК ст. 258 п. 5: paid 100 000 при 3 работниках (12 975) и paid_npp 50 000 при пределе 692 000: 12 975 + 50 000; без НПП при nap_limit=None слагаемого нет."""
    assert dg.membership_fees_deduction(100_000.0, 3, nap_limit=692_000.0, paid_npp=50_000.0) == 3 * 4325 + 50_000.0
    assert dg.membership_fees_deduction(100_000.0, 3, nap_limit=None, paid_npp=50_000.0) == 3 * 4325
    assert dg.membership_fees_deduction(10_000.0, 3) == 10_000.0


def test_ст258_п5_ч2_развилка_B_предел_по_каждому_периоду_и_без_отрицательных():
    """Р-25, вариант B: за 2026 уплачено 100 000 при 2 работниках (8 650), за 2025: 86 500 при 20 работниках по 3 932 (78 640) и отрицательное -50 при 5 работниках (0)."""
    got = dg.membership_fees_deduction(100_000.0, 2, 4325, earlier=((86_500.0, 20, 3932), (-50.0, 5, 3932)), reading='B')
    assert got == 2 * 4325 + 20 * 3932 + 0.0
    assert dg.membership_fees_deduction(-1.0, 2, 4325, earlier=((10.0, 20, 3932),), reading='B') == 10.0
    assert dg.membership_fees_deduction(5.0, 2, 4325, earlier=((1_000_000.0, 3, 1000),), reading='B') == 5.0 + 3000.0


def test_ст258_п5_ч2_вариант_A_общий_предел_и_ноль_при_отрицательном():
    """Вариант A: общий предел 1 МРП x работники отчётного периода на всё уплаченное: -5 и -10 даёт 0; 100 000 + 50 000 при 2 работниках даёт 8 650."""
    assert dg.membership_fees_deduction(-5.0, 2, 4325, earlier=((-10.0, 2, 4325),)) == 0.0
    assert dg.membership_fees_deduction(100_000.0, 2, 4325, earlier=((50_000.0, 9, 9),)) == 2 * 4325


def test_ст258_п6_вычет_отчислений_не_отрицателен():
    assert dg.social_payments_deduction(-10.0, 100.0) == 0.0
    assert dg.social_payments_deduction(100.0, -10.0) == 0.0
    assert dg.social_payments_deduction(50.0, 100.0) == 50.0


def test_ст258_п1_потери_не_отрицательны_и_в_пределах_норм():
    assert dg.natural_loss_deduction(-5.0, 10.0) == 0.0
    assert dg.natural_loss_deduction(5.0, -10.0) == 0.0
    assert dg.natural_loss_deduction(5.0, 10.0) == 5.0


def test_ст257_п11_малая_и_нулевая_разница_запасов_точно():
    """НК ст. 257 п. 11: отрицательная разница -0,0005 даёт вычет 0,0005; положительная разница 5 вычета не даёт (ровно 0)."""
    assert dg.inventory_method_change_deduction(-0.0005) == 0.0005
    assert dg.inventory_method_change_deduction(-2_000_000.0) == 2_000_000.0
    assert dg.inventory_method_change_deduction(5.0) == 0.0
    assert dg.inventory_method_change_deduction(0.0005) == 0.0


def test_ст261_п1_поездки_членов_органа_без_визы_по_умолчанию():
    assert dg.board_member_trip_deduction(100.0, 200.0, 300.0) == 600.0
    assert dg.board_member_trip_deduction(100.0, 200.0, 300.0, 50.0) == 650.0


def test_ст262_п3_представительские_не_отрицательны_и_в_пределе_1_процента():
    assert dg.representation_deduction(-5.0, 1000.0) == 0.0
    assert dg.representation_deduction(5.0, -1000.0) == 0.0
    assert dg.representation_deduction(5.0, 1000.0) == 5.0


def test_ст258_п5_пп2_отрицательный_взнос_НПП_вычета_не_даёт():
    assert dg.membership_fees_deduction(100_000.0, 3, nap_limit=692_000.0, paid_npp=-5.0) == 3 * 4325
