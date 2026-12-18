"""Правки ядра по пачке p14: nk/ipn/property.py::held_at_least, nk/ipn/reductions.py (social_deduction_full, cfc_ipn,
reduction_400). Ожидаемые значения посчитаны по тексту норм (ссылки в комментариях)."""
from datetime import date

import pytest

from nk.ipn.property import held_at_least


# --- held_at_least -------------------------------------------------------------------------------------------------

def test_held_at_least_mode_vne_perechnya():
    # Р-3: mode только 'calendar' или 'days'; опечатка не должна молча считаться календарно
    with pytest.raises(ValueError):
        held_at_least(date(2023, 3, 1), date(2025, 2, 28), 2, 'месяцы')
    assert held_at_least(date(2023, 3, 1), date(2025, 2, 28), 2, 'calendar') is False   # НК ст. 382 п. 5 пп. 1): менее двух лет


def test_held_at_least_841_zhile():
    # НК ст. 841 пп. 1) (ст. 382 п. 5 пп. 1) в переходной редакции): регистрация до 01.01.2026, один год и более
    assert held_at_least(date(2025, 3, 1), date(2026, 3, 1), 2, 'calendar', transition_841=True) is True
    assert held_at_least(date(2025, 3, 1), date(2026, 3, 1), 2, 'calendar') is False      # основная норма: два года
    assert held_at_least(date(2025, 3, 1), date(2026, 2, 28), 2, 'calendar', transition_841=True) is False


def test_held_at_least_841_zemlya():
    # НК ст. 841 пп. 1) (ст. 382 п. 5 пп. 4)): право до 01.01.2026, один год
    assert held_at_least(date(2025, 5, 10), date(2026, 5, 10), 2, 'calendar', transition_841=True) is True


def test_held_at_least_841_ddu_i_ustupka():
    # НК ст. 841 пп. 1) (ст. 382 п. 5 пп. 2)) и пп. 2) (ст. 382 п. 6 пп. 1)): договор до 01.01.2026, два года вместо трёх
    assert held_at_least(date(2024, 6, 1), date(2026, 6, 1), 3, 'calendar', transition_841=True) is True
    assert held_at_least(date(2024, 6, 1), date(2026, 6, 1), 3, 'calendar') is False
    # договор после 01.01.2026: три года и при переходной редакции
    assert held_at_least(date(2026, 2, 1), date(2027, 12, 31), 3, 'calendar', transition_841=True) is False


def test_held_at_least_841_posle_2028_osnovnaya_norma():
    # ст. 841: приостановка «до 1 января 2028 года»; продажа 01.03.2028: основной срок два года
    assert held_at_least(date(2025, 12, 1), date(2028, 3, 1), 2, 'calendar', transition_841=True) is True
    assert held_at_least(date(2026, 6, 1), date(2028, 3, 1), 2, 'calendar', transition_841=True) is False
    assert held_at_least(date(2025, 12, 1), date(2027, 12, 1), 2, 'calendar', transition_841=True) is True
    # регистрация после 01.01.2026: два года и в период приостановки
    assert held_at_least(date(2026, 6, 1), date(2027, 12, 31), 2, 'calendar', transition_841=True) is False


def test_held_at_least_841_granica_r2_4_20():
    # Р2-4-20: регистрация ровно 01.01.2026; А как «после» (два года), Б как «до» (один год)
    assert held_at_least(date(2026, 1, 1), date(2027, 1, 2), 2, 'calendar', transition_841=True, boundary='A') is False
    assert held_at_least(date(2026, 1, 1), date(2027, 1, 2), 2, 'calendar', transition_841=True, boundary='B') is True
    with pytest.raises(ValueError):
        held_at_least(date(2026, 1, 1), date(2027, 1, 2), 2, 'calendar', transition_841=True, boundary='Б')


def test_held_at_least_prezhnee_povedenie():
    # без флага прежний счёт: два года календарно, 'days' 730 дней
    assert held_at_least(date(2024, 1, 15), date(2026, 1, 15), 2) is True
    assert held_at_least(date(2024, 1, 15), date(2026, 1, 14), 2) is False
    assert held_at_least(date(2025, 1, 1), date(2026, 1, 1), 1, mode='days') is True


# --- social_deduction_full ------------------------------------------------------------------------------------------
from nk.ipn.reductions import social_deduction_full  # noqa: E402


def test_social_deduction_full_adoption_reading_vne_perechnya():
    # НК ст. 404 п. 1 пп. 3): 882 x 4 325 = 3 814 650 за усыновлённого до 18 лет (вариант А Р3.6-2)
    assert social_deduction_full(4325, adopted_under_18=1, adoption_reading='A') == 3_814_650
    with pytest.raises(ValueError):
        social_deduction_full(4325, adopted_under_18=1, adoption_reading='Б')   # кириллическая Б


def test_social_deduction_full_odin_iz_roditelej():
    # ст. 404 п. 1 пп. 3) «одним из родителей ... за каждого такого ребенка»: 882 x 4 325 = 3 814 650 у одного родителя, у второго 0
    assert social_deduction_full(4325, disabled_children_under_18=1) == 3_814_650
    assert social_deduction_full(4325, disabled_children_under_18=1, pp3_claimed_by_other=True) == 0
    # пп. 1) за себя остаётся: 5000 x 4 325 = 21 625 000
    assert social_deduction_full(4325, inv12=True, disabled_children_under_18=1, pp3_claimed_by_other=True) == 21_625_000


