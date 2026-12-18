"""12.14 (подраздел 9.7): порог обязательной постановки на учёт по НДС и ставка 16%: переход малого и среднего бизнеса.

Ядро: порог и ставка НК 2025 берутся из nk/nds/core.py (REG_THRESHOLD_MRP: НК ст. 99 п. 4 пп. 2); vat_rate: ст. 503 п. 1), обязанность встать
на учёт из nk/nds/core.py::must_register (ст. 101 п. 1, 4; ст. 99 п. 3), НДС к уплате из nk/nds/core.py::vat_period (ст. 502), ставка при
снятии с учёта из nk/nds/payment.py::deregistration_rate (ст. 503 п. 5), ставка КПН из nk/kpn/core.py::RATES (ст. 357 п. 2 пп. 5)), ставка
упрощённого режима из nk/regimes/core.py::SIMPL_RATE (ст. 726). Прежний кодекс (НК 2017) в ядре не закодирован (vat_rate для года до 2026
даёт ValueError), поэтому его порог и ставка заданы здесь со ссылкой на sources/nk2017/nk2017_na_2025-12-26_rus.txt.

Типовой субъект (синтетический): R выручка неплательщика за год (деньги от покупателей, НДС в ней нет), b доля выручки от покупателей,
которые сами плательщики НДС и берут налог в зачёт (B2B), c закупки (в ценах с НДС поставщика) к R, s доля закупок у поставщиков-плательщиков
со счётом-фактурой (ст. 480 п. 6). Допущения цены (docs/v4/porog_nds/dopushcheniya.csv, 14-1, 14-2): покупатель-плательщик платит ту же цену
без НДС (НДС ему возмещается зачётом); для конечного покупателя переключатель bearer: 'seller' (цена для покупателя не меняется, НДС
выделяется из прежней цены, по умолчанию, как VAT_BEARER = 'seller' в nk/vat_pop.py) или 'buyer' (цена растёт на ставку НДС).
"""
from dataclasses import dataclass

from nk.ipn.params import Params
from nk.kpn.core import RATES as KPN_RATES
from nk.nds.core import REG_THRESHOLD_MRP, must_register, vat_period, vat_rate
from nk.nds.payment import deregistration_rate
from nk.regimes.core import SIMPL_RATE

MRP = Params().mrp                                    # 4 325 тг на 2026 год (закон о республиканском бюджете, sources/budget2026_rus.txt)
RATE_2025 = vat_rate('std', 2026)                     # НК ст. 503 п. 1: 16%
THR_MRP_2025 = REG_THRESHOLD_MRP                      # НК ст. 99 п. 4 пп. 2): 10 000 МРП
RATE_2017 = 0.12                                      # НК 2017 ст. 422 п. 1 (sources/nk2017/nk2017_na_2025-12-26_rus.txt, строка 8788): 12%
THR_MRP_2017 = 20_000                                 # НК 2017 ст. 82 п. 4 ч. 1 (там же, строка 1663): минимум оборота 20 000 МРП
KPN = KPN_RATES['other']                              # НК ст. 357 п. 2 пп. 5): 20%
SIMPL = SIMPL_RATE                                    # НК ст. 726 ч. 1: 4%
BEARERS = ('seller', 'buyer')

KODEKSY = {'2025': (THR_MRP_2025, RATE_2025), '2017': (THR_MRP_2017, RATE_2017)}


def porog(kodeks: str = '2025', mrp: float = MRP) -> float:
    """Порог в тенге при одном и том же МРП (сравнение двух кодексов при МРП 2026 года)."""
    return KODEKSY[kodeks][0] * mrp


def stavka(kodeks: str = '2025') -> float:
    return KODEKSY[kodeks][1]


@dataclass
class Subekt:
    R: float              # выручка неплательщика за год, тг
    b: float = 0.0        # доля выручки от покупателей-плательщиков НДС (B2B)
    c: float = 0.0        # закупки с НДС поставщика к R
    s: float = 1.0        # доля закупок у поставщиков-плательщиков со счётом-фактурой
    e: float = 0.0        # доля экспорта в R (нулевая ставка, НК ст. 503 п. 4 ч. 1; цена покупателя без НДС)


def _check(x: Subekt, bearer: str):
    if bearer not in BEARERS:
        raise ValueError(f'bearer={bearer!r}: допустимо {BEARERS}')
    if not (0 <= x.b <= 1 and 0 <= x.s <= 1 and 0 <= x.e <= 1 and x.b + x.e <= 1 and x.c >= 0):
        raise ValueError(f'доли вне [0, 1]: {x}')


