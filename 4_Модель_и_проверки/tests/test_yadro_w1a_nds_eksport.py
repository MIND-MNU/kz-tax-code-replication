"""W1-A: НДС экспортёров. Экспорт облагается по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1), неподтверждённый экспорт по ставке п. 1 (ст. 503 п. 4 ч. 2).
Превышение зачёта: перенос (ст. 510 п. 1) или возврат плательщику с оборотом по нулевой ставке (ст. 125 п. 2 пп. 1)) в пределах ст. 126 п. 1.
Ожидаемые числа посчитаны по норме в комментариях, а не вызовом проверяемой функции."""
import pathlib
import pandas as pd
import pytest
from nk import vat_pop
from nk.analysis import nagruzka as ng, poisk
from nk.population.generator import subjects

ROOT = pathlib.Path(__file__).resolve().parents[1]

# субъект 67 исходной популяции: ИП на общем режиме, плательщик НДС; оборот 52 878 189, экспорт 10 275 377, прибыль 3 042 033, оплата труда 18 993 834,
# закупки модели = оборот - прибыль - оплата труда = 30 842 322, зачёт 16 % закупок = 4 934 771,52
T67, X67, P67 = 52_878_189.0, 10_275_377.0, 30_842_322.0


def cit(path: str, line: int, text: str):
    lines = (ROOT / path).read_text(encoding='utf-8').splitlines()
    assert text in lines[line - 1], (path, line, text)


@pytest.fixture(scope='module')
def row67():
    s = subjects()
    r = next(s[s.subject_id == 67].itertuples())
    assert (r.turnover, r.export_turnover, r.turnover - r.profit_before_tax - r.wage_bill) == (T67, X67, P67)
    return r


def test_citaty_norm():
    cit('sources/nk/st_0467.txt', 2, 'Оборот по реализации товаров на экспорт, за исключением оборотов по реализации товаров, предусмотренных статьей 474 настоящего Кодекса, облагается по нулевой ставке.')
    cit('sources/nk/st_0503.txt', 11, 'облагаются налогом на добавленную стоимость по нулевой ставке')
    cit('sources/nk/st_0503.txt', 12, 'подлежит обложению налогом на добавленную стоимость по ставке, указанной в пункте 1 настоящей статьи')
    cit('sources/nk/st_0510.txt', 2, 'зачитывается в счет предстоящих платежей по налогу на добавленную стоимость')
    cit('sources/nk/st_0125.txt', 4, '1) осуществляющим реализацию товаров, выполнение работ, оказание услуг, облагаемых по нулевой ставке;')
    cit('sources/nk/st_0126.txt', 3, '1) при постоянной реализации – сумма превышения налога;')
    cit('sources/nk/st_0126.txt', 4, '2) при непостоянной реализации – часть суммы налога, отнесенного в зачет по товарам, работам, услугам, использованным для целей оборота по реализации, облагаемого по нулевой ставке.')
    cit('sources/nk/st_0126.txt', 7, 'не менее 70 процентов от общего облагаемого оборота по реализации')
    cit('sources/nk/st_0099.txt', 14, 'оборот определяется как сумма оборотов, указанных в подпунктах 1) и 2) пункта 1 статьи 449')
    cit('sources/nk/st_0459.txt', 3, 'началом транспортировки товаров является Республика Казахстан')


# ---------- nk/vat_pop.py::subject_vat: числа по норме ----------

def test_eksport_100_nachisleno_0_zachet_perenositsya():
    # оборот 100 000 000 весь на экспорт: начислено 0 (ст. 503 п. 4); зачёт 16 % x 70 000 000 = 11 200 000 не теряется: превышение 11 200 000 (ст. 502 п. 1)
    v = vat_pop.subject_vat(100e6, 100e6, 11_200_000.0)
    assert v['accrued'] == 0.0
    assert v['payable'] == pytest.approx(-11_200_000.0)
    # 'carry' (ст. 510 п. 1): в нагрузку 0, превышение переносится целиком
    assert (v['burden'], v['refund'], v['excess_carried']) == (0.0, 0.0, pytest.approx(11_200_000.0))
    # при 'refund' вернули бы: доля нулевой ставки 100 % >= 70 %: постоянная реализация, вся сумма превышения (ст. 126 п. 1 пп. 1), п. 2 пп. 2))
    assert v['refundable'] == pytest.approx(11_200_000.0)


