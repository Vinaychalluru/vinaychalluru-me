# Plan: Linux Consumption → Flex Consumption, keeping `vinaychalluru.azurewebsites.net`

Status: **DEFERRED: pick up later.** No Azure resource has been created, updated or deleted.
Facts below were gathered with read-only commands on 2026-10-13.

> **Deferred note (2026-11-28).** The plan was written on 2026-10-13 and then paused before Phase 1. The original reason
> wasn't recorded. These factors, inferred from this plan, make it reasonable to postpone:
> - **No pressing need.** Y1 costs ≈ $0 at current traffic and Flex is expected to cost ≈ $0–1/month (§7.9). Python 3.12
>   is supported on Flex until 2028-10-31 (§7.13).
> - **Production delete with unrecoverable risk.** Phase 3 deletes the production app, with ~5–10 min of downtime. If the
>   name is taken in the gap, `vinaychalluru.azurewebsites.net` is lost permanently (§7.1).
> - **Prerequisite worth doing first.** Put a custom domain you own in front of the app (§7.1), so the move no longer
>   depends on keeping a `*.azurewebsites.net` name.
> - **Time cost.** The plan needs a multi-day soak (1.11), a rehearsal (Phase 2) and a planned cutover window.
>
> **When resuming:**
> - Phase 0.1 is already done. The scripts, `.funcignore` fix and this doc were merged to `main` in PR #20.
> - `gh` is now installed and authenticated, so the T-1 note in Phase 3 no longer applies.
> - The inventory (§2) and app settings are now stale. Redo Phase 0 (0.2–0.6) and refresh §2.
> - Recheck the CLI version and Flex docs for changes (`flex-migration`, concurrency defaults, pricing).
> - Update the commit to record in 0.3 (it was 71f5ccf).

## 0. Summary

`*.azurewebsites.net` names are globally unique, and Flex doesn't support in-place migration ("you must create a new
app"). So keeping the URL means **delete the old app, then recreate it as Flex under the same name**. No cheaper path
exists. Your intended approach is right. This plan adds four things to it:

| # | Addition | Why |
|---|---|---|
| 1 | **Rehearsal phase** (Phase 2): run the exact cutover commands against a throwaway name, including delete → name-free → recreate, then time it | Once the old app is deleted, the URL can't be brought back by undo. Every command must have run once before the real window. |
| 2 | **Hostname gate**: after every create, check `defaultHostName == <name>.azurewebsites.net` | CLI 2.87 has `--domain-name-scope`. A scoped name gives `name-<hash>.<region>.azurewebsites.net` and would silently break the plan. |
| 3 | **Final app is configured from the backed-up original settings**, minus the Flex-deprecated ones. It doesn't copy the temp app wholesale. | Flex adds app-specific deployment-storage settings to the temp app. Those must not leak into the final app. |
| 4 | **Set HTTP per-instance concurrency to 16** | On Flex, Python defaults to **1 concurrent request per instance**. Each concurrent chat would start a new instance: a cold start plus a lost in-memory chat session. |

Expected downtime of `vinaychalluru.azurewebsites.net`: **~5–10 min**. Phase 2 measures the real number.

Phases: **0 Prep** (repo only) → **1 Temp Flex app** → **2 Rehearsal** → **3 Cutover window** → **4 CI/CD** → **5 Cleanup**.
Each phase needs your go-ahead.

---

## 1. Repo review

| Item | Finding |
|---|---|
| Deployed code | Yes, this repo. `function_app.py` wraps the FastAPI app in `func.AsgiFunctionApp(..., http_auth_level=ANONYMOUS)`. Azure lists one function, `http_app_func`, route `/{*route}`, authLevel `ANONYMOUS`. |
| `host.json` | Extension bundle `[4.0.0, 5.0.0)` (Flex-compatible). `routePrefix: ""`. App Insights sampling excludes `Request`. No change needed. |
| `requirements.txt` | pip-compiled. numpy, tiktoken, pdfplumber, reportlab, anthropic, openai, azure-search-documents. Compiled under 3.11; the runtime is 3.12. Works today. |
| Routes (`app/main.py`) | `GET/HEAD /`, `GET /favicon.ico`, `GET /download-resume`, `/static/*`, `POST /api/chat` (SSE), `POST /api/chat/clear`, `POST /api/ingest` (Bearer `INGEST_SECRET_KEY`), plus FastAPI defaults `/docs` and `/openapi.json` |
| State | Vector data lives in Azure AI Search (`vc-profile-search`, RG `rag-vc-profile`), shared and external. **Chat sessions are in memory per instance** (`rag/session.py`). Embeddings come from Azure OpenAI `vc-profile-openai`. The LLM is the Claude API. |
| CI/CD | `.github/workflows/main_vinaychalluru.yml`: on push to `main`, `Azure/functions-action@v1` deploys with a **publish profile** secret, `slot-name: Production`, `scm-do-build-during-deployment`, `enable-oryx-build`, then calls `POST /api/ingest`. The build job runs `pip install` on **Python 3.11**, which is dead weight because the build happens remotely. |
| Packaging bug (fixed in this branch) | `.funcignore` ended in `.venv_fastapi` with no newline. It didn't exclude `.venv_pdf/` (38 MB). A local `func publish` would have uploaded it. It now uses `.venv*` and also excludes `.migration`, `smoke-results`, `scripts`, `docs`, `tests`. |

