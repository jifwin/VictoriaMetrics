# Evidence: discussion

Sources: `gh -R VictoriaMetrics/VictoriaMetrics` (the upstream; the local origin is a fork with no discussion of its own) + git (`.work/git-log.txt` via `attribute.py`). Window 2025-12-04 .. 2026-12-04.
Sample sizes: **all** 1,301 PRs created in the window (matches the search API total: 904 merged, 278 closed unmerged, 119 open); **all** 652 issues created in the window; all 83 open `bug` issues regardless of age. No limit was hit. GraphQL returned 502 on month-sized pages, so pages were cut to 10 days.
Raw output: `.work/disc-prs-all.json`, `disc-issues-all.json`, `disc-iss-openbugs-alltime.json`, `disc-report.txt` (every table below), `disc-markers.tsv`. Script: `.work/disc-analyze.py`.

**Mapping methods** (all `evidence` of attribution, not of meaning):
- **PR → capability**. First the files of the commit that carries the PR number (`(#N)`). If the subject has no number, the PR is matched to a commit with exactly the same title. Either way this goes through `attribute.py`. This covers 734 of 865 merged human PRs (85%). For the rest, and for every unmerged PR, the title scope is mapped (`app/vmauth:` → `cap_of(path)`; bare component names go through `app/<x>` or `lib/<x>`, else a keyword table), 392 PRs. Then title keywords alone (45). 40 PRs stay unmapped. PRs that only touched docs are mapped by doc file name and shown as "docs-only".
- **Issue → capability**. Component labels map to a capability (`vmstorage`→storage, `vmselect`/`metricsql`/`prom-compatibility`→query, `vmauth`/`jwt`→auth-proxy, …), and the title-keyword table is added on top. Labels mapped 562 issues and titles 60; 30 stayed unmapped. The `vmagent` label is ambiguous, so it is refined by the title: scrape/SD keywords → scraping, protocols → ingestion, relabel/aggregation → relabel-aggr, otherwise agent. One issue can count for several capabilities.
- **Docs → capability**, by file name (prose, false-signal 8). For example, `vmauth*`/`*openid*` → auth-proxy, `vmctl/*` → migration, `stream-aggregation/*`/`relabeling` → relabel-aggr, `Cluster-VictoriaMetrics` → cluster-tenancy. `CHANGELOG.md` (716 file-changes) is left out as a workflow-lockstep hub. `docs/anomaly-detection/**` covers vmanomaly, a separate product with no capability here, and is reported as `x-vmanomaly`.
- **Bots**: `dependabot`, `cubic-dev-ai` (an AI reviewer and fix agent), `copilot-pull-request-reviewer`, `github-advanced-security` and `codecov` are left out of authorship and review. Of the 1,301 PRs, 116 are bot-authored (110 dependabot, 6 cubic).

## Buzz per capability

Human PRs only. A cross-cutting PR counts once for each capability it touches. "Unlinked commits" are counted commits with no PR number and no title match (see Friction). The plans column is 0 everywhere: there are no planning artifacts in the repo (see Planning attention).

