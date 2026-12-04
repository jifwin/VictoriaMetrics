# Evidence: structure

Scope: tracked Go packages under `app/`, `lib/`, `apptest/` (225 runtime nodes, 1,226 runtime package edges; vendor and external modules removed) and the vmui TypeScript sources (`app/vmui/packages/vmui/src`, 318 nodes, 1,322 edges). Attribution through `context/map/.work/capabilities.tsv` via `attribute.py` (`cap_of`); graph-metrics `--modules` reported **0 unmapped** nodes for Go. `platform` and `docs` own no Go/TS code and do not appear in the graph.

## Graph sources

| Language | Source | Level | Confidence | Node granularity | Blind spots |
|---|---|---|---|---|---|
| Go (`go.mod`, one module) | `go list -e -json ./app/... ./lib/... ./apptest/...` with project toolchain go1.27.4, `-mod=vendor`, offline | 2 (project toolchain) | high for import edges | **package** (directory), not file — Go imports are package-level; within-package edges do not exist | Build tags: default GOOS=linux, no cgo/synctest tags → 46 files in 20 packages ignored (e.g. `lib/encoding/zstd/zstd_cgo.go`, `lib/fs/*_windows.go`, `lib/filestream/*_darwin.go`, `*_synctest_test.go`). Enterprise code is not in this repo (`app/vmgateway`, `app/vmbackupmanager` are README-only). Cluster binaries (vminsert/vmselect/vmstorage RPC clients) live in the upstream `cluster` branch, not here. Interfaces wired at runtime, flags, HTTP. |
| Go tests | same run: `TestImports`/`XTestImports` + `apptest/**` | 2 | high | package | apptest drives **prebuilt binaries** via `exec.Command` (`apptest/app.go:63`, `../../bin/<app>-race` or `VM*_PATH` env); couples over HTTP, not imports. Cluster apptests are skipped in OSS (`Makefile:515 -skip="^Test(Cluster|Mixed|Legacy).*"`). |
| TypeScript (vmui) | regex import extraction (`import … from`, `export … from`, `import()`/`require`) with relative paths resolved against `git ls-files`; vite alias `src → src` handled (0 uses) | 4 (universal fallback; no node_modules, no ast-grep) | **low** | file | No `import type` in the codebase (0 hits) → type-only edges cannot be separated from runtime ones; re-exports via `index.ts` followed only one hop; 3 dynamic imports (2 in tests, 1 `web-vitals`); 1 unresolved (`favicon.svg?raw`); 122 scss/asset imports dropped; 28 test-file imports dropped. |

Raw files: `.work/struct-golist.json`, `.work/edges-go.csv` (runtime), `.work/struct-edges-go-test.csv` (test), `.work/edges-ts.csv`, `.work/struct-go-capmetrics.md`, `.work/struct-go-pkgmetrics.md`, `.work/struct-go-capedges.tsv` (weighted cap→cap with sample edges), `.work/struct-go-contracts.txt`, `.work/struct-go-reach.txt`, `.work/struct-go-tests.txt`, `.work/struct-go-flags.txt`, `.work/struct-ts-layermetrics.md`, `.work/struct-ts-filemetrics.md`, `.work/struct-go-cap.mmd` (unfiltered tool Mermaid).

## Capability graph

Ca/Ce = number of **distinct capabilities** depending on / depended upon (graph-metrics, runtime Go edges). "W in/out" = package-level cross-capability edges (weight), from `struct-go-capedges.tsv`. Reach = Go packages outside the capability that transitively import it, and the binaries (main packages) affected (`struct-go-reach.txt`). `evidence`.

