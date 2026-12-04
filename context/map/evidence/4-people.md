# Evidence: people

- Window: 2025-12-04 .. 2026-12-04 (scan contract). 1,459 counted human commits plus 3 agent-authored ones (cubic-dev-ai). The agent commits count as activity, never as people. Bots, release-admin and mass vendor commits are excluded as the contract says.
- **119 humans in the window** (125 raw names). Merges come from the contract aliases (f41gh7 = Nikolay, hagen1778 = Roman Khavronenko, the two Artem Fetishev and two Zasda Yusuf Mikail identities, JAYICE = Jayice) plus three more pairs that share an e-mail: Haley Wang = Hui Wang, Evgenii M = Evgeny Martyn, Jiekun = Zhu Jiekun. Outside the window, "Yury Molodov" (before 2025-12) and "Yury Moladau" (in the window) also share an e-mail and are the same person. `evidence`
- **Baseline (false-signal rule 6):** the team is large, so concentration is a finding, but it is measured against a core-maintainer baseline. The top author (Max Kotliar) has 22.3% of all human commits. The top 5 (Max Kotliar, Nikolay, Artem Fetishev, Roman Khavronenko, Aliaksandr Valialkin) have 63%. The 15 identities with the company e-mail domain have 73.1%. That last figure is a lower bound for staff, because some staff commit under personal e-mails (for example the vmui lead). `evidence`
- **Filter note, mechanical sweeps:** 29 commits are codebase-wide mechanical sweeps (`all: run go fix -…`, `consistently use %w / WaitGroup.Go / DecompressZSTD`). Aliaksandr Valialkin wrote 28 of them. They brush every Go capability, so his per-capability counts are shown "raw / without sweeps". Concentration uses the sweep-free number. `evidence`
- Counting: commits are counted once per capability they touch (contract rule), so cross-cutting commits count for each capability. The topic groups below come from commit subjects and touched sub-paths in `.work/people-subjects.txt`, and they are `inference` from those subjects.
- Areas covered are the 14 capabilities rated high or medium. The top 5 by counted changes (storage, vmui, platform, foundations, alerting) are already among them. self-monitoring (low) and docs (prose) are not ranked.

## People per capability

Format: name, commits in the capability (raw / without sweeps where they differ), active period in the window, topic groups.

