#!/usr/bin/env bash
# tagrule demo: the whole journey on the synthetic data in this repository (D-064, docs/DEMO.md).
# Offline: uv runs with --locked --offline, and tagrule makes no network call. Writes only under out/demo/.
# Run from the repository root after `uv sync --locked`.
set -euo pipefail

cd "$(dirname "$0")/.."
OUT=out/demo
mkdir -p "$OUT"
tagrule() { uv run --locked --offline tagrule "$@"; }
# check-url and build exit 1 when they find something (PRD 10); the demo expects that on purpose.
expect1() { set +e; "$@"; local code=$?; set -e; [ "$code" -eq 1 ] || { echo "expected exit 1, got $code" >&2; exit 1; }; }

echo "== 1. The rules are data: rules/taxonomy.yaml and its hash"
tagrule rules-hash

echo; echo "== 2. One URL checked against the rules (E-35)"
expect1 tagrule check-url "https://shop.example.com/p?utm_source=Google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen"

echo; echo "== 3. The link builder on 24 compliant briefs"
tagrule build fixtures/briefs.csv --out "$OUT/links.csv"

echo; echo "== 4. The link builder refuses bad briefs, then --fix applies only NORMALISE/ALIAS (E-58, E-61-E-63)"
expect1 tagrule build fixtures/demo_briefs.csv --out "$OUT/demo_links.csv"
expect1 tagrule build fixtures/demo_briefs.csv --out "$OUT/demo_links_fix.csv" --fix
cat "$OUT/demo_links_fix.csv"

echo; echo "== 5. The synthetic export regenerates byte for byte from its seed"
uv run --locked --offline python tools/build_export.py --seed 20261212 --check

echo; echo "== 6. The audit: fixes.csv and report.html, with the fake suggestion column"
tagrule audit fixtures/export.csv --out "$OUT" --suggest fake

echo; echo "== 7. The report is byte-identical to the committed example"
cmp "$OUT/report.html" docs/demo/report.html && echo "out/demo/report.html = docs/demo/report.html"
cmp "$OUT/fixes.csv" docs/demo/fixes.csv && echo "out/demo/fixes.csv = docs/demo/fixes.csv"

echo; echo "== 8. Every golden worked example, then recall on the synthetic export"
tagrule eval | tail -n 16

echo; echo "Done. Open $OUT/report.html in a browser; it has no scripts and no links."