| Capability | Go pkgs | Ca | Ce | Instability | W in | W out (of which → foundations) | Transitive reach (pkgs / binaries of 8) |
|---|--:|--:|--:|--:|--:|--:|---|
| foundations | 33 | 12 | 6 | 0.33 | 419 | 21 (0) | 176 / 8 |
| storage | 15 | 10 | 4 | 0.29 | 68 | 69 (61) | 153 / 8 — **inflated**, see note |
| query | 12 | 8 | 7 | 0.47 | 42 | 82 (50) | 79 / 5 |
| ingestion | 75 | 8 | 7 | 0.47 | 59 | 203 (103) | 57 / 5 |
| scraping | 27 | 8 | 7 | 0.47 | 18 | 92 (56) | 38 / 7 |
| relabel-aggr | 3 | 7 | 5 | 0.42 | 30 | 39 (16) | 48 / 5 |
| self-monitoring | 2 | 6 | 1 | 0.14 | 11 | 9 (9) | 87 / 8 |
| cluster-tenancy | 4 | 4 | 2 | 0.33 | 33 | 4 (3) | 47 / 3 |
| backup | 14 | 2 | 4 | 0.67 | 7 | 32 (27) | 38 / 6 |
| vmui (Go side: `lib/htmlcomponents`) | 1 | 2 | 0 | 0 | 2 | 0 | 51 / 5 |
| agent | 5 | 1 | 8 | 0.89 | 31 | 72 (27) | 36 / 3 |
| alerting | 16 | 1 | 7 | 0.88 | 1 | 72 (42) | 2 / 3 |
| migration | 16 | 0 | 8 | 1.00 | 0 | 24 (8) | 0 / 1 (vmctl) |
| auth-proxy | 2 | 0 | 3 | 1.00 | 0 | 19 (17) | 0 / 1 (vmauth) |

Notes (`evidence` from `struct-go-contracts.txt` / `struct-go-reach.txt`):
- **storage Ca/reach is inflated by codec libs attributed to it**: `lib/encoding`, `lib/encoding/zstd`, `lib/decimal`, `lib/filestream`, `lib/bloomfilter` are imported by 8 other capabilities; `lib/bytesutil → lib/filestream` alone drags `filestream` into every binary (vmauth path: `app/vmauth → lib/bytesutil → lib/filestream`). The **storage engine proper** (`lib/storage*`, `lib/mergeset`, `app/vmstorage`) has 35 upstream packages and reaches 4 binaries: victoria-metrics, vmctl, vmalert-tool and **vmagent** (path `app/vmagent → app/vmagent/native → lib/protoparser/native/stream → lib/storage`).
- **query Ca is inflated by `lib/promutil`** (label/time helpers, Ca 32 packages, 76 upstream) imported by scraping (24 edges), agent, alerting, ingestion, relabel-aggr. The query engine proper (`app/vmselect/promql`) has 5 upstream packages, reaching only victoria-metrics and vmalert-tool.
- Most-shared single packages (package Ca): `lib/logger` 106, `lib/bytesutil` 64, `lib/prompb` 54 (110 transitive, 5 binaries), `lib/protoparser/protoparserutil` 45, `lib/flagutil` 39, `lib/fasttime` 35, `lib/promauth` 34 (63 transitive, 7 binaries), `lib/promutil` 32.

Mermaid (business capabilities + foundations; solid = runtime Go import edges with weight ≥ 5 package edges, label = weight; dashed = runtime coupling over HTTP/RPC that the import graph cannot see — `inference` from endpoint strings, see Unknowns; edges into foundations collapsed into the node label; edges < 5 listed in `struct-go-capedges.tsv`):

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

## Blast radius per capability

High-criticality capabilities only. `evidence` unless marked.

