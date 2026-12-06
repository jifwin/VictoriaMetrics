# Sources: code

- repo_root: /home/gpietrusza/workspace/10x-devs/module-4/VictoriaMetrics
- code_scope: . (whole repository, minus exclusions below)
- head: 5aa7c41a9 (dirty: untracked `.10x-cli.json`, `.claude/`, `CLAUDE.md` — tooling only, no product code)
- size: ~1,095 non-vendor Go files (441 of them `_test.go`), ~490 files in the web UI app (`app/vmui/`)

## Stack
- Go (single module, `go.mod`, vendored deps in `vendor/`), no ORM, no SQL database: the product implements its own on-disk storage engine.
- Web UI: TypeScript/React (Vite) under `app/vmui/packages/vmui/`.
- Configuration: command-line flags (`flag` package, `lib/flagutil`, `lib/envflag`) plus YAML config files parsed in Go.
- Many separate binaries; each `app/<binary>/main.go` is a process entry point.

## Layers
| layer | path patterns | notes |
| --- | --- | --- |
| entry points (process) | `app/*/main.go` (`package main`) | binaries: `victoria-metrics` (single-node; imports `app/vminsert`, `app/vmselect`, `app/vmstorage` as library packages — correction by code-language agent, verified `app/victoria-metrics/main.go:11-16`), `vmagent`, `vmalert`, `vmalert-tool`, `vmauth`, `vmctl`, `vmbackup`, `vmrestore` |
| entry points (HTTP/TCP handlers) | `app/*/main.go` (`requestHandler` switch on path), `app/vminsert/*/request_handler.go`, `app/vmagent/*/request_handler.go`, `app/vmselect/prometheus/`, `app/vmselect/graphite/`, `lib/ingestserver/`, `lib/httpserver/` | protocol handlers are per-protocol subdirectories |
| entry points (background jobs) | `lib/promscrape/` (scrape loops, service discovery), `app/vmalert/rule/` (rule evaluation loops), `lib/storage/` (background merges, retention), `lib/persistentqueue/`, `app/vmagent/remotewrite/` | schedules are driven by flags/config intervals, not cron files |
| application logic | `app/vminsert/common`, `app/vminsert/netstorage`, `app/vmselect/netstorage`, `app/vmselect/promql`, `app/vmagent/remotewrite`, `app/vmalert/*`, `app/vmauth/*`, `app/vmctl/*`, `lib/streamaggr`, `lib/promrelabel`, `lib/promscrape`, `lib/backup` | no separate service layer naming; logic lives in packages per capability |
| domain types | `lib/storage` (types and on-disk model), `lib/prompb`, `lib/protoparser/*` (per-protocol row types), query language types in `vendor/github.com/VictoriaMetrics/metricsql/` (the vendor's own library, vendored — may be read for query-language terms only; `lib/metricsql/` is a doc stub), `lib/promrelabel`, `lib/auth`, `lib/storage/metricsmetadata` | no dedicated "domain" package; types live next to their behaviour — a finding, not a gap |
| persistence | `lib/storage`, `lib/mergeset`, `lib/fs`, `lib/filestream`, `lib/persistentqueue`, `lib/backup`, `lib/snapshot` | custom file formats, no schema/migration files; on-disk format compatibility handled in code (`*_legacy.go`) |
| cluster RPC | `lib/vminsertapi`, `lib/vmselectapi`, `lib/handshake`, `lib/consistenthash`, `app/vmstorage/servers` | binary protocol between cluster roles |
| config parsing | `lib/promscrape/config.go`, `lib/promrelabel/config.go`, `lib/streamaggr/streamaggr.go`, `app/vmalert/config/`, `app/vmauth/auth_config.go`, `lib/flagutil` | business rules often live in config validation |
| UI | `app/vmui/packages/vmui/src/` | pages, components, client state; copy embedded in components |
| tests | `*_test.go` next to code (`*_timing_test.go` = benchmarks, `*_synctest_test.go`), integration tests in `apptest/` (`apptest/tests/*_test.go`, harness in `apptest/*.go`); vmui tests `*.test.ts(x)` | |

## Excluded
| path | reason |
| --- | --- |
| `vendor/` (except `vendor/github.com/VictoriaMetrics/metricsql/` for term lookup) | vendored third-party dependencies |
| `app/vmui/packages/vmui/node_modules/` and any build output | third-party / generated |
| `app/victoria-logs`, `app/vl*`, `app/vmgateway`, `app/vmbackupmanager`, `lib/logstorage` | stubs only (README/Makefile, no Go source in this tree) — outside code scope |
| `benchmarks/`, `deployment/`, `dashboards/`, `package/`, `codespell/`, `Makefile`, `.github/` | build, release, packaging, CI and deployment tooling, not the product |
| `docs/` | documents — read only by the docs agent |
| `context/domain/`, `context/archive/*-domain-distillation/` | earlier distillations would feed back as evidence |
| `context/map/`, `context/changes/*/research.md`, `context/changes/*/plan*.md` | earlier AI-written analyses; listed as narrative documents for the docs agent only |
| `.claude/`, `.10x-cli.json`, `CLAUDE.md` | agent tooling configuration (no product description) |
