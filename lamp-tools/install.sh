#!/usr/bin/env bash
# Install outside the checkout. Refuse to alter unrelated or edited tool checkouts.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
dest=${1:?Provide a directory for the two tool checkouts}
command -v openscad >/dev/null
command -v uv >/dev/null
mkdir -p "$dest"
cd "$dest"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$PWD/.uv-cache}"
checkout_tool() {
  local url="https://github.com/$1.git" folder=${1##*/} commit=$2
  if [ ! -e "$folder" ]; then
    git clone --no-checkout "$url" "$folder"
    git -C "$folder" checkout --detach "$commit"
  fi
  test "$(git -C "$folder" remote get-url origin)" = "$url"
  test "$(git -C "$folder" rev-parse HEAD)" = "$commit"
}
checkout_tool mjseabright/lampshades 5c20d7018cca118b88825590cf27469256e557ff
checkout_tool shaibenisti/lithophane-lamp-generator 675ed0f85ae02fa504830614192654a7efd8720c
openscad --version
cd lithophane-lamp-generator
if ! git apply --unidiff-zero -R --check --quiet "$here/lithophane-cpu.patch"; then
  git apply --unidiff-zero --check "$here/lithophane-cpu.patch"
  git apply --unidiff-zero "$here/lithophane-cpu.patch"
fi
test -x .venv/bin/python || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r "$here/requirements-cpu.txt"
uv pip check --python .venv/bin/python
QT_QPA_PLATFORM=offscreen .venv/bin/python -c 'import main; app = main.QApplication([]); window = main.LampGeneratorApp(); print("Qt window ready")'