def test_social_deduction_full_edinica_scheta_kaz():
    # рус «за каждое такое лицо»: 3 x 882 x 4 325 = 11 443 950; каз (nk2025_kaz.txt:7158) «әрбір ата-ана үшін»: 882 x 4 325 = 3 814 650
    assert social_deduction_full(4325, foster_children=3, adoption_reading='A') == 11_443_950
    assert social_deduction_full(4325, foster_children=3, adoption_reading='A', text='kaz') == 3_814_650
    assert social_deduction_full(4325, adopted_under_18=3, text='kaz') == 3_814_650
    # дети с инвалидностью и по каз тексту «әрбір мүгедектігі бар бала үшін»: за каждого, 2 x 3 814 650
    assert social_deduction_full(4325, disabled_children_under_18=2, text='kaz') == 7_629_300
    with pytest.raises(ValueError):
        social_deduction_full(4325, text='eng')


# --- cfc_ipn --------------------------------------------------------------------------------------------------------
from nk.ipn.reductions import cfc_ipn  # noqa: E402


def test_cfc_ipn_mrp_goda():
    # НК ст. 363 пп. 1) и сноска: порог 8500 МРП на 1 января года. МРП 4 325: 36 762 500 x 10% + 3 237 500 x 15% = 4 161 875
    assert round(cfc_ipn(40_000_000, 'A', 0.0)) == 4_161_875
    # МРП 4 000 (условный): 34 000 000 x 10% + 6 000 000 x 15% = 3 400 000 + 900 000 = 4 300 000
    assert round(cfc_ipn(40_000_000, 'A', 0.0, mrp=4000)) == 4_300_000
    # вариант Б (шкала пп. 4), 230 000 МРП): 40 000 000 ниже порога при любом МРП: 10% = 4 000 000
    assert round(cfc_ipn(40_000_000, 'B', 0.0, mrp=4000)) == 4_000_000


# --- reduction_400 --------------------------------------------------------------------------------------------------
from nk.ipn.reductions import reduction_400  # noqa: E402

_ARGS = (1_000_000, 3.01, False, 0.3, False, True, 0.0, 'rus')


def test_reduction_400_text_vne_perechnya():
    # ст. 400 п. 1 пп. 4): владение 3,01 > 3 лет, доля недропользователей 50% (рус «не более 50 процентов»): уменьшение 1 000 000
    assert reduction_400(4, 1_000_000, 3.01, False, 0.5, False, True, 0.0, 'rus') == 1_000_000
    with pytest.raises(ValueError):
        reduction_400(4, 1_000_000, 3.01, False, 0.5, False, True, 0.0, 'eng')


def test_reduction_400_podzemnye_vody():
    # пп. 4), 5): «недропользователем не признается недропользователь ... исключительно ... подземных вод ... для собственных нужд»
    for sub in (4, 5):
        assert reduction_400(sub, 1_000_000, 3.01, True, 0.3, False, True, 0.0, 'rus', subsoil_groundwater_only=True) == 1_000_000
        assert reduction_400(sub, 1_000_000, 3.01, True, 0.3, False, True, 0.0, 'rus') == 0


def test_reduction_400_emitent_nerezident():
    # пп. 4) «юридическом лице - резиденте», пп. 5) «эмитентом которых является юридическое лицо - резидент»
    for sub in (4, 5):
        assert reduction_400(sub, *_ARGS) == 1_000_000
        assert reduction_400(sub, *_ARGS, issuer_resident=False) == 0


def test_reduction_400_r3_6_3():
    # Р3.6-3: доля продана своей компании; А: пп. 4) применяется; Б: конструктивный дивиденд, 0
    assert reduction_400(4, *_ARGS, buyer='own', share_sale_reading='A') == 1_000_000
    assert reduction_400(4, *_ARGS, buyer='own', share_sale_reading='B') == 0
    assert reduction_400(4, *_ARGS, buyer='third', share_sale_reading='B') == 1_000_000
    with pytest.raises(ValueError):
        reduction_400(4, *_ARGS, share_sale_reading='Б')


def test_reduction_400_pp6_priznaki():
    # пп. 6): открытые торги, биржа РК, официальный список на день реализации: каждое условие отдельно
    assert reduction_400(6, 1_000_000, 0.5, False, 0.3, False, True, 0.0, 'rus') == 1_000_000
    assert reduction_400(6, 1_000_000, 0.5, False, 0.3, False, True, 0.0, 'rus', kz_exchange=False) == 0
    assert reduction_400(6, *_ARGS, in_official_list=False) == 0
    assert reduction_400(6, *_ARGS, open_trading=False) == 0


@pytest.mark.parametrize('sub', [7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 22, 23])
def test_reduction_400_uslovie_podpunkta(sub):
    # пп. 7)-24): условие подпункта (майнинг, даритель не агент, не гражданин РК, ...) не выполнено: уменьшения нет
    assert reduction_400(sub, *_ARGS) == 1_000_000
    assert reduction_400(sub, *_ARGS, conditions_met=False) == 0


def test_reduction_400_predely_mrp():
    # ст. 432 пп. 13): «в 12-кратном размере» МРП: 12 x 4 325 = 51 900
    assert reduction_400(20, *_ARGS, cap_mrp=12) == 51_900
    # ст. 436 пп. 12): выигрыш по одной лотерее в пределах 6 МРП: 6 x 4 325 = 25 950
    assert reduction_400(24, *_ARGS, cap_mrp=6) == 25_950
    # ст. 436 пп. 2): ЛПХ 282 МРП = 1 219 650 и 80% превышения: доход 2 219 650 -> 1 219 650 + 0,8 x 1 000 000 = 2 019 650
    assert reduction_400(24, 2_219_650, cap_mrp=282, excess_share=0.8) == pytest.approx(2_019_650)
    # без предела (пенсия, ст. 432 пп. 2)): полностью
    assert reduction_400(20, *_ARGS) == 1_000_000
