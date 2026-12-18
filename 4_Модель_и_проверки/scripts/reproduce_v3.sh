#!/usr/bin/env bash
# Пересборка выходов публикации 1 (reports/v3), которые имеют генератор в репозитории.
# Фиксируем PYTHONHASHSEED: без него порядок строк в graf.md зависит от запуска.
# Скрипт сравнивает результат с закоммиченным (git status). Ничего не откатывает: откат вручную (git checkout -- reports data).
set -u
cd "$(dirname "$0")/.."
export PYTHONHASHSEED=0
fail=0
for m in nk.analysis.admin_hh nk.analysis.graf nk.analysis.graf_akty nk.analysis.indexaciya_poln \
         nk.analysis.karta_obryvov nk.analysis.krivye nk.analysis.raspredelenie \
         nk.analysis.masshtab_vse nk.analysis.regiony_poln; do
  python3 -m "$m" >/dev/null 2>&1 || { echo "ОШИБКА: $m"; fail=1; }
done
python3 scripts/compare_indep_nk.py >/dev/null 2>&1 || { echo "ОШИБКА: scripts/compare_indep_nk.py"; fail=1; }
python3 tools/make_karta.py >/dev/null 2>&1 || { echo "ОШИБКА: tools/make_karta.py"; fail=1; }
echo "Расхождения с закоммиченными файлами (пусто = совпало):"
git status --short -- reports/v3 data/results | cat
exit $fail
