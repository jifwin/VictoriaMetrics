# Evidence: language in the documents

Source: the documents only (no source code opened). Every citation is `path:line`, checked in this session.
Paths are relative to the repo root. `docs/vm/` stands for `docs/victoriametrics/` in tables, so they stay readable.

**Labels.** `[E]` evidence: the document says it (quoted). `[I]` inference: my classification or reading. `[U]` unknown: the reviewed documents do not settle it.
The *kind* column in Terms is always `[I]`. Definitions and rules are always `[E]` and quoted.

## Documents read

There is no requirements document (inventory `0-documents.md`). The product docs act as the specification.

**Requirements and vision, read fully**
- `docs/vm/goals.md` (72 lines).

**Reference, read for business words and rules**
- `docs/vm/keyConcepts/keyConcepts.md`: all 995 lines, code samples and JSON skipped.
- `docs/vm/README.md`: the sections the inventory asked for, read in full:
  - Prominent features, Prometheus querying API enhancements, snapshots, How to delete time series, Forced merge, Forced flush, Relabeling;
  - Resource usage limits, High availability (writes and reads), Deduplication, Metrics Metadata, Storage, IndexDB;
  - Retention (including Multiple retentions and Retention filters), Downsampling, Multitenancy, Track ingested metrics usage;
  - Cardinality limiter, Caches (including Rollup result cache), Backfilling, Data updates, Series updates, Replication.
- `docs/vm/Cluster-VictoriaMetrics.md`, lines 35-620, 676-688, 704-1055 and 1134-1143:
  - architecture, availability, multi-level setup, vmstorage groups;
  - HA, replication, scaling, multitenancy (headers and labels), URL format;
  - operation, readonly mode, rebalancing, resource limits, dedup, metadata, retention filters, downsampling, cardinality limiter.
- `docs/vm/vmagent.md`, lines 28-62, 139-200, 256-352, 565-600, 839-873, 916-990 and 1046-1300:
  - motivation, features, replication, sharding, flexible dedup, MDX, life of a sample;
  - multitenancy, staleness markers, metadata, scraping big number of targets, HA, on-disk persistence, cardinality limiter.
- `docs/vm/vmalert.md`, lines 17-47, 114-392, 432-451, 489-548, 662-705, 866-972, 1032-1205 and 1317-1340:
  - features, limitations, groups, rules (alerting and recording), templating;
  - state on restarts, multitenancy, HA, replay, rule and alert state, data delay, flapping, never-firing, chaining groups.
- `docs/vm/vmauth.md`, lines 16-59, 461-480, 816-968, 983, 1087-1130, 1307-1345, 1561-1600 and 1728-1760:
  - use cases, JWT conflict resolution, per-tenant authorization, authorization, routing;
  - load balancing, concurrency limiting, auth config, security.
- `docs/vm/stream-aggregation/README.md`, lines 14-80, 355-530 and 617-842:
  - features, limitations, use cases, routing, deduplication, relabeling;
  - old samples, ignore first intervals, output names, horizontal scaling, troubleshooting, common mistakes.
- `docs/vm/stream-aggregation/configuration.md`, lines 1-237: the flags, the config schema and the list of outputs.
- `docs/vm/relabeling.md`, lines 14-160 and 1093-1131: stages, enhancements and tips.
- `docs/vm/FAQ.md`:
  - lines 134-140, 273-290, 372-428, 506-603;
  - the headings 18-559.
- `docs/vm/MetricsQL.md`, lines 14-30, 198-215, 1152-1156, 2058-2062 and 2381-2403: the definitions of the function classes, subqueries and implicit conversions.
- `docs/vm/vmbackup.md`: lines 14-40 and a keyword grep.
- `docs/vm/PerTenantStatistic.md`: lines 14-40.

**Narrative (decision history)**
- `docs/vm/changelog/CHANGELOG.md`, which holds 2026 and the current `## tip`:
  - lines 1-66 read in full;
  - every `Update Note` line listed with grep and the relevant ones read in full;
  - a grep for rule changes in stream aggregation and dedup.
  `CHANGELOG_2026.md` is a 20-line include stub that renders `CHANGELOG.md` (`docs/vm/changelog/CHANGELOG_2026.md:20`).
- `docs/vm/changelog/CHANGELOG_2025.md`: every `Update Note` line listed and the relevant ones read; the same grep for rule changes.
- `CHANGELOG_2020`–`2024`: not read. The brief limited the CHANGELOG to the current file, 2025 and 2026.

**Narrative sample (AI-written change folders and the map)**

Read in full or in part (6):
- `context/changes/remote-write-flow/change.md`, in full;
- `context/changes/refactor-opportunities/change.md`, in full;
- `context/changes/refactor-opportunities/plan-brief.md`, in full;
- `context/changes/refactor-opportunities/research.md`, section C2 (lines 179-232);
- `context/changes/remote-write-flow/research.md`, Summary and F4-F5 (lines 33-45 and 184-210);
- `context/map/repo-map.md`, TL;DR (lines 13-67).

Titled only (4):
- `context/changes/refactor-opportunities/plan.md`;
- `context/changes/refactor-opportunities/reviews/plan-review.md`;
- `context/map/evidence/1-4*.md`;
- the rest of `repo-map.md`.

**Skipped, with the reason**
- `context/map/.work/*`: raw tool output, not documents.
- `docs/anomaly-detection/*`, `vmgateway.md`, `vmbackupmanager.md`, `enterprise.md`: enterprise or separate products with no code in this tree (inventory).
- `docs/vm/*_flags.md`: generated from code, so weak as independent evidence (inventory).
- `docs/vm/data-ingestion/*`, `integrations/*`, `sd_configs.md`, `scrape_config_examples.md`, `vmctl/*`, `ExtendedPromQL.md`, `query-stats.md`, `docs/guides/*`: protocol and how-to detail. Not in the priority list; reading budget.
- Engineering docs (`CONTRIBUTING.md`, `BestPractices.md`, `Troubleshooting.md`, `Release-Guide.md`): not read. This is a gap for process rules.

## Terms

Kind is `[I]`. Definitions are quoted `[E]`. Several terms are only partly defined in the text; those are marked.

### Data model

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| metric | metrics; "measurement" (`docs/vm/keyConcepts/keyConcepts.md:343`); "metric family name" (`docs/vm/Cluster-VictoriaMetrics.md:991`) | measure | "Simply put, `metric` is a numeric measure or observation of something." | `docs/vm/keyConcepts/keyConcepts.md:14` |
| metric name | `__name__` | value | "Actually, the metric name is also a label with a special name `__name__`." | `docs/vm/keyConcepts/keyConcepts.md:46`; `:825` |
| label | labels, label-value pairs, `key="value"`; "labels (aka tags)" | value | "Every metric can contain additional meta-information in the form of label-value pairs" … "Label-value pairs are always of a `string` type." | `docs/vm/keyConcepts/keyConcepts.md:34,41-42`; tags: `docs/vm/vmagent.md:41` |
| schemaless | — | thesis | "VictoriaMetrics data model is schemaless, which means there is no need to define metric names or their labels in advance." | `docs/vm/keyConcepts/keyConcepts.md:42-43` |
| time series | series, timeseries | entity | "A combination of a metric name and its labels defines a `time series`." / "A time series is uniquely identified by its name plus a set of its labels." | `docs/vm/keyConcepts/keyConcepts.md:63`; `docs/vm/FAQ.md:374` |
| raw sample | samples, data points, `(value, timestamp)`, "rows" (`vm_rows_*`, "inserted rows" at `docs/vm/PerTenantStatistic.md:28`) | value | "Every unique time series may consist of an arbitrary number of `(value, timestamp)` data points (aka `raw samples`) sorted by `timestamp`." | `docs/vm/keyConcepts/keyConcepts.md:82` |
| timestamp | — | value | "The `timestamp` is a Unix timestamp with millisecond precision." | `docs/vm/keyConcepts/keyConcepts.md:88` |
| value | sample value | value | "VictoriaMetrics stores all the `values` as float64 with extra compression applied." | `docs/vm/keyConcepts/keyConcepts.md:83-84` |
| time series resolution | resolution | measure | "Resolution is the minimum interval between raw samples of the time series" | `docs/vm/keyConcepts/keyConcepts.md:104-105` |
| cardinality | high cardinality | measure | "The number of unique time series is named `cardinality`. Having too many unique time series is named `high cardinality`." / "High cardinality usually means a high number of active time series." | `docs/vm/keyConcepts/keyConcepts.md:73`; `docs/vm/FAQ.md:402` |
| active time series | active series | state | "A time series is considered active if it received at least a single sample during the last hour." | `docs/vm/FAQ.md:375` |
| churn rate | high churn rate | measure | "If old time series are constantly substituted by new time series at a high rate, then such a state is called `high churn rate`." | `docs/vm/FAQ.md:380-381` |
| slow insert | slow inserts | event | "…VictoriaMetrics needs to read and unpack the information from disk on every incoming sample for time series missing in the cache. This operation is much slower than the cache lookup, so such an insert is named a `slow insert`." | `docs/vm/FAQ.md:419-420` |
| metric type | counter, gauge, histogram, summary | thesis | "Internally, VictoriaMetrics does not have the notion of a metric type. The concept of a metric type exists specifically to help users to understand how the metric was measured." | `docs/vm/keyConcepts/keyConcepts.md:128-129`; `:325` |
| counter | counters | value | "A counter is a metric that counts an event. Its value increases or stays the same over time." | `docs/vm/keyConcepts/keyConcepts.md:133` |
| counter reset | counter reset event | event | "The only exception is, e.g., `counter reset`, when the metric resets to zero. The `counter reset` can occur when the service, which exposes the counter, restarts." | `docs/vm/keyConcepts/keyConcepts.md:134-135` |
| gauge | — | value | "Gauge is used for measuring a value that can go up and down" | `docs/vm/keyConcepts/keyConcepts.md:164` |
| histogram | buckets, `vmrange`, `le`; "Prometheus histogram" / "VictoriaMetrics histogram" | value | "A histogram is a set of counter metrics with different `vmrange` or `le` labels." | `docs/vm/keyConcepts/keyConcepts.md:185`; two implementations at `:270-278` |
| summary | — | value | "Summary metric type is quite similar to histogram … The main difference is that calculations are made on the client-side" | `docs/vm/keyConcepts/keyConcepts.md:289-291` |
| metric metadata | metadata, `TYPE`, `HELP`, `UNIT` | value | "Single-node VictoriaMetrics can store metric metadata (`TYPE`, `HELP`, `UNIT`)" … "Metadata is ingested independently from metrics, so a metric can exist without metadata, and vice versa." | `docs/vm/README.md:1428,1438` |

