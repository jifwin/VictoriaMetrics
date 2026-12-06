# Sources: documents

- documents: 0 requirements (no PRD / spec / vision file; `context/foundation/` holds only a README stub), ~175 product docs (`docs/**/*.md`, user-facing reference — primary source of business language), 2 narrative change folders (`context/changes/remote-write-flow`, `context/changes/refactor-opportunities`) + 1 repo map (`context/map/repo-map.md`), 9 changelog files (`docs/victoriametrics/changelog/`), 4 engineering (CONTRIBUTING, Release-Guide, BestPractices, Troubleshooting)

**Limitation:** there is no product requirements document. The closest substitutes are the public product documentation (written as the product's specification for users), `docs/victoriametrics/goals.md` (development goals and non-goals), and the CHANGELOG (decision history). Rules stated in the user docs are treated as the business model.

## Domain documents
| path | kind | what it is about |
| --- | --- | --- |
| `docs/victoriametrics/goals.md` | requirements (vision/goals) | development goals, non-goals, proverbs |
| `docs/victoriametrics/keyConcepts/keyConcepts.md` | reference (concepts — primary glossary source) | data model, writing, querying, modifying data |
| `docs/victoriametrics/README.md` (2,837 lines; `Single-server-VictoriaMetrics.md` is a stub pointing to it) | reference (product spec, single-node) | operation, import/export, deletion, retention, dedup, downsampling, multitenancy, limits, caches, backfilling |
| `docs/victoriametrics/Cluster-VictoriaMetrics.md` | reference (product spec, cluster) | architecture, replication, multitenancy, URL format, rebalancing, retention filters |
| `docs/victoriametrics/vmagent.md` | reference | collection agent, forwarding, persistent buffering, relabeling, limits |
| `docs/victoriametrics/vmalert.md` | reference | alerting and recording rules, groups, notifiers, state |
| `docs/victoriametrics/vmauth.md` | reference | auth proxy, users, routing, load balancing |
| `docs/victoriametrics/relabeling.md` | reference | relabeling cookbook |
| `docs/victoriametrics/stream-aggregation/README.md`, `configuration.md` | reference | stream aggregation |
| `docs/victoriametrics/MetricsQL.md`, `ExtendedPromQL.md` | reference | query language |
| `docs/victoriametrics/PerTenantStatistic.md`, `query-stats.md` | reference | per-tenant accounting, query stats |
| `docs/victoriametrics/vmbackup.md`, `vmrestore.md`, `vmctl/*.md` | reference | backup/restore, migration |
| `docs/victoriametrics/FAQ.md` | reference | FAQ |
| `docs/victoriametrics/enterprise.md`, `vmgateway.md`, `vmbackupmanager.md` | reference | enterprise-only features (code not in this tree) |
| `docs/victoriametrics/sd_configs.md`, `scrape_config_examples.md` | reference | scrape and service discovery config |
| `docs/victoriametrics/data-ingestion/*.md`, `integrations/*.md` | reference | per-protocol ingestion integrations |
| `docs/victoriametrics/*_flags.md` | reference | flag lists (generated from code — weak as independent evidence) |
| `docs/victoriametrics/changelog/CHANGELOG*.md` | narrative (decision history) | per-release changes 2020–2026 |
| `docs/guides/*` | reference (guides) | how-tos (e.g. `guide-delete-or-replace-metrics`, `guide-vmcluster-multiple-retention-setup`) |
| `docs/anomaly-detection/*` | reference | vmanomaly, a separate enterprise product with no code here |
| `context/changes/remote-write-flow/research.md` | narrative (AI-written analysis) | remote write ingestion path, vminsert vs vmagent |
| `context/changes/refactor-opportunities/research.md`, `plan.md`, `plan-brief.md` | narrative (AI-written analysis/plan) | ranked refactor candidates, stream aggregation input filter |
| `context/map/repo-map.md` | narrative (AI-written analysis) | capability map and risk zones |
| `README.md` (root) | reference | product pitch, features, enterprise features |
| `CONTRIBUTING.md`, `docs/victoriametrics/BestPractices.md`, `Troubleshooting.md`, `Release-Guide.md` | engineering | rules only |

## Product goals
- `README.md:17` — "VictoriaMetrics is a fast, cost-effective, and scalable solution for monitoring and managing time series data. It delivers high performance and reliability, making it an ideal choice for businesses of all sizes."
- `README.md:39` — "**Long-term storage for Prometheus** or as a drop-in replacement for Prometheus and Graphite in Grafana."
- `README.md:42` — "**Query language**: Supports both PromQL and the more performant MetricsQL."
- `README.md:44` — "**Global query view**: Multiple Prometheus instances or any other data sources may ingest data into VictoriaMetrics and be queried via a single query."
- `README.md:37` — "VictoriaMetrics is optimized for timeseries data, even when old time series are constantly replaced by new ones at a high rate"
- `docs/victoriametrics/goals.md:17` — "The main goal - **to help users and clients using VictoriaMetrics products in the most efficient way**."
- `docs/victoriametrics/goals.md:23` — "Simplifying usage of VictoriaMetrics products without breaking backwards compatibility"
- Non-goals: `docs/victoriametrics/goals.md:35` — "Breaking backwards compatibility in new releases"; `:36` — "Adding non-trivial features, which require significant changes in the code and the architecture"; `:39` — "Adding unnecessary abstractions".
- Enterprise value: `README.md:66-67` — "Multiple retentions: Reducing storage costs by specifying different retentions for different datasets." / "Downsampling: Reducing storage costs and increasing performance for queries over historical data."

## Change goals
- `context/changes/remote-write-flow/change.md` — trace the remote write flow, compare vminsert and vmagent handlers (change goal, not product goal).
- `context/changes/refactor-opportunities/change.md` — rank refactor opportunities from that analysis.

## Limitations
- No PRD; product docs are reference manuals, so rules appear as behaviour descriptions ("VictoriaMetrics does X") rather than requirements.
- `goals.md` states development-process goals, not product success criteria; the Core is judged from the README value proposition and feature list.
- Enterprise-only features (downsampling, retention filters, vmgateway, vmbackupmanager, anomaly detection) are documented but their code is not in this tree: rules about them cannot be checked.
- Flag reference files are generated from code; agreement with them is not independent evidence.
