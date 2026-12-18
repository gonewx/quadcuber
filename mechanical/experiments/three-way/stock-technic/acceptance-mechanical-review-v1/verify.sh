#!/usr/bin/env bash
set -euo pipefail
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
ROOT=${1:-$(CDPATH='' cd -- "$HERE/../../../../.." && pwd)}
export QC_REPO_ROOT="$ROOT"
node "$HERE/baseline.cjs" "$ROOT"
node --test "$HERE/reviewer.test.cjs" "$HERE/baseline.test.cjs"
THREE="$ROOT/mechanical/experiments/three-way"
node --test "$THREE/stock-technic/acceptance-log-review/acceptance-log-review.test.cjs" "$THREE/stock-technic/acceptance-inputs/physical-scrambles.test.cjs"
t=$(mktemp)
trap 'rm -f "$t"' EXIT HUP INT TERM
node "$HERE/compat-regression.cjs" "$ROOT" > "$t"
node - "$t" <<'JS'
const a=JSON.parse(require('node:fs').readFileSync(process.argv[2],'utf8'));
if(a.original.executions!==17||a.followup.executions!==30||a.status!=='HOLD') process.exit(2);
console.log('prior 17 + 30 portable behavioral regressions: PASS; physically HOLD');
JS