| Capability | Incoming (who depends on it, runtime) | Outgoing | Contracts others import from it |
|---|---|---|---|
| storage | query (22 edges: `app/vmselect{,/graphite,/netstorage} → app/vmstorage, lib/storage`), ingestion (16: `app/vminsert/common → app/vmstorage, lib/storage`), foundations (`app/victoria-metrics` wiring), migration (`app/vmctl → lib/storage`), alerting (`vmalert-tool/unittest → app/vmstorage`); codec libs → agent, scraping, relabel-aggr, cluster-tenancy | foundations 61, query 3 (`lib/querytracer`, `lib/vmselectapi`), ingestion 3 (`lib/vminsertapi`, `lib/prompb`), backup 2 (`lib/backup/backupnames`, `lib/snapshot/snapshotutil`) | `app/vmstorage` (Ca 6), `lib/storage` (Ca 16; MetricName/Search types), `lib/storage/metricsmetadata`, codecs `lib/encoding`/`lib/decimal` (109 upstream pkgs together). `app/vmstorage` implements `vmselectapi.API` and `vminsertapi.API` (`app/vmstorage/vmstorage.go:79`) — the cluster RPC server side. |
| query | alerting (`vmalert-tool/unittest → app/vmselect, /promql, /prometheus`; `app/vmalert/config → app/vmselect/graphiteql`), foundations (`app/victoria-metrics`), migration (`app/vmctl → app/vmselect/searchutil`), storage (`lib/querytracer`, `lib/vmselectapi`), `lib/promutil` ← 5 caps | foundations 50, storage 22, ingestion 5 (`lib/prompb`, `lib/protoparser/graphite`, `lib/ingestserver`), cluster-tenancy 2 (`lib/auth`, `lib/handshake`), alerting 1 (`lib/vmalertproxy`) | `lib/promutil` (shared utility, not query logic), `lib/querytracer`, `lib/vmselectapi`; public HTTP API to vmui/vmalert/Grafana/external clients — `unknown (external)` |
| ingestion | agent 27 (vmagent main wires 16 handler pkgs), alerting 7, foundations 7, query 5, scraping 5, relabel-aggr 3, storage 3, migration 2 | foundations 103, agent 31 (handlers → `app/vmagent/remotewrite`, `common`), cluster-tenancy 27 (`lib/auth`, `lib/tenantmetrics` from every vmagent handler), relabel-aggr 21, storage 16 | `lib/prompb` (Ca 54, 7 caps, 110 transitive pkgs), `lib/protoparser/protoparserutil` (45), `lib/protoparser/prometheus`, `lib/prommetadata`, `lib/vminsertapi`. **16 parallel handler packages** exist in both `app/vmagent/<proto>` and `app/vminsert/<proto>` (common, csvimport, datadog*, graphite, influx, native, newrelic, opentelemetry, opentsdb*, prometheusimport, promremotewrite, vmimport, zabbixconnector); neither imports the other → a parser change in `lib/protoparser/*` reaches both, a handler change must be made twice (`inference`). |
| scraping | alerting 7 (`lib/promauth`; `vmalert/notifier → lib/promscrape/discovery/{consul,dns}`), agent 3, migration 3, backup 1 (`lib/snapshot → lib/promauth`), auth-proxy 1 (`app/vmauth → lib/promauth`), query/ingestion/foundations (`lib/promscrape` in single-node) | foundations 56, query 24 (`lib/promutil`), ingestion 5, storage 4 | `lib/promauth` (HTTP client auth/TLS; 34 pkgs, 63 transitive, 7 of 8 binaries) — the widest-reaching non-foundation contract; `lib/promscrape` itself is Ce 55 / instability 0.93 (a leaf-consumer hub). |
| agent | ingestion only (31, handler → remotewrite; same binary) | ingestion 27, foundations 27, storage 6 (codecs, `lib/bloomfilter`), cluster-tenancy 3 (`lib/auth`, `lib/consistenthash`), scraping 3, relabel-aggr 3 (`lib/promrelabel`, `lib/streamaggr`), self-monitoring 2 | `app/vmagent/remotewrite` (Ca 16, Ce 30), `lib/persistentqueue`, `lib/ratelimiter`. Remote-write wire format consumed by vminsert/other TSDBs over HTTP — `unknown (external)`. |
| relabel-aggr | ingestion 21, agent 3, alerting 2, migration 1, query 1, scraping 1, foundations 1 | foundations 16, ingestion 3 (`lib/prompb`), query 2 (`lib/promutil`), storage 2, vmui 1 | `lib/promrelabel` (6 caps, 50 transitive, 5 binaries), `app/vminsert/relabel` (Ca 19), `lib/streamaggr` |
| alerting | query only (`app/vmselect → lib/vmalertproxy`, 1 edge) | foundations 42, ingestion 7, query 7, scraping 7, storage 6 | almost none in-process; Ca 1. Real consumers are HTTP (vmui alerts explorer `/vmalert/api/v1/*`, vmselect proxy) |
| auth-proxy | none (Ca 0, entry point) | foundations 17, scraping 1 (`lib/promauth`), self-monitoring 1 | none in-process; routes HTTP to any backend — `unknown` |
| cluster-tenancy | ingestion 27, agent 3, query 2, scraping 1 | foundations 3, storage 1 (`lib/handshake → lib/encoding/zstd`) | `lib/auth` (Ca 20, leaf, 26 transitive, 3 binaries — tenant token parsing), `lib/handshake` (only via `lib/vmselectapi`), `lib/consistenthash` (only `app/vmagent/remotewrite`), `lib/tenantmetrics`. In this repo the RPC **client** side is absent (cluster branch) → in-repo graph understates this capability. |
| backup | migration 5 (`app/vmctl/mimir → lib/backup/{azremote,gcsremote,s3remote,fsremote,common}`), storage 2 | foundations 27, self-monitoring 3, storage 1, scraping 1 | `lib/backup/common` + remote-FS drivers reused by vmctl's Mimir reader |

