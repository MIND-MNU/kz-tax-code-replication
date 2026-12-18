# Тематические визуализации этапа 12 (12.V)

Каждая картинка строится скриптом из файлов репозитория, числа не вводятся руками. Стиль как у карты модели (reports/v3/karta.svg): тёмный фон, счётчики сверху, подпись внизу: что значит точка, линия, цвет. PNG собирается через node и playwright (`--png`).

| Пункт | Картинка | Скрипт | Источники | Тест |
|---|---|---|---|---|
| 12.V1 | otsylki_ipn, kpn, nds, social, specrezhimy, imushestvennye, ndpi, admin (.svg, .png) | tools/make_viz_otsylki.py | docs/pokrytie.csv, docs/v2/pokrytie.csv, docs/svyazi.csv, docs/v2/svyazi.csv, docs/*/nahodki.md | tests/test_viz_otsylki_v4.py |
| 12.V5 | nagruzka_subekty | tools/make_viz_nagruzka.py | data/results/v3_nagruzka.csv, v3_predelnye.csv, threshold_jumps.csv | tests/test_viz_nagruzka_v4.py |
| 12.V6 | atlas_obryvov | tools/make_viz_atlas_obryvov.py | data/results/v3_karta_obryvov_perepis.csv, v3_karta_obryvov.csv, docs/*/nahodki.md | tests/test_viz_atlas_obryvov_v4.py |
| 12.V7 | admin_nagruzka | tools/make_viz_admin.py | data/results/v3_chasy_form.csv, v3_admin.csv | tests/test_viz_admin_v4.py |
| 12.V8а | maslihaty | tools/make_viz_maslihaty.py | data/results/v3_regiony_poln.csv, v3_regiony.csv | tests/test_viz_maslihaty_v4.py |

Не построено: 12.V2, 12.V3, 12.V4 (ждут моделей зерна 12.1.1 и 12.1.4, данных о возврате НДС и тарифах), 12.V8б (карта по областям: нужны тексты решений маслихатов, NEED_SOURCES.md).

Оговорки по рисункам: 12.V1 строится на уровне статей (узел это статья, а не норма), строки чужих актов (ОСМС, Соцкодекс) из реестра исключены; 12.V5 показывает 1 800 субъектов и 3 200 домохозяйств (а не 5 000 субъектов); 12.V6 даёт перепись находок-обрывов 11.46 без размеров скачков в тенге (в csv они текстом, см. reports/v3/karta_obryvov.md); 12.V7 не включает ККМ и ЭСФ.