### Writing and collection

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| push model | push protocols | thesis | "Client regularly sends the collected metrics to the server in the push model" | `docs/vm/keyConcepts/keyConcepts.md:375`; `:380` |
| pull model | scraping | thesis | "…the monitoring system decides when and where to pull metrics from" | `docs/vm/keyConcepts/keyConcepts.md:419-420` |
| scrape target | targets; status `UP`/`DOWN`/`DROPPED` | entity | "The metrics are scraped (pulled) from the known applications (aka `scrape targets`) via HTTP protocol on a regular basis (aka `scrape_interval`)." | `docs/vm/keyConcepts/keyConcepts.md:425`; statuses `docs/vm/vmagent.md:950` |
| relabeling | relabel_configs, metric_relabel_configs, `-remoteWrite.relabelConfig`, `-remoteWrite.urlRelabelConfig` | operation | "Relabeling is a powerful mechanism for modifying time series before they have been written to the database." | `docs/vm/keyConcepts/keyConcepts.md:985`; stages `docs/vm/relabeling.md:36` |
| Prometheus staleness markers | stale markers | event | "`vmagent` sends Prometheus staleness markers … If the metric disappears from the list of scraped metrics, then a stale marker is sent" | `docs/vm/vmagent.md:841,844` |
| backfilling | backfill, historical data, out-of-order data | operation | "VictoriaMetrics accepts out-of-order historical data via any supported ingestion method without limitations. Only make sure that backfilled data is within of the configured retention period." | `docs/vm/README.md:2468-2469`; `docs/vm/FAQ.md:136-137` |

### Querying

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| instant query | `/api/v1/query` | operation | "An instant query executes the `query` expression at the given `time`" | `docs/vm/keyConcepts/keyConcepts.md:487` |
| range query | `/api/v1/query_range` | operation | "Range query executes the `query` expression at the given [`start`...`end`] time range with the given `step`" / "Range query is an Instant query executed independently at `start`, `start+step`, …" | `docs/vm/keyConcepts/keyConcepts.md:584,609-610` |
| ephemeral data points | `real` and `ephemeral` | value | "`ephemeral` data points always repeat the closest raw sample that occurred before" | `docs/vm/keyConcepts/keyConcepts.md:718-719` |
| lookbehind window | window, `[5m]` | value | "For range queries, the lookbehind window isn't equal to the `step` parameter. It is calculated as the median of the intervals between the last 20 raw samples" | `docs/vm/keyConcepts/keyConcepts.md:733-734` |
| query latency | `-search.latencyOffset`, `latency_offset` | policy | "By default, Victoria Metrics does not immediately return the recently written samples. Instead, it retrieves the last results written prior to the time specified by the `-search.latencyOffset`" | `docs/vm/keyConcepts/keyConcepts.md:748-749` |
| MetricsQL | PromQL-like | thesis | "It is a PromQL-like query language … MetricsQL is backward-compatible with PromQL" | `docs/vm/keyConcepts/keyConcepts.md:779-780`; `docs/vm/MetricsQL.md:16-17` |
| series selector | filter, label filter, `or` filters | value | "To select only time series with a specific label value, specify the matching filter in curly braces" | `docs/vm/keyConcepts/keyConcepts.md:800`; `or` groups `:837,844-845` |
| rollup functions | range functions, window functions | operation | "**Rollup functions** (aka range functions or window functions) calculate rollups over raw samples on the given lookbehind window for the selected time series." | `docs/vm/MetricsQL.md:200-201` |
| transform functions | — | operation | "**Transform functions** calculate transformations over rollup results." | `docs/vm/MetricsQL.md:1154` |
| aggregate functions | aggregation and grouping | operation | "**Aggregate functions** calculate aggregates over groups of rollup results." | `docs/vm/MetricsQL.md:2060` |
| subquery | — | operation | "Any rollup function for something other than series selector form a subquery." | `docs/vm/MetricsQL.md:2384` |
| global query view | — | thesis | "It provides a global query view. Multiple Prometheus instances or any other data sources may ingest data into VictoriaMetrics. Later this data may be queried via a single query." | `docs/vm/README.md:45` |
| rollup result cache | query cache, response cache | policy | "VictoriaMetrics caches query responses by default and utilizes the cache for future queries when possible." | `docs/vm/README.md:2376` |
| extra_label / extra_filters | enforced label filters | policy | "…can be used for enforcing additional label filters for queries … This functionality can be used for limiting the scope of time series visible to the given tenant." | `docs/vm/README.md:467-470,474-477` |
| partial response | `isPartial`, `deny_partial_response`, `-search.denyPartialResponse` | state | "It marks responses as partial for queries served from the remaining healthy `vmstorage` nodes" | `docs/vm/Cluster-VictoriaMetrics.md:144-146` |
| metric names usage stats | `metric_names_stats` | measure | "VictoriaMetrics can track statistics of fetched metric names during querying" | `docs/vm/README.md:2017-2018` |

### Storage

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| part | parts, in-memory parts, `part` directory | entity | "Then the buffered data is written to in-memory `parts`, which can be searched during queries. The in-memory `parts` are periodically persisted to disk" | `docs/vm/README.md:1447-1448` |
| partition | month partition, per-month partition, `YYYY_MM` | entity | "…where `YYYY_MM` is the month partition for the stored data." / "Data is split in per-month partitions" | `docs/vm/README.md:1453,1569` |
| block | blocks | entity | "Each `block` contains up to 8K raw samples, which belong to a single time series." | `docs/vm/README.md:1465-1466` |
| TSID | time series ID, internal series id | value | "VictoriaMetrics identifies time series by `TSID` (time series ID) … the TSID is never exposed to the clients, i.e. it is for internal use only." | `docs/vm/README.md:1522-1528` |
| IndexDB | `indexDB`, `indexdb`, inverted index | entity | "VictoriaMetrics maintains an **inverted index** (known as `indexDB`) that enables searching the raw samples by metric name, label name, and label value … Every data partition has its own indexDB." | `docs/vm/README.md:1530-1533` |
| global index / per-day index | partition index, per-partition index | value | "Global index. Entries in this index are created only once per partition" / "Per-day index. This index stores entries for the same data as the global index, with the date included in each entry." | `docs/vm/README.md:1537-1541`; "per-partition index" `docs/vm/changelog/CHANGELOG.md:1426` |
| background merge | merges, compaction | operation | "`Parts` are periodically merged into bigger parts in background." | `docs/vm/README.md:1475`; `:720-721` |
| forced merge | `/internal/force_merge` | operation | "The user can **force** compaction on the specified per-month partition" | `docs/vm/README.md:724` |
| forced flush | `/internal/force_flush` | operation | "This endpoint converts in-memory buffers containing recently ingested samples into searchable data blocks." | `docs/vm/README.md:740` |
| snapshot | instant snapshot | entity | "Snapshots consist of a mix of hard-links and soft-links to various files and directories inside `-storageDataPath`." | `docs/vm/README.md:633,644` |
| deduplication | de-duplication, dedup, `-dedup.minScrapeInterval` | operation | "VictoriaMetrics leaves a single raw sample with the biggest timestamp for each time series per each `-dedup.minScrapeInterval` discrete interval" | `docs/vm/README.md:1386-1388` |
| downsampling | multi-level downsampling (Enterprise) | operation | "…instructs leaving the last sample per each `interval` for time series samples older than the `offset`." | `docs/vm/README.md:1682-1684` |
| retention | `-retentionPeriod`, retention period | policy | "Retention is configured with the `-retentionPeriod` command-line flag" … "The default retention period is one month" | `docs/vm/README.md:1564-1567` |
| future retention | `-futureRetention` | policy | "By default, VictoriaMetrics doesn't accept samples with timestamps bigger than `now+2d`" | `docs/vm/README.md:1590-1591` |
| max backfill age | `-maxBackfillAge` | policy | "If you need rejecting samples with historical timestamps older than the specified duration, then specify the desired duration via the `-maxBackfillAge` command-line flag." | `docs/vm/README.md:1604-1605` |
| retention filters | multiple retentions (Enterprise) | policy | "…which allow configuring multiple retentions for distinct sets of time series matching the configured series filters" | `docs/vm/README.md:1635-1636` |
| data updates | — | policy | "VictoriaMetrics doesn't support updating already existing sample values to new ones at storage level." | `docs/vm/README.md:2486` |
| series update | update, revision label, `merge_latest_label` (Enterprise) | entity | "An update is a regular time series with the same labels as the original series plus an extra revision label with an integer value." | `docs/vm/README.md:2497-2498` |
| delete series | delete API, `delete_series` | operation | "Delete API doesn't support the deletion of specific time ranges, the series can only be deleted completely." | `docs/vm/README.md:683-685` |
| cardinality limiter | `-storage.maxHourlySeries`, `-storage.maxDailySeries` | policy | "By default, VictoriaMetrics doesn't limit the number of stored time series. The limit can be enforced by setting the following command-line flags" | `docs/vm/README.md:2173-2176` |
| resource usage limits | `-search.max*` limits | policy | "Some workloads may need fine-grained resource usage limits." | `docs/vm/README.md:1183` |
| backup | full, incremental, smart backups | entity | "`vmbackup` creates backups of VictoriaMetrics data to protect against hardware failures and accidental data loss." / "Incremental backups are performed if `-dst` points to an already existing backup." | `docs/vm/vmbackup.md:17,114,122` |

