#!/usr/bin/env bash
set -euo pipefail

paper_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
output=${1:-"$paper_dir/main.pdf"}
case "$output" in
  /*) ;;
  *) output="$PWD/$output" ;;
esac

build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT
export TEXINPUTS="$paper_dir:${TEXINPUTS:-}"
export BIBINPUTS="$paper_dir/../research:${BIBINPUTS:-}"
export BSTINPUTS="$paper_dir:${BSTINPUTS:-}"
cd -- "$build_dir"

for pass in initial citations final settle; do
  if ! timeout 120s lualatex -interaction=nonstopmode -halt-on-error main.tex > "${pass}.out"; then
    cat "${pass}.out" >&2
    exit 1
  fi
  if [[ "$pass" == initial ]]; then
    timeout 60s bibtex main
  fi
done

if grep -nE 'Warning|Overfull' main.log; then
  printf '%s\n' 'Review the LaTeX diagnostics above.' >&2
fi
cp -- main.pdf "$output"