def test_eksport_100_vozvrat():
    v = vat_pop.subject_vat(100e6, 100e6, 11_200_000.0, excess_mode='refund')
    assert v['refund'] == pytest.approx(11_200_000.0)       # ст. 125 п. 2 пп. 1), ст. 126 п. 1 пп. 1)
    assert v['excess_carried'] == pytest.approx(0.0)
    assert v['burden'] == pytest.approx(-11_200_000.0)      # возврат уменьшает нагрузку года


def test_eksport_30_k_uplate():
    # оборот 100 000 000, экспорт 30 000 000, закупки 50 000 000: начислено 0,16 x 70 000 000 = 11 200 000, зачёт 8 000 000, к уплате 3 200 000
    v = vat_pop.subject_vat(100e6, 30e6, 8_000_000.0)
    assert v['accrued'] == pytest.approx(11_200_000.0)
    assert v['payable'] == pytest.approx(3_200_000.0) and v['burden'] == pytest.approx(3_200_000.0)
    assert v['refundable'] == 0.0                           # превышения нет: возвращать нечего
    # экспорт не подтверждён (ст. 503 п. 4 ч. 2): 0,16 x 100 000 000 - 8 000 000 = 8 000 000
    u = vat_pop.subject_vat(100e6, 30e6, 8_000_000.0, export_mode='unconfirmed')
    assert u['accrued'] == pytest.approx(16_000_000.0) and u['payable'] == pytest.approx(8_000_000.0)


def test_eksport_30_vozvrat_v_predelah_st126_pp2():
    # экспорт 30 % (меньше 70 %: реализация непостоянная, ст. 126 п. 2 пп. 2)); закупки 120 000 000 (вложения), зачёт 19 200 000;
    # начислено 0,16 x 70 000 000 = 11 200 000, превышение 8 000 000; возврату подлежит часть зачёта для оборота по нулевой ставке (ст. 126 п. 1 пп. 2)):
    # 19 200 000 x 30 % = 5 760 000 (допущение: зачёт по доле оборота), не больше превышения; остаток 2 240 000 переносится (ст. 510 п. 1)
    v = vat_pop.subject_vat(100e6, 30e6, 19_200_000.0, excess_mode='refund')
    assert v['payable'] == pytest.approx(-8_000_000.0)
    assert v['refund'] == pytest.approx(5_760_000.0)
    assert v['excess_carried'] == pytest.approx(2_240_000.0)
    assert v['burden'] == pytest.approx(-5_760_000.0)
    c = vat_pop.subject_vat(100e6, 30e6, 19_200_000.0, excess_mode='carry')
    assert (c['refund'], c['burden'], c['excess_carried'], c['refundable']) == (0.0, 0.0, pytest.approx(8_000_000.0), pytest.approx(5_760_000.0))


def test_nepodtverzhdennyi_eksport_vozvrata_net():
    # 'unconfirmed': оборота по нулевой ставке нет, право на возврат по ст. 125 п. 2 пп. 1) не возникает; превышение 1 600 000 переносится
    v = vat_pop.subject_vat(100e6, 100e6, 17_600_000.0, export_mode='unconfirmed', excess_mode='refund')
    assert v['payable'] == pytest.approx(16_000_000.0 - 17_600_000.0)
    assert v['refund'] == 0.0 and v['excess_carried'] == pytest.approx(1_600_000.0)


def test_pereklyuchateli_vne_perechnya():
    with pytest.raises(ValueError):
        vat_pop.subject_vat(1e6, 0.0, 0.0, export_mode='partial')
    with pytest.raises(ValueError):
        vat_pop.subject_vat(1e6, 0.0, 0.0, excess_mode='offset')


def test_umolchaniya():
    assert (vat_pop.VAT_EXPORT, vat_pop.VAT_EXCESS) == ('confirmed', 'carry')


# ---------- nk/analysis/nagruzka.py::subject_row ----------