### Cluster and tenancy

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| single-node / cluster | vmsingle, VictoriaMetrics cluster | thesis | "It is recommended to use the single-node version for ingestion rates lower than a million data points per second." | `docs/vm/Cluster-VictoriaMetrics.md:42-45` |
| vmstorage / vminsert / vmselect | storage node, `-storageNode` | role | "`vmstorage` - stores the raw data …"; "`vminsert` - accepts the ingested data and spreads it among `vmstorage` nodes according to consistent hashing over metric name and all its labels"; "`vmselect` - performs incoming queries by fetching the needed data from all the configured `vmstorage` nodes" | `docs/vm/Cluster-VictoriaMetrics.md:52-54` |
| shared nothing architecture | — | thesis | "`vmstorage` nodes don't know about each other, don't communicate with each other and don't share any data." | `docs/vm/Cluster-VictoriaMetrics.md:57-58` |
| tenant | multi-tenancy, multitenancy, namespace; `accountID`, `projectID`, `accountID:projectID`; `AccountID`/`ProjectID` headers; `vm_account_id`/`vm_project_id` labels | entity | "VictoriaMetrics cluster supports multiple isolated tenants (aka namespaces). Tenants are identified by `accountID` or `accountID:projectID`" / "Each `accountID` and `projectID` is identified by an arbitrary 32-bit integer in the range `[0 .. 2^32)`." | `docs/vm/Cluster-VictoriaMetrics.md:453-454,459`; labels `:510`; URL `:610-611` |
| multitenant endpoint | `/insert/multitenant/`, `/select/multitenant/`, `AccountID: multitenant` | operation | "`vminsert` can accept data from multiple tenants via special `multitenant` endpoints" | `docs/vm/Cluster-VictoriaMetrics.md:516-520,545` |
| replication | `-replicationFactor=N` | policy | "This instructs `vminsert` to store `N` copies for every ingested sample on `N` distinct `vmstorage` nodes." | `docs/vm/Cluster-VictoriaMetrics.md:348-349` |
| vmstorage group | `groupName`, `-globalReplicationFactor` | entity | "`vmselect` can be configured to query multiple distinct groups of `vmstorage` nodes with individual `-replicationFactor` per each group." | `docs/vm/Cluster-VictoriaMetrics.md:197` |
| re-routing | rerouting, slowness-based re-routing | operation | "`vminsert` re-routes newly ingested data from unavailable `vmstorage` nodes to remaining healthy `vmstorage` nodes." | `docs/vm/Cluster-VictoriaMetrics.md:137-138` |
| readonly mode | read-only mode, `vm_storage_is_read_only` | state | "`vmstorage` nodes automatically switch to readonly mode when the directory pointed by `-storageDataPath` contains less than `-storage.minFreeDiskSpaceBytes` of free space." | `docs/vm/Cluster-VictoriaMetrics.md:806-807` |
| rebalancing | re-balancing | operation | "The automatic re-balancing is the process of moving data between `vmstorage` nodes, so every node eventually contains the same amount of data." | `docs/vm/FAQ.md:522`; `docs/vm/Cluster-VictoriaMetrics.md:823-826` |
| high availability | HA, HA pair | policy | "The database is considered highly available if it continues accepting new data and processing incoming queries when some of its components are temporarily unavailable." / "Two **identically configured** vmagent instances or clusters are usually called an HA pair." | `docs/vm/Cluster-VictoriaMetrics.md:327`; `docs/vm/vmagent.md:981` |
| per-tenant statistic | `vm_tenant_*` (Enterprise) | measure | "VictoriaMetrics cluster for enterprise provides various metrics and statistics usage per tenant" | `docs/vm/PerTenantStatistic.md:24` |

### vmagent

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| vmagent | agent | role | "Vmagent is a lightweight agent whose main purpose is to collect, filter, relabel, and deliver metrics to VictoriaMetrics." | `docs/vm/keyConcepts/keyConcepts.md:455-456` |
| remote storage | `-remoteWrite.url`, remote write destination | role | "`vmagent` replicates the collected metrics among multiple remote storage instances configured via `-remoteWrite.url` args." | `docs/vm/vmagent.md:141` |
| on-disk persistence | persistent queue, file-based queue, pending data, replication queue | entity | "`vmagent` stores pending data that cannot be sent to the configured remote storage systems in a timely manner." / "Each `--remoteWrite.url` creates its own replication queue." | `docs/vm/vmagent.md:1048`; `docs/vm/README.md:1292` |
| sharding | `-remoteWrite.shardByURL`, `shardByURLReplicas` | operation | "…then `vmagent` spreads the outgoing time series evenly among all the remote storage systems listed in `-remoteWrite.url`." | `docs/vm/vmagent.md:161-163` |
| vmagent cluster | horizontal scaling, `-promscrape.cluster.*` | entity | "…scrape targets can be split among multiple `vmagent` instances (aka `vmagent` horizontal scaling, sharding, and clustering)." | `docs/vm/vmagent.md:919` |
| life of a sample | pipeline | value | "vmagent supports limiting, relabeling, deduplication, and stream aggregation for all metric samples, scraped or pushed." | `docs/vm/vmagent.md:315-316` (diagram `:321-344`) |
| Monitoring Data eXchange | MDX | policy | "…allows `vmagent` to forward only VictoriaMetrics metrics to selected `-remoteWrite.url` destinations while dropping metrics from non-VictoriaMetrics services." | `docs/vm/vmagent.md:279` |

### vmalert

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| group | rule group | entity | "Each group has the following attributes" (`name`, `interval`, `eval_offset`, `limit`, `concurrency`, `type`, `params`, `labels`, `rules`) | `docs/vm/vmalert.md:116-210` |
| rule | alerting rule, recording rule | entity | "There are two types of Rules" | `docs/vm/vmalert.md:221-229` |
| alerting rule | `alert`, `expr`, `for`, `keep_firing_for` | entity | "Alerting rules allow defining alert conditions via `expr` field and to send notifications to Alertmanager if execution result is not empty" | `docs/vm/vmalert.md:224-225` |
| recording rule | `record` | entity | "Recording rules are used to precompute frequently needed or computationally expensive expressions and save their result as a new set of time series" | `docs/vm/vmalert.md:227-229` |
| alert | alerts; states `inactive`, `pending`, `firing` | entity | "Alerts are considered firing once they have been returned for this long. Alerts which have not yet been fired for long enough are considered pending." | `docs/vm/vmalert.md:246-247`; `inactive` `:1051` |
| alert state persistence | `ALERTS`, `ALERTS_FOR_STATE` | value | "`vmalert` will persist alerts state to the configured address in the form of time series `ALERTS` and `ALERTS_FOR_STATE`" | `docs/vm/vmalert.md:438-440` |
| datasource / notifier | `-datasource.url`, `-notifier.url`, Alertmanager | role | "`vmalert` executes a list of the given alerting or recording rules against configured `-datasource.url`. For sending alerting notifications `vmalert` relies on Alertmanager" | `docs/vm/vmalert.md:17-20` |
| replay | rules backfilling | operation | "vmalert supports alerting and recording rules backfilling (aka `replay`)." | `docs/vm/vmalert.md:868` |
| flapping alerts | — | state | "Transient alerts, that change state from inactive to firing too frequently, called **flapping alerts**." | `docs/vm/vmalert.md:1148` |
| never-firing alerts | — | state | "vmalert can detect if alert's expression doesn't match any time series in runtime." | `docs/vm/vmalert.md:1170` |
| data delay | `-rule.evalDelay` | event | "Data delay is one of the most common problems when running rules." | `docs/vm/vmalert.md:1100,1117` |

### vmauth

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| vmauth | auth proxy | role | "`vmauth` is an HTTP proxy, which can authorize, route, and load balance requests across VictoriaMetrics components or any other HTTP backends." | `docs/vm/vmauth.md:16` |
| user / unauthorized_user | `users`, `username`, `bearer_token`, `auth_token`, `jwt` | role | "An arbitrary number of usernames may be put here. It is possible to set multiple identical usernames with different passwords." | `docs/vm/vmauth.md:1566-1568`; `unauthorized_user` `:67` |
| authorization mechanisms | Basic Auth, Bearer, JWT, mTLS | policy | "`vmauth` supports the following authorization mechanisms" | `docs/vm/vmauth.md:920-927` |
| routing | `url_map`, `src_paths`, `src_hosts`, `src_query_args`, `src_headers`, `default_url` | operation | "`vmauth` can proxy requests to different backends depending on the following parts of the HTTP request" | `docs/vm/vmauth.md:933-939` |
| load balancing | `url_prefix` list, least-loaded round-robin | operation | "…`vmauth` spreads requests among the specified URLs using the least-loaded round-robin policy." | `docs/vm/vmauth.md:1110` |

### Stream aggregation

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| stream aggregation | streaming aggregation, `-streamAggr.config`, `-remoteWrite.streamAggr.config` | operation | "It can calculate aggregates on ingested samples before they're sent to remote destination" | `docs/vm/stream-aggregation/README.md:24` |
| aggregation config | `match`, `interval`, `outputs`, `by`, `without`, `dedup_interval`, `staleness_interval` | entity | "The file can contain multiple aggregation configs. The aggregation is performed independently per each specified config entry." | `docs/vm/stream-aggregation/configuration.md:51-187,189-190` |
| aggregation outputs | `total`, `increase`, `rate_sum`, … | value | "Below are aggregation functions that can be put in the `outputs` list" | `docs/vm/stream-aggregation/configuration.md:216-236` |
| output metric name | `<metric_name>:<interval>[_by_..][_without_..]_<output>` | value | "Output metric names for stream aggregation are constructed according to the following pattern" | `docs/vm/stream-aggregation/README.md:507-510` |
| keepInput / dropInput | `-streamAggr.keepInput`, `-streamAggr.dropInput` | policy | "By default, the following data is written to the storage when stream aggregation is enabled: the aggregated samples; the raw input samples, which didn't match any `match` option" | `docs/vm/stream-aggregation/configuration.md:26-40` |
| aggregation windows | `enable_windows` | value | "In this mode, samples are assigned to aggregation intervals by their timestamps, and the current and the previous intervals are aggregated separately." | `docs/vm/stream-aggregation/README.md:676-677` |

