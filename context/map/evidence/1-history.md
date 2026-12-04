# Evidence: history

- Window 2025-12-04 .. 2026-12-04 (`12 months ago`..HEAD 3018bde59), quarter buckets: 2025Q4 = Dec 2025 only (about 1 month), 2026Q1–Q3 full, 2026Q4 = Oct 1 – Dec 4 (about 2.1 months).
- Commits counted: **1,462** (1,459 human + 3 agent-authored). Excluded: 78 bot/release-admin and 13 mass vendor updates, per the contract. 25 counted commits touch only noise files, so they belong to no capability.
- Source: `.work/git-log.txt`, attributed with `.work/attribute.py` (`load_commits`, `cap_of`). Path history fold: `lib/osinfo/*` → `lib/appmetrics/*` (self-monitoring). That moves only 7 file-changes.
- Counted file-changes: 5,198. Of these, `docs` has 2,219 (prose, not ranked) and code has **2,979**.

## Activity per capability

All rows: `evidence`. Ranked by code changes. "% code" is the share of the 2,979 code file-changes. Cross-cutting commits count for every capability they touch.

| Capability | Changes | % code | Commits | Agent-authored commits |
|---|---:|---:|---:|---:|
| storage | 533 | 17.9 | 173 | 0 |
| vmui | 351 | 11.8 | 79 | 0 |
| platform (bucket) | 302 | 10.1 | 165 | 0 |
| foundations (bucket) | 265 | 8.9 | 116 | 1 |
| alerting | 258 | 8.7 | 114 | 0 |
| auth-proxy | 208 | 7.0 | 87 | 0 |
| query | 194 | 6.5 | 104 | 0 |
| ingestion | 193 | 6.5 | 91 | 1 |
| self-monitoring | 160 | 5.4 | 72 | 0 |
| scraping | 139 | 4.7 | 60 | 0 |
| migration | 104 | 3.5 | 30 | 1 |
| agent | 104 | 3.5 | 70 | 0 |
| relabel-aggr | 84 | 2.8 | 34 | 0 |
| backup | 55 | 1.8 | 29 | 1 |
| cluster-tenancy | 23 | 0.8 | 14 | 0 |
| unmapped | 6 | 0.2 | 6 | 0 |
| *docs (prose, not ranked)* | *2,219* | — | *1,034* | *3* |

- **Unmapped:** 0.2% of code. These are 3 stray top-level files (`auth.yaml`, `.codex`, `cve/..foo.txt`), all deleted at HEAD. `evidence`
- **Agent-authored share:** 3 of 1,462 commits (0.2%), 10 file-changes, all by `cubic-dev-ai[bot]`: vmctl OpenTSDB errors, vmsingle shutdown order, and a vmrestore deadlock. 4 more human commits have AI co-author trailers (Claude ×3, Copilot ×1). These count as human. `evidence`
- **Catch-all buckets:** platform + foundations hold 19% of code. `evidence`
- **Docs lockstep:** `docs` is touched by 1,034 of 1,462 commits (71%). 679 of those are `docs/victoriametrics/changelog/CHANGELOG.md`, which almost every PR updates. `evidence`

## Top files in top capabilities

Numbers are counted commits that touched the file in the window. `evidence`, unless marked otherwise.

- **storage**
  - `lib/storage/index_db.go` 49
  - `lib/storage/storage.go` 34
  - `lib/storage/storage_test.go` 34
  - `app/vmstorage/main.go` 33
  - `lib/storage/index_db_test.go` 20
  - `lib/storage/storage_synctest_test.go` 16
  - `lib/mergeset/table.go` 14
  - `lib/storage/partition.go` 14
- **vmui**
  - `app/vmui/Dockerfile-web` 16: Go-builder and alpine bumps (mechanical)
  - `app/vmui/packages/vmui/package.json` 12: dependency updates (mechanical)
  - No `src/` file has more than 6 commits (`src/assets/MetricsQL.md` 6, `src/utils/uplot/series.ts` 5).
  - Most of the volume is 2 commits: `1c77ee9527` "removed anomaly ui" (41 files) and `b6952cf346` "favicon color" (27 files). `inference`: vmui volume comes from a few large, broad commits rather than a hot spot.
