"""Формы 880.01 и 880.02 (плата за цифровой майнинг) против НК ст. 659 п. 2 ч. 2, п. 3 (В3-72; Н3.5-34; вне волны; связь с Н2.3-30).

Закон: без контрольных приборов учёта или при их неисправности (и без лицензии) ставка 25 тг за кВт·ч, объём из круглосуточного потребления максимальной мощности
(nk/fees/plata_misc.py mining_rate, mining_consumption_kwh). Форма (файл форм 9343, 9374): 880.01.010 графа А «ставка по пункту 1 статьи 659» (2 тг), 880.02.010 графа А
«по пункту 2 статьи 659» без части: п. 2 содержит 1 тг (ч. 1) и 25 тг (ч. 2), форма 880.02 повторяет неопределённость Р2-3-8 (однозначное расхождение у 880.01, «пунктом 1», 2 тг); ставки 25 тг в строках нет; 010 E = A x D (условно потреблённый объём)."""
from nk.fees.plata_misc import mining_rate, mining_consumption_kwh

FORM_RATE_880_01_010 = 2.0   # НК ст. 659 п. 1
FORM_RATE_880_02_010 = 1.0   # НК ст. 659 п. 2 ч. 1


def fee_law(max_power_kw: float, hours: float, renewable: bool = False) -> float:
    kwh = mining_consumption_kwh(None, max_power_kw, hours, meter_ok=False)
    return kwh * mining_rate(licensed=True, meter_ok=False, renewable_own_or_offgrid=renewable)


def fee_form_880_01(max_power_kw: float, hours: float) -> float:
    return max_power_kw * hours * FORM_RATE_880_01_010


def fee_form_880_02(max_power_kw: float, hours: float) -> float:
    return max_power_kw * hours * FORM_RATE_880_02_010