def test_subject_row_eksport_subekta_67(row67):
    # по норме: 0,16 x (52 878 189 - 10 275 377) - 0,16 x 30 842 322 = 1 881 678,40 (было: 0,16 x (52 878 189 - 30 842 322) = 3 525 738,72)
    d = ng.subject_row(row67)
    assert d['tax:НДС к уплате'] == pytest.approx(1_881_678.40, abs=0.01)
    assert d['vat_payable_unconfirmed'] == pytest.approx(3_525_738.72, abs=0.01)
    assert d['vat_refund_excess'] == 0.0 and d['vat_excess_carried'] == 0.0
    u = ng.subject_row(row67, vat_export='unconfirmed')
    assert u['tax:НДС к уплате'] == pytest.approx(3_525_738.72, abs=0.01)
    # альтернативные ключи в итоги не входят: разница итогов ровно разница НДС 1 644 060,32
    assert u['total_direct'] - d['total_direct'] == pytest.approx(1_644_060.32, abs=0.01)
    assert u['w1_total'] - d['w1_total'] == pytest.approx(1_644_060.32, abs=0.01)


def test_subject_row_bez_eksporta_kak_prezhde(row67):
    # экспорта нет: 16 % на весь оборот, как прежде: 0,16 x 52 878 189 - 0,16 x 30 842 322 = 3 525 738,72 до копейки; оба переключателя дают одно
    r = row67._replace(export_turnover=0.0)
    d = ng.subject_row(r)
    assert round(d['tax:НДС к уплате'], 2) == 3_525_738.72
    for ve in ('confirmed', 'unconfirmed'):
        for vx in ('carry', 'refund'):
            o = ng.subject_row(r, vat_export=ve, vat_excess=vx)
            assert o['total_direct'] == d['total_direct'] and o['tax:НДС к уплате'] == d['tax:НДС к уплате']
            assert 'tax:НДС возврат превышения' not in o


def test_subject_row_eksport_100(row67):
    r = row67._replace(export_turnover=T67)
    c = ng.subject_row(r)                                   # 'confirmed', 'carry'
    # начислено 0, к уплате 0, превышение = зачёт 0,16 x 30 842 322 = 4 934 771,52 переносится (ст. 510 п. 1)
    assert c['tax:НДС к уплате'] == 0.0
    assert c['vat_excess_carried'] == pytest.approx(4_934_771.52, abs=0.01)
    assert c['vat_refund_excess'] == pytest.approx(4_934_771.52, abs=0.01)
    f = ng.subject_row(r, vat_excess='refund')              # постоянная реализация (100 % >= 70 %): возврат всей суммы превышения (ст. 126 п. 1 пп. 1))
    assert f['tax:НДС возврат превышения'] == pytest.approx(-4_934_771.52, abs=0.01)
    assert f['vat_excess_carried'] == pytest.approx(0.0, abs=0.01)
    assert c['total_direct'] - f['total_direct'] == pytest.approx(4_934_771.52, abs=0.01)
    u = ng.subject_row(r, vat_export='unconfirmed', vat_excess='refund')   # не подтверждён: 3 525 738,72 к уплате, возврата нет
    assert u['tax:НДС к уплате'] == pytest.approx(3_525_738.72, abs=0.01) and 'tax:НДС возврат превышения' not in u


def test_subject_row_eksport_30(row67):
    # экспорт 30 % оборота = 15 863 456,7: 0,16 x 37 014 732,3 - 4 934 771,52 = 987 585,65
    r = row67._replace(export_turnover=0.3 * T67)
    d = ng.subject_row(r)
    assert d['tax:НДС к уплате'] == pytest.approx(987_585.65, abs=0.01)
    assert d['vat_payable_unconfirmed'] == pytest.approx(3_525_738.72, abs=0.01)
    f = ng.subject_row(r, vat_excess='refund')
    assert f['total_direct'] == d['total_direct']           # превышения нет: возврат 0


def test_subject_row_znachenie_vne_perechnya(row67):
    with pytest.raises(ValueError):
        ng.subject_row(row67, vat_export='maybe')
    with pytest.raises(ValueError):
        ng.subject_row(row67, vat_excess='maybe')


