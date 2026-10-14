#!/usr/bin/env bash
# Create, configure, deploy and verify a Flex Consumption app from the backed-up settings.
# Steps 3.2–3.9 of docs/flex-migration-plan.md. Run verbatim for the rehearsal (Phase 2) and the cutover (Phase 3).
#
#   scripts/flex_create.sh <app-name>
#
# Needs .migration/appsettings.final.json (Phase 2 prep) and smoke-results/flex-temp.tsv (Phase 1).
# Stops at the first failure; safe to re-run after a failure past the create step. Never prints setting values.
set -euo pipefail
cd "$(dirname "$0")/.."

NAME="${1:?usage: $0 <app-name>}"
RG=vc-me-rg; LOC=centralindia; SUB=168dab51-6a09-4268-b0c6-05c3355f6a32
TEMP=vinaychalluru-flex; ST=vcmestorage; AI=vc-app-insights
FINAL=.migration/appsettings.final.json
for f in "$FINAL" smoke-results/old.tsv smoke-results/flex-temp.tsv; do [ -f "$f" ] || { echo "missing $f"; exit 1; }; done

name_free() { az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB/providers/Microsoft.Web/checknameavailability?api-version=2023-12-01" \
  --body "{\"name\":\"$1\",\"type\":\"Microsoft.Web/sites\"}" --query nameAvailable -o tsv; }
# stdin: appsettings JSON -> "name sha256prefix(value)" lines, sorted
fp() { jq -r '.[] | [.name, (.value // "")] | @tsv' | sort | while IFS=$'\t' read -r n v; do
  printf '%s %s\n' "$n" "$(printf %s "$v" | shasum -a 256 | cut -c1-12)"; done; }
flex_cfg() { az resource show -g $RG -n "$1" --resource-type Microsoft.Web/sites --query properties.functionAppConfig -o json; }
step() { printf '\n== %s  [%s, +%ss]\n' "$1" "$(date +%T)" "$SECONDS"; }
SECONDS=0

if az functionapp show -g $RG -n "$NAME" -o none 2>/dev/null; then
  # Re-run after a failure past 3.3: only safe if it's the Flex app we created, never the old Y1 app
  cfg=$(flex_cfg "$NAME")
  case "$cfg" in ""|null) echo "ABORT: $NAME exists and is NOT Flex (old app not deleted?)"; exit 1;; esac
  step "3.2/3.3 skipped: Flex app $NAME already exists (re-run)"
else
  step "3.2 wait until '$NAME' is globally free (max 10 min)"
  deadline=$((SECONDS + 600))
  until [ "$(name_free "$NAME")" = true ]; do
    [ $SECONDS -lt $deadline ] || { echo "ABORT: $NAME still taken after 10 min"; exit 1; }
    sleep 5
  done

  step "3.3 create Flex app (no --domain-name-scope)"
  az functionapp create -g $RG -n "$NAME" --flexconsumption-location $LOC \
    --runtime python --runtime-version 3.12 --instance-memory 2048 --maximum-instance-count 40 \
    --storage-account $ST --app-insights $AI --https-only true -o none
fi

step "3.4 GATE: default hostname"
host=$(az functionapp show -g $RG -n "$NAME" --query defaultHostName -o tsv)
[ "$host" = "$NAME.azurewebsites.net" ] || { echo "GATE FAILED: defaultHostName=$host"; exit 1; }
echo "hostname OK: $host"

step "3.5 app settings (values suppressed)"
az functionapp config appsettings set -g $RG -n "$NAME" --settings @"$FINAL" -o none
mismatch=$(join -a1 -e MISSING -o 0,1.2,2.2 <(fp < "$FINAL") \
  <(az functionapp config appsettings list -g $RG -n "$NAME" -o json | fp) | awk '$2!=$3{print "MISMATCH",$1}')
[ -z "$mismatch" ] || { echo "$mismatch"; exit 1; }
echo "all $(jq length "$FINAL") settings match"

step "3.6 HTTP concurrency + tags"
az functionapp scale config set -g $RG -n "$NAME" --trigger-type http --trigger-settings perInstanceConcurrency=16 -o none
az resource tag --ids "$(az functionapp show -g $RG -n "$NAME" --query id -o tsv)" --tags Environment=PROD --is-incremental -o none

step "3.7 deploy (remote build)"
func azure functionapp publish "$NAME" --build remote --python

step "3.8 wait for 200, then smoke + diff against baseline"
for _ in $(seq 30); do curl -fsS -o /dev/null --max-time 60 "https://$NAME.azurewebsites.net/" && break; sleep 10; done
scripts/smoke_test.sh "https://$NAME.azurewebsites.net" "$NAME"
# Gate on the Flex reference accepted in Phase 1; show (don't fail on) differences from the old Y1 baseline
diff smoke-results/flex-temp.tsv "smoke-results/$NAME.tsv"
diff smoke-results/old.tsv "smoke-results/$NAME.tsv" || echo "(above: differences from the old Y1 baseline, already accepted in Phase 1)"
echo "SERVING at +${SECONDS}s since script start (downtime = time since the 3.1 delete)"

step "3.9 config parity with $TEMP"
diff <(flex_cfg $TEMP | jq -S 'del(.deployment)') <(flex_cfg "$NAME" | jq -S 'del(.deployment)') \
  || { echo "Flex config differs from $TEMP (app IS serving; review the diff)"; exit 1; }
az functionapp config show -g $RG -n "$NAME" --query "{tls:minTlsVersion,cors:cors.allowedOrigins,ip:ipSecurityRestrictions[].name}" -o json
az functionapp show -g $RG -n "$NAME" --query "{httpsOnly:httpsOnly,hostNames:hostNames}" -o json
echo "DONE in ${SECONDS}s"