| capability | human PRs (docs-only) | closed unmerged (%) | open (median age d) | merged with human formal review / human approval | reverts in git | issues (open) | bug issues (open) | open bugs all-time (>1y) | prose docs file-changes / commits | debt markers / kLOC | unlinked commits / cap commits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| storage | 181 (7) | 22 (12%) | 10 (43) | 100% / 100% | 1 | 134 (41) | 67 (16) | 23 (7) | 30 / 26 | 0.31 | 41/173 (24%) |
| query | 180 (21) | 34 (19%) | 25 (35) | 100% / 100% | 2 (+1 re-enable) | 163 (58) | 75 (18) | 29 (11) | 69 / 58 | 0.12 | 27/104 (26%) |
| alerting | 125 (15) | 18 (14%) | 10 (47) | 100% / 100% | 0 code (1 changelog note) + spillover 1 | 73 (19) | 24 (2) | 4 (2) | 85 / 74 | 1.07 (21 of 24 in tests) | 60/114 (53%) |
| foundations (bucket) | 115 (0) | 18 (16%) | 11 (24) | 98% / 98% | spillover 1 | 92 (34) | 30 (9) | 9 (0) | – | 0.36 | 40/116 (34%) |
| auth-proxy | 107 (16) | 20 (19%) | 5 (59) | 100% / 99% | 1 | 62 (13) | 22 (1) | 1 (0) | **136 / 95** | 0.29 | 30/87 (34%) |
| agent | 98 (17) | 15 (15%) | 11 (**132**) | 99% / 99% | 1 | 110 (27) | 33 (5) | 11 (6) | 86 / 72 | 0.00 | 30/70 (43%) |
| ingestion | 88 (11) | 12 (14%) | 8 (9) | 100% / 100% | 0 | 64 (13) | 22 (1) | 3 (2) | 78 / 43 | 0.11 | 42/91 (46%) |
| platform (bucket) | 70 (0) | 3 (4%) | 1 (43) | 100% / 98% | 0 | 15 (7) | 8 (3) | 4 (1) | – | 0.09 | 98/165 (59%) |
| vmui | 60 (0) | 4 (7%) | 0 | 100% / 100% | 0 | 54 (18) | 18 (1) | 1 (0) | – | 0.08 | 26/79 (33%) |
| scraping | 60 (4) | 9 (15%) | 8 (**130**) | 100% / 100% | 1 | 61 (16) | 22 (4) | 5 (1) | 47 / 45 | 0.08 | 28/60 (47%) |
| self-monitoring | 58 (0) | 10 (17%) | 4 (**195**) | 100% / 98% | 1 (re-landed) | 14 (4) | 4 (1) | 1 (0) | – | 0.00 | 26/71 (37%) |
| relabel-aggr | 49 (14) | 6 (12%) | 3 (100) | 100% / 100% | 0 | 23 (6) | **14 (1) = 61% bug** | 4 (3) | 37 / 31 | 0.00 | 18/34 (53%) |
| cluster-tenancy | 37 (20) | 2 (5%) | 0 | 100% / 100% | 0 | 50 (14) | 20 (4) | 7 (3) | 47 / 43 | 0.30 | 3/14 (21%) |
| backup | 31 (4) | 5 (16%) | 3 (72) | 100% / 100% | 0 | 29 (9) | **18 (4) = 62% bug** | 4 (0) | 32 / 17 | 0.00 | 12/29 (41%) |
| migration | 30 (5) | 4 (13%) | 3 (20) | 100% / 100% | 0 | 10 (3) | 3 (0) | 3 (3) | **92 / 52** | 0.10 | 13/30 (43%) |
| docs / unmapped | x-docs 92 (65), unmapped 40 (52% closed unmerged) | | | | 3 prose reverts | x-docs 29, unmapped 30 | | | general 354, vmanomaly 410 | | docs-only commits 337/528 (64%) |

Medians for merged PRs (in `disc-report.txt`) sit in a narrow band. Human review events per merged PR: 2–5, highest for backup and migration (5) and lowest for platform (1). Days to merge: 0.4 for platform, about 2–4 for most capabilities, 5.2 for query and 6.3 for migration.

Trend (`evidence`, issues and human PRs per quarter; 2025Q4 covers only Dec 4–31):
- query issues stay flat at a high level (43/36/34/38 for Q1–Q4), and query PRs grow (33→48→42→53).
- storage issues stay high (36/29/26/33), and storage bug issues come back in Q4 (15).
- foundations bug issues rise through the year (6→3→8→12).
- relabel-aggr PRs spike in 2026Q2 (25, against 3 in Q1 and 9 in Q3).
- auth-proxy PRs are front-loaded (33 in Q1, 12 in Q4).

## Friction