### Positioning and product

| term | variants | kind | definition (quoted) | source |
|---|---|---|---|---|
| Enterprise | enterprise version, clients, customers | thesis | "Enterprise value": "Multiple retentions …" / "Downsampling …" | `README.md:66-67` (inventory); `docs/vm/goals.md:63` |
| backwards compatibility | — | policy | "Simplifying usage of VictoriaMetrics products without breaking backwards compatibility" | `docs/vm/goals.md:23`; non-goal `:35` |

## Lifecycles

### L1. Time series `[E]` (partial)

1. **Created** implicitly by the first sample: "VictoriaMetrics data model is schemaless … The user is free to add or change ingested metrics anytime." (`docs/vm/keyConcepts/keyConcepts.md:42-44`). The documents do not name a "created" state. The cardinality limiter counts series "added" (`docs/vm/README.md:2175`).
2. **Active**: "received at least a single sample during the last hour" (`docs/vm/FAQ.md:375`).
3. **Rejected at creation** when a cardinality limit is reached: "If any of these limits is reached, then incoming samples for new time series are dropped." (`docs/vm/README.md:2178`).
4. **Updated** only at query time (Enterprise): "Each update replaces the original samples from its first through last timestamp with the update's samples" (`docs/vm/README.md:2505`). There is no storage-level update (`:2486`).
5. **Deleted** by an operator through the delete API, whole series only (`docs/vm/README.md:683-685`):
   - space is freed during later background merges (`:686-687`);
   - "VictoriaMetrics doesn't delete entries from IndexDB for the deleted time series" (`:713`).
6. **Expired** by retention: its partition is dropped (L3).

Missing transitions `[U]`:
- whether a deleted series can be "re-created" by new samples. One CHANGELOG bugfix implies it can: "correctly re-ingest deleted timeseries" (`docs/vm/changelog/CHANGELOG.md:56`). The rule itself is not stated.
- what "inactive" (not active) means for limits other than the hourly limiter.

### L2. Raw sample (write path) `[E]`

1. **Accepted**, if `1970-01-02T00:00:00.000Z` ≤ timestamp ≤ `now + futureRetention` (default `now+2d`), and not older than `-maxBackfillAge` when that is set (`docs/vm/README.md:1586-1591,1600,1603-1607`).
2. **Buffered** in memory: "for up to a second" (`docs/vm/README.md:1447`) or "for up to a few seconds" (`docs/vm/keyConcepts/keyConcepts.md:767`; see conflict C9). Buffered samples are "invisible in query results" (`docs/vm/keyConcepts/keyConcepts.md:768`).
3. **Searchable** once written to an in-memory part (`docs/vm/README.md:1447-1448`), or after a forced flush (`:740`).
4. **Hidden** while still inside `-search.latencyOffset` (default 30s) (`docs/vm/keyConcepts/keyConcepts.md:748-750`).
5. **Persisted** to a disk part (`docs/vm/README.md:1448-1452`).
6. **Merged**. During merges it may be deduplicated or downsampled (`docs/vm/README.md:1480,1422,1725`).
7. **Deleted** when its part is "fully outside the configured retention" (`docs/vm/README.md:1574`).

### L3. Partition (per month) and part `[E]`

**Part**
- A new part is "atomically registered in the `parts.json` file … after it is fully written and fsynced" (`docs/vm/README.md:1487-1488`).
- "incompletely written `parts` are automatically deleted on the next VictoriaMetrics start" (`:1490-1491`).
- Merge is all-or-nothing (`:1492-1493`).
- Corrupted part: the process panics. Parts "need to be deleted or restored from backups" (`:1497-1500`).

**Partition**
- receives data and is merged;
- "Partitions that don't receive new data will eventually stop being merged" (`docs/vm/README.md:722`);
- can be force-merged (`:724`);
- "Data partitions outside the configured retention are deleted on the first day of the new month" (`:1570`);
- its indexDB "is dropped along with it" (`:1553`).

Missing `[U]`: the documents do not state when a partition is created, beyond "per-month".

### L4. Snapshot `[E]`

1. **Create** (`POST /snapshot/create`, `docs/vm/README.md:632`).
2. **List** (`:655`).
3. **Delete**:
   - one snapshot or all (`:659-662`);
   - or automatically by age with `-snapshotsMaxAge` (`:676`), whose default became `3d` in v1.122.0 (`docs/vm/changelog/CHANGELOG_2025.md:467`).
4. **Restore**: stop, `vmrestore`, start (`docs/vm/README.md:666-669`).

### L5. Alert (vmalert) `[E]`, partial

States: `inactive` → `pending` → `firing`.
- An alerting rule with 0 series is "in inactive state" (`docs/vm/vmalert.md:1051`).
- `pending` until `for` elapses; `firing` after (`:246-249`).
- "Alerts with `for: 0` (or not set) fire **immediately**" (`:1081`).

Transitions and guards:
- "If evaluation returns error (i.e. datasource is unavailable), alert state doesn't change. If at least one evaluation returns no data, then alert's `for` state resets." (`:1084-1085`)
- `keep_firing_for`: "Alert will continue firing for this long even when the alerting expression no longer has results." (`:252`)
- State is tracked per series: "the alert will remain active **only for B**" (`:1090-1091`).
- Persisted on each evaluation as `ALERTS`/`ALERTS_FOR_STATE` (`:438-442`).
- Restored "only once when `vmalert` process starts, and only for the configured rules" (`:444-445`).

Missing `[U]`: the reviewed text never names a `resolved` / `inactive-after-firing` transition. Only "delay alert resolution" appears (`:253`). The Alertmanager notification on resolution is not described.

### L6. vmstorage node `[E]`

- **Writable ↔ readonly** by free disk space. vminsert stops sending to it and re-routes (`docs/vm/Cluster-VictoriaMetrics.md:806-811`).
- **Unavailable**: data is re-routed, queries are partial (`:137-146`).
- **Added**: "Start new `vmstorage` node with the same `-retentionPeriod` as existing nodes", then restart vmselect, then vminsert (`:412-414`). Historical data is not moved (`:824-826`).
- **Removed**:
  - drop it from vminsert first, keep it in vmselect;
  - keep it until retention passes or migrate its data;
  - only then remove it from vmselect (`:424-448`).

### L7. Tenant `[E]`, partial

- **Created**: "Tenants are automatically created when the first data point is written into the given tenant." (`docs/vm/Cluster-VictoriaMetrics.md:465`)
- **Listed** on a time range (`:682-684`).

Missing `[U]`: the documents state no deletion or deactivation of a tenant. The tenant's data presumably ends with retention, but that is not stated as a tenant lifecycle.

### L8. vmagent pending data (per `-remoteWrite.url` queue) `[E]`

1. In-memory.
2. On-disk queue at `-remoteWrite.tmpDataPath` "until this data is sent … or until the folder becomes full" (`docs/vm/vmagent.md:1049-1050`).
3. Oldest data dropped when `-remoteWrite.maxDiskUsagePerURL` is reached (`:1052-1053`).
4. Sent in FIFO order (`:1127-1128`), unless `-remoteWrite.inmemoryQueues` is set (`:1133-1135`).

With `-remoteWrite.disableOnDiskQueue`, the pending data is rejected (429) or dropped instead (`:1159-1173`).

### L9. Scrape target `[E]`

- Discovered.
- Relabeled. Status `UP`, `DOWN` or `DROPPED` "with the reason why the target has been dropped" (`docs/vm/vmagent.md:950`).
- Stale markers are sent when the target becomes unavailable or is removed (`:845-846`).
- Per-target series limiter: "resets every 24 hours" (`:1216`).

### L10. Stream aggregation state `[E]`

- State is "held in the process memory and will be lost on process restart" (`docs/vm/stream-aggregation/README.md:34`).
- Results are flushed "once per `interval`" (`docs/vm/stream-aggregation/configuration.md:210-211`).
- Per-series last value is dropped after `staleness_interval` with no new samples (`docs/vm/stream-aggregation/README.md:728-729`).
- First intervals can be ignored after start (`:463-471`).
- On config reload only changed configs restart. Unchanged configs "keep their aggregation state" (`docs/vm/stream-aggregation/configuration.md:205-206`).

## Rules

All rules are `[E]`: quoted, with a location. Scope (entity or policy) is `[I]`. Rules about Enterprise-only features are marked **(Ent)**; the inventory says their code is not in this tree.