- **platform**
  - `deployment/docker/vmanomaly/vmanomaly-integration/compose.yml` 54
  - `deployment/docker/compose-vm-single.yml` 31 and `compose-vm-cluster.yml` 31: 24 of each are "deplyoment/docker: bump version to N" release bumps (mechanical)
  - `go.mod` 47: Go builder and vendor bumps (mechanical)
  - `Makefile` 26
  - `deployment/docker/Makefile` 22
  - `.github/workflows/test.yml` 12
- **foundations**
  - `lib/httpserver/httpserver.go` 16
  - `app/victoria-metrics/main.go` 14
  - `apptest/client.go` 12
  - `apptest/vmsingle.go` 10
  - `apptest/model.go` 9
  - `lib/timeutil/time.go` 7
- **alerting**
  - `app/vmalert/rule/group.go` 20
  - `app/vmalert/remotewrite/client.go` 12
  - `app/vmalert/rule/alerting.go` 10
  - `app/vmalert-tool/unittest/unittest.go` 9
  - `app/vmalert/main.go` 9
  - `app/vmalert/notifier/init.go` 8
  - `deployment/docker/rules/alerts-health.yml` 7
- **auth-proxy**
  - `app/vmauth/main.go` 47
  - `app/vmauth/auth_config.go` 34
  - `app/vmauth/main_test.go` 23
  - `lib/jwt/jwt.go` 14
  - `app/vmauth/auth_config_test.go` 14
  - `app/vmauth/jwt.go` 11
- **query**
  - `app/vmselect/main.go` 16
  - `app/vmselect/prometheus/prometheus.go` 16
  - `app/vmselect/netstorage/netstorage.go` 15
  - `app/vmselect/promql/eval.go` 14
  - `app/vmselect/promql/exec_test.go` 10
- **ingestion**
  - `apptest/vminsert.go` 11
  - `lib/protoparser/protoparserutil/compress_reader.go` 10
  - `lib/protoparser/opentelemetry/stream/streamparser_test.go` 10
  - `app/vminsert/main.go` 8
  - `lib/protoparser/opentelemetry/pb/pb.go` 8
- **agent**
  - `app/vmagent/remotewrite/remotewrite.go` 25
  - `app/vmagent/main.go` 15
  - `app/vmagent/remotewrite/client.go` 14
  - `apptest/tests/vmagent_remotewrite_test.go` 9
  - `lib/persistentqueue/fastqueue.go` 5
- **scraping**
  - `lib/promscrape/scrapework.go` 12
  - `lib/promscrape/config.go` 12
  - `lib/promscrape/client.go` 8
  - `lib/promscrape/discovery/kubernetes/api_watcher.go` 6
- **relabel-aggr**
  - `lib/streamaggr/streamaggr.go` 16
  - `lib/streamaggr/streamaggr_synctest_test.go` 12
  - `lib/streamaggr/deduplicator.go` 8
- **self-monitoring**
  - `dashboards/victoriametrics-cluster.json` 31
  - `dashboards/victoriametrics.json` 28
  - `dashboards/vmagent.json` 22
  - `dashboards/vmauth.json` 14
- **migration**
  - `app/vmctl/main.go` 12
  - `app/vmctl/flags.go` 8
  - `app/vmctl/vm_native.go` 8
- **backup**
  - `app/vmrestore/main.go` 7
  - `lib/backup/actions/restore.go` 6
  - `lib/backup/actions/util.go` 6
- **cluster-tenancy**
  - `apptest/tests/multitenancy_via_headers_test.go` 4
  - `lib/handshake/handshake.go` 3

## Trend

Counted commits per quarter. "/mo" is the monthly rate, which corrects for the partial first and last buckets (Q4'25 ≈ 1 month, Q4'26 ≈ 2.1 months). Counts are `evidence`; labels and named campaigns are `inference` from commit subjects.

