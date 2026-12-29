#!/usr/bin/env bash
# 논문 HTML -> PDF. 사용: bash reports/paper_20261230/build.sh [ko|en ...]
set -e
cd "$(dirname "$0")"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
for L in "${@:-ko en}"; do
  for l in $L; do
    "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
      --print-to-pdf="$(cygpath -w "$PWD/paper_$l.pdf")" \
      "file:///$(cygpath -m "$PWD/paper_$l.html")" 2>/dev/null
    n=$(grep -a -c "/Type /Page$" "paper_$l.pdf" || true)
    [ "$n" = "0" ] && n=$(grep -a -o "/Type /Page[^s]" "paper_$l.pdf" | wc -l)
    echo "paper_$l.pdf: $n pages"
  done
done