### Data model and ingestion

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R1 | "VictoriaMetrics limits the number of labels per measurement to `40` and drops other labels." | label, measurement | policy | `docs/vm/keyConcepts/keyConcepts.md:345` |
| R2 | "By default, VictoriaMetrics limits label values to 4KiB." | label value | policy | `docs/vm/keyConcepts/keyConcepts.md:351` |
| R3 | "If it is missing, then the current timestamp is used when storing the sample" | raw sample, timestamp | entity (sample) | `docs/vm/keyConcepts/keyConcepts.md:99-100` |
| R4 | "If the value has more than 12 significant decimal digits, then the less significant digits can be lost" | value | entity | `docs/vm/keyConcepts/keyConcepts.md:86` |
| R5 | "VictoriaMetrics does not support samples with negative timestamps … It therefore rejects samples with timestamps before `1970-01-02T00:00:00.000Z`." | raw sample, timestamp | policy | `docs/vm/README.md:1586-1588`; `:42` |
| R6 | "By default, VictoriaMetrics doesn't accept samples with timestamps bigger than `now+2d`" … "This flag accepts values starting from `2d`." | raw sample, future retention | policy | `docs/vm/README.md:1590-1592` |
| R7 | "VictoriaMetrics does not support stamples after `2262-03-31T23:59:59.999Z`." | raw sample | policy | `docs/vm/README.md:1600-1601` |
| R8 | "`-maxBackfillAge` cannot exceed the configured `-retentionPeriod` - bigger values are automatically clamped to `-retentionPeriod`." | backfill, retention | policy | `docs/vm/README.md:1607` |
| R9 | "Only make sure that backfilled data is within of the configured retention period." | backfilling, retention | policy | `docs/vm/README.md:2469` |
| R10 | "It stores all the ingested data points for the same time series with identical timestamps." (no storage-level update) | raw sample, time series | policy | `docs/vm/README.md:2486-2487` |
| R11 | "If any of these limits is reached, then incoming samples for new time series are dropped." / "These limits are approximate … (usually less than 1%)." | cardinality limiter, time series | policy | `docs/vm/README.md:2178,2202` |
| R12 | "Note that these limits are set and applied individually per each `vmstorage` node in the cluster." | cardinality limiter, vmstorage | policy | `docs/vm/Cluster-VictoriaMetrics.md:1141` |

### Storage, merges, deletion

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R13 | "Thanks to this algorithm, storage never contains partially created parts" / "`parts` are either fully merged into a new `part` or fail to merge, leaving the source `parts` untouched." | part, merge | entity (part) | `docs/vm/README.md:1489,1492-1493` |
| R14 | "Process will intentionally panic when this happens" (on detected corruption) | part, block | policy | `docs/vm/README.md:1497` |
| R15 | "VictoriaMetrics does not merge parts if their combined size exceeds the available free disk space." | part, merge | policy | `docs/vm/README.md:1505` |
| R16 | "Each `block` contains up to 8K raw samples, which belong to a single time series. Raw samples in each block are sorted by `timestamp`." | block, raw sample | entity (block) | `docs/vm/README.md:1465-1467` |
| R17 | "the TSID is never exposed to the clients, i.e. it is for internal use only." | TSID | policy | `docs/vm/README.md:1527-1528` |
| R18 | "The flag must be set only once and on a fresh deployment. The flag must not change during the deployment's lifetime or else some or all of historical data will not be searchable." (`-disablePerDayIndex`) | IndexDB, global/per-day index | policy | `docs/vm/README.md:1548-1551`; restated `docs/vm/changelog/CHANGELOG.md:33` |
| R19 | "Delete API doesn't support the deletion of specific time ranges, the series can only be deleted completely." | delete series, time series | entity (time series) | `docs/vm/README.md:685` |
| R20 | "Note that handler accepts only HTTP POST method." (delete_series). Generalised in tip: "state-changing HTTP endpoints … no longer accept `GET` requests. Use `POST` instead." | delete, snapshot, force merge | policy | `docs/vm/README.md:698`; `docs/vm/changelog/CHANGELOG.md:29,35` |
| R21 | "Note that VictoriaMetrics doesn't delete entries from IndexDB for the deleted time series." | delete, IndexDB | policy | `docs/vm/README.md:713` |
| R22 | `-search.maxDeleteSeries` "limits the number of unique time series that can be deleted by a single … call." | delete | policy | `docs/vm/README.md:1226-1229` |
| R23 | "Do not delete subdirectories inside `<-storageDataPath>/snapshots` with `rm` or similar commands" / "Do not copy subdirectories … with `cp`, `rsync`" | snapshot | entity (snapshot) | `docs/vm/README.md:648,650` |

### Retention and downsampling

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R24 | "The **minimum retention** period is 24h or 1d." / "If the time unit is not specified, a month (31 days) is assumed." | retention | policy | `docs/vm/README.md:1565,1567` |
| R25 | "Data partitions outside the configured retention are deleted on the first day of the new month." / "a data part can be deleted only **when fully outside the configured retention**." | partition, part, retention | policy | `docs/vm/README.md:1570,1574` |
| R26 | "The maximum disk space usage for a given `-retentionPeriod` is going to be (`-retentionPeriod` + 1) months." | retention, partition | policy | `docs/vm/README.md:1579` |
| R27 | "VictoriaMetrics does not support indefinite retention" | retention | policy | `docs/vm/README.md:1585` |
| R28 | "Community version of VictoriaMetrics supports only a single retention" | retention, Enterprise | policy | `docs/vm/README.md:1620` |
| R29 | **(Ent)** "The `duration` of the `-retentionFilter` must be lower or equal to -retentionPeriod flag value." … "If series matches multiple configured retention filters, then the smallest retention is applied." | retention filter, time series | policy | `docs/vm/README.md:1640-1642` (see conflict C5) |
| R30 | **(Ent)** "If the tenant doesn't match specified `-retentionFilter` options, then the global `-retentionPeriod` is used for it." | retention filter, tenant | policy | `docs/vm/Cluster-VictoriaMetrics.md:1001` |
| R31 | **(Ent)** "The `offset` must be a multiple of `interval`." / "intervals of `-downsampling.period` for a single filter must be multiples of each other" / "value of `-dedup.minScrapeInterval` … must also be multiple of `-downsampling.period` intervals." | downsampling, dedup | policy | `docs/vm/README.md:1684,1735-1737` |
| R32 | **(Ent)** "If the time series doesn't match any `filter`, then it isn't downsampled. If the time series matches multiple filters, then the downsampling for the first matching `filter` is applied." | downsampling, time series | policy | `docs/vm/README.md:1699-1700` (see conflict C4) |
| R33 | **(Ent)** "`-downsampling.period=0s:interval` or `-downsampling.period=filter:0s:0s` cannot be used with deduplication simultaneously as they could conflict." | downsampling, dedup | policy | `docs/vm/README.md:1706` |
| R34 | **(Ent)** "It cannot be performed if there is not enough of free disk space or if vmstorage is in read-only mode." | downsampling, readonly mode | policy | `docs/vm/README.md:1726` |
| R35 | **(Ent)** "The same flag value must be passed to both `vmstorage` and `vmselect` nodes." (`-downsampling.period`) | downsampling, cluster | policy | `docs/vm/Cluster-VictoriaMetrics.md:1042` |
| R36 | **(Ent)** "The revision label value must be an integer. Otherwise, the query fails with an error." / "Updates without the original series … are ignored." / "Updates are applied to the original series in ascending order of revision label values." | series update | entity (series update) | `docs/vm/README.md:2504-2509` |

### Deduplication

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R37 | "VictoriaMetrics leaves a single raw sample with the biggest timestamp for each time series per each `-dedup.minScrapeInterval` discrete interval" | dedup, raw sample | policy | `docs/vm/README.md:1386-1388` |
| R38 | "If multiple raw samples have **the same timestamp** … then the sample with **the biggest value** is kept. Numerical values are preferred over stale markers." | dedup | policy | `docs/vm/README.md:1393-1395` |
| R39 | "…labels of raw samples should be identical in order to be deduplicated." / HA instances "must have **identical** `external_labels`" | dedup, HA pair | policy | `docs/vm/README.md:1397,1410` |
| R40 | "VictoriaMetrics stores all the ingested samples to disk even if `-dedup.minScrapeInterval` command-line flag is set. The ingested samples are de-duplicated during background merges and during query execution." | dedup, merge | policy | `docs/vm/README.md:1421-1422` |
| R41 | "`-dedup.minScrapeInterval=1ms` command-line flag must be passed to `vmselect` nodes when the replication is enabled" | dedup, replication | policy | `docs/vm/Cluster-VictoriaMetrics.md:357` |
| R42 | "…deduplication can't be guaranteed when samples and sample duplicates for the same time series end up on different `vmstorage` nodes." | dedup, cluster | policy | `docs/vm/Cluster-VictoriaMetrics.md:963-965` |
| R43 | "If both downsampling and deduplication are enabled, then deduplication is replaced by zero-offset downsampling." | dedup, downsampling | policy | `docs/vm/FAQ.md:508` |
| R44 | "If multiple `vmagent` instances scrape the same target, data deduplication must be enabled for the remote storage" / "When running HA pairs, deduplication must be configured on the VictoriaMetrics side" | dedup, vmagent cluster, HA pair | policy | `docs/vm/vmagent.md:962,983-984` |

### Query

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R45 | "Each returned series contains exactly one `(timestamp, value)` entry" (instant query) | instant query | entity | `docs/vm/keyConcepts/keyConcepts.md:509` |
| R46 | "`end` is included only when it equals to `start+N*step`." / "If the `step` isn't set, then it defaults to `5m`" | range query | entity | `docs/vm/keyConcepts/keyConcepts.md:601-602` |
| R47 | "`rate()` must be applied only to counters. The result of applying the `rate()` to gauge is undefined." | rate, counter, gauge | policy | `docs/vm/keyConcepts/keyConcepts.md:953` |
| R48 | "If there are no matches, then the time series is dropped from the result." (binary operations) | time series, matching | policy | `docs/vm/keyConcepts/keyConcepts.md:886-887` |
| R49 | "-search.maxMemoryPerQuery … Queries, which need more memory, are rejected." / "-search.maxQueryDuration … If the query takes longer than the given duration, then it is canceled." | resource limits, query | policy | `docs/vm/README.md:1188,1195` |
| R50 | "The limit can be overridden to a smaller value by passing `timeout` GET parameter." | query timeout | policy | `docs/vm/README.md:1197` |
| R51 | "`vmselect` doesn't serve partial responses for API handlers returning raw datapoints, since users usually expect this data is always complete." | partial response, raw sample | policy | `docs/vm/Cluster-VictoriaMetrics.md:157-158` |
| R52 | "If you prefer consistency over availability, then run `vmselect` nodes with `-search.denyPartialResponse` … `vmselect` returns an error if at least a single `vmstorage` node is unavailable." | partial response | policy | `docs/vm/Cluster-VictoriaMetrics.md:147-148` |
| R53 | "This cache may work incorrectly when ingesting historical data" / "Single-node VictoriaMetrics automatically resets response cache when samples with timestamps older than `now - search.cacheTimestampOffset` are ingested to it." | rollup result cache, backfilling | policy | `docs/vm/README.md:2383,2481-2482` |
| R54 | "Multiple `extra_label` and `extra_filters` args are merged with `AND` logic … a tenant is selected only if it matches all of them." | extra_label, extra_filters, tenant | policy | `docs/vm/Cluster-VictoriaMetrics.md:591`; `docs/vm/changelog/CHANGELOG.md:31,37` |
| R55 | "It is expected that the `extra_label` query args are automatically set by auth proxy sitting in front of VictoriaMetrics." | extra_label, vmauth | policy | `docs/vm/README.md:471` |