## Cycles

- **Package level: 0 cycles** (`evidence`; graph-metrics on 225 nodes; Go compiler forbids import cycles).
- **Capability level**: graph-metrics reports one 11-node SCC; it decomposes into 2-cycles created by folding, not real loops (`evidence` for edges, `inference` for the reading):

| Loop | Forward edges | Back edges | Reading |
|---|---|---|---|
| agent ↔ ingestion | `app/vmagent → app/vmagent/<16 protos>` (27) | `app/vmagent/<proto> → app/vmagent/{remotewrite,common}`, `lib/ratelimiter` (31) | inventory splits one binary's folder in two; mechanical |
| query ↔ storage | `app/vmselect/* → app/vmstorage, lib/storage` (22) | `app/vmstorage → lib/vmselectapi, lib/querytracer`; `lib/storage → lib/querytracer` (3) | contracts (`lib/vmselectapi`, `lib/querytracer`) attributed to query; real direction query → storage |
| ingestion ↔ storage | `app/vminsert/common → app/vmstorage, lib/storage` (16) | `app/vmstorage → lib/vminsertapi`; `lib/storage → lib/prompb` (3) | same pattern: storage serves the insert API contract |
| foundations ↔ storage | `lib/bytesutil, lib/chunkedbuffer → lib/filestream` (+ `app/victoria-metrics` wiring) (7) | 61 | `lib/filestream` behaves as a foundation lib |
| foundations ↔ self-monitoring | `lib/httpserver → lib/appmetrics` | 9 | httpserver exposes `/metrics` |
| query ↔ alerting | `app/vmselect → lib/vmalertproxy` (1) | `vmalert-tool/unittest → app/vmselect*`, `app/vmalert/config → app/vmselect/graphiteql` (7) | plus an HTTP loop invisible here: vmalert queries vmselect; vmselect proxies `/vmalert/*` |
| scraping ↔ query, relabel-aggr ↔ query, ingestion ↔ query | `→ lib/promutil` | `lib/promutil → lib/prompb, lib/protoparser/prometheus`; `app/vmselect → lib/promscrape` | `lib/promutil` misplaced in query; mechanical |

- **vmui (TS, file level, `confidence: low`)**: 11 file cycles (graph-metrics). Smallest real runtime loops (confirmed by reading the import lines): `state/customPanel/reducer.ts → pages/CustomPanel/DisplayTypeSwitch.tsx` (value `displayTypeTabs`) `→ state/customPanel/CustomPanelStateContext.tsx → reducer.ts` (3 files, state ↔ page); `router/index.ts → pages/CardinalityPanel/helpers.ts` (function `getCardinalityTenantPeriod`) `→ router/index.ts` (2 files); `state/query/reducer.ts ↔ components/QueryHistory/utils.ts` (back edge imports only the type `QueryHistoryType` → type-inflated, effectively 1-way). The rest are intra-component parent/child loops (Legend, Tabs, Header, GlobalSettings, QueryAnalyzer, TopQueries).