| Capability | 25Q4 | 26Q1 | 26Q2 | 26Q3 | 26Q4 | /mo (Q4'25 → Q4'26) | Label | Campaign behind the spike |
|---|---:|---:|---:|---:|---:|---|---|---|
| storage | 23 | 48 | 27 | 45 | 30 | 23 → 16 → 9 → 15 → 14 | constant, high (Dec-25 spike) | Dec-25: partition index (`f97f627f79`, #8134), metricID/dateMetricID/tagFilters cache rework, per-indexDB cache stats. Q3–Q4: request context cancellation (`caf52ac311`) |
| platform | 9 | 46 | 47 | 37 | 26 | 9 → 15 → 16 → 12 → 12 | constant | Release version bumps. Q2: GitHub Actions hardening (least privilege, persist-credentials). Q4: solaris/netbsd/windows-arm64 builds |
| foundations | 2 | 30 | 33 | 33 | 18 | 2 → 10 → 11 → 11 → 8.5 | constant | Feb-26 `go fix` modernization. Q3: httpserver auth refactor, Unix sockets, multitenancy via headers |
| alerting | 2 | 29 | 33 | 33 | 17 | 2 → 10 → 11 → 11 → 8 | constant | Q1: `/api/v1/rule` pagination. Q3–Q4: alert-state restore and Prometheus compatibility |
| query | 5 | 24 | 24 | 28 | 23 | 5 → 8 → 8 → 9 → 11 | rising (gently) | Q4: cancel the query on client disconnect (`209457447c`), panic hardening in promql |
| ingestion | 22 | 23 | 24 | 16 | 6 | 22 → 8 → 8 → 5 → 3 | fading | Dec-25: OpenTelemetry/Influx allocation-reduction campaign, Zabbix connector |
| auth-proxy | 10 | 31 | 20 | 18 | 8 | 10 → 10 → 7 → 6 → 4 | fading after a Q1 campaign | Q1: open-sourced `lib/jwt` (#10426), JWT auth and `match_claims` routing, OIDC discovery. Sep: OIDC SSO (#11122) |
| vmui | 2 | 22 | 19 | 23 | 13 | 2 → 7 → 6 → 8 → 6 | constant | Jan: anomaly UI removed. Aug: favicon customization |
| self-monitoring | 8 | 25 | 18 | 13 | 8 | 8 → 8 → 6 → 4 → 4 | fading | Dec/Q1: dashboard links and panels |
| agent | 2 | 13 | 26 | 24 | 5 | 2 → 4 → 9 → 8 → 2 | seasonal (Q2–Q3) | remotewrite hot paths and queue priority, persistent-queue durability, secret flags, MDX remote write, the data-race fix plus its revert |
| scraping | 7 | 18 | 11 | 13 | 11 | 7 → 6 → 4 → 4 → 5 | constant | discovery fixes (ec2 IPv6, vultr, marathon, docker) |
| relabel-aggr | 1 | 5 | 13 | 6 | 9 | 1 → 2 → 4 → 2 → 4 | seasonal / rising | `lib/streamaggr` `enable_windows` correctness, staleness and flush delay (Q2 and Q4) |
| migration | 1 | 6 | 14 | 6 | 3 | 1 → 2 → 5 → 2 → 1 | seasonal (Q2) | vmctl Thanos mode (#10659), Mimir object storage, `%w` error wrapping |
| backup | 0 | 8 | 12 | 4 | 5 | 0 → 3 → 4 → 1 → 2 | seasonal, low | Q2: vmrestore path-traversal guard (#1051), S3 retry, restore deadlock |
| cluster-tenancy | 0 | 3 | 3 | 4 | 4 | 0 → 1 → 1 → 1 → 2 | constant, low | — |
| *docs (prose)* | 57 | 240 | 301 | 244 | 192 | 57 → 80 → 100 → 81 → 90 | constant | changelog lockstep, vmanomaly releases |

Total commits per month runs from 94 to 168 (peak Feb-26: the `go fix` campaign, 23 commits on 2026-02-18/19). `evidence`

## Fix pressure

**Heuristic.** I used the contract's fix rule, not the brief's shorter list. A fix commit is one whose subject matches `\b(fix|bug|regression|crash|panic|race|leak|deadlock|incorrect|properly|correctly)` (case-insensitive). A revert is a subject that starts with or contains `revert`. A commit counts for every capability it touches; "cross" means it touched more than 3 capabilities.

**Adjustment, after reading every non-docs fix subject.** 58 fix-matching commits are mechanical, and I removed them for the "adj" column:

- the `go fix -<analyzer>` modernization campaign (23 commits; `\bfix` matches `go fix`)
- typo and spelling fixes
- "fix broken links"
- golangci-lint/errorlint cleanups

The rule also over-matches non-fixes, for example "properly expose metric". Treat these shares as upper bounds.

| Capability | Commits | Raw fix | Raw % | Mechanical | Adj fix | **Adj %** | Adj cross | Reverts (cross) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| relabel-aggr | 34 | 10 | 29.4 | 2 | 8 | **23.5** | 0 | 0 |
| cluster-tenancy | 14 | 4 | 28.6 | 1 | 3 | **21.4** | 2 | 0 |
| scraping | 60 | 18 | 30.0 | 6 | 12 | **20.0** | 1 | 1 (0) |
| migration | 30 | 10 | 33.3 | 4 | 6 | **20.0** | 3 | 0 |
| ingestion | 91 | 25 | 27.5 | 7 | 18 | **19.8** | 3 | 0 |
| foundations | 116 | 31 | 26.7 | 8 | 23 | **19.8** | 6 | 1 (1) |
| query | 104 | 26 | 25.0 | 8 | 18 | **17.3** | 2 | 2 (0) |
| agent | 70 | 15 | 21.4 | 5 | 10 | **14.3** | 3 | 1 (1) |
| auth-proxy | 87 | 17 | 19.5 | 5 | 12 | **13.8** | 0 | 1 (0) |
| backup | 29 | 6 | 20.7 | 2 | 4 | **13.8** | 2 | 0 |
| storage | 173 | 39 | 22.5 | 16 | 23 | **13.3** | 1 | 1 (0) |
| alerting | 114 | 26 | 22.8 | 11 | 15 | **13.2** | 1 | 1 (1) |
| vmui | 79 | 11 | 13.9 | 1 | 10 | **12.7** | 0 | 0 |
| self-monitoring | 72 | 7 | 9.7 | 2 | 5 | **6.9** | 0 | 1 (0) |
| platform | 165 | 13 | 7.9 | 3 | 10 | **6.1** | 1 | 0 |
| *docs* | 1,034 | 179 | 17.3 | 18 | 161 | 15.6 | 3 | 7 (1) |

### Findings

All findings below are `evidence` from subjects, with `inference` where marked.

- **relabel-aggr (23.5%)** is the most fix-dense code capability once mechanical fixes are removed. Its fixes are real correctness bugs in `lib/streamaggr` under `enable_windows`: false counter resets in `rate`, incorrect `increase`/`total`, non-monotonic `sum_samples_total`, stale quantiles, and the incomplete first interval. 2 more of its fix commits are spillover from `app/vmselect` XSS and tenant-regexp fixes that touched `lib/promrelabel`. `inference`: this is the clearest concentrated defect stream.
- **cluster-tenancy and migration** have small n (14 and 30). Half of their adjusted fixes are cross-cutting spillover: "fix flaky cluster tests" (#11659), the `/admin/tenants` time range, and the race-detector apptest change. Do not rank them high on this signal alone.
- **ingestion and scraping** fixes are real, mostly memory/pool reuse and discovery edge cases:
  - Firehose infinite loop on an incomplete varint (`4946a403eb`)
  - a deadlock in `writeconcurrencylimiter`
  - an OpenTelemetry metadata race
  - EC2 IPv6, Marathon stop, and Kubernetes SD metrics in discovery
- **auth-proxy** includes a security fix: `f233c9603d` "lib/jwt: fix unanchored match_claims regex allowing JWT authorization bypass" (#11500). Its other fixes are data races (SSO CSRF cookie, retries, default_url) on code that the Q1 JWT/OIDC campaign had just added. `inference`: fixes followed the new feature code.
- **storage** raw 22.5% drops to 13.3%: 16 of its fix hits were mechanical, the most of any capability. What remains:
  - a DoS via panic in `/api/v1/import/native` (`20b6215b80`)
  - an integer overflow in `lib/encoding`
  - a concurrent forced-flush fix
  - a deadlock on panic while merging
  - several flaky-test fixes
- **query** fixes are mostly panic hardening in promql (`aggr_over_time`, `sort_by_label_numeric`, negative limit), plus pool memory returns.

### Reverts

Code reverts:

| Revert commit | What it reverted | Capability it was about |
|---|---|---|
| `8e9af3911f` | `9479007c11` "vmagent/remotewrite: fix a data race when sending HTTP requests" (new `lib/httputil/transport_sync_body.go`) | agent, with alerting's shared remotewrite client |
| `fe678e6bb7` | series/count default timeout | query |
| `8d924f0631` | rollup cache for `rate` instant queries | query |
| `81a13cf925` | promscrape buffer reuse | scraping |
| `b003d6c6ae` | vmauth body-buffering flags | auth-proxy |
| `3be5ed0e32` | reset tsid once after delete | storage |
| `8e81d54851` | dashboard memory panels | self-monitoring |

The `8e9af3911f` revert's foundations hit is spillover, through `lib/httputil` (rule 12). The original commit also brushed scraping (`lib/promauth`, `lib/awsapi` test).

Docs reverts: `5983d27b00` restored the removed vmanomaly docs (23 files) and is prose only. `aa32d59cc8` is also docs. `532fcc3dfe` is not a revert: its subject only mentions a reverted commit.

## Co-change between capabilities

- **Base:** 1,458 counted commits. 4 were dropped for touching more than 8 capabilities.
- **Metrics:** support is the number of shared commits. Confidence is shared ÷ commits of the less active side. All rows: `evidence`.
- **Docs pairs (mechanical):** every `docs+X` pair, for example alerting+docs 75/0.68 and vmui+docs 60/0.77, is driven by CHANGELOG.md lockstep (rule 3: guarded by `.github/workflows/changelog-linter.yml`). They are not listed below.

Code pairs, support ≥ 8 or confidence ≥ 0.35:

| Pair | Support | Confidence | Less active side (commits) | Note |
|---|---:|---:|---|---|
| foundations + query | 26 | 0.26 | query 100 | httpserver/apptest harness and vmselect handlers |
| foundations + storage | 25 | 0.22 | foundations 112 | `go fix`/WaitGroup campaigns, `lib/fs` |
| query + storage | 25 | 0.25 | query 100 | netstorage/search API ↔ `lib/storage` (real runtime contract) |
| agent + foundations | 22 | 0.33 | agent 67 | flags, httpserver, apptest vmagent harness |
| alerting + foundations | 20 | 0.18 | foundations 112 | — |
| foundations + ingestion | 19 | 0.22 | ingestion 88 | — |
| platform + vmui | 17 | 0.22 | vmui 78 | Go-builder bumps hit `app/vmui/Dockerfile-web` (mechanical, rule 7) |
| ingestion + query | 17 | 0.19 | ingestion 88 | apptest harness (`apptest/vminsert.go`, `vmselect.go`) |
| agent + ingestion | 16 | 0.24 | agent 67 | vmagent hosts the per-protocol handlers (folder split) |
| agent + alerting | 16 | 0.24 | agent 67 | shared remote-write client and basic-auth/secret flags |
| ingestion + storage | 16 | 0.18 | ingestion 88 | metadata/prompb types ↔ storage |
| alerting + auth-proxy | 11 | 0.13 | auth-proxy 84 | — |
| backup + foundations | 11 | **0.42** | backup 26 | apptest harness and `lib/fs` |
| cluster-tenancy + foundations | 9 | **0.69** | cluster-tenancy 13 | apptest cluster harness |
| cluster-tenancy + query | 8 | **0.62** | cluster-tenancy 13 | tenant filtering in vmselect (`/admin/tenants`, label values) |
| cluster-tenancy + storage | 5 | **0.38** | cluster-tenancy 13 | — |
| cluster-tenancy + ingestion | 4 | 0.31 | cluster-tenancy 13 | — |

`inference`:

- High confidence on the cluster-tenancy pairs reflects how small cluster-tenancy is (13 commits), and that tenancy logic lives inside vmselect and vminsert rather than in its own packages.
- The strongest code-to-code contract visible in history is **query ↔ storage**.
- vmui ↔ query co-change is almost nil (1 commit). See Unknowns.

## Hub files and freshness

A hub is a file that co-changes with many distinct capabilities other than its own. Only partners seen in at least 2 commits count. All present at HEAD unless noted. `evidence`; the "Rule" column is `inference`.

| File | Own cap | Commits | Partners | What it is | Rule |
|---|---|---:|---:|---|---|
| `docs/victoriametrics/changelog/CHANGELOG.md` | docs | 679 | 16 (all) | Changelog every PR edits | 3 + 7: workflow lockstep guarded by `changelog-linter.yml` (mechanical) |
| `app/victoria-metrics/main.go` | foundations | 12 | 9 | Single-node binary wiring: registers every component | 2/4: fan-in by design (mechanical) |
| `apptest/vmagent.go`, `apptest/client.go`, `apptest/testcase.go`, `apptest/vmauth.go`, `apptest/vmsingle.go` | foundations | 7, 12, 4, 3, 10 | 9, 7, 7, 6, 6 | Integration-test harness | 4: tests touch every app they start (mechanical) |
| `apptest/vminsert.go`, `apptest/vmselect.go` | ingestion, query | 11, 9 | 7, 6 | Harness per app | same as above |
| `docs/victoriametrics/README.md`, `Cluster-VictoriaMetrics.md`, `vmagent.md` | docs | 63, 39, 45 | 8, 7, 6 | Component docs (flags lists) | prose (rule 8) |
| `Makefile` | platform | 25 | 7 | Build/release targets | 4: release tooling (mechanical) |
| `app/vmauth/main.go` | auth-proxy | 45 | 8 | vmauth entry, flags | partly cross-cutting flag/secret campaigns (`chore: unify the management of secret flags`) |
| `app/vmstorage/main.go` | storage | 30 | 8 | vmstorage entry, flags, metrics | real: storage flags and metrics exposed here |
| `app/vmagent/remotewrite/remotewrite.go` | agent | 24 | 8 | vmagent fan-out core | real: ingestion, relabel and streamaggr hooks converge here |
| `app/vmagent/main.go` | agent | 13 | 8 | vmagent entry, wires protocol handlers | 2: wiring (mostly mechanical) |
| `lib/httpserver/httpserver.go` | foundations | 15 | 7 | Shared HTTP server, auth keys, CORS | real shared runtime code. The fix `bedc690141` "fix auth check for various routes" touched it |
| `app/vmselect/netstorage/netstorage.go` | query | 14 | 7 | Cluster/storage search client | real: query ↔ storage contract |
| `lib/storage/storage_test.go` | storage | 33 | 7 | Storage tests | test hub |

**Freshness.** I checked all 136 files named in this report with `git cat-file -e HEAD:<path>`.

- 132 are present.
- 4 are missing at HEAD: `auth.yaml`, `.codex`, `cve/..foo.txt` (the unmapped strays) and `lib/osinfo/*`, which moved to `lib/appmetrics/osmetrics_*` (`0a31eacb3d`, #10776) and is folded into self-monitoring.
- A second check covered the extra paths named in the text. `lib/httputil/transport_sync_body.go` is absent at HEAD: it was added by `9479007c11` and removed by the revert `8e9af3911f`, so it is history only (rule 11). `changelog-linter.yml` and `lib/appmetrics/osmetrics_other.go` are present.

## Mechanical signals

These were demoted by `false-signals.md` and kept out of the risk ranking:

- **Rule 7 / release admin:** the platform top files are release bumps the contract did not exclude: `deployment/docker/vmanomaly/.../compose.yml` (54), `compose-vm-*.yml` (24 bumps each), `go.mod` (47, Go-builder/vendor). `app/vmui/Dockerfile-web` (16) and `package.json` (12) inflate vmui. The platform+vmui pair (17) is the same Go-builder bump.
- **Rules 5/7, `go fix` modernization (Feb 18–19, 2026):** 23 commits match the fix rule but change no behaviour. This is the biggest inflater of storage's raw fix share (16 of its 39 raw fix hits are mechanical). Together with typo, spelling, broken-link and lint commits, there are 58 mechanical fix hits.
- **Rule 3, CHANGELOG lockstep:** this makes `docs` co-change with everything. All `docs+X` pairs are excluded from the ranking.
- **Rules 2/4, wiring and harness hubs:** `app/victoria-metrics/main.go`, `app/vmagent/main.go`, `apptest/*.go`.
- **Rule 12, spillover:**
  - Revert `8e9af3911f` and its original `9479007c11` are about agent/alerting remotewrite. They spill into foundations and scraping.
  - "apptest: fix flaky cluster tests" (#11659) and the race-detector apptest commit spill into migration, cluster-tenancy, backup and storage fix counts.
- **Rule 5, platform and self-monitoring:** their low adjusted fix shares (6.1%, 6.9%) are CI/dashboard iteration, for example "fix apptest-mixed again" or a dashboard typo or legend. No capability risk.
- **Rule 6 (team size):** does not apply. 119 humans.

## Unknowns

All items are `unknown`.

- **Branch-split code.** Subjects like "apptest: sync code between branches" (`8a20ccf21d`) and "Extract vmstorage code common for single node and cluster" suggest cluster and enterprise variants are kept on other branches. Master history cannot show how often they drift or how fixes are ported.
- **Pairs that should co-change but rarely do:**
  - vmui TypeScript types/API calls ↔ vmselect HTTP API: query+vmui is 1 commit, so a hand-kept twin is possible.
  - vmalert web UI ↔ vmui: alerting+vmui is 2 commits.
  - Grafana dashboards ↔ metric names emitted by the code: self-monitoring+storage is 1 commit and self-monitoring+query is 4.
  - Docs flag pages (`*_common_flags.md`) ↔ flag definitions.
  - vminsert ↔ vmagent duplicated per-protocol handler dirs. Both map to ingestion, so co-change between them is invisible at capability level.
- **Fix heuristic.** It is subject-based. Bug-labelled upstream issues were not joined, because that is the discussion agent's source. Fixes that land without fix vocabulary are missed.
- **File-level co-change** inside a capability (for example `index_db.go` ↔ `partition.go`) was not computed.
- **Recommended tool:** a coupling tool such as code-maat would add temporal-coupling degree per file. It was not installed (read-only rule); the Python fallback above was used.

## Commands run

- `cat` of the brief, the scan contract, `capabilities.tsv`, `attribute.py`, `false-signals.md`
- `awk`/`grep` over `.work/commits.tsv` and `.work/git-log.txt`: class counts, renames, `lib/osinfo` history
- `python3 -I` with scratchpad scripts `hist.py`, `hist2.py` and `hist3.py`, importing `attribute.load_commits` and `cap_of` → `.work/hist-raw.txt` (activity, top files, trend, fix, reverts, co-change, hubs, fix subjects), `.work/hist-raw2.txt` (adjusted fix, agent share, largest commits, quarter subjects), `.work/hist-raw3.txt` (subjects for platform/vmui top files)
- `git -c core.quotepath=off cat-file -e HEAD:<path>` for each named file → `.work/hist-freshness.txt` (list in `.work/hist-named-files.txt`)
- `git -c core.quotepath=off show --stat 9479007c11` and `8e9af3911f`: revert tracing
- `ls .github/workflows | grep changelog`: lockstep guard
