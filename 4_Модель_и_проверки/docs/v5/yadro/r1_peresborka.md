# R1: пересборка результатов после правок ядра (docs/v5/yadro)

База сравнения «было»: коммит c9ad8519c (ветка claude/nk-work до пересборки). Все генераторы запускались с `PYTHONHASHSEED=0`,
порядок: источники раньше читателей (nk.run, nk.run2, nk.vat_pop, nk.compare, nk.marginal, nk.analysis.nagruzka, poisk, kfh_porog,
poisk_hh, poisk_doli; затем модули, читающие v3_poisk.csv и v3_nagruzka.csv: admin_load, predelnye, chuvstvitelnost, raspredelenie, krivye,
rabotayushchie_pensionery, masshtab, razmery, admin_hh, polnaya_nagruzka_otchet, nk.applied.intl.ceq; затем читатели v3_admin.csv и
v3_predelnye.csv: povedenie, chasy_form, cifra, koap_sostavy, sanctions; остальные модули nk/analysis с `__main__`; scripts/compare_indep_*.py,
tools/make_karta.py, tools/polnota.py; прикладные модели nk/applied/*; tools/fig_v4.py, tools/make_viz_*.py, make_karta_maslihaty.py,
make_web_data_v4.py, cifry_sverka.py, reproduce_map.py, reproduce_map_v4.py). Ни один генератор не упал.

Не запускались: nk.analysis.razvilki_tablica (v3_razvilki_tablica.csv, v3_razvilki_bez_pereklyuchatelya.csv: их ведёт другой исполнитель),
nk.analysis.awkward (пишет входную популяцию data/population), mutants, mutants_rerun, mutants_svodka (мутационный прогон: v3_mutants*.csv),
модули, которые пишут только docs/v3 (termin*, nk115, ne_ranee*, konst_srez, tekst, otsylki, rus_kaz_razbor, itog_yarlyki), PNG через браузер
(`--png` у make_karta.py и make_viz_*.py). Без генератора в репозитории: v3_kalendar_2026_social_B.csv, v3_sroki_normy.csv, v3_trudnost_tekst.csv,
threshold_jumps.csv (печатает nk/verify/thresholds.py::jump_table, в файл не пишет; сверено: таблица функции равна файлу, разница 0).

Итог: из 91 файла data/results пересобрано 79 (плюс новый v5_varianty_pereklyuchateley.csv), изменились 43; у трёх (forms_comparison.csv,
v3_gorizont.csv, v3_mnogoletka.csv) разница только в последнем знаке float, они откатаны. Сгенерированные файлы вне data/results, которые
изменились и закоммичены: reports/polnaya_nagruzka.md, reports/v3/admin.md (раздел Д3-5), reports/v3/karta.svg (счётчики реестров, не ядро),
reports/v4/viz/admin_nagruzka.svg, nagruzka_subekty.svg, docs/v4/cifry_sverka.md, docs/v4/impvat/shemy.csv, docs/v4/pererabotchik/shemy.csv,
docs/v4/construction/neoplata_st465.csv, docs/v4/intl/ceq/{deciles,dzhini,kakuani}.csv; рисунки reports/img/subjects_rate.png, worker_rate.png,
reports/v3/img/v3_krivye_effektivnaya.png, v3_krivye_predelnaya.png, v3_rate_by_decile.png, v3_suits_curve.png,
reports/v4/fig/pererabotchik_zamorozhennyi_ostatok.png (данные под ними изменились). Остальные 14 рисунков reports/v4/fig и
reports/v4/taxing_wages_razlozhenie.png перерисовались без изменения данных (шум отрисовки): откатаны.

## Главные числа: было / стало

| показатель | было | стало | правка ядра |
|---|---|---|---|
| нагрузка 1 000 субъектов, nk.run (summary_subjects.csv, tax) | 15,241 млрд, 3,62 % оборота | 31,747 млрд, 7,54 % | W1-B (w1b_platezhi_rabotodatelya.md): платежи работодателя ОПВР, СО, ООСМС, СН в subject_burden; Е3-22 КФХ |
| ставка по формам (rate_weighted): farm / ip_general / ip_simplified / self_employed | 7,55 / 2,52 / 10,85 / 3,68 % | 10,37 / 5,28 / 13,59 / 3,68 % | W1-B, W1-D |
| too_general small / medium / large / too_simplified | 3,06 / 2,89 / 3,22 / 3,45 % | 7,20 / 7,39 / 7,32 / 5,99 % | W1-B (СН и взносы с ФОТ), перенос убытка (ст. 339) |
| нагрузка домохозяйств, nk.run (summary_households.csv) | 3,973 млрд, 29,17 % | 3,989 млрд, 29,13 % | w_run.md: изменились 384 из 4 034 членов (прочие доходы, ИПН прочие доходы) |
| v3_nagruzka.csv, субъекты исходные 1 000 (total_direct) | 58,227 млрд | 47,125 млрд | W1-A экспорт по нулевой ставке (НДС ниже), W1-B |
| v3_nagruzka.csv, домохозяйства (total_direct) | 7,063 млрд | 7,078 млрд | w_run.md |
| НДС к уплате, 1 000 субъектов (v3_nagruzka, tax:НДС к уплате) | 22,546 млрд | 11,628 млрд | W1-A (w1a_nds_eksport.md, строка 44: совпало) |
| subjects_vat.csv, vat_payable | 22,546 млрд | 11,313 млрд | W1-A (строка 33: совпало) |
| перебор форм v3_poisk.csv: меняют форму (выигрыш > 1 тг) | 1 476 из 1 800, 23,580 млрд | 1 509 из 1 800, 29,587 млрд | W1-A, W1-B, W1-D |
| то же, исходная популяция | 845, 11,795 млрд | 842, 12,705 млрд | |
| КФХ, уходящие с режима (исходная / добавка) | 20 из 31 / 65 из 100 | 30 из 31 / 97 из 100 | W1-D (ожидалось 30 / 96, см. расхождения) |
| порог КФХ v3_kfh_porog.csv, 5 000 га балл 50, доля закупок с НДС 1,0 | 4 растут, сумма -38 748 505 | 2 растут, -51 640 217 | W1-D, I7 (i7.md: совпало) |
| то же, доля 0,0 | нет (один край) | 7 растут, -9 959 879 | W1-D + I7 |
| НДС КФХ на ОУР, оба края (сумма vat) | в файле один край: 130,0 млн (по i7.md до правки экспорта оба края 511 346 180) | 364 386 625 | I7 (совпало) |
| дробление (splitting_candidates.csv): выгодно / экономия | 14 из 59, 13,6 млн | 3 из 59, 3,0 млн; лучший: общий 55, дробление 3, упрощёнка 1 (было 44 / 13 / 2) | W1-A (экспорт), W1-B |
| обрывы кривых (v3_krivye_obryvy.csv) | 3: ip_general 43,1-45,3 млн (+2,69 млн), self_employed, too_simplified (+127,8 млн) | 2: self_employed (+2,13 млн), too_simplified (+113,3 млн); обрыв ip_general исчез | W1-A, W1-B, W1-C (упрощёнка сверх предела) |
| обрывы v3_predelnye.csv: n_cliff / предельная > 1 | 726 / 306 | 713 / 269 | W1-A, W1-B |
| административная нагрузка v3_admin.csv: cost_to_tax_high > 0,1 | 78 | 14 | знаменатель с платежами работодателя (W1-B) и без двойного счёта КФХ (раздел «admin_load») |
| масштаб v3_masshtab.csv: налоги субъектов к поступлениям / лазейки 11.15 | 41 183 / 8 505 (value_bn) | 34 268 / 8 739 | через v3_nagruzka.csv, v3_poisk.csv |

## Таблица файлов data/results

Изменился «да»: число или строка вышли за шум последнего знака. «Было / стало»: суммы по всему файлу, если не сказано иное.

| файл | генератор | изменился | что сдвинулось: было / стало | правка ядра |
|---|---|---|---|---|
| households_burden.csv | nk.run | да | total 3,973 / 3,989 млрд; 384 строки; новый столбец tax:ИПН прочие доходы | w_run.md (совпало: 384 из 4 034) |
| subjects_burden.csv | nk.run | да | total 15,24 / 31,75 млрд (830 строк); КПН 8,175 / 8,000 млрд; новые столбцы платежей работодателя, income_tax_after/before | W1-B, перенос убытка (w_run.md) |
| summary_households.csv | nk.run | да | tax 3,973 / 3,989 млрд; n 2 608 / 2 672 | w_run.md |
| summary_subjects.csv | nk.run | да | см. ставки по формам выше | W1-B |
| households_burden_all.csv | nk.run2 | да | total_all 4,032 / 4,047 млрд | w_run.md |
| subjects_burden_all.csv | nk.run2 | да | total_all 18,99 / 35,50 млрд; транспорт организаций 46,09 / 45,97 млн (8 строк) | W1-B, W1-E (run2) |
| summary_households_all.csv | nk.run2 | да | w1 3,973 / 3,989 млрд; w2 36,9 / 37,4 млн | w_run.md, W1-E |
| summary_subjects_all.csv | nk.run2 | да | w1 15,24 / 31,75 млрд | W1-B |
| subjects_vat.csv | nk.vat_pop | да | vat_payable 22,546 / 11,313 млрд (284 строки); новые столбцы vat_payable_unconfirmed, vat_refund_excess, vat_excess_carried, vat_burden | W1-A (совпало) |
| splitting_candidates.csv | nk.vat_pop | да | vat_payable 232,5 / 124,4 млн; выгодно 14 / 3 | W1-A |
| forms_comparison.csv | nk.compare | нет (шум, откат) | | |
| marginal_worker.csv, marginal_ip_general.csv | nk.marginal | нет | | |
| v3_nagruzka.csv | nk.analysis.nagruzka | да | total_direct 99,98 / 83,40 млрд (1 044 строки); w1_total 92,08 / 75,49 млрд; новые столбцы income_tax_after/before, w1_total_before, vat_payable_unconfirmed, vat_refund_excess, tax:ИПН прочие доходы | W1-A, W1-B, w_run.md (совпало) |
| v3_poisk.csv | nk.analysis.poisk | да | baseline_burden 76,02 / 81,78 млрд; gain 23,58 / 29,59 млрд; best_variant у 173 строк; новые best_variant_export_unconfirmed, gain_export_unconfirmed | W1-A, W1-B, W1-D |
| v3_poisk_hh.csv | nk.analysis.poisk_hh | да | gain_total 4,880 / 4,894 млрд | w_run.md |
| v3_poisk_doli.csv | nk.analysis.poisk_doli | нет | | |
| v3_kfh_porog.csv | nk.analysis.kfh_porog | да | строк 138 / 276 (оба края доли закупок), новые vat_purchase_share, vat_credit; vat 130,0 / 364,4 млн (оба края) | W1-D, I7 (совпало с i7.md; w1d.md раздел 1 устарел) |
| v3_admin.csv | nk.analysis.admin_load | да | tax_denominator 26,28 / 45,62 млрд; медиана cost_to_tax_high у КФХ 0,073 / 0,004; > 0,1: 78 / 14 | W1-B, W1-D, R1 (admin_load) |
| v3_chasy_form.csv | nk.analysis.chasy_form | да | ratio_low 55,13 / 25,31 (4 665 строк) | через v3_admin.csv |
| v3_cifra.csv | nk.analysis.cifra | да | tax 4,36 / 46,74 млн (6 строк), cap_tg 2,40 / 25,71 млн | через v3_admin.csv |
| v3_cifra_esf_vremya.csv | nk.analysis.cifra | да | max_ratio 0,072 / 0,039 | через v3_admin.csv |
| v3_koap_sostavy.csv | nk.analysis.koap_sostavy | да | base_amount 29,5 / 63,2 млрд; fine 5,72 / 12,02 млрд; what у 16 строк | через v3_admin.csv |
| v3_sanctions.csv | nk.analysis.sanctions | да | fine_to_tax 118,4 / 44,2 (сумма отношений) | через v3_admin.csv |
| v3_admin_hh.csv | nk.analysis.admin_hh | да | tax_direct 7,063 / 7,078 млрд (355 строк) | w_run.md |
| v3_chuvstvitelnost.csv | nk.analysis.chuvstvitelnost | да | блок F total_pct: mzp 7,005 / 5,098; farm_rate 0,637 / 0,485; opv_rate 8,503 / 6,566; opv_cap_mzp 6,145 / 4,420; so 0,717 / 0,565; osms 0,143 / 0,113 | I7 (совпало) |
| v3_chuvstvitelnost_limits.csv | nk.analysis.chuvstvitelnost | да | delta_vat_burden_tg одной строки 342 500 / 4 171 000 | W1-A (d_vat с экспортом, w1a_nds_eksport.md строка 68); i7.md говорит «не сдвигается» только о правке блока F |
| v3_krivye.csv, v3_krivye_postoyannye.csv | nk.analysis.krivye | да | tax 806,9 / 367,2 млрд (409 строк); постоянные 8,08 / 3,85 млрд | W1-A, W1-B, W1-C |
| v3_krivye_obryvy.csv | nk.analysis.krivye | да | строк 3 / 2 (обрыв ip_general исчез); скачок too_simplified 127,8 / 113,3 млн | W1-A, W1-C |
| v3_krivye_stupeni_tonkie_too_general_{large,medium}.csv | nk.analysis.krivye | да | marginal_before 0,712 / 0,340 и 1,004 / 0,582 | W1-B |
| v3_krivye_stupeni_too_general_{large,medium}.csv | nk.analysis.krivye | нет | | |
| v3_raspredelenie_hh.csv, v3_raspredelenie_subj_deciles.csv, v3_raspredelenie_subj_types.csv, v3_indeksy.csv | nk.analysis.raspredelenie | да | субъекты direct 58,23 / 47,12 млрд; Какуани (сумма 4 строк) 0,067 / 0,057; Суитс 0,066 / 0,076 | через v3_nagruzka.csv |
| v3_rabotayushchie_pensionery.csv | nk.analysis.rabotayushchie_pensionery | да | direct_total 15,33 / 15,39 млрд | w_run.md |
| v3_masshtab.csv | nk.analysis.masshtab | да | строка 6 (налоги субъектов) 41 183 / 34 268; строка 7 (лазейки) 8 505 / 8 739 | через v3_nagruzka.csv, v3_poisk.csv |
| v3_predelnye.csv | nk.analysis.predelnye | да | delta_tax 33,31 / 25,61 млрд; n_cliff 726 / 713; top_component у 289 строк | W1-A, W1-B |
| v3_karta_obrywov.csv | nk.analysis.predelnye | да | units 628 / 618; joint_units 590 / 584 | W1-A, W1-B |
| v3_predelnye_chleny.csv, v3_predelnye_stipendiya.csv | nk.analysis.predelnye | нет | | |
| v3_povedenie.csv | nk.analysis.povedenie | да | потеря поступлений (сумма строк) 34 320 / 35 110 млн; доля в нагрузке популяции (сумма) 80,9 / 60,4 % | через v3_poisk.csv |
| v3_razmery.csv | nk.analysis.razmery | нет | | |
| v3_nds490.csv | nk.analysis.kpn_priznaki | да | НДС без ст. 490 569,9 / -33,2 млн; со ст. 490 114,0 / -85,9 млн (экспортёры с превышением зачёта) | W1-A (w1a строка 67) |
| v3_kpn_priznaki.csv, v3_kpn_invalidnost.csv | nk.analysis.kpn_priznaki | нет | | |
| v3_mnogoletka_nasledie.csv | nk.analysis.mnogoletka_nasledie | да | gain_gift 65,0 / 46,7 млн; gain_inherit 17,0 / 10,7 млн (одна строка) | правки ядра по ИПН с имущества (видно по sale, taxable) |
| v3_vychety.csv | nk.analysis.vychety | да | экономия ИПН 13,70 / 13,54 млн (3 строки) | правки ядра ИПН (w_run.md) |
| v3_formy_verdikty.csv | nk.analysis.formy_verdikty | да | вердикт у 6 строк | не ядро: читает docs/v3/nahodki.md (реестр изменён после прошлой сборки) |
| v3_opredelennost.csv | nk.analysis.opredelennost | да | новый столбец местные_органы, числа те же | не ядро: генератор изменён после прошлой сборки |
| v3_switch.csv | nk.analysis.razvilki_switch | да | строк 245 / 419 (новые переключатели в nk/) | не ядро по смыслу: перечень переключателей кода |
| v3_gorizont.csv, v3_mnogoletka.csv | gorizont, mnogoletka | нет (шум, откат) | | |
| v3_semya.csv, v3_semya_poln.csv, v3_regiony.csv, v3_regiony_poln.csv, v3_indexaciya.csv, v3_indexaciya_poln.csv, v3_dohody_vne_nagruzki.csv, v3_karta_obryvov.csv, v3_karta_obryvov_perepis.csv, v3_masshtab_vse.csv, v3_graf.csv, v3_graf_akty.csv, v3_formy_otsylki.csv, v3_formy_otsylki_vse.csv, v3_formy_podpunkty.csv, v3_podpisi_tablic.csv, v3_kalendar_2026.csv, v3_sroki_rus_kaz.csv, v3_sroki_deistviya.csv, v3_awkward_probes.csv, v3_znak_sravneniya.csv, v4_polnota_baza.csv, v4_polnota_stroki.csv | одноимённые модули nk/analysis, tools/polnota.py | нет | | |
| v5_varianty_pereklyuchateley.csv | tools/varianty_pereklyuchateley.py | новый | см. раздел «Варианты переключателей» | |

Прикладные таблицы docs/v4 (nk/applied): impvat/shemy.csv строк 72 / 81, потеря_тг 1,44 / 2,30 млн; pererabotchik/shemy.csv замороженный остаток
897,2 / 901,1 млн, средний срок 1 706 / 1 713 дней (13 строк); construction/neoplata_st465.csv последний эффект 25.05.2030 / 27.05.2030, срок 1 126 / 1 127
дней; intl/ceq: Какуани (сумма) 0,037 / 0,043 (через v3_nagruzka.csv). Остальные shemy/setka не изменились.

## Сверка с ожидаемыми сдвигами записей

- w_run.md (households_burden*, summary_households*, v3_nagruzka): совпало, 384 из 4 034 членов.
- w1a_nds_eksport.md: НДС к уплате 22,546 -> 11,628 млрд (v3_nagruzka, перенос) и 11,313 млрд (subjects_vat, начислено минус зачёт): совпало.
- i7.md, блок F v3_chuvstvitelnost.csv: совпало до третьего знака. v3_kfh_porog.csv: совпало с i7.md (2 из 23, -51 640 217; 1 000 га, балл 30, -80 877 464;
  сумма vat обоих краёв 364 386 625).
- Расхождение 1: w1d_kfh.md раздел 1 (таблица 4 / 10 растут, -38 748 505 / +4 978 064, НДС 24 849 574 / 68 576 143) устарела после I7 (экспорт КФХ по нулевой
  ставке): по свежему расчёту 2 / 7 растут, -51 640 217 / -9 959 879, НДС 11 957 863 / 53 638 200. Запись w1d не правилась (её обновит перепрогон).
- Расхождение 2: w1d_kfh.md раздел 2: КФХ добавки, уходящие с режима, ожидалось 96 из 100, стало 97 из 100 (исходные 30 из 31 совпало). Вероятная причина: после
  W1-D в v_farm добавлены платежи работодателя (W1-B, комментарий в poisk.v_farm), запись w1d их не учитывает.
- Сдвиг, не названный в записях: v3_chuvstvitelnost_limits.csv (d_vat одной строки, из W1-A, запись w1a строка 68 называет только отчёт).

## admin_load: двойной счёт взносов главы КФХ (п. 5 задания)

Проверка. w1d_kfh.md раздел 2: «v_farm берёт ОПВ, СО, ВОСМС за себя вызовом nk.run.subject_burden». Код nk/analysis/poisk.py::v_farm (строки 110-118):
taxes = КФХ 0,5 % + 'ОПВ за себя', 'СО за себя', 'ВОСМС за себя' из subject_burden. v3_poisk.csv: baseline_without_vat = baseline_burden прогона 'none',
то есть v_farm без НДС, со взносами главы. nk/analysis/admin_load.py::run прибавлял к нему FARM_SO + FARM_VOSMS (51 000 + 71 400) в tax_denominator и ещё
FARM_OPV (102 000) в tax_denominator_with_opv. Это двойной счёт: подтверждено.

Правка: прибавки сняты, знаменатель КФХ равен налогу из v3_poisk.csv (как у ИП, у которого взносы за себя тоже в baseline); tax_denominator_with_opv = tax_without_vat
(ОПВ уже внутри). Константы FARM_* оставлены справочными (их проверяет тест). Было / стало по 131 КФХ (исходные и добавка, после пересборки v3_poisk.csv):
без правки знаменатель = налог + 122 400; с правкой = налог; КФХ с cost_to_tax_high > 0,1: было 40 (на старом v3_poisk.csv), стало 0.

Тесты: tests/test_yadro_r1_admin_load.py::test_v_farm_uzhe_so_vznosami_glavy (оборот 12 000 000: 60 000 + ОПВ 1 200 000 + СО 357 000 + ВОСМС 71 400 =
1 688 400, Соцкодекс ст. 244, 245 п. 2, 249 п. 1 пп. 2), закон об ОСМС ст. 28 п. 3), ::test_admin_load_znamenatel_kfh_bez_pribavki. Изменён
tests/test_poisk.py::test_admin_farm_denominator_includes_social (было: знаменатель = налог + 122 400, 40 КФХ выше 0,1; стало: знаменатель = налог, 0).
Сдвинулись: v3_admin.csv, v3_chasy_form.csv, v3_cifra*.csv, v3_koap_sostavy.csv, v3_sanctions.csv (через tax_denominator), reports/v4/viz/admin_nagruzka.svg.

## Варианты переключателей (п. 4 задания)

Скрипт tools/varianty_pereklyuchateley.py, файл data/results/v5_varianty_pereklyuchateley.csv, тест tests/test_varianty_pereklyuchateley.py.
Нагрузка и налоги: исходные 1 000 субъектов (как archetype base в v3_nagruzka.csv); перебор форм: 1 800 субъектов, как v3_poisk.csv. Перебор форм от PROFIT_BASIS
не зависит (свой расчёт подоходного налога в poisk), поэтому его столбцы меняются только по экспорту и превышению. Доля закупок КФХ с НДС (1,0 и 0,0)
собрана обоими краями в v3_kfh_porog.csv (столбец vat_purchase_share). Строка по умолчанию совпадает с v3_nagruzka.csv и v3_poisk.csv.

| экспорт | превышение | база прибыли | нагрузка всего, млрд | ТОО ОУР (малые+средние+крупные) | ИП ОУР | ИП упрощёнка | КФХ | НДС к уплате | возврат превышения | КПН и ИПН | меняют форму (из 1 800) | выигрыш, млрд |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confirmed | carry | after (умолчание) | 47,125 | 40,062 | 2,267 | 3,697 | 0,223 | 11,628 | 0,000 | 12,599 | 1509 | 29,587 |
| confirmed | carry | before | 43,727 | 36,727 | 2,204 | 3,697 | 0,223 | 11,628 | 0,000 | 9,202 | 1509 | 29,587 |
| confirmed | refund | after | 46,810 | 39,817 | 2,197 | 3,697 | 0,223 | 11,628 | 0,315 | 12,599 | 1509 | 30,096 |
| confirmed | refund | before | 43,413 | 36,483 | 2,134 | 3,697 | 0,223 | 11,628 | 0,315 | 9,202 | 1509 | 30,096 |
| unconfirmed | carry | after | 58,043 | 50,151 | 3,096 | 3,697 | 0,223 | 22,546 | 0,000 | 12,599 | 1517 | 24,092 |
| unconfirmed | carry | before | 54,646 | 46,817 | 3,033 | 3,697 | 0,223 | 22,546 | 0,000 | 9,202 | 1517 | 24,092 |
| unconfirmed | refund | after | 58,043 | 50,151 | 3,096 | 3,697 | 0,223 | 22,546 | 0,000 | 12,599 | 1517 | 24,092 |
| unconfirmed | refund | before | 54,646 | 46,817 | 3,033 | 3,697 | 0,223 | 22,546 | 0,000 | 9,202 | 1517 | 24,092 |

«НДС к уплате» это max(к уплате, 0); при возврате превышение 0,315 млрд идёт в нагрузку со знаком минус (столбец «возврат превышения»), поэтому
нагрузка при refund на 0,315 млрд ниже. При неподтверждённом экспорте превышения нет, варианты carry и refund совпадают. Контроль записи w1a:
22,546 млрд при неподтверждённом экспорте (тест test_kontrol_nds_eksport_ne_podtverzhden).

## Тесты после пересборки

Полный набор без tests/test_pereprogon_kartochki.py и tests/test_pereprogon_nahodki.py (`PYTHONHASHSEED=0`). Первый прогон после пересборки:
15 failed, 9 866 passed, 4 skipped, 10 xfailed, 1 xpassed (674 с). Из 13 падений до пересборки ушли сами: test_rezultaty_svezhie,
test_run2::test_run2_consistency, test_e4_27_polnaya_nagruzka::test_otchet_raven_generatoru (после пересборки отчёта), tests/test_razvilki_tablica_v3.py
и test_razvilki_obe_vetvi_v3.py (не мои, прошли). Итог после правок тестов: 3 failed, 9 878 passed, 4 skipped, 10 xfailed, 1 xpassed (603 с; оставшиеся падения: test_admin_report_v3::test_table_both_waves_matches_csv и test_h3414_chisla класса (а), test_red4_nagruzka_subektov::test_social_tax_year_norma класса (г)); после прогона шум только v3_gorizont.csv (откатан).

(б) Числа, снятые с данных, обновлены с комментарием «было / стало / правка ядра»: tests/test_povedenie.py::test_split_components_sum_g3_11
(845, 389, 1058,6, 452,6, -324,1 -> 842, 418, 1346,8, 644,4, -194,4); test_opredelennost.py::test_razmery_bands_i_okno (423 -> 491);
test_e4_27_polnaya_nagruzka.py::test_granicy_r7_i_k5 (КФХ a 17 133 106,85 -> 74 588 503,86, b 153 572 599,55 -> 211 027 996,56, ставки 0,0142 / 0,0812 ->
0,0423 / 0,1094; ИП упрощёнка 0,0491 / 0,1155 -> 0,0765 / 0,1429; К-5 0,025214 / 0,025135 -> 0,052844 / 0,052765) и ::test_e4_29_sravnenie_form_obe_granicy_r7
(ИП ОУР a 409 517 086,90 / 2,18 % -> 1 150 964 041,44 / 4,94 %; «ИП на упрощёнке выше всех» держится теперь только при варианте Б; кратность к ТОО малому
2,93 / 1,24 -> 1,77 / 0,95; «ИП на ОУР ниже всех» не держится ни при одном варианте); test_applied_intl_ceq.py::test_deciles_shape, ::test_b4_3_weighted_gini_matches_replication
(1 839 / 5 730 -> 1 847 / 5 746; Джини 0,4104 / 0,4043 / 0,4042 -> 0,4112 / 0,4050 / 0,4048; по людям 0,3978 / 0,3921 -> 0,3980 / 0,3922; рыночный 0,3997 -> 0,4000;
Какуани ИПН 0,114 -> 0,115); test_rabotayushchie_pensionery.py (1 839 -> 1 847; Какуани 0,0186 -> 0,0192; Суитс 0,0127 -> 0,0132); test_krivye.py::test_curves_and_cliffs
(обрыв ip_general на пороге НДС исчез: скачок 2,69 млн -> 0,34 млн, предельная 1,19 -> 0,15); test_viz_admin_v4.py (КФХ выше 10 % налога, верхняя оценка
30,5 / 25,2 / 64,1 % -> 0 / 0 / 0 %, нижняя 0 / 0 / 2,3 % -> 0 / 0 / 0 %); test_viz_nagruzka_v4.py::test_counts_equal_files (skip_hh 161 -> 153),
::test_g4_15_... (у предела упрощёнки два кластера колец: НДС и ИПН упрощёнки у субъектов 1016, 1081; W1-C); test_e4_28_dva_puti.py::test_subekty_zakommichennye_faily
(платежи работодателя после W1-B есть в обоих путях, разница путей только налоги, которых нет в пути 1); test_poisk.py::test_admin_farm_denominator_includes_social
(раздел admin_load). Сгенерированная таблица docs/v3/svoystva_tablica.csv отстала от новых файлов тестов (test_yadro_p06.py, test_yadro_p39_ndpi_hc.py): пересобрана
(test_svoystva_tablica_v3.py).

(а) Тексты, написанные вручную, устарели (НЕ правились, в узкий перепрогон):
- reports/v3/admin.md:61-66 (таблица обеих волн) и :67 (вывод): ТОО малое на ОУР медиана / 90-й процентиль cost_to_tax_high_both_waves 2,0 % / 7,5 % -> 1,3 % / 4,3 %;
  КФХ 7,7 % / 14,6 % -> 0,4 % / 1,1 %; ИП на ОУР 2,6 % / 9,5 % -> 1,4 % / 3,3 %; ИП упрощёнка 0,6 % / 1,6 % -> 0,5 % / 1,4 %; ТОО упрощёнка 0,8 % / 1,6 % -> 0,5 % / 0,9 %;
  ТОО среднее и крупное 0,3 % / 1,2 % -> 0,2 % / 0,8 % (среднее), 0 % (крупное); вывод «несоразмерны КФХ и малое ТОО на ОУР» и «у КФХ медиана 7,3 % -> 7,7 %» не держатся
  (тест test_admin_report_v3.py::test_table_both_waves_matches_csv падает).
- reports/v3/chasy_form.md:21 (КФХ выше 10 % налога 0,0 / 0,0 / 2,3 % и 30,5 / 25,2 / 64,1 % -> 0 / 0 / 0 % и 0 / 0 / 0 %), :22 (ИП на ОУР 0 / 0 / 0,7 % и 6,3 / 1,5 / 18,9 % ->
  0 / 0 / 0 % и 0 / 0 / 1,1 %), :27 (малое ТОО на ОУР 1,2 / 1,2 / 2,7 % и 3,9 / 2,9 / 17,6 % -> 0,2 / 0,2 / 1,2 % и 2,2 / 1,2 / 5,6 %), :32-33 (вывод 2 «несоразмерна у КФХ» не держится),
  :33 (вывод 3: 1,2 % / 2,7 % -> 0,2 % / 1,2 %). Тест test_viz_admin_v4.py сверялся с этим текстом, обновлён по данным.
- docs/v3/nahodki.md:413 (Н3.4-14, «Пересчёт после Е3-12»): Суитс с НДС без / с льготами 0,00560 / 0,00568 -> 0,00613 / 0,0062; по прямым 0,00921 / 0,00932 -> 0,0099 / 0,01001;
  прямые налоги 4 032 040 575 с льготами / 4 033 233 755 без -> 4 047 215 679 / 4 048 408 859 (136 домохозяйств и 1 193 180,12 тг не изменились); там же «v3_indeksy.csv
  ... 0,0128 и 0,0082» -> 0,0137 и 0,0090 (тест test_h3414_chisla падает).
- reports/v3/krivye.md:77: строка «ИП ОУР 43,1 -> 45,3 млн, 2,69 млн, 1,19» больше не обрыв (скачок 0,34 млн, предельная 0,15); строка ТОО упрощёнка: 128 млн -> 113 млн.
- reports/v3/povedenie.md:31 «из 845 субъектов» -> 842; таблицы разделов 8-43 считаются из v3_povedenie.csv и разложения (суммы выше), переписать целиком.
- reports/v3/kfh_porog.md и docs/v3/nahodki.md:1422 (Н3.7-47): числа по свежему v3_kfh_porog.csv (раздел «Сверка» выше), как уже указано в w1d_kfh.md и i7.md.
- docs/v5/yadro/w1d_kfh.md, раздел 1 (таблица популяции): устарела после I7, см. «Расхождение 1».
- Индекс Какуани субъектов (v3_indeksy.csv, subjects_direct) сменил знак: 0,0035 -> -0,0095 (Суитс 0,0274 -> 0,0339); тексты reports/v3/raspredelenie.md по
  прогрессивности субъектов проверить.

(в) xfail «ждёт пересчёта data/results» / «расчёты publikaciya1/red4»: все в tests/test_red4_nagruzka_subektov.py (по заданию не трогать). XPASS
test_uzkoe_a_ravno_summary_subjects (проходит после пересборки, пометка оставлена: файл не мой). Остальные 6 xfail этого файла с `--runxfail` падают
(ValueError type 'too_general' в расчётах publikaciya1/red4, числа 2 400 000 / -15 570 / 10,8 против ядра): ждут правки publikaciya1/red4. Прочие xfail
(test_verdikt_svezhest, test_razvilki_na_puti, test_sert_chisla_v_zapisi, test_sert_tavtologii) не про пересчёт.

(г) Иное, не чинилось:
- tests/test_red4_nagruzka_subektov.py::test_social_tax_year_norma падает (КФХ без работников: 0,0 против 103 800; расчёты publikaciya1/red4), файл не мой.
- nk/analysis/polnaya_nagruzka_otchet.py::sravnenie пишет в reports/polnaya_nagruzka.md «у 434 ИП на упрощёнке налоги за работников 0,00 тг; у ТОО тоже 0,00 тг»:
  после W1-B платежи работодателя в subjects_burden_all.csv есть (столбцы «(работодатель)»), фраза генератора, видимо, ищет старые имена столбцов. Тест
  test_e4_29 эту фразу закрепляет. Нужна правка генератора (код анализа, вне задания).
- Тесты переписывают data/results иначе, чем генераторы: v3_predelnye_chleny.csv и v3_predelnye_stipendiya.csv пишут predelnye.run_members и run_scholar_variants,
  которые из `__main__` не вызываются (только тестами tests/test_predelnye.py); v3_predelnye_chleny.csv после пересборки отставал (base_income у 870 строк, w_run.md),
  закоммичен по выводу run_members. Прогон тестов также переписывает v3_gorizont.csv шумом последнего знака (откатан).
