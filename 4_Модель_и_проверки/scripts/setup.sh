#!/usr/bin/env bash
# Повторный запуск безопасен. Catala: пакет vendor/*.deb распаковывается без root в .tools/catala.
set -u
cd "$(dirname "$0")/.."
# Обычный venv: pip. Окружение от `uv venv` создаётся без pip: тогда uv pip, иначе ensurepip.
if python3 -m pip --version >/dev/null 2>&1; then
  python3 -m pip install -q -r requirements.txt || exit 1
elif command -v uv >/dev/null 2>&1; then
  uv pip install -q --python "$(command -v python3)" -r requirements.txt || exit 1
else
  python3 -m ensurepip -q && python3 -m pip install -q -r requirements.txt || exit 1
fi
if [ ! -x .tools/catala/usr/bin/catala ]; then
  deb=$(ls vendor/catala_*.deb 2>/dev/null | head -1)
  if [ -n "$deb" ]; then
    t=$(mktemp -d); abs=$(readlink -f "$deb")
    (cd "$t" && ar x "$abs" && mkdir -p out && tar xf data.tar.* -C out)
    mkdir -p .tools/catala && cp -r "$t"/out/usr .tools/catala/ && rm -rf "$t"
    # catala ищет рантайм в usr/lib/catala
    [ -e .tools/catala/usr/lib/catala ] || ln -s x86_64-linux-gnu/ocaml/5.3.0/catala .tools/catala/usr/lib/catala
  fi
fi
export PATH="$PWD/.tools/catala/usr/bin:$PATH"
if command -v catala >/dev/null 2>&1; then echo "catala: $(catala --version)"
  # ninja ставится из requirements.txt в bin окружения Python: это окружение должно быть в PATH при make test
  command -v ninja >/dev/null 2>&1 || echo "ninja: нет в PATH, тесты Catala упадут (активируйте окружение Python)"
else echo "catala: нет, используется nk/core/default.py"; fi