Things this migration leaves alone, noted for later:
- Invalid JSON to `/api/chat` returns an **empty 500 from the host**, not the app's JSON error body: Starlette re-raises after the global handler. The smoke test asserts today's behaviour so it can check parity.
- The `SECRET_KEY` app setting isn't referenced anywhere in the code.
- The comment in `rag/vector_store.py:72` says "stable UUID key", but `chunker.py` uses `uuid4()`. Ingest is still safe because it calls `delete_all()` before the upsert.

## 2. Current state (inventory)

| Property | Value |
|---|---|
| App | `vinaychalluru`, RG `vc-me-rg`, Central India, `functionapp,linux`, plan `ASP-vcmerg-b9b9` (Y1) |
| Runtime | `python|3.12`, Functions `~4` |
| Hostnames | `vinaychalluru.azurewebsites.net` and `www.vinaychalluru.me` (stale: **DNS doesn't resolve**, no SSL binding, no certs in RG) |
| HTTPS only / TLS | `httpsOnly: true`, min TLS 1.2 (site and SCM), FTPS `AllAllowed` |
| CORS | `allowedOrigins: []`, `supportCredentials: true`. This is effectively nothing, since same-origin is all that's used. |
| IP restrictions | None ("Allow all") on site and SCM |
| Scale limit | `functionAppScaleLimit: 200` |
| Auth / identity / slots | None / None / None |
| Basic-auth publishing | Allowed (CI's publish profile depends on it) |
| App Insights | `vc-app-insights` (RG `vc-me-rg`, workspace-based), linked via settings and `hidden-link` tags |
| Tags | `Environment=PROD` plus App Insights hidden-links |
| Storage | `vcmestorage` StorageV2/Hot LRS. Containers: `azure-webjobs-hosts`, `azure-webjobs-secrets`. Content share `vinaychalluru8c0e`. |
| Outbound IPs | `52.172.197.124, 52.172.204.47, 52.172.198.32, 52.172.208.112`. **Not pinned anywhere**: AI Search has no IP rules; OpenAI has no network ACLs. |
| DNS | `vinaychalluru.azurewebsites.net CNAME hosts.vinaychalluru.azurewebsites.net`, TTL 30 s |
| Name availability | `vinaychalluru`: taken (by us). `vinaychalluru-flex`: available. |

App settings (21; names only):
```
APPINSIGHTS_INSTRUMENTATIONKEY  APPLICATIONINSIGHTS_CONNECTION_STRING  AZURE_OPENAI_EMBEDDING_DEPLOYMENT
AZURE_OPENAI_ENDPOINT  AZURE_OPENAI_KEY  AZURE_SEARCH_ENDPOINT  AZURE_SEARCH_INDEX  AZURE_SEARCH_KEY
AzureWebJobsSecretStorageType(=Blob)  AzureWebJobsStorage  CLAUDE_API_KEY  CLAUDE_MODEL  INGEST_SECRET_KEY
SECRET_KEY  SESSION_TTL_SECONDS
-- dropped on Flex (deprecated): ENABLE_ORYX_BUILD  SCM_DO_BUILD_DURING_DEPLOYMENT  FUNCTIONS_EXTENSION_VERSION
   FUNCTIONS_WORKER_RUNTIME  WEBSITE_CONTENTAZUREFILECONNECTIONSTRING  WEBSITE_CONTENTSHARE
```

### Function / host keys
Clients use no function keys: authLevel is `ANONYMOUS` and every request goes through the `/{*route}` catch-all.
The only app-level secret clients use is `INGEST_SECRET_KEY` (Bearer header, CI only), which is an app setting and gets restored with the others.
Host keys sit in Blob storage (`azure-webjobs-secrets`) under a folder named after the host ID, which comes from the app name.
The recreated `vinaychalluru` *may* read the same keys, but blob secrets can be encrypted per site, in which case the
new host regenerates them. Nothing depends on them, but the plan still backs them up (0.2), compares them after the
cutover, and restores them with `az functionapp keys set` if they differ (Phase 3, "After the window").

---

## Shared variables (paste once per shell)

Run every block in **bash** (type `bash` first). zsh treats `#` comment lines as commands unless
`interactivecomments` is set. Blocks are meant to be pasted one step at a time; read each `verify:` before moving on.

```bash
RG=vc-me-rg; LOC=centralindia; SUB=168dab51-6a09-4268-b0c6-05c3355f6a32
OLD=vinaychalluru; TEMP=vinaychalluru-flex; REH=vinaychalluru-rehearsal
ST=vcmestorage; AI=vc-app-insights
cd ~/Projects/vinaychalluru-me

# name free? -> true/false (global check; `az functionapp show` only sees our subscription)
name_free() { az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB/providers/Microsoft.Web/checknameavailability?api-version=2023-12-01" \
  --body "{\"name\":\"$1\",\"type\":\"Microsoft.Web/sites\"}" --query nameAvailable -o tsv; }
# stdin: settings JSON -> "name sha256-prefix(value)" lines, so values can be compared without printing them
fp() { jq -r '.[] | [.name, (.value // "")] | @tsv' | sort | while IFS=$'\t' read -r n v; do
  printf '%s %s\n' "$n" "$(printf %s "$v" | shasum -a 256 | cut -c1-12)"; done; }
settings_json() { az functionapp config appsettings list -g $RG -n "$1" -o json; }
# Flex config of an app (memory, max instances, concurrency, runtime, deployment storage)
flex_cfg() { az resource show -g $RG -n "$1" --resource-type Microsoft.Web/sites --query properties.functionAppConfig -o json; }
```

---

## Phase 0: Prep (no Azure writes)

```bash
# 0.1 Merge the repo changes from this branch: scripts/smoke_test.sh, scripts/flex_create.sh, .gitignore, .funcignore, this doc.
#     Do NOT merge the CI change (§6) yet: it targets Flex and would break deploys to the Y1 app.
#     verify: CI deploy to the old app still green; smoke passes.   rollback: git revert

# 0.2 Back up config. Secrets go to files only, never to stdout.
mkdir -p .migration && chmod 700 .migration
settings_json $OLD > .migration/appsettings.$OLD.json
az functionapp config show -g $RG -n $OLD -o json > .migration/siteconfig.$OLD.json
az functionapp show -g $RG -n $OLD -o json > .migration/site.$OLD.json
az functionapp keys list -g $RG -n $OLD -o json > .migration/hostkeys.$OLD.json
chmod 600 .migration/*
#     verify (expect 21, then 0, then the ignored path printed):
jq length .migration/appsettings.$OLD.json
jq '[.[] | select((.value // "") == "")] | length' .migration/appsettings.$OLD.json
git check-ignore .migration/appsettings.$OLD.json
#     rollback: rm -rf .migration

# 0.3 Record the deployed commit (today 71f5ccf); it should match the last green CI run
git rev-parse --short origin/main

# 0.4 Warm baseline: ALREADY DONE 2026-10-13, ALL PASS (19 checks) -> smoke-results/old.tsv. Re-run only if the code changes:
# scripts/smoke_test.sh https://$OLD.azurewebsites.net old

# 0.5 Cold baseline: after >=20 min with no traffic. The first line of smoke-results/old-cold.timings is the cold sample.
scripts/smoke_test.sh https://$OLD.azurewebsites.net old-cold

# 0.5b The App Insights query commands need this extension (otherwise they stop to prompt)
az extension add -n application-insights --only-show-errors

# 0.6 Pick a window: requests per hour-of-day (UTC) over 14 days, quietest first
az monitor app-insights query -g $RG --app $AI --analytics-query \
  "requests | where timestamp > ago(14d) | summarize n=count() by hour=hourofday(timestamp) | order by n asc" -o table
```

## Phase 1: Temp Flex app `vinaychalluru-flex` (old app keeps serving; zero client impact)

Rollback for the whole phase: `az functionapp delete -g $RG -n $TEMP`, delete the Flex plan it created
(`az appservice plan list -g $RG -o table`), and delete the App Insights resource and any workspace that 1.1
auto-created (see 1.1b).

`flex-migration start` (CLI 2.87) calls `create_functionapp` **without** `--app-insights`, so for Python it **creates a
new App Insights resource `vinaychalluru-flex`**. It may also create a default Log Analytics workspace. It also
drops the source's `APPLICATIONINSIGHTS_CONNECTION_STRING`. Step 1.1b points the temp app back at `vc-app-insights`;
otherwise the 1.10 log check would query the wrong resource and pass falsely.

```bash
# 1.0 Snapshot workspaces so you can spot any that 1.1 auto-creates
az monitor log-analytics workspace list --query "[].id" -o tsv | sort > .migration/workspaces.before

# 1.1 Migrate config to a new Flex app
az functionapp flex-migration start --source-name $OLD --source-resource-group $RG \
  --name $TEMP --resource-group $RG --skip-hostnames true --maximum-instance-count 40

# 1.1b Point the temp app at vc-app-insights (value goes via file, never printed), then list what 1.1 auto-created
jq '[.[] | select(.name=="APPLICATIONINSIGHTS_CONNECTION_STRING") | {name,value}]' .migration/appsettings.$OLD.json > .migration/ai.json
az functionapp config appsettings set -g $RG -n $TEMP --settings @.migration/ai.json -o none && rm .migration/ai.json
az monitor app-insights component show -g $RG --app $TEMP --query id -o tsv        # auto-created component (delete in 5.1)
comm -13 .migration/workspaces.before <(az monitor log-analytics workspace list --query "[].id" -o tsv | sort)   # new workspaces, if any

# 1.2 GATE: hostname must be EXACTLY vinaychalluru-flex.azurewebsites.net (a hash or region suffix -> stop, revisit plan)
az functionapp show -g $RG -n $TEMP --query defaultHostName -o tsv

# 1.3 Flex config. verify: python 3.12, instanceMemoryMB 2048, maximumInstanceCount 40, deployment storage on vcmestorage.
#     If memory or max differ, change them in scripts/flex_create.sh so the final app matches what you tested.
flex_cfg $TEMP

# 1.4 Settings. verify: only the 6 deprecated names are missing on the right-hand side. Flex may add
#     DEPLOYMENT_STORAGE_CONNECTION_STRING. Every shared name, including APPLICATIONINSIGHTS_CONNECTION_STRING
#     after 1.1b, has the SAME fingerprint.
settings_json $TEMP > .migration/appsettings.$TEMP.json; chmod 600 .migration/appsettings.$TEMP.json
diff <(fp < .migration/appsettings.$OLD.json) <(fp < .migration/appsettings.$TEMP.json)
#     fix a missing or different setting (via file, so the value never reaches shell history or ps):
#     jq '[.[] | select(.name=="NAME") | {name,value}]' .migration/appsettings.$OLD.json > .migration/fix.json
#     az functionapp config appsettings set -g $RG -n $TEMP --settings @.migration/fix.json -o none; rm .migration/fix.json

# 1.5 Site config. verify: TLS 1.2, CORS [], "Allow all", httpsOnly true, only *.azurewebsites.net hostnames
az functionapp config show -g $RG -n $TEMP --query "{tls:minTlsVersion,cors:cors.allowedOrigins,ip:ipSecurityRestrictions[].name}" -o json
az functionapp show -g $RG -n $TEMP --query "{httpsOnly:httpsOnly,hostNames:hostNames}" -o json
#     fix: az functionapp update -g $RG -n $TEMP --set httpsOnly=true

# 1.6 HTTP concurrency (Python defaults to 1 per instance on Flex). verify: http perInstanceConcurrency = 16
az functionapp scale config set -g $RG -n $TEMP --trigger-type http --trigger-settings perInstanceConcurrency=16 -o none
az functionapp scale config show -g $RG -n $TEMP -o json

# 1.7 Deploy with remote build. verify: "Remote build succeeded" and http_app_func listed.   rollback: redeploy
func azure functionapp publish $TEMP --build remote --python
az functionapp function list -g $RG -n $TEMP --query "[].name" -o tsv

# 1.8 Smoke + diff. verify: ALL PASS and empty diff
scripts/smoke_test.sh https://$TEMP.azurewebsites.net flex-temp && diff smoke-results/old.tsv smoke-results/flex-temp.tsv

# 1.9 Cold start after >=20 min idle. verify: first request within ~2x of old-cold (Flex has a hard 30 s host-init timeout)
#     If too slow: try --instance-memory 4096, or 1 always-ready instance (cost, §7)
scripts/smoke_test.sh https://$TEMP.azurewebsites.net flex-temp-cold

# 1.10 Startup/import errors. verify: only "Host started" / "Job host started" lines
az monitor app-insights query -g $RG --app $AI --analytics-query "
union traces, exceptions
| where timestamp > ago(1h) and cloud_RoleName =~ '$TEMP'
| where itemType == 'exception' or severityLevel >= 3
   or message has_any ('Worker failed','ModuleNotFoundError','ImportError','Timeout','Host started','Job host started')
| project timestamp, itemType, severityLevel, msg=coalesce(message, outerMessage)
| order by timestamp desc | take 50" -o table

# 1.11 Soak: leave it up a few days; re-run 1.8 daily
```

**Don't call `/api/ingest` on the temp or rehearsal apps.** They share the production `vc-profile` index, and ingest
runs `delete_all()` before re-upserting, so production chat sees an empty index for a few seconds. The index is
already populated, so there's no reason to ingest.

## Phase 2: Rehearsal (throwaway names; proves the cutover script and measures downtime)

`scripts/flex_create.sh <name>` holds steps 3.2–3.9. It stops at the first failure and never prints setting values.
The rehearsal runs the **same script** that the cutover runs.

```bash
# 2.1 Final settings file = original backup minus the 6 Flex-deprecated settings.
#     verify: 15, then a diff where only Flex's own additions show on the temp side
jq '[.[] | select(.name | IN("ENABLE_ORYX_BUILD","SCM_DO_BUILD_DURING_DEPLOYMENT","FUNCTIONS_EXTENSION_VERSION","FUNCTIONS_WORKER_RUNTIME","WEBSITE_CONTENTAZUREFILECONNECTIONSTRING","WEBSITE_CONTENTSHARE") | not) | {name,value}]' \
  .migration/appsettings.$OLD.json > .migration/appsettings.final.json && chmod 600 .migration/appsettings.final.json
jq length .migration/appsettings.final.json
diff <(fp < .migration/appsettings.final.json) <(fp < .migration/appsettings.$TEMP.json)

# 2.2 First run on a fresh name. verify: ends with "DONE in Ns"
scripts/flex_create.sh $REH

# 2.3 The realistic run: delete, then recreate the SAME name. The timed span is the expected downtime.
az functionapp delete -g $RG -n $REH
time scripts/flex_create.sh $REH        # includes waiting for the name to free up
az functionapp delete -g $RG -n $REH

# 2.4 Prove the last-resort Y1 rollback still works (Microsoft could block new Linux Consumption apps before 2028)
az functionapp create -g $RG -n vinaychalluru-y1check --plan ASP-vcmerg-b9b9 \
  --runtime python --runtime-version 3.12 --functions-version 4 --storage-account $ST --app-insights $AI -o none
az functionapp delete -g $RG -n vinaychalluru-y1check --keep-empty-plan

# 2.5 Clean up rehearsal leftovers. Delete ONLY plans/containers belonging to $REH or y1check.
az appservice plan list -g $RG -o table
az storage container list --account-name $ST --auth-mode key --query "[?starts_with(name,'app-package')].name" -o tsv
az storage share list --account-name $ST --query "[].name" -o tsv   # y1check created its own content share
```
Verify: 2.2 and 2.3 both print `DONE`, the hostname gate passes, and 2.4 succeeds. Write down the `time` result from 2.3.

## Phase 3: Cutover window

### T-1 day
- Re-take the 0.2 backup and redo 2.1 in case settings changed since the rehearsal.
- Have the CI branch with the §6 change ready (not merged).
- `gh` isn't installed. Either run `brew install gh && gh auth login`, or plan to update the GitHub secret in the web UI.

### Window. Stop at the first failure and go to §5.

```bash
# 3.0 Freeze CI so a merge can't deploy mid-cutover: GitHub → Actions → "Build and deploy…" → ⋯ → Disable workflow
#     Pre-check: the temp app (the known-good reference) is healthy. verify: ALL PASS
scripts/smoke_test.sh https://$TEMP.azurewebsites.net flex-temp-precut

# 3.1 Delete the old app; keep its Y1 plan for the rollback path.       ===== DOWNTIME STARTS =====
az functionapp delete -g $RG -n $OLD --keep-empty-plan

# 3.2–3.9 Same script as the rehearsal: name-free gate → create → hostname gate → settings → concurrency/tags
#         → deploy → smoke+diff ("SERVING at +Ns" = DOWNTIME ENDS) → config parity with temp app
scripts/flex_create.sh vinaychalluru
```
After the window: run the 1.10 query with `cloud_RoleName =~ 'vinaychalluru'`, run the cold-start test
(≥20 min idle), and check in a browser that the site and chat work. Then compare host keys by fingerprint:
```bash
keys_fp() { jq -r '[.masterKey] + ([.functionKeys, .systemKeys] | map(. // {} | to_entries[] | .value)) | .[]' | sort \
  | shasum -a 256 | cut -c1-12; }
[ "$(keys_fp < .migration/hostkeys.$OLD.json)" = "$(az functionapp keys list -g $RG -n vinaychalluru -o json | keys_fp)" ] \
  && echo "host keys identical" || echo "host keys differ -> restore below"
# restore (values come from the backup; nothing depends on them, so this is optional):
az functionapp keys set -g $RG -n vinaychalluru --key-type masterKey --key-name _master \
  --key-value "$(jq -r .masterKey .migration/hostkeys.$OLD.json)" -o none
jq -r '.functionKeys // {} | keys[]' .migration/hostkeys.$OLD.json | while read -r k; do
  az functionapp keys set -g $RG -n vinaychalluru --key-type functionKeys --key-name "$k" \
    --key-value "$(jq -r --arg k "$k" '.functionKeys[$k]' .migration/hostkeys.$OLD.json)" -o none; done
```
(System keys belong to extensions; the host recreates them as needed.)

`AzureWebJobsStorage` and `APPLICATIONINSIGHTS_CONNECTION_STRING` come from `create` and are also in `final.json`.
The values are identical (same account, same AI resource), so setting them again is harmless.

## Phase 4: CI/CD

```bash
# 4.1 Basic-auth publishing must be allowed for the publish profile. verify: true
az resource show -g $RG -n scm --namespace Microsoft.Web --resource-type basicPublishingCredentialsPolicies \
  --parent sites/vinaychalluru --query properties.allow -o tsv
#     if false:
az resource update -g $RG -n scm --namespace Microsoft.Web --resource-type basicPublishingCredentialsPolicies \
  --parent sites/vinaychalluru --set properties.allow=true -o none

# 4.2 New publish profile -> GitHub secret (the old one belonged to the deleted app). Goes to a file, never stdout.
az functionapp deployment list-publishing-profiles -g $RG -n vinaychalluru --xml > .migration/pp.xml
#     Paste .migration/pp.xml into repo secret AZUREAPPSERVICE_PUBLISHPROFILE_D6C72544E19B43CC94C7E307E46769A0
#     (or: gh secret set AZUREAPPSERVICE_PUBLISHPROFILE_D6C72544E19B43CC94C7E307E46769A0 < .migration/pp.xml)
rm .migration/pp.xml
#     verify: the secret's "updated" timestamp in GitHub

# 4.3 Merge the §6 workflow change, re-enable the workflow, run it via workflow_dispatch.
#     verify: Deploy + "Trigger RAG ingest" steps green, then:
scripts/smoke_test.sh https://vinaychalluru.azurewebsites.net flex-ci && diff smoke-results/old.tsv smoke-results/flex-ci.tsv
#     rollback: git revert the workflow; deploy manually: func azure functionapp publish vinaychalluru --build remote --python
```

Follow-up (optional): switch from publish profile to OIDC (`azure/login` with a federated credential), then disable
basic auth. Recommended by Microsoft, but it means Entra app registration work, so it isn't part of this migration.

## Phase 5: Cleanup (after ≥1 week stable)

| Step | Command | Verify | Roll back |
|---|---|---|---|
| 5.1 Temp app | `az functionapp delete -g $RG -n $TEMP` | `az functionapp list -g $RG -o table` | Not needed; recreate via Phase 1 |
| 5.2 Old plan | `az appservice plan show -g $RG -n ASP-vcmerg-b9b9 --query numberOfSites` → 0, then `az appservice plan delete -g $RG -n ASP-vcmerg-b9b9 --yes` | Gone from `az appservice plan list -g $RG -o table` | Y1 rollback would then need `--consumption-plan-location $LOC` instead of `--plan` |
| 5.3 Leftover Flex plans and deployment containers | `az appservice plan list -g $RG -o table`; list `app-package-*` containers (Phase 2) and delete those not referenced by `flex_cfg vinaychalluru` | Exactly one Flex plan and one `app-package-*` container remain | n/a |
| 5.4 `www.vinaychalluru.me` | The binding was deleted along with the old app and was never copied (`--skip-hostnames`). Confirm: `az functionapp config hostname list -g $RG --webapp-name vinaychalluru -o table`. If you still own the domain, remove its `asuid.www` TXT / `www` CNAME at the registrar. | Only `vinaychalluru.azurewebsites.net` | n/a |
| 5.5 Old content share (this is the **Y1 rollback lifeline**, so delete it last) | `az storage share delete --account-name $ST -n vinaychalluru8c0e` | Gone from `az storage share list` | None. Do this only once you're sure. |
| 5.5b App Insights / workspace auto-created in 1.1 | `az monitor app-insights component delete -g $RG --app vinaychalluru-flex`; delete any workspace listed by 1.1b's `comm` line with `az monitor log-analytics workspace delete --ids <id> --yes` | Gone from `az monitor app-insights component show` | n/a |
| 5.5c Storage housekeeping (optional) | Leftover `azure-webjobs-secrets/` and `azure-webjobs-hosts/` folders for the temp, rehearsal and y1check host IDs in `vcmestorage` | n/a | n/a |
| 5.6 Local secrets | `rm -rf .migration` | `ls .migration` fails | n/a |
| 5.7 Docs | Mark this plan "Done" | | |

---

## 5. Rollback

| Failure point | Client impact | Action |
|---|---|---|
| Phase 0–2, any step | None (old app untouched) | Delete the temp or rehearsal app. Stop. |
| 3.0 pre-check fails | None | Abort the window; re-enable CI. |
| 3.1 delete fails | None (app still there) | Abort. |
| 3.2 name not free after 10 min | **Down** | Keep polling. Check `az webapp deleted list` and the Activity Log. If someone else took the name (`reason: AlreadyExists` and not in our subscription), the URL is **lost permanently**. Fall back to `vinaychalluru-flex.azurewebsites.net` (still running) and update the places you control. This is the one unrecoverable risk; see §7.1. |
| 3.3 Flex create fails | **Down** | Retry the create once (copy the line from `scripts/flex_create.sh`). If Flex keeps failing, run the **Y1 rollback** below. |
| 3.4 hostname gate fails (hashed name) | **Down** | Delete the new app, re-check `name_free`, recreate with `--domain-name-scope` unset / the global option. The rehearsal should have caught this. |
| Script stops after 3.3 (app exists) | **Down** | Fix the cause and **re-run `scripts/flex_create.sh vinaychalluru`**. It skips 3.2/3.3 when a Flex app with that name exists (and aborts if a non-Flex app holds it); every later step is safe to repeat. |
| 3.5–3.7 settings or deploy fails | **Down** (app exists but errors) | Fix forward: the temp app is a known-good reference (`fp` diff, `flex_cfg` diff). Redeploy. Read the App Insights query. |
| 3.8 smoke diff vs `flex-temp` not empty | Partial | The script gates on the Phase 1 Flex reference (`flex-temp.tsv`). Any difference here is config drift between temp and final: compare settings and `flex_cfg`, fix, re-run the script. Differences from `old.tsv` are only printed, because you accepted them in Phase 1. |
| Phase 4 CI fails | None (app runs) | Deploy manually with `func`. Fix the workflow. |
| Later bad deployment | Depends | Redeploy the previous commit (no slots on Flex). |

**Y1 rollback (last resort).** There's no "undo delete" for Consumption apps. Microsoft's documented workaround is
to create a new Consumption app pointed at the old content share. Phase 2.4 proves the create works.
```bash
az functionapp delete -g $RG -n vinaychalluru            # only if a half-built Flex app holds the name
until [ "$(name_free vinaychalluru)" = true ]; do sleep 5; done
az functionapp create -g $RG -n vinaychalluru --plan ASP-vcmerg-b9b9 \
  --runtime python --runtime-version 3.12 --functions-version 4 --storage-account $ST --app-insights $AI -o none
# FULL original settings, including WEBSITE_CONTENTSHARE=vinaychalluru8c0e (re-attaches the old code)
az functionapp config appsettings set -g $RG -n vinaychalluru --settings @.migration/appsettings.$OLD.json -o none
scripts/smoke_test.sh https://vinaychalluru.azurewebsites.net y1-rollback || \
  func azure functionapp publish vinaychalluru --build remote --python   # if the share didn't bring the code back
```
The 5.5 cleanup step keeps that share until the very end for this reason. After a Y1 rollback, CI also needs that
app's publish profile (4.2) and the **old** workflow (don't merge §6).

## 6. CI/CD change (merge in Phase 4, not before)

```diff
--- a/.github/workflows/main_vinaychalluru.yml
+++ b/.github/workflows/main_vinaychalluru.yml
@@
-env:
-  AZURE_FUNCTIONAPP_PACKAGE_PATH: '.' # set this to the path to your web app project, defaults to the repository root
-  PYTHON_VERSION: '3.11' # set this to the python version to use (supports 3.6, 3.7, 3.8)
-
 jobs:
-  build:
-    runs-on: ubuntu-latest
-    steps:
-      - name: Checkout repository
-        uses: actions/checkout@v4
-
-      - name: Setup Python version
-        uses: actions/setup-python@v4
-        with:
-          python-version: ${{ env.PYTHON_VERSION }}
-
-      - name: Create and start virtual environment
-        run: |
-          python -m venv venv
-          source venv/bin/activate
-
-      - name: Install dependencies
-        run: pip install -r requirements.txt
-
-      # Optional: Add step to run tests here
-
-      - name: Upload artifact for deployment job
-        uses: actions/upload-artifact@v5
-        with:
-          name: python-app
-          path: |
-            .
-            !venv/
-
   deploy:
-    runs-on: ubuntu-22.04
-    needs: build
+    runs-on: ubuntu-latest
     environment:
       name: 'Production'
       url: ${{ steps.deploy-to-function.outputs.app-url }}
 
     steps:
-      - name: Download artifact from build job
-        uses: actions/download-artifact@v5
-        with:
-          name: python-app
-          path: .
+      - name: Checkout repository
+        uses: actions/checkout@v4
 
       - name: 'Deploy to Azure Functions'
         uses: Azure/functions-action@v1
         id: deploy-to-function
         with:
           app-name: 'vinaychalluru'
-          slot-name: 'Production'
-          package: ${{ env.AZURE_FUNCTIONAPP_PACKAGE_PATH }}
+          package: '.'
           publish-profile: ${{ secrets.AZUREAPPSERVICE_PUBLISHPROFILE_D6C72544E19B43CC94C7E307E46769A0 }}
-          scm-do-build-during-deployment: true
-          enable-oryx-build: true
+          sku: flexconsumption   # required when authenticating with a publish profile on Flex
+          remote-build: true
+          respect-funcignore: true   # package only what .funcignore allows
 
       - name: Trigger RAG ingest   # unchanged
```
Why: on Flex, `slot-name`, `scm-do-build-during-deployment` and `enable-oryx-build` aren't supported. With
`remote-build`, the build job's 3.11 `pip install` was never used, so it goes. The ingest step's retry loop already
covers the post-deploy cold start.

## 7. Risks and gotchas

1. **Name squatting in the gap (unrecoverable).** The gap lasts seconds to minutes and a random squatter is unlikely, but if it happens the URL is gone. Mitigations: rehearsed script, `name_free` polling, create immediately, quiet hour. Longer term, put a custom domain you own in front of the app so the next platform move doesn't depend on a `*.azurewebsites.net` name.
2. **Hashed default hostname** (`--domain-name-scope`): gated in 1.2, Phase 2 and 3.4.
3. **Python concurrency defaults to 1 on Flex.** Set to 16 (the non-Python default for 2048 MB). The app is async and I/O-bound (LLM streaming), much like Y1, where one worker took many concurrent requests. Without this, every concurrent chat gets its own instance.
4. **In-memory chat sessions** (existing issue): any scale-out loses conversation history for users who land on a new instance. Point 3 keeps this rare; the real fix (shared session store) is out of scope.
5. **Max instances: 200 → 40.** Docs: valid range 1–1000, default 100, and "below 40 for HTTP apps can cause … throttling". 40 caps runaway cost from bot traffic (each instance-second is billed and each chat costs LLM tokens). A portfolio site never needs more than 1–2 instances. Raise it if you prefer the default.
6. **Settings Flex drops:** `ENABLE_ORYX_BUILD`, `SCM_DO_BUILD_DURING_DEPLOYMENT`, `FUNCTIONS_EXTENSION_VERSION`, `FUNCTIONS_WORKER_RUNTIME`, `WEBSITE_CONTENTAZUREFILECONNECTIONSTRING`, `WEBSITE_CONTENTSHARE` (runtime and version now live in `functionAppConfig`). Also unsupported: `WEBSITE_TIME_ZONE`/`TZ` (unused here) and deployment slots (CI fixed in §6).
7. **Publish-profile credentials change** with the recreate, and basic auth must be allowed (Phase 4).
8. **30-second host init timeout** on Flex. `lifespan` only builds SDK clients, so it should be fine; 1.9/1.10 confirm.
9. **Cost.** Y1 has been ≈ $0 at this traffic. Flex on-demand bills GB-s at the *configured* memory (2048 MB) while executing, with a **1 s minimum per execution**, plus per-execution charges, minus a monthly free grant (check the [pricing page](https://azure.microsoft.com/pricing/details/functions/) for current grant and rates). Expect ≈ $0–1/month. **Always-ready instances have no free grant** and bill a baseline 24/7: one 2 GB instance is ~5.3M GB-s/month, so it's off (0) unless cold starts are unacceptable. The deployment blob costs pennies. Optional: `az consumption budget create` alert at $5.
10. **Shared production index:** never ingest from temp or rehearsal apps (empty-index window).
11. **DNS caching:** CNAME TTL is 30 s, but the stamp behind `hosts.vinaychalluru…` may change. Stale resolvers can see "site not found" for a few minutes after cutover.
12. **Outbound IPs change:** checked, nothing allowlists them (AI Search and OpenAI are open; the Claude API isn't IP-restricted).
13. **Python 3.12 reaches end of life on Flex 2028-10-31.** Plan a separate move to 3.13; `requirements.txt` was compiled with 3.11, so recompile then.
14. **Shared App Insights:** temp, rehearsal and final apps all log to `vc-app-insights`. Filter by `cloud_RoleName`.
15. **Package contents:** `functions-action` only honours `.funcignore` with `respect-funcignore: true` (now in §6). Without it, `.git`, `docs/`, `tests/` and so on would ship, as they do today.
16. **Site settings that `flex-migration` copies but `flex_create.sh` doesn't:** `http20Enabled` (false on the old app, also the default) and `minTlsCipherSuite` (default). Both stay at their defaults, so nothing to do. Basic-auth publishing is handled in 4.1.

## 8. Approval checklist

- [ ] Phase 0: merge the repo changes and take the backup
- [ ] Phase 1: create `vinaychalluru-flex`, which also auto-creates an App Insights resource (and maybe a workspace) (Azure writes)
- [ ] Phase 2: rehearsal with `vinaychalluru-rehearsal` and `vinaychalluru-y1check` (Azure writes and deletes of throwaway apps)
- [ ] Phase 3: cutover window (**deletes the production app**)
- [ ] Phase 4: CI secret and workflow change
- [ ] Phase 5: cleanup (deletes temp app, its auto-created App Insights/workspace, old plan, old content share)
