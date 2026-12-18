#!/usr/bin/env bash
# Устанавливает elan и Lean 4 в .tools/elan (без root, без изменения PATH). Повторный запуск безопасен.
set -e
cd "$(dirname "$0")/.."
export ELAN_HOME="$PWD/.tools/elan"
if [ ! -x "$ELAN_HOME/bin/lean" ]; then
  t=$(mktemp -d)
  curl -sL -o "$t/e.tgz" https://github.com/leanprover/elan/releases/latest/download/elan-x86_64-unknown-linux-gnu.tar.gz
  tar xzf "$t/e.tgz" -C "$t"
  "$t/elan-init" -y --no-modify-path --default-toolchain stable
  rm -rf "$t"
fi
"$ELAN_HOME/bin/lean" --version
