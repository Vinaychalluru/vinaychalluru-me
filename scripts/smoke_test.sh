#!/usr/bin/env bash
# Smoke test for the portfolio Function App (see docs/flex-migration-plan.md).
#
#   scripts/smoke_test.sh <base-url> <label>
#
# Writes stable results to smoke-results/<label>.tsv (diff these between apps)
# and latencies to smoke-results/<label>.timings (not diffed: they vary run to run).
# The first request is the cold-start sample if the app has been idle >20 min.
# Makes exactly one real /api/chat call (costs one embedding + one Claude call).
# Exits non-zero if any check fails.
set -uo pipefail

BASE="${1:?usage: $0 <base-url> <label>}"; BASE="${BASE%/}"
LABEL="${2:?usage: $0 <base-url> <label>}"
mkdir -p smoke-results
OUT="smoke-results/$LABEL.tsv"; TIMES="smoke-results/$LABEL.timings"
: > "$OUT"; : > "$TIMES"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
failed=0

# check <name> <want-status> <want-content-type|-> <comma-separated EREs that must all match headers+body|-> <curl args...>
check() {
  local name=$1 want=$2 want_ct=$3 patterns=$4; shift 4
  local meta code t ct ok=PASS p
  : > "$TMP/headers"; : > "$TMP/body"   # no stale data if curl fails
  meta=$(curl -sS -o "$TMP/body" -D "$TMP/headers" -w '%{http_code} %{time_total}' --max-time 90 "$@") || meta="000 0"
  code=${meta% *}; t=${meta#* }
  ct=$(grep -i '^content-type:' "$TMP/headers" 2>/dev/null | head -1 | cut -d' ' -f2- | cut -d';' -f1 | tr -d '\r')
  [ "$code" = "$want" ] || ok=FAIL
  [ "$want_ct" = - ] || [[ "$ct" == *"$want_ct"* ]] || ok=FAIL
  if [ "$patterns" != - ]; then
    IFS=',' read -ra pats <<< "$patterns"
    for p in "${pats[@]}"; do grep -Eqi -- "$p" "$TMP/headers" "$TMP/body" || ok=FAIL; done
  fi
  [ $ok = PASS ] || failed=1
  printf '%s\t%s\t%s\t%s\n' "$name" "$code" "${ct:--}" "$ok" | tee -a "$OUT"
  printf '%s\t%s\n' "$name" "$t" >> "$TIMES"
}

J='Content-Type: application/json'

# Pages and static content (first call = cold-start sample)
check "GET / (first request)"   200 text/html  '<html'                 "$BASE/"
check "HEAD /"                  200 text/html  -                       -I "$BASE/"
check "GET / ?code=bogus"       200 text/html  -                       "$BASE/?code=bogus"   # anonymous: keys ignored
check "GET /favicon.ico"        200 image      -                       "$BASE/favicon.ico"
check "GET /download-resume"    200 application/pdf 'content-disposition: attachment' "$BASE/download-resume"
check "GET /static css"         200 text/css   -                       "$BASE/static/about/css/profile.css"
check "GET /docs"               200 text/html  -                       "$BASE/docs"
check "GET /openapi.json"       200 application/json '"openapi"'       "$BASE/openapi.json"
check "GET /no-such-page"       404 application/json '"detail"'        "$BASE/no-such-page-$$"
check "HTTP -> HTTPS redirect"  301 -          '^location: https://'   "http://${BASE#https://}/"

# Host keys: anonymous app, but host admin API must still require the master key
check "GET /admin/host/status (no key)" 401 -  -                       "$BASE/admin/host/status"

# Chat error paths
check "POST /api/chat empty"    400 application/json 'must not be empty' -X POST -H "$J" -d '{"message":"  "}' "$BASE/api/chat"
check "POST /api/chat too long" 400 application/json 'too long'        -X POST -H "$J" -d "{\"message\":\"$(printf 'x%.0s' {1..2001})\"}" "$BASE/api/chat"
# ponytail: asserts today's behaviour (empty 500 from the host, not the app's JSON body) — parity, not correctness
check "POST /api/chat bad JSON" 500 -          -                       -X POST -H "$J" -d '{not json' "$BASE/api/chat"
check "GET /api/chat"           405 application/json -                 "$BASE/api/chat"

# One real chat round-trip: SSE stream, terminal [DONE], session cookie
check "POST /api/chat valid"    200 text/event-stream 'data: \{"token",data: \[DONE\],set-cookie: session_id=' \
  -X POST -H "$J" -d '{"message":"What is Vinay current role?"}' "$BASE/api/chat"
check "POST /api/chat/clear"    200 application/json '"cleared": ?true' -X POST "$BASE/api/chat/clear"

# Ingest auth (never sends the real key)
check "POST /api/ingest no auth"   401 application/json 'Unauthorized' -X POST "$BASE/api/ingest"
check "POST /api/ingest bad auth"  401 application/json 'Unauthorized' -X POST -H 'Authorization: Bearer wrong' "$BASE/api/ingest"

echo "---- timings (s) -> $TIMES"; column -t -s $'\t' "$TIMES"
[ $failed = 0 ] && echo "ALL PASS ($LABEL)" || { echo "FAILURES ($LABEL)"; exit 1; }
