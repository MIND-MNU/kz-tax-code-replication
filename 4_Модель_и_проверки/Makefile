.PHONY: setup test test-fast test-search build reproduce reproduce4
export PATH := $(CURDIR)/.tools/catala/usr/bin:$(PATH)
setup:
	scripts/setup.sh
test:
	python3 -m pytest -q --no-header
test-fast:
	python3 -m pytest -q --no-header -m "not slow"
# усиленный случайный поиск Hypothesis (К-2): make test-search [N=3000] [SEED=1]; make test и make test-fast детерминированы
test-search:
	NK_HYP_SEARCH=$(or $(N),3000) python3 -m pytest -q --no-header -p no:cacheprovider $(if $(SEED),--hypothesis-seed=$(SEED),) tests
build:
	python3 -c "import nk.core.default"
reproduce:
	bash scripts/reproduce_v3.sh
	python3 tools/reproduce_map.py
reproduce4:
	bash scripts/reproduce_v4.sh