def test_porog_postanovki_vklyuchaet_eksport(row67):
    # ст. 99 п. 4 пп. 1): оборот для порога по ст. 449 п. 1 пп. 1) (облагаемый оборот, нулевая ставка в него входит; место реализации РК, ст. 459 п. 1 пп. 1));
    # оборот 43 250 001 (выше 10 000 x 4 325), весь экспорт: обязательная постановка
    r = row67._replace(turnover=43_250_001.0, export_turnover=43_250_001.0, vat_registered=False)
    assert ng.normalise_subject(r).vat_registered is True


# ---------- nk/vat_pop.py::analyse (карточка docs/v5/pereprogon/8/nk.vat_pop__analyse.csv, строка ст. 503 п. 4) ----------

@pytest.fixture(scope='module')
def an():
    return vat_pop.analyse()


def test_analyse_kartochka_st503_p4(an):
    s, _ = an
    # строка карточки: ожидаемое 0,16 x (52 878 189 - 10 275 377) - 0,16 x 30 842 322 (субъект 67) и 0,16 x (58 595 531 - 9 491 296) - 0,16 x 24 972 200 (субъект 46)
    assert float(s.loc[67, 'vat_payable']) == pytest.approx(0.16 * (52878189 - 10275377) - 0.16 * 30842322)
    assert float(s.loc[46, 'vat_payable']) == pytest.approx(0.16 * (58595531 - 9491296) - 0.16 * 24972200)
    assert float(s.loc[67, 'vat_payable_unconfirmed']) == pytest.approx(0.16 * 52878189 - 0.16 * 30842322)


def test_analyse_vse_platelshiki_po_norme(an):
    s, _ = an
    r = s[s.vat_registered]
    exp = 0.16 * (r.turnover - r.export_turnover) - 0.16 * r.purchases        # ст. 503 п. 1, п. 4, ст. 502 п. 1
    assert (r.vat_payable - exp).abs().max() < 1e-6
    assert (r.vat_payable_unconfirmed - (0.16 * r.turnover - 0.16 * r.purchases)).abs().max() < 1e-6
    assert (r.vat_burden - r.vat_payable.clip(lower=0)).abs().max() < 1e-6      # 'carry'


def test_analyse_sohranenie(an):
    s, c = an
    # совпавшие строки карточки: порог 43 250 000 (ст. 99 п. 4 пп. 2)), НДС в закупках неплательщика 16 % (ст. 503 п. 1), упрощёнка 4 % (ст. 726)
    assert bool(s.query("type == 'ip_general' and turnover > 43250000").vat_registered.all())
    assert not bool(s.query("type == 'ip_general' and turnover <= 43250000").vat_registered.any())
    assert float(c.loc[46, 'embedded_vat_if_split']) == pytest.approx(0.16 * 24972200)
    assert float(c.loc[67, 'total_simplified']) == pytest.approx(0.16 * 30842322 + 0.04 * 52878189)


def test_analyse_znachenie_vne_perechnya():
    with pytest.raises(ValueError):
        vat_pop.analyse(vat_export='x')


# ---------- nk/analysis/poisk.py: перебор форм ----------