### Cluster, tenancy, replication

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R56 | "VictoriaMetrics cluster architecture prioritizes availability over data consistency." | cluster | policy | `docs/vm/Cluster-VictoriaMetrics.md:107` |
| R57 | "At least a single `vminsert` / `vmselect` / `vmstorage` node must remain available" (three conditions) | cluster availability | policy | `docs/vm/Cluster-VictoriaMetrics.md:116,121,128` |
| R58 | "This guarantees that all the stored data remains available for querying if up to `N-1` `vmstorage` nodes are unavailable." | replication | policy | `docs/vm/Cluster-VictoriaMetrics.md:349` |
| R59 | "The cluster must contain at least `2*N-1` `vmstorage` nodes, where `N` is replication factor" | replication, vmstorage | policy | `docs/vm/Cluster-VictoriaMetrics.md:354-355` |
| R60 | "The only rule is that every `vmstorage` group must have an unique name." | vmstorage group | entity | `docs/vm/Cluster-VictoriaMetrics.md:199` |
| R61 | "every `vmstorage` node must have a dedicated data storage" / "must listen for a distinct tcp address" | vmstorage | entity | `docs/vm/Cluster-VictoriaMetrics.md:101-103` |
| R62 | "Each `accountID` and `projectID` is identified by an arbitrary 32-bit integer in the range `[0 .. 2^32)`. If `projectID` is missing, then it is automatically assigned to `0`." | tenant | entity (tenant) | `docs/vm/Cluster-VictoriaMetrics.md:459-460` |
| R63 | "Tenants are automatically created when the first data point is written into the given tenant." | tenant | entity (tenant) | `docs/vm/Cluster-VictoriaMetrics.md:465` |
| R64 | "…other information about tenants such as auth tokens, tenant names, limits, accounting, etc. is stored in a separate relational database. This database must be managed by a separate service sitting in front of VictoriaMetrics cluster" | tenant, vmauth | policy | `docs/vm/Cluster-VictoriaMetrics.md:460-463` |
| R65 | "If `vm_account_id` or `vm_project_id` labels are missing or invalid, then the corresponding `accountID` and `projectID` are set to 0. These labels are automatically removed from samples before forwarding them to `vmstorage`." | multitenant endpoint, tenant labels | policy | `docs/vm/Cluster-VictoriaMetrics.md:521-522` |
| R66 | "The `vm_account_id` and `vm_project_id` labels are extracted after applying the relabeling set via `-relabelConfig`" | tenant labels, relabeling | policy | `docs/vm/Cluster-VictoriaMetrics.md:533-534` |
| R67 | "When simplified path … is used and headers `AccountID`, `ProjectID` are missing, then IDs are set to `0:0` as default. If tenant IDs are specified in URL, then headers are ignored." | tenant, headers | policy | `docs/vm/Cluster-VictoriaMetrics.md:503-504` |
| R68 | "It is recommended restricting access to `multitenant` endpoints only to trusted sources, since untrusted source may break per-tenant data … or get access to data of arbitrary tenants." | multitenant endpoint | policy | `docs/vm/Cluster-VictoriaMetrics.md:597-598` |
| R69 | "Single-node VictoriaMetrics does not support multitenancy as cluster version does." / "Multitenancy via labels requires all ingested data to have a label set that would uniquely identify the tenant." | tenant (single-node emulation) | policy | `docs/vm/README.md:1751,1754` |
| R70 | "VictoriaMetrics doesn't rebalance data between `vmstorage` nodes when new `vmstorage` nodes are added" / "VictoriaMetrics doesn't restore replication factor when some of `vmstorage` nodes are removed" | rebalancing, replication | policy | `docs/vm/FAQ.md:518,546-547` |
| R71 | "Start new `vmstorage` node with the same `-retentionPeriod` as existing nodes in the cluster." | vmstorage, retention | policy | `docs/vm/Cluster-VictoriaMetrics.md:412` |
| R72 | "`vminsert` nodes stop sending data to such nodes and start re-routing" (readonly) | readonly mode, re-routing | policy | `docs/vm/Cluster-VictoriaMetrics.md:807-808` |
| R73 | "Slowness re-routing is automatically disabled when `-replicationFactor` is greater than 1." | re-routing, replication | policy | `docs/vm/changelog/CHANGELOG.md:318` |
| R74 | "The `start` and `end` query args must be specified together. If both are missing, then only the tenants for the current day are returned." | tenant listing | policy | `docs/vm/Cluster-VictoriaMetrics.md:683`; `docs/vm/changelog/CHANGELOG.md:139` |

### vmagent

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R75 | "When this limit is reached, `vmagent` drops the oldest data from disk in order to save newly ingested data." | persistent queue | entity (queue) | `docs/vm/vmagent.md:1052-1053` |
| R76 | "If data has been written to the on-disk queue, it must be flushed to the remote storage before newly ingested data can be forwarded there." | persistent queue | entity (queue) | `docs/vm/vmagent.md:1127-1128` |
| R77 | "Samples for the same time series are routed to the same remote storage system if the `-remoteWrite.shardByURL` flag is specified." | sharding, time series | policy | `docs/vm/vmagent.md:170` |
| R78 | "Command-line flags `-remoteWrite.shardByURL.labels` and `-remoteWrite.shardByURL.ignoreLabels` are mutually exclusive." | sharding | policy | `docs/vm/vmagent.md:196` |
| R79 | "Each `vmagent` instance in the cluster must use identical `-promscrape.config` files with distinct `-promscrape.cluster.memberNum` values in the range `0 ... N-1`" | vmagent cluster | policy | `docs/vm/vmagent.md:921-922` |
| R80 | "By default, each scrape target is scraped only by a single `vmagent` instance in the cluster." | scrape target, vmagent cluster | policy | `docs/vm/vmagent.md:939` |
| R81 | "Once a target reaches the limit, vmagent drops samples for new series and keeps scraping series it has already seen since the last reset." | series limit, scrape target | entity (target) | `docs/vm/vmagent.md:1216-1217` |
| R82 | "If any of these limits are reached, then samples for the new time series are dropped instead of being sent to remote storage systems." / "These limits are applied globally, before workload is aggregated, replicated or sharded." | vmagent cardinality limiter | policy | `docs/vm/vmagent.md:1280,1248` |
| R83 | "…`vmagent` may send the same samples multiple times … In this case deduplication must be enabled on all the configured remote storage systems." (`disableOnDiskQueue`) | persistent queue, dedup | policy | `docs/vm/vmagent.md:1185-1187` |
| R84 | "Metadata sending is always disabled for `-remoteWrite.url` destinations with MDX enabled" | MDX, metadata | policy | `docs/vm/vmagent.md:870-871` |
| R85 | "During processing, metadata won't be dropped or modified by relabeling or streaming aggregation." | metadata | policy | `docs/vm/vmagent.md:860` |
| R86 | "All labels that start with the `__` prefix are automatically removed from metrics after relabeling." | relabeling, label | policy | `docs/vm/relabeling.md:1124-1125` |

### vmalert

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R87 | "The name of the group. Must be unique within a file." | group | entity (group) | `docs/vm/vmalert.md:119` |
| R88 | "`vmalert` forbids defining duplicates - rules with the same combination of name, expression and labels within one group." | rule, group | entity (group) | `docs/vm/vmalert.md:231` |
| R89 | "The name of the alert. Must be a valid metric name." / "The name of the time series to output to. Must be a valid metric name." | alerting rule, recording rule | entity (rule) | `docs/vm/vmalert.md:238,294` |
| R90 | "For recording rules to work `-remoteWrite.url` must be specified." | recording rule | policy | `docs/vm/vmalert.md:324` |
| R91 | "`interval` must be specified if `eval_offset` is used, and the `abs(eval_offset)` cannot exceed `interval`. `eval_offset` cannot be used with `eval_delay`" | group | entity (group) | `docs/vm/vmalert.md:131-132` |
| R92 | "Limit limits the number of alerts or recording results a single rule within this group can produce. If exceeded, the rule will be marked with an error and all its results will be discarded." | group, rule | entity | `docs/vm/vmalert.md:142-143` |
| R93 | "If evaluation returns error … alert state doesn't change. If at least one evaluation returns no data, then alert's `for` state resets." | alert | entity (alert) | `docs/vm/vmalert.md:1084-1085` |
| R94 | "`vmalert` executes rules within a group sequentially, but persistence of execution results to remote storage is asynchronous. Hence, user shouldn't rely on chaining of recording rules" | group, recording rule | policy | `docs/vm/vmalert.md:44-46` |
| R95 | "Labels do not support templating … due to cardinality concerns." (recording rules) | recording rule, label | entity | `docs/vm/vmalert.md:308` |
| R96 | "vmalert supports only the `prometheus` datasource type for backfilling." / "`limit` group's param has no effect during replay" / "`keep_firing_for` … has no effect during replay" | replay | policy | `docs/vm/vmalert.md:870,970-971` |
| R97 | "reject responses with the matrix data type during normal rule evaluation" | rule evaluation | policy | `docs/vm/changelog/CHANGELOG_2025.md:118` |
| R98 | "It is not recommended having `-dedup.minScrapeInterval` smaller than `-evaluationInterval`" | HA vmalert, dedup | policy | `docs/vm/vmalert.md:693` |

