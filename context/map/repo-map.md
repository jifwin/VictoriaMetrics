---
artifact: repo-map
generated: 2026-12-04
repo_root: . (VictoriaMetrics, branch master)
history_window: 12 months ago..HEAD @ 3018bde59 (effective 2025-12-04 .. 2026-12-04; 1,553 commits, 1,462 counted)
evidence_sources: git + gh (VictoriaMetrics/VictoriaMetrics upstream; local origin is the fork jifwin/VictoriaMetrics)
graph_coverage: "Go: go list with the project toolchain (go1.27.4, vendored, offline), package-level, high confidence; TypeScript (vmui): regex import fallback, file-level, low confidence"
evidence: context/map/evidence/
---

# Project Map — VictoriaMetrics

## TL;DR

VictoriaMetrics is a time-series database and monitoring stack. It **ingests** metrics over many push protocols (Prometheus remote write, Influx, OpenTelemetry, Graphite, DataDog …) and also **scrapes** targets it finds through 20+ service-discovery mechanisms. It **stores** them in its own TSDB, made of `lib/storage` and the `lib/mergeset` index. It **answers** MetricsQL/PromQL and Graphite queries through a Prometheus-compatible HTTP API. Around that core sit separate binaries:

- vmagent, for forwarding with a persistent queue;
- vmalert, for alerting and recording rules;
- vmauth, an auth proxy with JWT/OIDC;
- vmbackup and vmrestore;
- vmctl, for migrations;
- vmui, a React web UI.

The most activity is in **storage**: 18% of code changes, with a steady stream of indexDB rework, rising Q4 bug reports and one person carrying half the commits. **query** draws the most user-facing friction: the most issues, 29 long-open bugs and two reverts. **ingestion** combines real defect fixes in shared parsers with the widest business-level blast radius (`lib/prompb`, and protocol handlers duplicated across vmagent and vminsert). **auth-proxy** is the newest high-stakes code: a JWT/OIDC/SSO campaign, followed by a JWT authorization-bypass fix and a cluster of race fixes. Two areas narrowly miss the risk bar and are on watch: stream aggregation correctness, and the vmagent remote-write data race whose fix was reverted.

```mermaid
graph LR
  FND["foundations<br/>(lib/* utils, single-node wiring)<br/>fan-in: 12 caps, 419 pkg edges"]
  STO["storage"]
  QRY["query"]
  ING["ingestion<br/>(75 pkgs)"]
  SCR["scraping"]
  AGT["agent"]
  REL["relabel-aggr"]
  ALR["alerting"]
  AUT["auth-proxy"]
  TEN["cluster-tenancy"]
  UI["vmui"]
  BAK["backup"]
  MIG["migration"]
  MON["self-monitoring<br/>fan-in: 6 caps via lib/pushmetrics"]

  ING -- 31 --> AGT
  AGT -- 27 --> ING
  ING -- 27 --> TEN
  ING -- 21 --> REL
  ING -- 16 --> STO
  QRY -- 22 --> STO
  SCR -- "24 (lib/promutil only)" --> QRY
  SCR -- 5 --> ING
  QRY -- 5 --> ING
  ALR -- 7 --> ING
  ALR -- 7 --> QRY
  ALR -- 7 --> SCR
  ALR -- "6 (codecs)" --> STO
  AGT -- "6 (codecs)" --> STO
  MIG -- 5 --> BAK

  UI -. "HTTP /api/v1/*, /vmalert/api/v1/*" .-> QRY
  ALR -. "HTTP query API + /api/v1/write" .-> QRY
  AGT -. "remote write HTTP" .-> ING
  AUT -. "reverse proxy (any backend)" .-> QRY
  MIG -. "HTTP import/export" .-> ING
```

*Source: the structure evidence, unchanged. Solid edges are Go runtime imports (weight = package edges, ≥ 5). Dashed edges are HTTP couplings inferred from endpoint strings.*

## Terrain

How to read the buzz columns:

- Each family is rated H / M / L relative to the other capabilities: change, fix pressure, friction, attention, reach.
- Change is the share of the 2,979 code file-changes.
- Fix is the adjusted fix share, after 58 mechanical hits are removed (the `go fix` campaign, typos, lint).
- Friction combines open and long-open bugs, PRs closed unmerged, reverts and second attempts.
- Attention combines prose docs and enhancement requests.
- Reach is runtime blast radius from the Go graph.

