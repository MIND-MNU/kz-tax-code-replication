# 12.14. Порог постановки на учёт по НДС (10 000 МРП) и ставка 16%: переход МСБ (подраздел 9.7)

Что посчитано
- Сравнение норм НК 2017 и НК 2025 (порог, ставка, срок заявления, снятие, спецрежимы, остатки): docs/v4/porog_nds/normy_sravnenie.csv.
- Скачок нагрузки при постановке на учёт на сетке доли B2B и доли закупок с зачётом, оба кодекса: setka.csv. НДС на покупателе: setka_pokupatel.csv.
  Прирост нагрузки в доле выручки k = ставка / (1 + ставка) x (1 - b - e - s x c), безубыточность s x c = 1 - b - e от ставки не зависит.
- «Мёртвая зона» (выручка, при которой прибыль на учёте догоняет прибыль на пороге) при марже 5-20%: mertvaya_zona.csv.
- Порог маржи выбора упрощённой декларации у ТОО выше порога: rezhim.csv.
- Популяция (data/results/subjects_vat.csv): populyaciya.csv, populyaciya_subekty.csv, populyaciya_svodka.csv.
- Примеры находок Н4.14-2 (необратимость учёта) и Н4.14-3 (остатки 12% -> 16%): primery.csv.
- Рисунок publikaciya1/red5/fig/porog_nds_pribyl.png.

Находки: docs/v4/porog_nds/nahodki.md (Н4.14-1, -2, -3), развилка Р4.14-1: docs/v4/porog_nds/razvilki.md.
Сертификаты: lean/Certificates/nahodki/N4_14_1..3.lean, строки для реестра docs/v4/sertifikaty_spisok.csv: docs/v4/porog_nds/sertifikaty_spisok_dobavit.csv.
Допущения: docs/v4/porog_nds/dopushcheniya.csv (14-1 ... 14-7), внешние данные: docs/v4/porog_nds/istochniki.csv.

Команды
- PYTHONHASHSEED=0 python -m nk.applied.porog_nds.run
- python -m pytest -q tests/test_applied_porog_nds.py
- ~/.elan/bin/lean lean/Certificates/nahodki/N4_14_1.lean (и 2, 3)

Модуль: nk/applied/porog_nds/model.py (ядро: nk/nds/core.py must_register, vat_period, vat_rate, REG_THRESHOLD_MRP, nk/nds/payment.py
deregistration_rate, nk/kpn/core.py RATES, nk/regimes/core.py SIMPL_RATE). НК 2017 в ядре нет (vat_rate для года до 2026: ValueError), порог
20 000 МРП и ставка 12% заданы в модуле со ссылкой на sources/nk2017.