## Broken boundaries

Intended layering (`inference` from layout and edge directions): `lib/*` utilities → codec/storage libs → feature libs (`lib/protoparser`, `lib/promrelabel`, `lib/streamaggr`, `lib/promscrape`) → component packages (`app/vminsert`, `app/vmselect`, `app/vmstorage`, `app/vmagent/*`) → binaries (`app/victoria-metrics`, `app/vmagent`, `app/vmalert`, …).

Held (`evidence`): **no `lib/*` package imports any `app/*` package** (0 edges).

Against it (`evidence` edges, `inference` judgement):
1. **Cross-binary app imports** (component internals reused by other binaries): `app/vmalert-tool/unittest → app/vminsert, app/vminsert/promremotewrite, app/vmselect, app/vmselect/promql, app/vmselect/prometheus, app/vmstorage, app/victoria-metrics/test` (embeds a whole single-node in the rules unit-test tool); `app/vmalert/config → app/vmselect/graphiteql`; `app/vmctl → app/vmselect/searchutil`. A refactor of vmselect/vminsert/vmstorage internals can break vmalert-tool and vmctl builds.
2. **Foundation → capability**: `lib/bytesutil → lib/filestream`, `lib/chunkedbuffer → lib/filestream` (storage-attributed), `lib/httpserver → lib/appmetrics` (self-monitoring). Likely attribution rather than design (these libs are foundation-grade).
3. **Feature libs → UI helper**: `lib/promscrape → lib/htmlcomponents`, `lib/promrelabel → lib/htmlcomponents` (server-rendered debug pages inside data-path libs).
4. **Ingestion wire format → storage engine**: `lib/protoparser/native/stream → lib/storage` makes vmagent link the storage engine package.
5. **Query contract → ingestion**: `lib/vmselectapi → lib/ingestserver`; storage → `lib/prompb`.
6. **Alerting → scraping internals**: `app/vmalert/notifier → lib/promscrape/discovery/{consul,dns}` (reuses SD for notifier discovery).
7. **vmui (TS)** upward edges (lower layer → higher; layers types/constants → utils/api → state/contexts/hooks → components → pages → layouts/router/App): hooks → components 7, components → pages 4, state → components 3, state → pages 1, utils → state 1, contexts → components 2, types → api 1. Edges into `router/index.ts` (components 4, pages 4, state 1) are to a route-path table → config-as-code (Mechanical).

## Test risks

`evidence` counts from `struct-go-tests.txt` (unit test files / packages with tests, apptest files attributed by `attribute.py`) and `struct-go-flags.txt` (package-level `flag.*`/`flagutil.New*` globals in non-test code, 539 total).