def platelshchik(x: Subekt, kodeks: str = '2025', bearer: str = 'seller') -> dict:
    """Год субъекта на учёте по НДС при той же сделке (устойчивое состояние: год после постановки, НК ст. 99 п. 5, ст. 101 п. 3).
    Облагаемый оборот без НДС (ст. 461 п. 1): B2B и экспорт по прежней цене без НДС; конечный покупатель: при bearer='seller' из прежней цены
    выделяется НДС, R x (1 - b - e) / (1 + ставка); при 'buyer' оборот прежний, цена покупателя выше на ставку.
    Зачёт (ст. 480 п. 1, 6): НДС в цене закупок у плательщиков, s x c x R x ставка / (1 + ставка).
    Для НК 2025 НДС к уплате считает ядро (nk/nds/core.py::vat_period, ст. 502 п. 1); для НК 2017 та же формула со ставкой 12%.
    Возвращает: оборот, начислено, зачёт, к уплате, изменение прибыли до подоходного налога против неплательщика (отрицательное: нагрузка)."""
    _check(x, bearer)
    r = stavka(kodeks)
    dom_b2b = x.b * x.R
    b2c = (1 - x.b - x.e) * x.R
    b2c_net = b2c / (1 + r) if bearer == 'seller' else b2c
    oborot_std = dom_b2b + b2c_net
    oborot_zero = x.e * x.R
    zachet = x.s * x.c * x.R * r / (1 + r)
    if kodeks == '2025':
        res = vat_period(turnover_std=oborot_std, turnover_zero=oborot_zero, credit=zachet, year=2026)
        nachisleno, k_uplate = res.accrued, res.payable
    else:
        nachisleno = r * oborot_std
        k_uplate = nachisleno - zachet
    # деньги от покупателей без НДС минус закупки без возмещаемого НДС; у неплательщика R - c x R
    pribyl_delta = (oborot_std + oborot_zero) - x.R + zachet
    return {'oborot': oborot_std + oborot_zero, 'nachisleno': nachisleno, 'zachet': zachet, 'k_uplate': k_uplate,
            'delta_pribyli': pribyl_delta, 'nagruzka': -pribyl_delta}


def koef_k(b: float, sc: float, kodeks: str = '2025', e: float = 0.0, bearer: str = 'seller') -> float:
    """Прирост нагрузки при постановке на учёт в доле выручки: k = ставка / (1 + ставка) x ((1 - b - e) - s x c) при bearer='seller';
    при 'buyer' только выигрыш зачёта: -ставка / (1 + ставка) x s x c."""
    r = stavka(kodeks)
    if bearer == 'seller':
        return r / (1 + r) * ((1 - b - e) - sc)
    return -r / (1 + r) * sc


def tochka_bezubytochnosti_sc(b: float, e: float = 0.0) -> float:
    """Доля закупок с зачётом s x c, при которой учёт по НДС не меняет прибыль (bearer='seller'): s x c = 1 - b - e. Не зависит от ставки."""
    return 1 - b - e


def obryv(x: Subekt, kodeks: str = '2025', bearer: str = 'seller') -> dict:
    """Обрыв у порога: субъект с выручкой ровно на пороге (учёта нет, ст. 101 п. 1: «превышает») и на 1 тенге больше (учёт есть).
    Сравниваются устойчивые состояния (год после постановки). Возвращает нагрузку до и после, скачок до и после КПН (ст. 357 п. 2 пп. 5))."""
    thr = porog(kodeks)
    if kodeks == '2025':
        assert not must_register(thr) and must_register(thr + 1)          # ст. 101 п. 1: строго больше порога
    x1 = Subekt(thr + 1, x.b, x.c, x.s, x.e)
    p = platelshchik(x1, kodeks, bearer)
    skachok = p['nagruzka']                      # при R = порог нагрузка от НДС 0, сверх неё +1 тенге выручки ничего не меняет
    return {'porog': thr, 'skachok_do_kpn': skachok, 'skachok_posle_kpn': skachok * (1 - KPN), 'dolya_vyruchki': skachok / x1.R,
            'k_uplate': p['k_uplate']}


def mertvaya_zona(m: float, b: float, sc: float, kodeks: str = '2025', e: float = 0.0, bearer: str = 'seller') -> float | None:
    """Выручка R2, при которой плательщик впервые зарабатывает столько же, сколько неплательщик на самом пороге (прибыль до налога у
    неплательщика m x R, у плательщика (m - k) x R; КПН пропорционален прибыли и равенства не меняет). Между порогом и R2 рост выручки
    снижает прибыль против стояния на пороге («мёртвая зона»). k <= 0: зоны нет (None не возвращается, возвращается порог);
    m <= k: прибыль на учёте не догоняет никогда (None)."""
    thr = porog(kodeks)
    k = koef_k(b, sc, kodeks, e, bearer)
    if k <= 0:
        return thr
    if m <= k:
        return None
    return m * thr / (m - k)