def test_poisk_vat_eksport_i_droblenie():
    try:
        poisk.VAT_MODE, poisk.VAT_EXPORT, poisk.VAT_EXCESS = 'A', 'confirmed', 'carry'
        poisk.EXPORT_SHARE = 0.0
        # явный экспорт: оборот 100 000 000, прибыль 10 000 000, оплата труда 20 000 000, закупки 70 000 000, экспорт 30 000 000:
        # 0,16 x 70 000 000 - 0,16 x 70 000 000 = 0 к уплате; I11a п. 16: путь плательщика с НДС в цене закупок 0,16 x 70 000 000 = 11 200 000 (было 0)
        assert poisk._vat(100e6, 10e6, 20e6, export=30e6)[0] == pytest.approx(0.16 * 70e6)
        # доля экспорта 30 % без явного экспорта: в части дробления на 2 (оборот 50 000 000) экспорт 15 000 000 (пропорционально обороту)
        poisk.EXPORT_SHARE = 0.3
        # 0,16 x 70 000 000 - 0,16 x 75 000 000 = -800 000: превышение переносится (ст. 510 п. 1), нагрузка 0
        # I11a п. 16: ко всем суммам ниже прибавляется НДС в цене закупок (было без него): 0,16 x 75 000 000 и 0,16 x 60 000 000
        assert poisk._vat(100e6, 5e6, 20e6)[0] == pytest.approx(0.16 * 75e6)
        assert poisk._vat(100e6, 20e6, 20e6)[0] == pytest.approx(0.16 * 70e6 - 0.16 * 60e6 + 0.16 * 60e6)        # 1 600 000 + 9 600 000
        poisk.VAT_EXPORT = 'unconfirmed'
        assert poisk._vat(100e6, 20e6, 20e6)[0] == pytest.approx(0.16 * 100e6)                    # 6 400 000 к уплате + 9 600 000 закупки
        poisk.VAT_EXPORT, poisk.VAT_EXCESS = 'confirmed', 'refund'
        # превышение 800 000 (0,16 x 70 000 000 - 0,16 x 75 000 000), непостоянная реализация: возврат min(800 000, 12 000 000 x 30 %) = 800 000
        assert poisk._vat(100e6, 5e6, 20e6)[0] == pytest.approx(0.16 * 75e6 - 800_000.0)
    finally:
        poisk.VAT_MODE, poisk.VAT_EXPORT, poisk.VAT_EXCESS, poisk.EXPORT_SHARE = 'A', 'confirmed', 'carry', 0.0


def test_poisk_search_oba_varianta(row67):
    s = pd.DataFrame([row67._asdict()]).drop(columns=['Index'])
    try:
        c = poisk.search(s, 'A', 'full')
        u = poisk.search(s, 'A', 'full', vat_export='unconfirmed')
        # базовая форма ИП ОУР: разница нагрузки = разница НДС 3 525 738,72 - 1 881 678,40 = 1 644 060,32
        assert float(u.baseline_burden[0] - c.baseline_burden[0]) == pytest.approx(1_644_060.32, abs=0.01)
        # дробление на 2: в каждой части оборот 26 439 094,5 (ниже порога 43 250 000): НДС в закупках, экспорт не влияет
        assert float(u['v:дробление ИП ОУР на 2'][0]) == pytest.approx(float(c['v:дробление ИП ОУР на 2'][0]))
        with pytest.raises(ValueError):
            poisk.search(s, 'A', 'full', vat_excess='x')
    finally:
        poisk.search(s.head(0), 'A', 'full')


def test_poisk_split_eksport_proporcionalno():
    # дробление ТОО ОУР на 2 при обороте 200 000 000 (части 100 000 000 выше порога): доля экспорта 30 % в каждой части;
    # часть: прибыль 20 000 000, оплата труда 20 000 000, закупки 60 000 000: НДС 0,16 x 70 000 000 - 0,16 x 60 000 000 = 1 600 000, на 2 части 3 200 000
    try:
        poisk.VAT_MODE, poisk.VAT_EXPORT, poisk.VAT_EXCESS, poisk.EXPORT_SHARE = 'A', 'confirmed', 'carry', 0.3
        poisk.split(poisk.v_too_general, 2, 200e6, 40e6, 40e6, 2)
        # I11a п. 16: было 3 200 000 (только к уплате); плюс НДС в цене закупок 2 x 0,16 x 60 000 000 = 19 200 000
        assert poisk._last['vat'] == pytest.approx(3_200_000.0 + 19_200_000.0)
    finally:
        poisk.VAT_MODE, poisk.VAT_EXPORT, poisk.VAT_EXCESS, poisk.EXPORT_SHARE = 'A', 'confirmed', 'carry', 0.0


# ---------- масштабирование оборота (кривые, предельные ставки) ----------

def test_masshtab_eksport_proporcionalno(row67):
    from nk.analysis import krivye, predelnye
    b = krivye._scale_subj(row67, 2.0)
    assert b.export_turnover == pytest.approx(2 * X67)
    p = predelnye.bump_subject(row67, 0.1 * T67)
    assert p.export_turnover == pytest.approx(1.1 * X67)