| Capability | Go files / test files | Pkgs with tests | apptest files | Global flags | Isolation difficulty (`inference`) |
|---|---|---|---|---|---|
| alerting | 54 / 31 | 9 of 16 | 0 | 134 (most) | high — heavy global flag state; vmalert-tool unit tests boot in-process vmselect/vminsert/vmstorage (integration, not isolation); no apptest coverage |
| agent | 12 / 11 | 2 of 5 | 2 | 101 | high — remotewrite has Ce 30, persistent queue on disk, global flags per remote URL |
| ingestion | 95 / 43 | 23 of 75 | 4 | 56 | medium — 52 of 75 packages have no tests (mostly thin per-protocol handlers, duplicated vmagent/vminsert); parsers testable in isolation |
| query | 63 / 34 | 9 of 13 | 8 | 49 | medium-high — `app/vmselect/*` reaches into `app/vmstorage` directly (in-process storage needed); covered by apptests |
| storage | 71 / 75 | 14 of 15 | 8 | 44 | low-medium — best unit-test density; filesystem-bound; synctest files excluded under default tags |
| scraping | 100 / 74 | 26 of 27 | 0 | 31 | medium — SD packages need cloud/k8s API mocks; no apptest |
| backup | 21 / 8 | 7 of 14 | 2 | 39 | high — S3/GCS/Azure remotes need emulators; mostly e2e via apptest |
| cluster-tenancy | 5 / 6 | 4 of 4 | 5 | 0 | cluster apptests skipped in OSS (`Makefile:515`) → integration only with binaries from another branch |
| auth-proxy | 16 / 12 | 2 of 2 | 1 | 29 | medium — HTTP proxy; testable with httptest |
| migration | 38 / 13 | 10 of 16 | 5 | 0 (urfave/cli) | medium — e2e against real sources |
| vmui (TS) | 340 src files; 28 test-file imports | — | 0 | — | Hubs: `types/index.ts` Ca 100, `components/Main/Icons` 84, `hooks/useDeviceDetect` 61, `state/common/StateContext` 40, `state/time/TimeStateContext` 33 — components bound to global React contexts → need provider wrappers; no e2e in repo (`unknown`). |

## Centres and thin entry points