def marzha_vybora_uproshchenki(b: float, sc: float, e: float = 0.0, bearer: str = 'seller') -> float:
    """ТОО выше порога выбирает между общим порядком с НДС (КПН 20% с прибыли (m - k) x R, ст. 357 п. 2 пп. 5)) и упрощённой декларацией
    (4% дохода, ст. 726 ч. 1; не плательщик НДС, ст. 722 п. 4 пп. 2), ст. 99 п. 3 пп. 4)). Упрощёнка выгоднее при марже m выше
    m* = (4% - (1 - 20%) x k) / 20%. Социальный налог, дивиденды и условия ст. 723 не учитываются (dopushcheniya.csv, 14-4)."""
    k = koef_k(b, sc, '2025', e, bearer)
    return (SIMPL - (1 - KPN) * k) / KPN


def lovushka(R_god_vhoda: float, R_dalee: float, b: float, c: float, s: float = 1.0, let: int = 4, bearer: str = 'seller') -> dict:
    """Н4.14-2. Плательщик, вставший на учёт в году превышения порога, остаётся на учёте при любом последующем обороте: ст. 103 п. 1 знает два
    основания снятия (переход на специальный режим, прекращение деятельности или ликвидация); добровольного снятия при обороте ниже порога,
    как в НК 2017 ст. 85 п. 1, нет. Сравнение с конкурентом с тем же оборотом R_dalee, не вставшим на учёт (ст. 101 п. 1: оборот не выше порога)."""
    assert must_register(R_god_vhoda), 'в году входа оборот должен превышать порог'
    assert not must_register(R_dalee), 'дальнейший оборот должен быть не выше порога'
    p = platelshchik(Subekt(R_dalee, b, c, s), '2025', bearer)
    return {'R_vhoda': R_god_vhoda, 'R_dalee': R_dalee, 'nds_k_uplate_v_god': p['k_uplate'], 'nagruzka_v_god': p['nagruzka'],
            'konkurent_nds': 0.0, 'let': let, 'nagruzka_za_let': p['nagruzka'] * let}


VARIANTY_SNR = ('A', 'B')     # развилка Р4.14-1 (docs/v4/razvilki.md)


def ostatki(zapasy_balans: float, os_balans: float = 0.0, stavka_zacheta: float = RATE_2017, variant_snr: str | None = None) -> dict:
    """Н4.14-3. Снятие с учёта в 2026 году: остатки товаров облагаются (ст. 449 п. 1 пп. 3)) по балансовой стоимости (ст. 461 п. 4), ставка
    по запасам на дату снятия, по основным средствам на дату приобретения (ст. 503 п. 5, ядро nk/nds/payment.py::deregistration_rate).
    Запасы, купленные в 2025 году, взяты в зачёт по 12% (НК 2017 ст. 422 п. 1); в разделе 22 НК 2025 переходного правила нет.
    variant_snr: плательщик НДС на специальном режиме по НК 2017 (развилка Р4.14-1): 'A' снятие без ликвидационной отчётности (ст. 722 п. 4
    пп. 2) прямо), остатки не облагаются; 'B' по аналогии со ст. 103 п. 1 ч. 2, п. 2 пп. 7): ликвидационная отчётность, остатки облагаются;
    None: обычный плательщик на общем режиме, переходящий на специальный режим в 2026 году (ст. 103 п. 1 пп. 1))."""
    if variant_snr not in (None,) + VARIANTY_SNR:
        raise ValueError(variant_snr)
    zachet_zapasy = zapasy_balans * stavka_zacheta
    zachet_os = os_balans * stavka_zacheta
    if variant_snr == 'A':
        nds_zapasy = nds_os = 0.0
    else:
        nds_zapasy = zapasy_balans * deregistration_rate('inventory', RATE_2025, stavka_zacheta)
        nds_os = os_balans * deregistration_rate('fixed_asset', RATE_2025, stavka_zacheta)
    return {'zachet_zapasy': zachet_zapasy, 'nds_zapasy': nds_zapasy, 'sverh_zacheta_zapasy': nds_zapasy - zachet_zapasy,
            'zachet_os': zachet_os, 'nds_os': nds_os, 'sverh_zacheta_os': nds_os - zachet_os}