| Capability | What it does | Crit. | Change | Fix | Friction | Attention | Reach | Trend | Where it lives |
|---|---|---|---|---|---|---|---|---|---|
| **storage** | TSDB parts, mergeset indexDB, retention, dedup, deletes; vmstorage | high (user data, core value, all paths depend on it) | **H** 17.9% | M 13.3% | **H** 67 bugs, 23 open (7 > 1 yr), Q4 bug rise, 4 follow-ups, 1 revert | L 30 docs, 47 enh. | **H** engine: 35 pkgs, 4 binaries (incl. vmagent) | constant-high | `lib/storage`, `lib/mergeset`, `app/vmstorage` |
| **query** | MetricsQL/PromQL engine, Prometheus and Graphite HTTP API; vmselect | high (core value, public API) | M 6.5% | **H** 17.3%, 2 reverts plus a cache re-enable | **H** 163 issues, 29 open bugs (11 > 1 yr), 19% closed unmerged | **H** 66 enh. (most) | M-H public API (external consumers unknown); internals imported by vmalert-tool and vmctl | gently rising | `app/vmselect/{promql,prometheus,netstorage,graphite}` |
| **ingestion** | Push protocols (remote write, Influx, OTel, Graphite, DataDog, NewRelic, CSV, native); vminsert | high (user data, many unauthenticated endpoints) | M 6.5% | **H** 19.8% (Firehose infinite loop, deadlock, OTel race) | L-M 22 bugs, 14% closed | M 78 docs | **H** `lib/prompb` 54 importers / 110 transitive / 7 caps; 16 handler packages duplicated | fading (Dec-25 campaign) | `lib/protoparser/*`, `app/vminsert`, `app/vmagent/<proto>` |
| **auth-proxy** | vmauth routing proxy with basic/bearer/JWT/OIDC/SSO auth; vmgateway | high (identity & access, public entry) | **H** 7.0% (Q1 campaign) | M 13.8% (incl. JWT bypass fix #11500) | **H** 19% closed unmerged, 1 revert, Sep fix cluster, 3 follow-ups | **H** 136 docs (most) | L in-process (Ca 0); sits in front of every backend | fading after Q1 | `app/vmauth`, `lib/jwt` |
| relabel-aggr | Relabeling, streaming aggregation | medium | L 2.8% | **H** 23.5% (highest; real streamaggr bugs) | **H** 61% bug share, 4 correctness PRs closed unmerged, bug open 1,142 d | M Q2 PR spike | M (`lib/promrelabel` reaches 7 caps; `lib/streamaggr` only vmagent and vminsert) | seasonal / rising | `lib/streamaggr`, `lib/promrelabel` |
| agent | vmagent remote-write fan-out, persistent queue, sharding | high (data in transit) | M 3.5% | M 14.3% | M-H data-race fix reverted (#11507); open PRs median 132 d; 11 open bugs | H 86 docs, 53 enh. | L in-process (Ca 1); remote-write consumers external | seasonal Q2–Q3 | `app/vmagent/remotewrite`, `lib/persistentqueue` |
| scraping | Scraping and 20+ SD mechanisms, scrape auth/TLS | high (external creds) | L 4.7% | **H** 20.0% (SD edge cases) | M 1 revert; open PRs median 130 d | M | H via `lib/promauth` (7 of 8 binaries), but SD leaves are consumers (instability 0.93) | constant | `lib/promscrape`, `lib/promauth` |
| alerting | vmalert rules, notifiers, replay; vmalert-tool | high (alert delivery) | **H** 8.7% | M 13.2% | L 0 code reverts, 2 open bugs | H 85 docs | L (Ca 1; HTTP only) | constant | `app/vmalert`, `app/vmalert-tool` |
| vmui | React UI: explorer, cardinality, top queries, alerts | medium | H 11.8% (mostly mechanical, see below) | M 12.7% | L 7% closed unmerged | M 35 enh. | L (HTTP to vmselect) | constant | `app/vmui/packages/vmui/src` |
| backup | vmbackup/vmrestore, snapshots, S3/GCS/Azure | high (recovery, creds) | L 1.8% | M 13.8% | M 62% bug share (18 of 29) | L | L (reused by vmctl's Mimir reader) | seasonal, low | `lib/backup`, `app/vmbackup`, `app/vmrestore` |
| migration | vmctl from Prometheus/Thanos/Mimir/Influx/OpenTSDB | medium | L 3.5% | M 20% (small n, spillover) | L | H 92 docs | L (leaf binary) | seasonal Q2 | `app/vmctl` |
| cluster-tenancy | Cluster RPC handshake, sharding, tenant parsing | high (tenant isolation) | L 0.8% | n/a (n = 14, spillover) | M 7 open bugs (#5789) | M 47 docs | M (`lib/auth` → 3 binaries); RPC client side is not in this repo | constant-low | `lib/handshake`, `lib/auth`, `lib/consistenthash` |
| self-monitoring | Grafana dashboards, app/OS metrics | low | M 5.4% | L 6.9% | L (revert then re-land = polish) | L | M (`lib/pushmetrics`) | fading | `dashboards/*.json`, `lib/appmetrics` |

Buckets:

- **Platform** (CI, Makefiles, Docker compose, deb/rpm, release): 10.1% of code changes, mostly release and builder bumps. It can ship broken binaries or images, so criticality is medium.
- **Foundations** (`lib/logger`, `bytesutil`, `flagutil`, `httpserver`, `fs`, `app/victoria-metrics` wiring, the apptest harness): 8.9%. Fan-in comes from 12 capabilities, and `lib/httpserver/httpserver.go` is a real shared runtime hub.
- **Docs**: 42% of all counted file-changes, all prose. 679 commits touch `CHANGELOG.md` (workflow lockstep). vmanomaly docs are the biggest prose topic (410 changes) for a product with no code here.

**Coverage.** Unmapped is 0.2% of code changes (3 deleted stray files). The catch-alls (platform + foundations) hold 19%, against a 40% threshold.

**Where folders and capabilities don't match.**

- `app/vmagent` serves two capabilities: the per-protocol handlers belong to ingestion and `remotewrite` belongs to agent. vminsert and vmagent each carry their own copy of 16 handler packages.
- `app/vminsert/relabel` belongs to relabel-aggr.
- `app/vmselect/vmui` is the committed vmui build output, not query code.
- `app/vminsert`, `app/vmselect` and `app/vmstorage` are libraries of the single-node binary here, not mains.
- Tenancy logic lives inside vmselect, vminsert and the apptest harness rather than in its own packages.
- `lib/promutil` (in query) and the codec libraries `lib/encoding`, `lib/decimal` and `lib/filestream` (in storage) behave like foundations.

## Real couplings

| Coupling | How we know | Mechanical? |
|---|---|---|
| **query → storage**: `app/vmselect/{,graphite,netstorage}` call `app/vmstorage` and `lib/storage` in-process. Hub: `app/vmselect/netstorage/netstorage.go` | runtime graph (22 edges) **and** co-change (25 commits, conf 0.25). The strongest code-to-code contract. | no |
| **ingestion → storage**: `app/vminsert/common` → `app/vmstorage`, `lib/storage`. `lib/protoparser/native/stream → lib/storage` makes vmagent link the storage engine. | runtime graph (16) and co-change (16) | no |
| **storage implements the cluster RPC server** (`vmselectapi.API`, `vminsertapi.API` in `app/vmstorage/vmstorage.go`). The clients live on the upstream `cluster` branch. | runtime graph (server side only); client side `unknown` | no |
| **`lib/prompb`**, the ingestion wire types: 54 direct importers, 7 capabilities, 110 transitive packages | runtime graph | no |
| **`lib/promauth`**, scrape and HTTP-client auth/TLS, reused by vmalert, vmauth, vmctl and backup: 7 of 8 binaries | runtime graph | no |
| **agent ↔ alerting**: shared remote-write client patterns and secret/basic-auth flags. The reverted data-race fix touched both. | co-change (16) | no |
| **vmalert-tool embeds a whole single-node** (`app/vmalert-tool/unittest → app/vmselect, vminsert, vmstorage`). `app/vmalert/config → app/vmselect/graphiteql`, `app/vmctl → app/vmselect/searchutil`. | runtime graph, cross-binary app imports | no. A vmselect, vminsert or vmstorage refactor can break vmalert-tool and vmctl builds. |
| **vmui → vmselect HTTP API** (`/api/v1/*`, `/status/*`, `/vmalert/api/v1/*`) | `inference` from endpoint strings. Co-change is only 1 commit, so it may be a hand-kept twin. | no, and unguarded |
| **vmalert → query API + `/api/v1/write`**; vmagent → any remote-write endpoint; vmauth → any backend | `inference` from endpoint strings; external consumers `unknown (external)` | no |
| **Dashboards ↔ metric names emitted by code** | co-change 1–4 commits; no tool covers it | `unknown`, likely hand-kept |
| agent ↔ ingestion loop (58 edges) | runtime graph | **mechanical**: one binary split by the inventory |
| query ↔ storage, ingestion ↔ storage back-edges via `lib/vmselectapi`, `lib/querytracer`, `lib/vminsertapi` | runtime graph | **mechanical**: contracts filed under query/ingestion |
| scraping/relabel/agent → query (`lib/promutil`); 8 capabilities → storage (codec libs) | runtime graph | **mechanical**: helper libraries attributed to a business capability |
| `docs` + every capability (`CHANGELOG.md`, 679 commits) | co-change | **mechanical**: workflow lockstep guarded by `.github/workflows/changelog-linter.yml` |
| `dashboards/vm/*.json` ↔ `dashboards/*.json` | Makefile `dashboards-sync` | **mechanical**: regeneration (excluded as noise) |

## Risk zones

### 1. storage: indexDB and the storage engine

**Why.** It is the most-changed critical code, and user bug reports rose again in Q4. One person now carries the indexDB rework after a handover. A bug here corrupts or loses user data in every binary that links `lib/storage`.

**Signals** (independent):

- **change**: 173 commits, 17.9% of code. `lib/storage/index_db.go` had 49 commits. The Dec-25 partition-index and cache rework was followed by per-day/global-index work all year (1-history, Activity and Trend).
- **friction**: 67 bug issues, 23 still open (7 over a year old, for example #4595 high CPU during merge), 15 bug issues in Q4. 4 follow-up commits ("use workingsetcache … again"), and the revert of the tsid reset (#10143) (2-discussion, Buzz table, Friction).
- **reach**: the engine proper reaches 35 packages and 4 binaries, including vmagent through `lib/protoparser/native/stream`. query and ingestion call it in-process (3-structure, Blast radius).

**Demoted.** The raw fix share of 22.5% falls to 13.3% without the `go fix` campaign. The inflated reach (10 capabilities) comes from codec libraries filed under storage.

**Files.**

- `lib/storage/index_db.go`
- `lib/storage/storage.go`
- `lib/storage/partition.go`
- `lib/mergeset/table.go`
- `app/vmstorage/main.go`
- `app/vmstorage/vmstorage.go`

### 2. query: vmselect, the MetricsQL engine and the HTTP API

**Why.** It is the main source of user-facing problems. Second attempts at correctness keep landing and being reverted, and the API is consumed by external clients that cannot be seen from here.

**Signals:**

- **friction**: 163 issues, the most of any capability. 29 of the 83 open bugs of any age are query bugs, 11 of them over a year old (the oldest is #751, 2,278 days). 19% of PRs are closed unmerged (2-discussion, Buzz table, Friction).
- **fix pressure**: 17.3% adjusted fix share, made up of promql panic hardening and memory-pool returns. 2 reverts: the series/count timeout, and the rollup cache for instant `rate`, which was later re-enabled. The densest second-attempt week was `app/vmselect`, 2026-08-18..24, ending in a revert (1-history, Fix pressure and Reverts; 2-discussion, Second attempts).

  The reverts appear in both sources and are counted once. Open bugs and closed-unmerged PRs come from users and the forge, so they are independent of commit subjects.
- **attention**: 66 enhancement requests, the most of any capability.

**Contradiction (question).** The PromQL engine itself (`app/vmselect/promql`) has only 5 upstream packages. Its blast radius is the public HTTP API, which is `unknown (external)`. vmalert-tool and vmctl import vmselect internals.

**Files.**

- `app/vmselect/main.go` (29 literal routes)
- `app/vmselect/prometheus/prometheus.go`
- `app/vmselect/promql/eval.go`
- `app/vmselect/netstorage/netstorage.go`

### 3. ingestion: shared parsers and duplicated protocol handlers

**Why.** Many public, unauthenticated parsers share a few hot utility packages. Defects there have been real (an infinite loop, a deadlock, a race). Each protocol handler exists twice, so a fix must be made in both places.

**Signals:**

- **fix pressure**: 19.8% adjusted:
  - Firehose infinite loop on an incomplete varint (`4946a403eb`, #11424)
  - deadlock in `writeconcurrencylimiter`
  - OpenTelemetry metadata race

  A DoS via panic in `/api/v1/import/native` was attributed to storage, but it is on the ingestion path (1-history, Fix pressure findings).
- **reach**: `lib/prompb` has 54 importers, 7 capabilities and 110 transitive packages. `lib/protoparser/protoparserutil` has 45 importers. 16 handler packages exist in both `app/vmagent/<proto>` and `app/vminsert/<proto>`, and neither imports the other (3-structure, Blast radius, Centres).

**Supporting signal, not counted.** 52 of 75 ingestion packages have no tests, mostly the thin duplicated handlers (3-structure, Test risks).

**Files.**

- `lib/protoparser/protoparserutil/compress_reader.go`
- `lib/protoparser/opentelemetry/stream/`
- `lib/prompb/prompb.go`
- `app/vminsert/main.go`
- `app/vminsert/common/`
- `app/vmagent/<proto>/`

### 4. auth-proxy: JWT, OIDC and SSO in vmauth

**Why.** It is the public access-control front door. New authentication code from the Q1 campaign produced an authorization bypass and a cluster of races.

**Signals:**

- **change and attention, one shared cause** (counted once, false-signal 4): the Q1 campaign open-sourced `lib/jwt` (#10426), then added JWT routing, `match_claims` and OIDC discovery; OIDC SSO followed in September (#11122). That gives 87 commits, 7.0% of code, and the most docs of any capability (136 changes) (1-history, Trend; 2-discussion, Planning attention).
- **friction and fix pressure, consequences of the new code**:
  - `f233c9603d` "lib/jwt: fix unanchored match_claims regex allowing JWT authorization bypass" (#11500);
  - the 2026-09-28..30 fix cluster: retry data race, SSO login race, misleading 401;
  - the revert of the body-buffering flags;
  - 19% of PRs closed unmerged, mostly maintainer experiments (1-history, Fix pressure; 2-discussion, Friction).

**Contradiction (question).** In-process reach is 0, because vmauth imports nobody's internals and nobody imports it. Its blast radius is everything behind it, and no tool here measures that.

**Files.**

- `app/vmauth/main.go`
- `app/vmauth/auth_config.go`
- `app/vmauth/jwt.go`
- `app/vmauth/oidc.go`
- `app/vmauth/sso.go`
- `lib/jwt/jwt.go`

### Watch

These narrowly miss the bar.

**relabel-aggr: stream aggregation correctness.** This is the clearest concentrated defect stream in the repo, but its criticality is medium.

- **Fix pressure**: the highest adjusted fix share, 23.5%, all real `enable_windows` correctness bugs: false counter resets, incorrect `increase`/`total`, stale quantiles.
- **Friction**: 61% of its issues are bugs. 4 correctness PRs from one contributor were closed unmerged. The open bug #5200 is 1,142 days old, and PR #11459 has been open for 100 days.
- **Why it misses the bar**: reach is only medium. The wide fan-in belongs to `lib/promrelabel`, while the bugs are in `lib/streamaggr`, which only vmagent and vminsert use.
- Files: `lib/streamaggr/streamaggr.go`, `lib/streamaggr/deduplicator.go`.

**agent: vmagent remote write.** The data-race fix `9479007c11` was reverted after 3 days (`8e9af3911f`, #11507: "fixes issue only partially … could add a deadlock"). Whether a complete fix has landed since is `unknown`.

- Open PRs wait a median of 132 days (for example #10227, a persistentqueue disk-space fix).
- The capability has 101 global flags.
- Files: `app/vmagent/remotewrite/remotewrite.go`, `app/vmagent/remotewrite/client.go`, `lib/persistentqueue/fastqueue.go`.

### Looks hot, is not

- **vmui's 11.8% of changes** come from two broad commits ("removed anomaly ui", 41 files; favicon, 27 files) plus Go-builder bumps to `Dockerfile-web` and `package.json`. No `src/` file has more than 6 commits (rule 7).
- **platform's top files** are release bumps: `compose-vm-*.yml` (24 bumps each), the vmanomaly compose file (54), `go.mod` (47) (rule 7).
- **storage's raw 22.5% fix share** is inflated by the Feb-26 `go fix` modernisation campaign, which accounts for 16 of its 39 raw fix hits (rules 5 and 12).
- **The reach of storage and query** is inflated by misfiled helpers: the codec libraries and `lib/promutil` (rule 2).
- **Capability cycles** (agent↔ingestion, query↔storage, foundations↔storage) are artefacts of how packages were folded into capabilities. There are 0 Go package cycles.
- **The `CHANGELOG.md` hub** and every docs+X co-change pair are workflow lockstep (rule 3).
- **cluster-tenancy and migration fix shares** come from small samples (n = 14 and 30) plus apptest spillover, such as "fix flaky cluster tests" (rule 12).
- **The self-monitoring dashboard revert and re-land**, and the platform "fix apptest-mixed again" commits, are trial and error (rule 5).
- **cubic-dev-ai's 1,783 PR reviews** are an automated reviewer, not review (rule 7).
- **Two huge closed PRs** (#11117, #10722) are large only because of accidental vendor or build output.
- **Aliaksandr Valialkin's raw counts** include 28 mechanical sweep commits.

## Whom to ask

The baseline is 119 humans. The top 5 maintainers author 63% of commits. Max Kotliar (22% of commits) and Nikolay are the dominant reviewers and mergers in every capability.

| Zone | Ask first | Then |
|---|---|---|
| storage / indexDB | **Artem Fetishev**: 52% of storage commits against a 10% team share, so this is concentrated (per-day vs global index, #11196). | **Nikolay**: reviewed 71 of 91 storage PRs. Aliaksandr Valialkin for mergeset and dedup internals from before the window, though his current activity is unknown. |
| query / vmselect | **Nikolay**: cancellation, connection reuse, memory pools. | **Hui Wang**: MetricsQL functions and the rollup cache. Artem Fetishev: the vmselect RPC refactor. |
| ingestion | **Nikolay**: limits, metadata. **Max Kotliar**: #11424, remote-write conversions. | The Dec-25 parser work is Aliaksandr Valialkin's (25% of ingestion), and he has made no commits since 2026-07. |
| auth-proxy (JWT/OIDC/SSO) | **Max Kotliar**: 36% of commits (#10435, #11122, #11500). | **Nikolay**: reviewed 27 of 32 auth-proxy PRs. |
| watch: stream aggregation | **Hui Wang**: 43% (8× their team share) on a small sample; Q4 work on windows and flush delay. | **Roman Khavronenko**: reviews and merges it. |
| watch: vmagent remote write | **Nikolay**, **JAYICE**: per-URL queues, MDX. | **Max Kotliar**: shutdown and sharding correctness. |
| other concentration | vmui: **Yury Moladau**, 44% (18×) and the long-term lead. alerting: **Hui Wang**, 29%. | backup and vmctl have no current carrier: 28–29 commits across 13–16 authors. Ask Max Kotliar, who reviews and merges them. |

## First day

1. `app/victoria-metrics/main.go` is the single-node binary. It is thin: it only wires `app/vminsert`, `app/vmselect`, `app/vmstorage`, relabeling and `lib/promscrape`. Read it to see the shape.
2. For storage, read `lib/storage/storage.go` and then `lib/storage/index_db.go`. These are the engine and the hottest file. Then read `app/vmstorage/main.go` for the flags and metrics, and to see where the cluster RPC server is implemented (`app/vmstorage/vmstorage.go`).
3. For query, read `app/vmselect/main.go` for the route table, then `app/vmselect/prometheus/prometheus.go` for the HTTP handlers, `app/vmselect/promql/eval.go` for the engine, and `app/vmselect/netstorage/netstorage.go` for the contract with storage.
4. For ingestion, read `app/vminsert/main.go` for the protocol routes, then `lib/protoparser/protoparserutil/compress_reader.go` and `lib/prompb/prompb.go`. These are the shared hot paths. After that, compare one protocol in `app/vmagent/<proto>` and `app/vminsert/<proto>`.
5. For auth-proxy, read `app/vmauth/main.go` and `app/vmauth/auth_config.go` for routing, then `lib/jwt/jwt.go` and `app/vmauth/oidc.go` for the new auth code.
6. For agent, read `app/vmagent/remotewrite/remotewrite.go`. It is the fan-out core where ingestion, relabeling and streamaggr hooks converge.
7. For relabel-aggr, read `lib/streamaggr/streamaggr.go`, the watch zone.
8. For tests, read `apptest/app.go`. The integration tests drive prebuilt binaries over HTTP. Cluster tests are skipped in this repo (`Makefile`: `-skip="^Test(Cluster|Mixed|Legacy).*"`).

## Limitations

**Window and sources.**

- The window is 12 months (2025-12-04..2026-12-04) on a full clone of 13,231 commits.
- 1,462 commits were counted. Excluded: 78 bot or release-admin commits and 13 mass vendor updates.
- Forge data comes from the upstream repo (`gh -R VictoriaMetrics/VictoriaMetrics`): all 1,301 PRs and 652 issues in the window, and all 83 open bugs of any age.
- Correction to the scan contract: AI co-author trailers appear on 43 human commits, 39 of them from cubic-dev-ai. The contract named only Claude and Copilot, and no counts change.

**Graph coverage.**

- Go uses `go list` (project toolchain), with high confidence but at package level. 46 files in 20 packages are not in the graph because of build tags (cgo zstd, OS-specific, synctest).
- vmui (TypeScript) uses the regex fallback, with low confidence. Type-only edges cannot be separated (there are no `import type` statements), so its cycle and fan-in counts are upper bounds.
- HTTP, RPC and flag-driven wiring is invisible to imports. The dashed edges in the diagram are `inference`.

**Capability coverage.** Unmapped is 0.2%, and the catch-alls hold 19% of code. Docs are 42% of file-changes and are treated only as attention.

**Agents.** All four ran in full; none failed.

**What this map does not say.**

- It says nothing about runtime performance, production incidents or error rates. No error tracker is wired in, and user problems arrive as GitHub issues.
- It does not cover enterprise code (`app/vmgateway` and `app/vmbackupmanager` are README-only here), cluster RPC clients or the cluster integration tests. These live on other upstream branches.
- It does not check line-level ownership (no `git blame`), CODEOWNERS or current team membership.

**Unknowns worth a focused investigation.**

1. **Cluster branch drift.** The RPC client side, the "sync code between branches" commits, and how fixes are ported between master and cluster.
2. **Review of 48% of commits.** 703 counted commits link to no PR. These may be direct pushes, retitled PRs or cherry-picks.
3. **Whether the vmagent remote-write data race (#11507) is now fully fixed.**
4. **Hand-kept twins with almost no co-change.** vmui types ↔ vmselect HTTP API (1 commit); dashboards ↔ metric names (1–4); `*_common_flags.md` ↔ flag definitions; the 16 duplicated vmagent and vminsert handlers.
5. **Knowledge continuity.** Aliaksandr Valialkin led 9 capabilities before the window and has made no commits since 2026-07-15. cluster-tenancy core paths had 3 commits in 3 years, so whoever knows them predates that history.
6. **External consumers** of the Prometheus-compatible API, remote write and the Graphite, Influx and OTel endpoints are `unknown (external)`.
7. **Fix shares are heuristic.** They are based on subjects only and are upper bounds. Bug-labelled issues were joined only on the discussion side.
8. **Dead code.** `lib/certwatcher` has no in-repo importer; it may be dead or enterprise-only.

**Tools that would sharpen this map** (not installed, per the read-only rule):

- goda, for Go package and file clusters;
- dependency-cruiser or madge, for vmui after `npm ci`;
- code-maat, for file-level temporal coupling;
- ripgrep.