### vmauth

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R99 | "All backend services behind `vmauth` must be in an isolated private network, accessible to external users only through `vmauth`." | vmauth | policy | `docs/vm/vmauth.md:1730` |
| R100 | "The incoming request is routed to the given `url_prefix` if **the whole** requested path matches at least one `src_paths` entry." | routing | policy | `docs/vm/vmauth.md:964` |
| R101 | "A request matching `deny_paths` is rejected with `403 Forbidden` (or `401 Unauthorized` for anonymous requests). It can't be used on its own" | routing | policy | `docs/vm/vmauth.md:983` |
| R102 | "`vmauth` selects the user whose `match_claims` map contains the **greatest number of entries**." | user, JWT | policy | `docs/vm/vmauth.md:463-465` |
| R103 | "If all backends are marked as unavailable, requests are proxied to the first configured backend in the list instead of failing immediately." | load balancing | policy | `docs/vm/vmauth.md:1116` |
| R104 | "`vmauth` responds with `429 Too Many Requests` HTTP error when the number of concurrent requests exceeds the configured limits for the duration exceeding the `-maxQueueDuration`" | concurrency limit, user | policy | `docs/vm/vmauth.md:1325-1326` |

### Stream aggregation

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R105 | "By default, the following data is written … the aggregated samples; the raw input samples, which didn't match any `match` option" | keepInput/dropInput | policy | `docs/vm/stream-aggregation/configuration.md:26-29` |
| R106 | `keepInput`: "input samples that match any rule … are preserved"; `dropInput`: "input samples that do not match any rule … are dropped" | keepInput/dropInput | policy | `docs/vm/stream-aggregation/configuration.md:36,40` |
| R107 | Both flags set: "Now, only input samples matching any aggregation are retained; all others are dropped." (v1.129.0) | keepInput/dropInput | policy | `docs/vm/changelog/CHANGELOG_2025.md:129` |
| R108 | "This option can't be enabled together with `-streamAggr.keepInput` … This option can be set only if outputs list contains a single output." (`keep_metric_names`) | aggregation config | entity | `docs/vm/stream-aggregation/configuration.md:144-145`; `docs/vm/stream-aggregation/README.md:525` |
| R109 | "If `-streamAggr.dedupInterval` is enabled, out-of-order samples (older than already received) within the configured interval are treated as duplicates and ignored." | stream dedup | policy | `docs/vm/stream-aggregation/README.md:374` |
| R110 | "Stream aggregation deduplication is applied before aggregation rules" / "The deduplication is performed after `-relabelConfig` relabeling" | stream dedup, relabeling | policy | `docs/vm/stream-aggregation/README.md:401,395` |
| R111 | "Aggregation output is only correct when all contributing samples are processed by the same aggregator instance." | aggregation, sharding | policy | `docs/vm/stream-aggregation/README.md:619` |
| R112 | "Labels configured in `-remoteWrite.shardByURL.labels` must be a subset of the labels listed in `by`." / "…`ignoreLabels` must be a superset of the labels listed in `without`." | sharding, aggregation config | policy | `docs/vm/stream-aggregation/README.md:640,643` |
| R113 | "Never shard histograms by `le` (or `vmrange` in case of VM histograms) label." | sharding, histogram | policy | `docs/vm/stream-aggregation/README.md:651` |
| R114 | "Samples that arrive after their interval has been flushed are dropped" (aggregation windows) | aggregation windows | policy | `docs/vm/stream-aggregation/README.md:684` |
| R115 | "Counter-specific outputs skip samples with timestamps older than the last accepted sample for the same series." | outputs, counter | policy | `docs/vm/stream-aggregation/README.md:706` |
| R116 | "The processed data is then stored in local storage, and **can't be forwarded further**." (single-node) | routing | policy | `docs/vm/stream-aggregation/README.md:359` |

### Product and process (goals)

| id | rule (quoted) | binds | scope | source |
|---|---|---|---|---|
| R117 | Non-goal: "Breaking backwards compatibility in new releases" | backwards compatibility | policy (thesis) | `docs/vm/goals.md:35` |
| R118 | "Other feature requests must be closed as `won't implement`" / "Other pull requests must be closed as `won't merge`" | process | policy (thesis) | `docs/vm/goals.md:41,43` |

## Multiple meanings

All `[E]` for the citations. The "boundary" reading in each row is `[I]`.

| word | meaning A | meaning B (and more) | why it matters `[I]` |
|---|---|---|---|
| **deduplication** | Storage dedup: keeps "the biggest timestamp" per interval; same timestamp keeps "the biggest value"; samples stay on disk, dedup runs at merge and query (`docs/vm/README.md:1386-1395,1421-1422`) | Stream-aggregation dedup before storing: "leave only the last sample" per interval; older-than-received samples are "treated as duplicates and ignored" (`docs/vm/stream-aggregation/README.md:374,381-382,393-394`) | Two different selection rules under one word. Storage is in `lib/storage`, ingestion pipeline in stream aggregation. Mixing them gives mismatched results (`docs/vm/stream-aggregation/README.md:833-838`). |
| **replication / replicationFactor** | vminsert: "store `N` copies for every ingested sample on `N` distinct `vmstorage` nodes" (`docs/vm/Cluster-VictoriaMetrics.md:348-349`) | (2) vmselect: "not mark responses as `partial`" (`:351`). (3) vmagent "replicates the collected metrics among multiple remote storage instances" (`docs/vm/vmagent.md:141`). (4) `-promscrape.cluster.replicationFactor`: targets scraped by several vmagents (`:939-941`). (5) `shardByURLReplicas` (`:165-167`). | The same word covers storage durability, query completeness and agent fan-out: three contexts. |
| **cluster** | VictoriaMetrics cluster (vminsert/vmselect/vmstorage) (`docs/vm/Cluster-VictoriaMetrics.md:50-54`) | (2) vmagent cluster for sharding scrape targets (`docs/vm/vmagent.md:919`). (3) Alertmanager "cluster mode" (`docs/vm/vmalert.md:699`). (4) vmalert `-clusterMode` (Enterprise, tenant per group) (`docs/vm/vmalert.md:523`). | Boundary between storage and collection and alerting. |
| **group** | vmalert rule group (`docs/vm/vmalert.md:114-120`) | vmstorage group at vmselect (`docs/vm/Cluster-VictoriaMetrics.md:197-199`) | Alerting vs query topology. |
| **tenant** | Cluster tenant `accountID:projectID`, isolated namespace (`docs/vm/Cluster-VictoriaMetrics.md:453-460`) | (2) Single-node emulated tenant: "`team` label can be treated as a tenant identifier" (`docs/vm/README.md:1760`). (3) vmalert group `tenant` param (`docs/vm/vmalert.md:528`). (4) vmagent writing to a tenant URL (`docs/vm/vmagent.md:580`). | "Real data isolation" only in the cluster (`docs/vm/keyConcepts/keyConcepts.md:58-59`). |
| **interval** | `scrape_interval` (pull model) (`docs/vm/keyConcepts/keyConcepts.md:425`) | `-dedup.minScrapeInterval` (`docs/vm/README.md:1388`), stream aggregation `interval` (`docs/vm/stream-aggregation/configuration.md:68-69`), vmalert group `interval` / `-evaluationInterval` (`docs/vm/vmalert.md:123`), downsampling `offset:interval` (`docs/vm/README.md:1682-1684`) | The documents require these to align (R31, R98, `docs/vm/README.md:1404`). Each subdomain owns its own interval. |
| **staleness** | Prometheus staleness markers sent by vmagent (`docs/vm/vmagent.md:841-846`) | Stream aggregation `staleness_interval`, which resets per-series state (`docs/vm/stream-aggregation/configuration.md:89-90`) | Event on the wire vs internal state reset. |
| **series limit** | Storage cardinality limiter `-storage.maxHourlySeries/maxDailySeries` (`docs/vm/README.md:2175-2176`) | vmagent per-target `series_limit` / `__series_limit__` (`docs/vm/vmagent.md:1202-1210`); vmagent `-remoteWrite.maxHourlySeries` (`:1243-1245`); per-query `-search.maxUniqueTimeseries` (`docs/vm/README.md:1191`) | Same measure, different scope (node, target, agent, query). |
| **sample / row / data point** | "raw samples" (`docs/vm/keyConcepts/keyConcepts.md:82`) | "rows" in metrics (`vm_rows_read_per_query`, "inserted rows" `docs/vm/PerTenantStatistic.md:28`); "data points" (`docs/vm/Cluster-VictoriaMetrics.md:42`); "ephemeral" vs "real" points in range queries (`docs/vm/keyConcepts/keyConcepts.md:718`) | Synonyms in user docs. "Ephemeral" points are computed, not stored. |
| **metric** | "a numeric measure or observation" (`docs/vm/keyConcepts/keyConcepts.md:14`) | the metric name (`:46`); a "metric family name" (`docs/vm/Cluster-VictoriaMetrics.md:991`); loosely a time series ("Every metric can contain … label-value pairs", `docs/vm/keyConcepts/keyConcepts.md:34`) | The ubiquitous word has no single referent. "Time series" is the precise term. |
| **backfilling** | Ingesting historical samples (`docs/vm/README.md:2468`) | vmalert "rules backfilling (aka `replay`)" (`docs/vm/vmalert.md:868`); recording rule results "backfilled to configured `-remoteWrite.url`" (`:227-228`) | Data import vs rule re-evaluation. |
| **partition** | Per-month data partition (`docs/vm/README.md:1453,1569`) | "partition index" / per-partition indexDB (`docs/vm/changelog/CHANGELOG.md:1426`; `docs/vm/README.md:1533`) | Same unit, now also owns the index (since v1.133.0). |
| **retention** | `-retentionPeriod`: how long data is kept (`docs/vm/README.md:1564`) | "future retention" means how far ahead timestamps are accepted (`:1591`); retention filters (`:1635`) | "Future retention" is an acceptance window, not a deletion rule. |
| **rate** | MetricsQL `rate()`: "average per-second increase rate" (`docs/vm/keyConcepts/keyConcepts.md:925`) | stream aggregation outputs `rate_sum` / `rate_avg` (`docs/vm/stream-aggregation/configuration.md:227-228`); results can differ (`docs/vm/stream-aggregation/README.md:836-837`) | Query time vs ingest time. |

