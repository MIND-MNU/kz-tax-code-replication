#!/usr/bin/env bash
# Пересборка выходов публикации 2 (reports/v4), которые имеют генератор в репозитории, и docs/v4/web/data.json.
# Фиксируем PYTHONHASHSEED. Ничего не откатывает: сравнение с закоммиченным покажет git status (откат вручную: git checkout -- reports/v4 docs/v4).
# Карта «выход -> скрипт -> функция -> данные»: tools/reproduce_map_v4.py, результат docs/v4/reproduce_map.csv.
# PNG у tools/make_viz_*.py делаются только с флагом --png (браузер); здесь не запускаются.
set -u
cd "$(dirname "$0")/.."
export PYTHONHASHSEED=0
fail=0
run() {
  python3 "$@" >/dev/null 2>&1 || { echo "ОШИБКА: $*"; fail=1; }
}
run tools/fig_v4.py
run tools/make_viz_admin.py
run tools/make_viz_atlas_obryvov.py
run tools/make_viz_marshruty_zerno.py
run tools/make_viz_maslihaty.py
run tools/make_viz_nagruzka.py
run tools/make_viz_nds_zerno.py
run tools/make_viz_otsylki.py
run tools/make_viz_vozvrat_vremya.py
run tools/make_karta_maslihaty.py
run tools/make_web_data_v4.py
run tools/cifry_sverka.py
run -m nk.applied.intl.run_taxing_wages
python3 tools/reproduce_map_v4.py || { echo "ОШИБКА: tools/reproduce_map_v4.py"; fail=1; }
echo "Расхождения с закоммиченными файлами (пусто = совпало):"
git status --short -- reports/v4 docs/v4/web docs/v4/cifry_sverka.md docs/v4/reproduce_map.csv | cat
exit $fail