| Capability | Human commits / authors | People (1–4) |
|---|---|---|
| **storage** (high) | 173 / 28 | **Artem Fetishev** 83 (2025-12..2026-12, every quarter): indexDB search paths (per-day vs global index, search concurrency limits, legacy indexDB, disabling the global index #11196), vmstorage/vmsingle code extraction, legacy-index and per-day apptests. **Nikolay** 18 (..2026-10): request-cancel contexts, metric-metadata and metricnamestats limits, metricID and mergeset caches, NFS deletion. **JAYICE** 10 (..2026-12): working-set cache persistence, snapshot cancellation, LabelNames/Values correctness, fs and filestream metrics. **Aliaksandr Valialkin** 21 / 9 (..2026-06): mergeset/dedup comments, snapshot cleanup. |
| **query** (high) | 104 / 26 | **Nikolay** 21 (2026-01..11, rising in Q3–Q4): client-disconnect cancellation and connection reuse, memory-pool and export-corruption fixes, vmselectapi RPC tests, multitenancy via headers. **Artem Fetishev** 14 (2026-03..11): vmselect RPC server refactor, vmsingle vmselect-RPC support, query apptests. **Hui Wang** 12 (..2026-08): MetricsQL functions (fill modifiers, histogram_fraction, changes() gaps), rollup-result-cache behaviour, HTTP error codes. **Aliaksandr Valialkin** 11 / 4 (..2026-06): netstorage, graphite, vmalertproxy extraction. |
| **ingestion** (high) | 90 / 24 | **Aliaksandr Valialkin** 26 / 21 (2025-12..2026-06, mostly 2025Q4): OpenTelemetry parser allocations, protoparserutil buffer and memory limits (snappy block size cap), prompb metadata types, influx parser. **Nikolay** 12 (..2026-09): timeseries limits, metric metadata and tenant info, native-histogram parsing, OTEL and zabbix integration tests. **Max Kotliar** 9 (..2026-10): promremotewrite conversions, Firehose infinite-loop fix #11424, metadata ingestion on by default. **Artem Fetishev** 8: vminsert apptest harness. |
| **scraping** (high) | 60 / 23 | **Nikolay** 10 (2026-02..08): scrape CPU and memory (label handling), http_sd background discovery, docker SD IPv6, client-cert rotation, unbounded error-body read (plus one revert of buffer reuse). **Aliaksandr Valialkin** 13 / 6 (..2026-06): maxScrapeSize handling. **JAYICE** 5 (2026-01..12): per-target `max_scrape_size`, missed-scrapes metric, target sharding by label. **Roman Khavronenko** 4 (2026-11 only): SD fixes (vultr, marathon, idle SD connections). |
| **agent** (high) | 70 / 21 | **Nikolay** 11 (2026-04..11): per-URL queue path, atomic persistent-queue metainfo, prioritising fresh data, load-balancing transport. **JAYICE** 11 (2026-01..09): MDX remote write, `-remoteWrite.obfuscateLabels`, per-URL queues, persistent-queue flush and disk-space metrics. **Max Kotliar** 8 (2026-01..08): shutdown draining, sharding correctness with disableOnDiskQueue, label-hash collision, corrupt zero-length blocks. **Hui Wang** 5. |
| **relabel-aggr** (medium) | 34 / 12 | **Hui Wang** 13 (2026-01..11, 8 of them in Q4): streamaggr flush delay and windows, rate outputs and false counter resets, restart-on-reload, staleness. **Andrii Chubatiuk** 4 (2026-04..06): flush timer, counter-resets metric, output refactor. **Max Kotliar** 3: promrelabel debug page and XSS escaping. **Aliaksandr Valialkin** 6 / 2. |
| **alerting** (high) | 114 / 32 | **Hui Wang** 30 (2025-12..2026-12, every quarter): group evaluation timing (eval_offset, clock jumps), alert-state restore, remote-write client (zstd, queue metrics, jitter), notifier reload, replay mode, rules API. **Roman Khavronenko** 10 (2026-02..11): shipped alert rules (`deployment/docker/rules`), expr validation, config-reload docs. **Nikolay** 8 (2026-05..12): notifier relabel races and reload, memory, secret flags. **Aliaksandr Valialkin** 16 / 6 (2026-01..06): vmalertproxy, vmalert-tool. |
| **auth-proxy** (high) | 87 / 16 | **Max Kotliar** 29 (2025-12..2026-11): JWT auth and open-sourcing lib/jwt, OIDC discovery and SSO, brute-force slowdown, backend health checks, header/query matching. Includes the security fix "unanchored match_claims regex allowing JWT authorization bypass" (#11500). **Nikolay** 10 (2026-03..09): match_claims routing, data races in retries and default_url, JWT parse allocations. **Aliaksandr Valialkin** 15 / 8 (..2026-06): request-body buffering, `-maxQueueDuration`, concurrency limits. **Hui Wang** 6: backend error counters, load-balancing policy edge cases. |
| **cluster-tenancy** (high) | 14 / 7 | **Artem Fetishev** 5 (2026-05..10): replication and multitenancy apptests, `/admin/tenants` default range. **Nikolay** 3 (2026-05..11): multitenancy via headers on by default, handshake. Too few commits to rank. |
| **vmui** (medium) | 79 / 21 | **Yury Moladau** 35 (2025-12..2026-10): the React app end to end (URL and step state sync, charts and legend, alerting pages, XSS sanitisation and server-URL override prevention, dependency updates, Top Queries tenant columns). **Max Kotliar** 11: `vmui-update` builds, Top Queries UX, XSS escaping in vmselect. **Andrii Chubatiuk** 4: anomaly UI removal, vmalert API pagination. Nikolay's 9 are Go-builder bumps touching `app/vmui` (mechanical). |
| **backup** (high) | 28 / 16 | Spread thin. **Aliaksandr Valialkin** 6 / 4 (2026-01..06): last-part size validation on restore. **Max Kotliar** 3: restore path-traversal guard (`-storageDataPath`). **Artem Fetishev** 3: backup/restore apptests. **Zasda Yusuf Mikail** 2 (2026-08..10): S3 tagging directive. |
| **migration** (medium) | 29 / 13 | Spread thin. **Roman Khavronenko** 4 (2026-08..11): vm-native resume, promauth switch, connection handling. **Max Kotliar** 4: import auth flags. **Artem Fetishev** 3: vmctl migration apptests. **Dmytro Kozlov** 2: mimir. |
| **platform** (medium) | 165 / 15 | **Max Kotliar** 43: CI workflows, golangci-lint and govulncheck, cross-compile builds, release version bumps. **Nikolay** 33: Go-builder, vendor and go.mod bumps, release bumps. **Fred Navruzov** 27: vmanomaly release docs that touch `deployment/docker` (mechanical). **Aliaksandr Valialkin** 21: vendor and go.mod updates. Mostly release admin. |
| **foundations** (high) | 115 / 27 | **Nikolay** 19 (..2026-11): lib/fs NFS deletion, cgroup, httpserver TLS and tenancy headers, memory validation. **Artem Fetishev** 17 (2026-03..12): apptest harness refactors. **Aliaksandr Valialkin** 18 / 10 (..2026-06): httpserver compression and escaping, timeutil. **Max Kotliar** 7: lib/mdx, rejecting cross-origin requests to state-changing endpoints. |

**Reviewers** (`gh -R VictoriaMetrics/VictoriaMetrics`, read-only). This covers only the 526 PRs referenced as `(#N)` in subjects. Direct-push commits have no PR, so their review is `unknown`. The table lists the top human reviewers who are not the PR author, by number of PRs reviewed. `evidence`

| Capability | PRs | Top reviewers | Top mergers |
|---|---|---|---|
| storage | 91 | Nikolay 71, Max Kotliar 21, Aliaksandr Valialkin* 14 | Artem Fetishev 70 |
| query | 46 | Nikolay 24, Max Kotliar 19, Artem Fetishev 6 | Max Kotliar 24, Artem Fetishev 17 |
| ingestion | 34 | Nikolay 19, Max Kotliar 13, Roman Khavronenko 4 | Max Kotliar 19 |
| scraping | 7 | Nikolay 4, Max Kotliar 3 | Max Kotliar 4 |
| agent | 22 | Nikolay 14, Max Kotliar 12, Hui Wang 4 | Max Kotliar 19 |
| relabel-aggr | 12 | Roman Khavronenko 7, Max Kotliar 3, Hui Wang 3 | Roman Khavronenko 7 |
| alerting | 31 | Max Kotliar 17, Nikolay 9, Hui Wang 8, Roman Khavronenko 6 | Max Kotliar 21 |
| auth-proxy | 32 | Nikolay 27, Max Kotliar 9, Hui Wang 3 | Max Kotliar 30 |
| cluster-tenancy | 7 | Nikolay 7 | Artem Fetishev 5 |
| vmui | 43 | Max Kotliar 25, Artur Minchukou 24, Yury Moladau 14, Roman Khavronenko 10 | Max Kotliar 35 |
| backup | 11 | Max Kotliar 7, Nikolay 5 | Max Kotliar 7 |
| migration | 13 | Nikolay 6, Max Kotliar 4, Dmytro Kozlov 4 | Max Kotliar 6 |
| platform | 60 | Max Kotliar 36, Nikolay 13 | Max Kotliar 46 |
| foundations | 39 | Nikolay 25, Max Kotliar 15, Artem Fetishev 6 | Artem Fetishev 20, Max Kotliar 15 |

\*The reviewer handle `valyala` is mapped to Aliaksandr Valialkin by `inference`, because he rarely opens PRs and so no PR-to-commit match exists. 92–100% of PRs in every capability have at least one human non-author review. The automated reviewer cubic-dev-ai (810 reviews) and Copilot (22) are excluded. Automation is not review (false-signal rule 7).

## Concentration

The rule: one person carries most of a capability's commits (without sweeps) **and** that share is well above the person's team-wide share.

| Capability | Top person (share without sweeps) | Team-wide share | Ratio | Verdict |
|---|---|---|---|---|
| storage | Artem Fetishev 83/161 = **52%** | 10.2% | 5× | **Concentrated** (`evidence`). Before the window, Aliaksandr Valialkin led (110 vs 45 commits on lib/storage, lib/mergeset and app/vmstorage, 2023-12..2025-12), so a handover is visible. Mitigation: Nikolay reviewed 71 of 91 storage PRs. |
| vmui | Yury Moladau 35/79 = **44%** | 2.4% | 18× | **Concentrated, near majority** (`evidence`). The same person also leads the 2 years before the window (120 commits as "Yury Molodov"; next is Aliaksandr Valialkin with 22). Mitigation: Artur Minchukou and Max Kotliar each review about half of the vmui PRs. |
| relabel-aggr | Hui Wang 13/30 = 43% | 5.4% | 8× | Elevated in streamaggr specifically. Small sample. Before the window, Aliaksandr Valialkin led (75). Roman Khavronenko reviews and merges. |
| alerting | Hui Wang 30/104 = 29% | 5.4% | 5× | Long-term specialist rather than sole owner. Also the top author before the window (62, then Roman Khavronenko 42). |
| ingestion | Aliaksandr Valialkin 21/85 = 25% | 8.4% | 3× | Elevated, but his window activity ends 2026-06 (see Unknowns). |
| auth-proxy | Max Kotliar 29/80 = 36% | 22.3% | 1.6× | Not concentrated relative to the team. |
| query, agent, scraping, foundations, platform, backup, migration | top < 25% | — | ≤ 2× | Diffuse. Backup and migration are *thin*: 28–29 commits across 13–16 authors, with no window carrier above 4 substantive commits. |
| cluster-tenancy | 5/12 | — | — | Too few commits to judge. The core paths (lib/handshake, consistenthash, tenantmetrics, lib/auth) had 3 commits in the 2 years before the window. `unknown`: whoever knows them predates that history. |

Mechanical, not risk: Fred Navruzov's 16% of platform comes from vmanomaly release-doc commits that touch compose files. Nikolay's 9 vmui commits are Go-builder bumps. Aliaksandr Valialkin's raw counts are inflated by the 28 sweep commits (false-signal rules 7 and 12).

## Agent co-authorship

Human commits with an agent `Co-authored-by` trailer: **43 of 1,459 (2.9%)**, of which cubic-dev-ai has 39, Claude 3 and Copilot 1. The scan contract lists only Claude and Copilot. cubic-dev-ai trailers come from accepted AI-review fix suggestions. Agent-authored commits: 3 (cubic-dev-ai: vmctl, vminsert, vmrestore). This is context only; the human stays the author.

| Capability | Agent co-authored (share) |
|---|---|
| migration | 3 (10.3%) |
| backup | 2 (7.1%) · cluster-tenancy 1 (7.1%) |
| auth-proxy | 4 (4.6%) · ingestion 4 (4.4%) · foundations 5 (4.3%) · storage 7 (4.0%) |
| query 3 (2.9%) · agent 2 (2.9%) · relabel-aggr 1 (2.9%) · platform 2 (1.2%) | |
| alerting, vmui, scraping | 0 |
| docs (prose) | 36 (3.5%) |

Separately, maintainers appear as human co-authors on other people's commits. The main one is Max Kotliar (104 docs, 20 vmui, 10–11 each in query, ingestion and alerting). `inference`: maintainers edit contributor PRs before squash-merging them, which is review activity rather than authorship.

## Implications

`inference` from the tables above:
- **storage / indexDB** (per-day vs global index, search concurrency, legacy index): ask Artem Fetishev first and Nikolay second (he reviews nearly all storage PRs). Read the 2026 indexDB series: #11196 (disable global index), #11576, #11787, #11813, #11931, #12104. For mergeset and dedup internals that predate the window, the long-term author is Aliaksandr Valialkin.
- **query / vmselect** (cancellation, RPC, memory pools): ask Nikolay. For MetricsQL functions and the rollup cache, ask Hui Wang. For the vmselect RPC refactor, ask Artem Fetishev (#11872, #10926).
- **ingestion parsers** (OTEL, protoparserutil buffers): the 2025Q4–2026Q1 work is by Aliaksandr Valialkin. Currently active: Nikolay (limits, metadata) and Max Kotliar (#11424 Firehose loop).
- **vmagent remote write / persistent queue**: Nikolay and JAYICE (per-URL queues, MDX), with Max Kotliar for shutdown and sharding correctness (#10947, #10937, #10984).
- **scraping / SD**: Nikolay. JAYICE for per-target scrape limits and sharding (#11114).
- **stream aggregation**: Hui Wang (2026Q4 burst on windows and flush delay). Roman Khavronenko reviews it.
- **vmalert**: Hui Wang for evaluation, restore, remote write and notifier. Roman Khavronenko for the shipped alert rules.
- **vmauth / JWT / OIDC**: Max Kotliar (#11122 SSO, #11500 JWT bypass fix, #10435 JWT auth), reviewed by Nikolay.
- **vmui**: Yury Moladau. Read #11485 (XSS sanitise) and #11667 (server URL override) before touching rendering or URL state.
- **backup and vmctl**: no clear current carrier. Ask Max Kotliar (merges and reviews them) or Roman Khavronenko (vmctl vm-native resume #11830).
- **Release, CI, Go builder**: Max Kotliar and Nikolay.

## Unknowns

- **Is Aliaksandr Valialkin still active in this repo?** His last commit is 2026-07-15, with none in the 4.5 months since. Before the window he was the top author for storage, query, ingestion, scraping, agent, relabel-aggr, auth-proxy, backup and migration. `unknown`: whether this is a departure, a move to another repo (for example VictoriaLogs) or a pause. Pre-2025 design knowledge may sit with him.
- Who is on the team now, and who formally owns what: there is no CODEOWNERS check in this pass, and team membership is not visible from git. The e-mail domain is only a partial staff marker. `unknown`
- Reviews of direct-push commits (no PR number, 63% of human commits) are `unknown`. Reviewer data covers only PR-referenced commits.
- The before-window ownership check is cheap: `git log --since=36m --until=12m` on each capability's core paths, author counts only. No `git blame` of current lines was run. Line ownership is `unknown`.
- Ownership of cluster-tenancy RPC and handshake predates the 3-year look-back. `unknown`

### Commands run
- `python3 -I` with `attribute.load_commits()` (from `.work/`): per-capability authors, shares, periods, sub-paths, subjects and agent co-author trailers → `.work/people-analysis.json`, `people-summary.txt`, `people-subjects.txt`
- The same script with a sweep filter, last activity, human co-authors and PR refs → `.work/people-extra.txt`, `people-prs.json`
- Private identity-duplicate check by shared e-mail or name (e-mails not written anywhere)
- `git -c core.quotepath=off log --no-merges --since='36 months ago' --until='12 months ago' --format=%aN -- <core paths>` per capability → `.work/people-prewindow.txt`
- `git log --author=… -1` for last-activity and Yury identity checks
- `gh api graphql` (read-only, 7 batched queries on VictoriaMetrics/VictoriaMetrics): PR author, reviews and mergedBy for 526 PRs → `.work/people-reviews-raw.json`, `people-reviewers.txt`