- **Load-bearing contracts** (high Ca, low instability, `evidence`): `lib/logger` (106 / 0.03), `lib/bytesutil` (64 / 0.06), `lib/prompb` (54 / 0.04), `lib/protoparser/protoparserutil` (45 / 0.20), `lib/flagutil` (39 / 0.05), `lib/promauth` (34 / 0.13), `lib/promutil` (32 / 0.14), `lib/auth` (20 / 0 — leaf). Business-level centres: **`lib/prompb`** (ingestion's wire types, 7 caps) and **`lib/promauth`** (7 of 8 binaries).
- **Hubs that are consumers, not cores**: `lib/promscrape` (Ca 4, Ce 55, 0.93), `app/vmagent/remotewrite` (16 / 30), `lib/storage` (16 / 28, 0.64), `app/vminsert/common` (18 / 17).
- **Entry candidates (graph-metrics)**: `app/vmagent` (Ce 36), `app/vmctl` (25), `app/victoria-metrics` (24), `app/vmalert` (18), `app/vmauth` (18), `app/vmbackup` (13), `app/vmrestore` (10), `app/vmalert-tool` (2), plus `lib/certwatcher` (Ce 2, **no importer in app/ or lib/** — dead or enterprise-only, `unknown`).
- **Thin entry points** (`inference`): `app/victoria-metrics` only wires `app/vminsert`, `app/vmselect`, `app/vmstorage`, `app/vminsert/relabel`, `lib/promscrape` — the core is in those packages, not in the main package. `app/vminsert`, `app/vmselect`, `app/vmstorage` are **not** main packages in this repo (Ca 2/2/6); they are libraries of the single-node binary. `app/vmalert-tool` (Ce 2) delegates to `unittest`.
- vmui: entry `src/index.tsx → App.tsx → router/layouts/pages`; `pages/CustomPanel/index.tsx` Ce 21 is the heaviest page.

## Mechanical signals

- **Attribution-made coupling** (rule 2 / folding): `lib/promutil` in query causes 24 scraping→query + 11 other edges; codec libs in storage cause ~30 edges from 8 capabilities and storage's "reaches all 8 binaries"; `lib/filestream` in storage creates the foundations↔storage loop; agent↔ingestion loop (58 edges) is one binary split by the inventory.
- **Config-as-code fan-in**: vmui `router/index.ts` (route path table) imported by components/pages/state (9 upward edges); `types/index.ts` Ca 100 is a type barrel (probably type-only, but not distinguishable — no `import type`); `components/Main/Icons/index.tsx` Ca 84 is an icon registry.
- **Type-only edges**: Go has none separable at package level; TS cannot be separated (0 `import type`), so TS cycle/fan-in counts are upper bounds.
- **Build edges**: none in the graph — `app/vmselect/vmui/**` (committed vmui bundle) is noise and has no Go importers; `app/vmselect/vmui.go` embeds it but attributes to package `app/vmselect` (query) at package granularity.
- **Test-only edges**: 212 test-import edges, 38 not also runtime, 28 of those cross capabilities (largest: foundations(apptest)→ingestion 5, ingestion→foundations 3). apptest harness imports only `lib/prompb`, `lib/prommetadata`, `lib/protoparser/opentelemetry/pb`, `lib/fs`, `lib/httputil`, `lib/decimal` (10 edges) — it is a black-box process/HTTP harness.

## Unknowns

- **Cluster RPC boundary** (vminsert/vmselect ↔ vmstorage via `lib/handshake`, `lib/vmselectapi`, `lib/vminsertapi`): only the **server side** is in this repo (`app/vmstorage` implements both APIs); RPC clients are in the upstream `cluster` branch → `unknown`, not "no dependency". Cluster apptests are skipped here.
- **HTTP-level contracts** (`inference` from string literals, not imports): vmui → vmselect (`/api/v1/query`, `query_range`, `labels`, `export`, `status/tsdb`, `status/top_queries`, `status/active_queries`, `status/metric_names_stats`, `/vmalert/api/v1/{rules,group,notifiers}`); vmalert → datasource (`/api/v1/query`, `query_range`, `/render`, `/api/v1/write`, and VictoriaLogs `/select/logsql/stats_query*`); vmagent → any remote-write endpoint; vmauth → any backend; vmctl → VM native import/export. External consumers of the Prometheus-compatible API, remote write and Graphite/Influx/OTel endpoints (Grafana, Prometheus, collectors) — `unknown (external)`.
- **Runtime wiring invisible to imports**: ~539 package-level flags select behaviour at startup; HTTP route tables (`app/vmselect/main.go` has 29 literal `case "/…"` routes); `lib/vmalertproxy` forwards to vmalert by URL.
- **Build tags**: cgo zstd (`lib/encoding/zstd/zstd_cgo.go`), OS-specific fs/memory/filestream files, `synctest` test files (46 files) not in the graph; enterprise build (`app/vmgateway`, `vmbackupmanager`, enterprise flags) not in repo.
- `lib/certwatcher` has no in-repo importer — dead code or used by enterprise/other repos (`unknown`).
- **vmui graph is level 4** (regex): re-exports, type-only imports and dynamic imports approximated. Worth installing (not installed): **dependency-cruiser** or **madge** (with `npm ci` in `app/vmui/packages/vmui`) for vmui; **goda** for Go (package/file cluster views). `ast-grep` is not installed (`/usr/bin/sg` is shadow-utils).
- Tiny Go module `app/vmui/packages/vmui/web/go.mod` (dev server shim) was not graphed.

## Commands run

- `GOTOOLCHAIN=local GOFLAGS=-mod=vendor GOPROXY=off GOCACHE=<scratch> /home/gpietrusza/sdk/go1.27.4/bin/go list -e -json ./app/... ./lib/... ./apptest/...` → `struct-golist.json`
- `python3 -I goedges.py` (Imports → `edges-go.csv`; TestImports/XTestImports/apptest → `struct-edges-go-test.csv`)
- `node graph-metrics.mjs edges-go.csv --modules capabilities.tsv --kind runtime` (capability), same without `--modules` (package), `--emit mermaid`; same for `struct-edges-go-test.csv`
- `python3 -I fold.py` (cap_of folding, weights); reverse-reachability and shortest-path scripts (`struct-go-reach.txt`); contracts grouping (`struct-go-contracts.txt`)
- regex import extraction for vmui (`tsedges.py` → `edges-ts.csv`); `node graph-metrics.mjs edges-ts.csv --kind runtime [--collapse-depth 6]`
- `rg` for flags per capability, `import type`, endpoint literals, apptest binary resolution, certwatcher usage; `head`/`grep` on 4 vmui files and `router/index.ts` to confirm cycle edges