## Conflicting statements

"Newer" is judged by CHANGELOG version order or by the `## tip` section. README and FAQ carry no dates; their relative age is `[I]`.

| id | older statement | newer statement | which is newer | note |
|---|---|---|---|---|
| C1 | Per-day index "stores entries for the same data as the global index" (`docs/vm/README.md:1540-1541`), which implies both are written. FAQ: "rely only on global index during queries" after disabling per-day (`docs/vm/FAQ.md:595`). | "Upgrading to this version will stop writing global index for deployments with enabled per-day index … the `-disablePerDayIndex` flag now controls what index type to use." (`docs/vm/changelog/CHANGELOG.md:33`, `## tip`) | `[E]` CHANGELOG tip is newest | README:1540 is not yet updated. Compare the code with the tip statement. |
| C2 | "VictoriaMetrics stores index data into `<-storageDataPath>/indexdb` subdirectory" (`docs/vm/FAQ.md:561`) | "Every data partition has its own indexDB." (`docs/vm/README.md:1533`); "introduce per-partition index" (`docs/vm/changelog/CHANGELOG.md:1426`, v1.133.0) | `[E]` v1.133.0 and README are newer than the FAQ wording `[I]` | The FAQ location is probably stale `[I]`. |
| C3 | Before: multiple `extra_filters` args "were merged with `or` logic" (`docs/vm/changelog/CHANGELOG.md:37`) | "now merged with `and` logic" (`docs/vm/changelog/CHANGELOG.md:31,37`, `## tip`); Cluster doc: "Multiple `extra_label` and `extra_filters` args are merged with `AND` logic {{available_from "#"}} (previously `OR`)" (`docs/vm/Cluster-VictoriaMetrics.md:591`) | `[E]` tip | Sub-conflict: Cluster:591 says both were previously OR. The CHANGELOG says "`extra_label` args were already merged with `and` logic" (`docs/vm/changelog/CHANGELOG.md:37`). The two disagree about `extra_label` history. |
| C4 | **(Ent)** "If the time series doesn't match any `filter`, then it isn't downsampled." (`docs/vm/README.md:1699`) | Cluster example: `-downsampling.period='{vm_account_id=~"12|42"}:1h:1m'` "…only for tenants with accountID equal to 12 and 42, while series for other tenants are dropped" (`docs/vm/Cluster-VictoriaMetrics.md:1029-1032`) | `[U]` no dates | One says unmatched series are kept as-is, the other says "dropped". Probably a wording slip in the Cluster doc `[I]`. |
| C5 | **(Ent)** "The `duration` of the `-retentionFilter` must be lower or equal to -retentionPeriod" (`docs/vm/README.md:1640`) | "Make sure that, if `-retentionFilter` is used, its duration is lower than `-retentionPeriod` before upgrading; otherwise, the deployment will fail." (`docs/vm/changelog/CHANGELOG_2025.md:85`, v1.130.0) | `[U]` README undated | "lower or equal" vs "lower than". The equality case is undetermined. |
| C6 | **(Ent)** Cluster example prose: "3 days for time series with label `env="dev"` or `env="prod"`" (`docs/vm/Cluster-VictoriaMetrics.md:1004`) | The same example's flag: `-retentionFilter='{env=~"dev|staging"}:3d'` (`docs/vm/Cluster-VictoriaMetrics.md:1008`) | same doc | An internal inconsistency in the doc, not a rule change. |
| C7 | `-promscrape.dropOriginalLabels` default "changed from `false` to `true`" (`docs/vm/changelog/CHANGELOG_2025.md:145`, v1.128.0) | "changed from `true` to `false`. It enables back `Discovered targets` debug UI by default." (`docs/vm/changelog/CHANGELOG.md:846-847`, v1.137.0) | `[E]` v1.137.0 | A decision that was reversed. |
| C8 | `keepInput` + `dropInput` both true: "Previously, all input samples were kept when both flags were `true`." (`docs/vm/changelog/CHANGELOG_2025.md:129`) | "Now, only input samples matching any aggregation are retained; all others are dropped." (same line, v1.129.0) | `[E]` v1.129.0 | The narrative says single-node still keeps everything (`context/changes/refactor-opportunities/research.md:197`; `plan-brief.md:8`). That is a claim about code, for the code agents to verify. |
| C9 | "VictoriaMetrics buffers the ingested data in memory for up to a second." (`docs/vm/README.md:1447`) | "VictoriaMetrics buffers recently ingested samples in memory for up to a few seconds" (`docs/vm/keyConcepts/keyConcepts.md:767`); "aren't available for querying for up to a few seconds" (`docs/vm/README.md:737-738`) | `[U]` | A soft conflict on the buffering duration. |
| C10 | `/admin/tenants`: "The list of registered tenants can be obtained via `http://<vmselect>:8481/admin/tenants` url." (`docs/vm/Cluster-VictoriaMetrics.md:473`) | "requests without `start` and `end` query args now return tenants for the current day. This is a breaking change because previously it was expected to return all tenants." (`docs/vm/changelog/CHANGELOG.md:139`, v1.155.0); URL format updated (`docs/vm/Cluster-VictoriaMetrics.md:682-684`) | `[E]` v1.155.0 | Cluster:473 reads as "all registered tenants". Only the URL-format section reflects the change. |
| C11 | `-disableRerouting` default `true` (slowness re-routing off) | "default value of `-disableRerouting` flag has changed from `true` to `false`, enabling slowness-based re-routing by default" (`docs/vm/changelog/CHANGELOG.md:318`, v1.149.0) | `[E]` v1.149.0 | A rule change, recorded for the code comparison. |
| C12 | `-enableMultitenancyViaHeaders` default `false` | "default value … has changed from `false` to `true`" (`docs/vm/changelog/CHANGELOG.md:293`, v1.150.0); doc agrees: "enabled by default {{available_from "v1.150.0"}}" (`docs/vm/Cluster-VictoriaMetrics.md:481`) | `[E]` v1.150.0 | Consistent now. |
| C13 | `-snapshotsMaxAge`: never deletes automatically (previous behaviour) | "default have been changed to `3d`" (`docs/vm/changelog/CHANGELOG_2025.md:467`, v1.122.0) | `[E]` v1.122.0 | README:676 does not state the default. |
| C14 | "MetricsQL is backward-compatible with PromQL, so it shares most of the query concepts." (`docs/vm/keyConcepts/keyConcepts.md:780`) | "However, there are some intentional differences between these two languages." (`docs/vm/MetricsQL.md:19`); FAQ heading "Why isn't MetricsQL 100% compatible with PromQL?" (`docs/vm/FAQ.md:479`) | `[U]` | A positioning claim with a caveat. Not a rule change. |

## Unknowns

- `[U]` **No requirements document.** The rules above are behaviour descriptions in user docs, not owner-approved requirements. Which of them are guarantees and which are current behaviour is not stated.
- `[U]` **Alert resolution.** The reviewed vmalert text has no explicit `resolved` state or notification-on-resolve rule (searched `docs/vm/vmalert.md` for `inactive|resolved|resolve|pending|firing`).
- `[U]` **Tenant end of life.** No tenant deletion or deactivation is described (searched `docs/vm/Cluster-VictoriaMetrics.md` sections Multitenancy and URL format).
- `[U]` **Time series creation.** No explicit "created" event for a time series in keyConcepts or README. "Registered" and "added" are used loosely (`docs/vm/README.md:2175`; `docs/vm/FAQ.md:572`).
- `[U]` **Enterprise features.** Rules R29-R36 cover downsampling, retention filters, series updates and per-tenant stats. They cannot be checked against code here (inventory).
- `[U]` **Engineering docs not read.** `CONTRIBUTING.md`, `BestPractices.md`, `Troubleshooting.md`, `Release-Guide.md`. Process rules (release, compatibility, CHANGELOG etiquette) from them are missing.
- `[U]` **CHANGELOG 2020–2024 not read.** Rule changes before v1.122.0 are not covered.
- `[U]` **Equality case for `-retentionFilter`** (C5) and the meaning of "dropped" for unmatched downsampling filters (C4).

## Commands run

- `cat` / `sed -n` / `awk` with line numbers (`NR`) over:
  - the brief and the two inventory files;
  - `goals.md`, `keyConcepts.md`, `README.md`, `Cluster-VictoriaMetrics.md`, `FAQ.md`, `vmagent.md`, `vmalert.md`, `vmauth.md`;
  - `stream-aggregation/README.md`, `stream-aggregation/configuration.md`, `relabeling.md`, `MetricsQL.md`, `vmbackup.md`, `PerTenantStatistic.md`;
  - `changelog/CHANGELOG.md`, `CHANGELOG_2025.md`, `CHANGELOG_2026.md`, `changelog/_index.md`;
  - the narrative change and map files listed above.
- `grep -n '^#'` for the section headings of every document read.
- Keyword greps:
  - `grep -n -iE` for `inactive|resolved|pending|firing`, `default_url|unauthorized_user`, `global index|per-day|disablePerDayIndex`, `admin/tenants`;
  - `grep -n -iE` for `partition index`, `Update Note`, `(stream aggregation|streamaggr|dedup).*(previously|now|changed)`, `incremental|smart backups`.
- `wc -l` and `find context/changes context/map -type f` to size the documents and list the narrative files.