**Reverts.** There are 10 subjects that match `revert` in the window. Seven of them revert code. Most land, get reverted within 1–4 days, and some re-land:

| when | capability (spillover) | what | pattern |
|---|---|---|---|
| 2025-12-05 → 12-09 | storage | `lib/storage: after deleting series, reset tsid only once` reverted (#10143) | land → revert after 4 days |
| 2025-12-06 → 2026-02-27 | query | rollup result cache disabled for instant `rate` queries, then that change reverted (#10553) | second attempt at cache correctness |
| 2025-12-08 → 12-08 → 12-11 | self-monitoring | dashboard memory breakdown panels: landed, reverted the same day, re-landed | revert → re-land (UI polish, false-signal 5) |
| 2026-04-06 → 04-10 | auth-proxy | `app/vmauth: align request body buffering flags` reverted | land → revert after 4 days |
| 2026-08-24 → 08-26 | query | `app/vmselect: correctly apply default timeout for /api/v1/series/count` reverted | land → revert after 2 days |
| 2026-08-24 → 08-26 | scraping | `lib/promscrape: properly re-use buffer at http request` reverted | land → revert after 2 days (same author, same day as the line above) |
| 2026-09-22 → 09-25 | **agent** (spillover: alerting, foundations `lib/httputil`) | `app/vmagent/remotewrite: fix a data race` reverted: "fixes issue only partially … could add a deadlock in rare cases" (#11507) | failed fix; the commit body records the reasoning |

The other three are prose: a vmalert LogsQL breaking-change changelog note was reverted (alerting); the removal of the vmanomaly docs was reverted (d36f7b6b49 / 5983d27b00); and a "remove reverted commit changelog" entry.

**Second attempts** (`evidence`; read from subjects).
- Fix clusters, meaning the same subject scope with 3 or more fix commits within 14 days:
  - **query**, `app/vmselect`, 2026-08-18..24: a panic in `sort_by_label_numeric`, the series/count timeout (then reverted), and "correctly return memory into pool on error" followed by "properly return memory to the pool (#11421)". This is the densest second-attempt week in the window.
  - **auth-proxy**, `app/vmauth`, 2026-09-28..30: a data race in request retries, an SSO login race, and a misleading 401 for JWT users.
  - **storage**, `lib/storage`, 2025-12-23..31: cache-stats fixes.
  - **vmui**, 2026-01-15..27: tenant ID, heatmap and build fixes.
- Explicit "follow-up for <sha>" or "again" code commits: storage 4 (metricIDCache sharding, searchAndMerge, the indexDB early check, "use workingsetcache for tfss loops cache **again**"), auth-proxy 3, platform 3 (for example "fix apptest-mixed **again**"; trial and error, false-signal 5), query 2, scraping 2, self-monitoring 2, agent 1, alerting 1.
- Correctness PRs closed unmerged in **relabel-aggr**: 4 of 6 `lib/streamaggr` PRs by one contributor (dedup on total/increase/rate, missed data with `enable_windows`+`dedup_interval`, stale samples, advancing flushTime). The partial-counter-reset PR #11459 has been open for 100 days, and the oldest open relabel-aggr bug (#5200, "Incorrect max aggregation") is 1,142 days old. Read together, these look like an unsettled correctness area (`inference`).

**PRs closed unmerged.** 206 of 1,185 human PRs (17%). The highest share is query (34, 19%; examples: a JSONP XSS sanitiser, a rollup cache-key fix, vmselect connection-pool health checks), then auth-proxy (20, 19%, mostly maintainer experiments: JWT parse caching, request buffering) and self-monitoring (17%). Unmapped PRs are closed 52% of the time, which looks like drive-by or spam PRs (`inference`).

**Long-open PRs.** Median age of open PRs: agent 132 d (examples: #10227 persistentqueue disk-space fix, 339 d; ECS metadata; k8s SD labels), scraping 130 d (ZooKeeper serverset SD, ECS SD, keeping k8s watch state on network errors), self-monitoring 195 d (community dashboards). External feature contributions to vmagent and scraping wait the longest (`evidence` for the ages, `inference` for the reading).

**Long-open bugs.** There are 83 open `bug` issues of any age, with a median age of 311 days; 38 are over a year old. **query has 29** (11 over a year; the oldest is #751, 2,278 d, a last datapoint of `foo[duration]`). **storage has 23** (7 over a year; #4595 high CPU during merge, 1,246 d). agent has 11 (6 over a year), cluster-tenancy 7 (#5789 `disableRerouting`), relabel-aggr 4 (3 over a year). Among issues opened in the window, open bugs are oldest for relabel-aggr (median 311 d), platform (262 d) and cluster-tenancy (60 d). Backup issues have the highest bug share (18 of 29), with relabel-aggr close behind (14 of 23).

**Review visibility.**
- Every merged human PR has human review. 861 of 865 have human review or comment events, 99% carry a human APPROVED review, and only 3 were reviewed solely by the bot.
- The gap is commits with no PR at all: **703 of 1,462 counted commits (48%) link to no PR**, either by number or by exact title. Two thirds of them are docs-only (337), for example changelog edits. Among code commits, the highest unlinked shares are platform 59%, alerting 53%, relabel-aggr 53%, scraping 47% and ingestion 46%; the lowest are cluster-tenancy 21%, storage 24% and query 26%.
- The unlinked commits come mostly from maintainers (Max Kotliar 226, Aliaksandr Valialkin 123, f41gh7/Nikolay 121, Artem Fetishev 52, hagen1778 48).
- Whether they were reviewed is `unknown`: they may be direct pushes, PRs retitled at merge, or cherry-picks between the master and cluster branches.

## Planning attention

- **No planning artifacts in the repo** (`evidence`). `context/changes`, `context/archive` and `context/foundation` hold only a README, and `git ls-files` shows no ADR, RFC or `docs/decisions` paths outside `vendor/`.
- Planning happens in GitHub issues instead (`evidence`). Of the 652 window issues, 295 are labelled `enhancement`; 102 are `question` and 82 are `need more info`. Enhancement requests per capability: query 66, agent 53, foundations 50, storage 47, alerting 40, vmui 35, auth-proxy 29, scraping 27, ingestion 25, cluster-tenancy 21.
- Prose attention (docs as discussion, false-signal 8): **auth-proxy leads the capabilities with 136 doc file-changes in 95 commits**: vmauth.md (48), three OpenID guides (vmauth, vmagent, vmgateway; 52 together) and vmauth flags.
  - migration follows with 92 changes (vmctl docs), then agent 86 and alerting 85.
  - storage has the least prose of any capability (30) relative to its code activity.
  - vmanomaly docs are the single biggest prose topic (410 changes) even though no code here belongs to that product.

## Debt markers

Counted with `git grep -c -I` at HEAD, excluding vendor and noise and leaving docs out. Strict pattern `\b(TODO|FIXME|HACK)\b`; the loose `TODO|FIXME|HACK|XXX` totals are in `disc-markers.tsv`.

- The repo has **very few markers**: 74 strict markers in about 383k counted lines (`evidence`). Leaving TODOs in the code is not part of this codebase's style (`inference`), so the absence of markers says little about debt.
- alerting has the highest density at 1.07 per kLOC, but 21 of its 24 are in two test files (`app/vmalert/rule/alerting_test.go` 10, `recording_test.go` 8).
- storage has 19 markers in 10 files (`lib/storage/storage.go` 4, `index_db.go` 4, `app/vmstorage/main.go` 3), and auth-proxy has 4, all in `app/vmauth/jwt.go`.
- agent, relabel-aggr, backup and self-monitoring have 0.

## Mechanical signals (demoted)

- **cubic-dev-ai**: 1,783 review submissions on 1,093 PRs, plus 6 authored PRs and 3 agent commits. This is an automated reviewer, not review (false-signal 7), and it is left out of every review figure. The same applies to codecov, copilot-pull-request-reviewer, github-advanced-security and dependabot, which accounts for 110 PRs and 68 comments.
- **Largest PRs**: #11117 "Fix/reset cache propagation" (2.39M lines) and #10722 "vminsert: optimize the buffer size" (2.30M) were both closed unmerged. Their size is accidental vendor or build output, not scope. #11072 (pmm conflict merge, 48k) and #11587 (vmauth dashboard JSON, 13k) are merged regenerations or JSON.
- **`all: run go fix -*`**: 9 commits on 2026-02-18..19 touching 9 capabilities. This is a mechanical modernisation and is left out of the fix clusters (false-signal 12).
- **Revert spillover**: the agent remotewrite data-race revert also touches alerting (`app/vmalert/remotewrite/client.go`) and foundations (`lib/httputil`). It belongs to agent.
- **Trial and error**: platform follow-ups (Makefile `apptest-mixed` "again", `.github` netbsd build, govulncheck target) and the dashboard revert → re-land are how CI and UI work gets done, not breakage (false-signal 5).
- **Workflow lockstep**: `CHANGELOG.md` has 716 file-changes and nearly every PR touches it. The CI `changelog-linter.yml` guards it. It is not counted as prose for any capability.
- **docs-only PRs** (for example 20 of 37 cluster-tenancy PRs, mostly the Multi-Regional Setup guide #11334 at 43k lines) are attention, not code activity.

## Unknowns

- **Review of 48% of commits** (703 with no PR link): `unknown`. They may be direct pushes, PRs retitled at merge, or cluster-branch cherry-picks; the forge does not show them.
- **Enterprise and cluster branches and private trackers**: VictoriaMetrics ships enterprise features (`*_enterprise_flags.md`, the `enterprise` label on 28 issues). Their discussion and planning are `unknown (external)`.
- **Production error trackers**: no Sentry, Bugsnag or Rollbar dependency appears in `go.mod` or the vmui `package.json` (grep was negative). User-reported production problems reach the team through GitHub issues, which have bug, question and configuration templates. Error data from operators is `unknown`.
- **Inline review threads and comment bodies** were not analysed. Only counts of review submissions and conversation comments were used. GitHub Discussions and Slack/Telegram community channels were not queried.
- **Issue attribution** is by labels and keywords, and one issue can count for several capabilities. For example, "vmctl influx imports some data twice" counts for both migration and ingestion. There are 30 unmapped issues and 40 unmapped PRs.
- **Tooling**: `rg` is not installed, so `git grep` was used. Install ripgrep for faster marker scans.

### Commands run
- `gh api -X GET search/issues -f q="repo:VictoriaMetrics/VictoriaMetrics <is:pr|is:issue …> created:>=2025-12-04"` (totals)
- `gh pr list -R VictoriaMetrics/VictoriaMetrics --state all --search "created:<10-day range>" --limit 300 --json number,title,author,createdAt,mergedAt,closedAt,state,additions,deletions,changedFiles,reviews,comments,labels`
- `gh issue list -R … --state all --search "created:<range>" --json number,title,labels,createdAt,closedAt,state,author,comments,stateReason`; `gh issue list -R … --state open --label bug`
- `python3 -I .work/disc-analyze.py` (attribution through `attribute.load_commits`/`cap_of`)
- `git log -1 9479007c…`, `git show --stat 8e9af3911f`, `grep` of `commits.tsv` for revert re-lands
- `git -c core.quotepath=off grep -c -I -E '…' HEAD -- . ':!vendor'`, `git ls-files -z | xargs -0 grep -c ''` (lines)
- `git ls-files | grep -iE 'adr|rfc|decision|proposal|design'`; `ls context/*`; `grep -iE 'sentry|bugsnag|rollbar' go.mod package.json`
