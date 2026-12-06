---
title: "Destylacja domeny: VictoriaMetrics"
created: 2026-12-06
type: domain-distillation
artifact: domain-distillation
repo_root: /home/gpietrusza/workspace/10x-devs/module-4/VictoriaMetrics
code_scope: . (app/, lib/, app/vmui/packages/vmui/src; bez vendor/, docs/, narzędzi build/CI)
head: 5aa7c41a9
dirty: "untracked: .10x-cli.json, .claude/, CLAUDE.md, context/domain/ (ten raport)"
documents: "0 requirements (brak PRD; goals.md jako wizja), ~175 reference (docs/**), 9 changelog + 3 narrative w context/ (6 przeczytanych, 4 tylko tytuły), 4 engineering (nieprzeczytane)"
previous: none
evidence: context/domain/evidence/
glossary: context/domain/glossary.md
---

# Destylacja domeny: VictoriaMetrics

## Podsumowanie

VictoriaMetrics to baza i stos monitoringu szeregów czasowych. Przyjmuje próbki (`raw sample`) wieloma protokołami lub je scrape'uje. Przechowuje je jako `time series`, identyfikowane nazwą metryki i etykietami, we własnym silniku LSM (miesięczne `partition`, `part`, `IndexDB`). Odpowiada na zapytania MetricsQL/PromQL. Wokół rdzenia działają vmagent (zbieranie i przekazywanie), vmalert (reguły), vmauth (proxy dostępu), vmbackup/vmrestore i vmctl.

**Rdzeń (Core)** to silnik przechowywania szeregów (tożsamość serii, okno przyjmowania próbek, retencja, deduplikacja, kardynalność, usuwanie) i zapytania. Wynika to z obietnicy „fast, cost-effective, and scalable solution for monitoring and managing time series data” (`README.md:17`).

Z 62 terminów Core i Supporting w tabeli **11 nie ma w kodzie**: 5 Core (z czego 3 to funkcje Enterprise) i 6 Supporting (głównie role klastra, którego kodu nie ma w tym drzewie).

**Najsilniejszy rozjazd:** reguła widoczności `extra_label`/`extra_filters` („limiting the scope of time series visible to the given tenant”, `docs/victoriametrics/README.md:469`). Kod egzekwuje ją w zapytaniach, ale co najmniej sześć ścieżek odczytu ją pomija (`/api/v1/series/count`, `/api/v1/metadata`, Graphite `/tags*` i `/metrics/*`, `metric_names_stats`). To ekspozycja danych, dlatego reguła jest **#1** rankingu. Zaraz za nią jest **#2**: limit usuwania serii, który dokumentacja opisuje jako limit „na jedno wywołanie”, a kod stosuje per partycja miesięczna.

Rozjazdy wg strony naprawy: **code 4 / docs 2 / decision 7**. Otwartych pytań jest 10.

## Zmiany od poprzedniego przebiegu

To pierwszy przebieg: brak wcześniejszego raportu w `context/archive/`.

## Ubiquitous language

Konwencja: `vm/` = `docs/victoriametrics/`. Definicje cytowane są z dokumentów. „Brak w kodzie” stoi tylko tam, gdzie celowane wyszukiwanie (`rg -i` po nie-testowych plikach `*.go` w `app/` i `lib/`) nic nie zwróciło; zakres jest podany w wierszu.

### Core — przechowywanie szeregów i zapytania

| id | termin | rodzaj | definicja (cytat) | źródło | w kodzie (path:line) lub **brak w kodzie** | inne nazwy w kodzie |
|---|---|---|---|---|---|---|
| T-01 | time series | entity | "A time series is uniquely identified by its name plus a set of its labels." | `vm/FAQ.md:374` | `TSID` "unique id for a time series" `lib/storage/tsid.go:10`; `MetricName` `lib/storage/metric_name.go:136` | `prompb.TimeSeries`, `netstorage.Result`, `datasource.Metric` (vmalert), "metric" |
| T-02 | metric name (`__name__`) | value | "the metric name is also a label with a special name `__name__`" | `vm/keyConcepts/keyConcepts.md:46` | `MetricName.MetricGroup` `lib/storage/metric_name.go:138` | `MetricGroupID`, `MetricFamilyName` (`lib/prompb/prompb.go:82`), `Row.Metric`, `Row.Measurement`, `StatRecord.MetricName` |
| T-03 | label | value | "Every metric can contain additional meta-information in the form of label-value pairs" | `vm/keyConcepts/keyConcepts.md:34` | `prompb.Label` `lib/prompb/prompb.go:43` | `storage.Tag` (`lib/storage/metric_name.go:27`), `Row.Tags`, `TagFilters` |
| T-04 | raw sample | value | "`(value, timestamp)` data points (aka `raw samples`) sorted by `timestamp`" | `vm/keyConcepts/keyConcepts.md:82` | `rawRow` `lib/storage/raw_row.go:36`; `prompb.Sample` `lib/prompb/prompb.go:34` | `MetricRow` (`lib/storage/storage.go:1606`), "row", "data point", "point" |
| T-05 | cardinality | measure | "The number of unique time series is named `cardinality`." | `vm/keyConcepts/keyConcepts.md:73` | `TSDBStatus` `lib/storage/index_db.go:1675` | "TSDB status", UI "Explore cardinality" |
| T-06 | active time series | state | "A time series is considered active if it received at least a single sample during the last hour." | `vm/FAQ.md:375` | `currHourMetricIDs` `lib/storage/storage.go:102` (inference: zbiór metricID z bieżącej godziny) | `hour_metric_ids` |
| T-07 | churn rate | measure | "If old time series are constantly substituted by new time series at a high rate, then such a state is called `high churn rate`." | `vm/FAQ.md:380-381` | **brak w kodzie** jako identyfikator; występuje tylko w tekście flagi `app/vmstorage/main.go:74` i w komentarzu `app/vmstorage/vmstorage_with_tenant_id.go:185` (szukano `churn` w app/, lib/) | — |
| T-08 | slow insert | event | "such an insert is named a `slow insert`" | `vm/FAQ.md:419-420` | `SlowRowInserts` `lib/storage/storage.go:565` | `vm_slow_row_inserts_total` |
| T-09 | TSID | value | "the TSID is never exposed to the clients, i.e. it is for internal use only." | `vm/README.md:1522-1528` | `TSID` `lib/storage/tsid.go:10` | `MetricID` |
| T-10 | IndexDB | entity | "an **inverted index** (known as `indexDB`) … Every data partition has its own indexDB." | `vm/README.md:1530-1533` | `indexDB` `lib/storage/index_db.go:74` | "partition index" |
| T-11 | global index / per-day index | value | "Global index. Entries in this index are created only once per partition" / "Per-day index … with the date included in each entry." | `vm/README.md:1537-1541` | `createGlobalIndexes` `lib/storage/index_db.go:417`; `createPerDayIndexes` `:3134` | `globalIndexDate`, `dateMetricID` |
| T-12 | partition | entity | "Data is split in per-month partitions" | `vm/README.md:1569` | `timestampToPartitionName` → `"2006_01"` `lib/storage/time.go:73` | `pt`, `ptw` |
| T-13 | part | entity | "the buffered data is written to in-memory `parts`" | `vm/README.md:1447-1448` | `part` `lib/storage/part.go:30` | `partInmemory/partSmall/partBig` |
| T-14 | block | entity | "Each `block` contains up to 8K raw samples, which belong to a single time series." | `vm/README.md:1465-1466` | `Block` `lib/storage/block.go:21` | — |
| T-15 | retention | policy | "Retention is configured with the `-retentionPeriod` command-line flag" | `vm/README.md:1564` | `retentionMsecs` `lib/storage/storage.go:67` | `-retentionPeriod` |
| T-16 | future retention | policy | "VictoriaMetrics doesn't accept samples with timestamps bigger than `now+2d`" | `vm/README.md:1590-1591` | `futureRetentionMsecs` `lib/storage/storage.go:68` | `-futureRetention` |
| T-17 | max backfill age | policy | "rejecting samples with historical timestamps older than the specified duration … `-maxBackfillAge`" | `vm/README.md:1604-1605` | `app/vmstorage/main.go:34` | `getMinMaxIngestionTimestamps` |
| T-18 | deduplication (storage) | operation | "leaves a single raw sample with the biggest timestamp for each time series per each `-dedup.minScrapeInterval` discrete interval" | `vm/README.md:1386-1388` | `-dedup.minScrapeInterval` `app/vmstorage/main.go:57`; `lib/storage/dedup.go` | `GetDedupInterval`, `MinDedupInterval` |
| T-19 | cardinality limiter | policy | "incoming samples for new time series are dropped" | `vm/README.md:2178` | `registerSeriesCardinality` `lib/storage/storage.go:2120` | `-storage.maxHourlySeries/maxDailySeries` |
| T-20 | delete series | operation | "the series can only be deleted completely" | `vm/README.md:685` | `Storage.DeleteSeries` `lib/storage/storage.go:1375` | `deleteSeries_v5`, `/tags/delSeries` |
| T-21 | readonly mode | state | "`vmstorage` nodes automatically switch to readonly mode when … less than `-storage.minFreeDiskSpaceBytes`" | `vm/Cluster-VictoriaMetrics.md:806-807` | `startFreeDiskSpaceWatcher` `lib/storage/storage.go:758`; check `app/vmstorage/vmstorage.go:134` | `IsReadOnly`, `errReadOnly` |
| T-22 | snapshot | entity | "Snapshots consist of a mix of hard-links and soft-links" | `vm/README.md:644` | `Storage.CreateSnapshot` `lib/storage/storage.go:419` | — |
| T-23 | staleness marker | event | "If the metric disappears from the list of scraped metrics, then a stale marker is sent" | `vm/vmagent.md:844` | `decimal.IsStaleNaN` `lib/storage/storage.go:1898` | `StaleNaN`, `NoStaleMarkers` |
| T-24 | instant / range query | operation | "An instant query executes the `query` expression at the given `time`" / "Range query executes the `query` expression at the given [`start`...`end`] time range with the given `step`" | `vm/keyConcepts/keyConcepts.md:487,584` | `/api/v1/query`, `/api/v1/query_range` `app/vmselect/main.go:212,221` | — |
| T-25 | MetricsQL | thesis | "It is a PromQL-like query language" | `vm/keyConcepts/keyConcepts.md:779` | `metricsql.Expr` `vendor/github.com/VictoriaMetrics/metricsql/parser.go:52` | — |
| T-26 | lookbehind window | value | "the lookbehind window isn't equal to the `step` parameter" | `vm/keyConcepts/keyConcepts.md:733` | `window, lookbackDelta` `app/vmselect/promql/rollup.go:375` | `max_lookback`, `lookback_delta` |
| T-27 | ephemeral data points | value | "`ephemeral` data points always repeat the closest raw sample that occurred before" | `vm/keyConcepts/keyConcepts.md:718-719` | **brak w kodzie** (szukano `ephemeral` w app/, lib/) | — |
| T-28 | series selector | value | "specify the matching filter in curly braces" | `vm/keyConcepts/keyConcepts.md:800` | `TagFilters` `lib/storage/tag_filters.go:160`; `metricsql.LabelFilter` | `TagFilter`, `match[]` |
| T-29 | rollup result cache | policy | "VictoriaMetrics caches query responses by default" | `vm/README.md:2376` | `ResetRollupResultCacheIfNeeded` (wpięcie `app/victoria-metrics/main.go:99`) | "response cache" |
| T-30 | extra_label / extra_filters | policy | "This functionality can be used for limiting the scope of time series visible to the given tenant." | `vm/README.md:469` | `GetExtraTagFilters` `app/vmselect/searchutil/searchutil.go:173` | `etfs`, `metrics_extra_filters` (JWT) |
| T-31 | metric metadata | value | "Metadata is ingested independently from metrics" | `vm/README.md:1438` | `prompb.MetricMetadata` (`MetricFamilyName` `lib/prompb/prompb.go:82`); `lib/storage/metricsmetadata` | `Row` (metadata) |
| T-32 | downsampling (Ent) | operation | "leaving the last sample per each `interval` for time series samples older than the `offset`" | `vm/README.md:1682-1684` | **brak w kodzie** (szukano `downsampl` w app/, lib/: tylko tekst flag i vmctl/thanos) | UI `/downsampling-filters-debug` (tylko Enterprise) |
| T-33 | retention filters (Ent) | policy | "configuring multiple retentions for distinct sets of time series" | `vm/README.md:1635-1636` | **brak w kodzie** (szukano `retentionFilter`: tylko tekst flagi `app/vmstorage/main.go:31`) | UI `/retention-filters-debug` |
| T-34 | series update (Ent) | entity | "An update is a regular time series with the same labels as the original series plus an extra revision label" | `vm/README.md:2497-2498` | **brak w kodzie** (szukano `seriesUpdate|revision label|merge_latest`) | — |

### Supporting

| id | termin | rodzaj | definicja (cytat) | źródło | w kodzie (path:line) lub **brak w kodzie** | inne nazwy w kodzie |
|---|---|---|---|---|---|---|
| T-35 | tenant | entity | "Tenants are identified by `accountID` or `accountID:projectID`" | `vm/Cluster-VictoriaMetrics.md:453-454` | `auth.Token` `lib/auth/auth.go:10` | `TenantToken`, `tenantmetrics.TenantID`, `jwt.TenantID`, `authToken`, `__tenant_id__`, `vm_account_id`/`vm_project_id` |
| T-36 | multitenant endpoint | operation | "`vminsert` can accept data from multiple tenants via special `multitenant` endpoints" | `vm/Cluster-VictoriaMetrics.md:516` | literał `"multitenant"` `lib/auth/auth.go:39` | `IsMultiTenant` |
| T-37 | relabeling | operation | "a powerful mechanism for modifying time series before they have been written to the database" | `vm/keyConcepts/keyConcepts.md:985` | `RelabelConfig` `lib/promrelabel/config.go:20` | `relabel_configs`, `ParsedConfigs` |
| T-38 | scrape target | entity | "scraped (pulled) from the known applications (aka `scrape targets`)" | `vm/keyConcepts/keyConcepts.md:425` | `ScrapeWork` `lib/promscrape/scrapework.go:53` | `targetStatus`, `droppedTarget`, "job" |
| T-39 | stream aggregation | operation | "It can calculate aggregates on ingested samples before they're sent to remote destination" | `vm/stream-aggregation/README.md:24` | `streamaggr.Config` `lib/streamaggr/streamaggr.go:165` | `Aggregators`, `aggregator` |
| T-40 | keepInput / dropInput | policy | "the raw input samples, which didn't match any `match` option" (domyślnie zapisywane) | `vm/stream-aggregation/configuration.md:26-29` | `-streamAggr.keepInput/dropInput` `app/vminsert/common/streamaggr.go:26,29`; vmagent `app/vmagent/remotewrite/streamaggr.go:21,49` | `matchIdxs`, `dropAggregatedRows` |
| T-41 | stream deduplication | operation | "out-of-order samples … are treated as duplicates and ignored" | `vm/stream-aggregation/README.md:374` | `Deduplicator` `lib/streamaggr/deduplicator.go:18` | `dedup_interval` |
| T-42 | remote storage / on-disk persistence | entity | "Each `--remoteWrite.url` creates its own replication queue." | `vm/README.md:1292` | `-remoteWrite.url` `app/vmagent/remotewrite/remotewrite.go:42`; `FastQueue` `lib/persistentqueue/fastqueue.go:18` | `remoteWriteCtx`, "pending data" |
| T-43 | sharding (vmagent) | operation | "`vmagent` spreads the outgoing time series evenly among all the remote storage systems" | `vm/vmagent.md:161-163` | `tryShardingTimeSeriesAmongRemoteStorages` `app/vmagent/remotewrite/remotewrite.go:673` | `shardByURL` |
| T-44 | vmagent cluster | entity | "scrape targets can be split among multiple `vmagent` instances" | `vm/vmagent.md:919` | `-promscrape.cluster.membersCount` `lib/promscrape/config.go:66` | "cluster of scrapers" |
| T-45 | replication (storage, `-replicationFactor`) | policy | "store `N` copies for every ingested sample on `N` distinct `vmstorage` nodes" | `vm/Cluster-VictoriaMetrics.md:348-349` | **brak w kodzie** (szukano `replicationFactor`: tylko `promscrape.cluster.replicationFactor` `lib/promscrape/config.go:83`; klastrowego vminsert nie ma w drzewie, Q-10) | — |
| T-46 | re-routing | operation | "`vminsert` re-routes newly ingested data from unavailable `vmstorage` nodes" | `vm/Cluster-VictoriaMetrics.md:137-138` | **brak w kodzie** (szukano `reroute|rerouting`) | — |
| T-47 | vmstorage group | entity | "query multiple distinct groups of `vmstorage` nodes" | `vm/Cluster-VictoriaMetrics.md:197` | **brak w kodzie** (szukano `storageGroup|globalReplicationFactor|storageNode`: tylko tekst logu `app/vmselect/graphite/eval.go:205`) | — |
| T-48 | partial response | state | "It marks responses as partial for queries served from the remaining healthy `vmstorage` nodes" | `vm/Cluster-VictoriaMetrics.md:144-146` | **brak w kodzie** po stronie vmselect (szukano `isPartial|denyPartialResponse` w `app/vmselect`, `lib/vmselectapi`); konsument w vmalert `app/vmalert/datasource/client_prom.go:38` | `IsPartial` |
| T-49 | rebalancing | thesis | "VictoriaMetrics doesn't rebalance data between `vmstorage` nodes" | `vm/FAQ.md:518` | **brak w kodzie** (szukano `rebalanc`; zgodne z tezą „nie robimy”) | — |
| T-50 | alerting rule / recording rule | entity | "There are two types of Rules" | `vm/vmalert.md:221-229` | `AlertingRule` `app/vmalert/rule/alerting.go:28`; `RecordingRule` `app/vmalert/rule/recording.go:26` | `config.Rule{Record, Alert}`, `ApiRule.Type` |
| T-51 | rule group | entity | "Each group has the following attributes" | `vm/vmalert.md:116` | `config.Group` `app/vmalert/config/config.go:25` | `rule.Group`, `ApiGroup` |
| T-52 | alert (inactive/pending/firing) | entity/state | "Alerts which have not yet been fired for long enough are considered pending." | `vm/vmalert.md:246-247` | `notifier.Alert` `app/vmalert/notifier/alert.go:17`; `AlertState` `:59` | `ApiAlert`, `KeepFiringSince`, `Stabilizing` |
| T-53 | notifier | role | "For sending alerting notifications `vmalert` relies on Alertmanager" | `vm/vmalert.md:17-20` | `Notifier` `app/vmalert/notifier/notifier.go:10` | `AlertManager`, `notifier.Target` |
| T-54 | datasource | role | "executes … rules against configured `-datasource.url`" | `vm/vmalert.md:17` | `config.Type` `app/vmalert/config/types.go:14` | `datasourceType`, `Querier` |
| T-55 | replay | operation | "rules backfilling (aka `replay`)" | `vm/vmalert.md:868` | `app/vmalert/replay.go:39` | — |
| T-56 | alert state persistence | value | "time series `ALERTS` and `ALERTS_FOR_STATE`" | `vm/vmalert.md:438-440` | `alertMetricName` `app/vmalert/rule/alerting.go:701` | — |
| T-57 | never-firing alerts | state | "vmalert can detect if alert's expression doesn't match any time series" | `vm/vmalert.md:1170` | stan `nomatch` `app/vmalert/web.go:60` | "noData" |
| T-58 | flapping alerts | state | "Transient alerts, that change state from inactive to firing too frequently" | `vm/vmalert.md:1148` | **brak w kodzie** (szukano `flapping` w app/, lib/) | — |
| T-59 | data delay | event | "Data delay is one of the most common problems when running rules." | `vm/vmalert.md:1100` | `EvalDelay` `app/vmalert/config/config.go:31` | `eval_delay`, `-rule.evalDelay` |
| T-60 | backup | entity | "`vmbackup` creates backups of VictoriaMetrics data" | `vm/vmbackup.md:17` | `actions.Backup` `lib/backup/actions/backup.go:29` | `backup_complete.ignore` |
| T-61 | HA pair | entity | "Two **identically configured** vmagent instances or clusters are usually called an HA pair." | `vm/vmagent.md:981` | **brak w kodzie** (szukano `haPair|HA pair`; pojęcie operacyjne) | — |
| T-62 | MDX | policy | "forward only VictoriaMetrics metrics to selected `-remoteWrite.url` destinations" | `vm/vmagent.md:279` | `lib/mdx/filter.go:1` (skrót nigdzie nie rozwinięty w kodzie) | `-remoteWrite.mdx.enable` |

Pliki evidence zawierają ~95 terminów z dokumentów i 22 koncepty z kodu. W tabeli jest 62 terminów Core i Supporting. Terminy Generic (vmauth `user`, `url_map`, load balancing, JWT/OIDC, flagi, service discovery providers) są tylko policzone: 7 obszarów.

**Brak w kodzie wg rodzaju** (11 liczonych):
- measure: 1 (T-07);
- value: 1 (T-27);
- operation: 2 (T-32, T-46);
- policy: 2 (T-33, T-45);
- entity: 3 (T-34, T-47, T-61);
- state: 2 (T-48, T-58).

T-49 jest tezą: jest wymieniony, nie liczony. 7 z 11 braków to funkcje Enterprise (3) albo klastra (4), których kodu nie ma w tym drzewie (zob. Q-10).

**Koncepty tylko w kodzie:**
- stan reguły `ok`/`nomatch`/`unhealthy` i `Health` (`app/vmalert/rule/web.go:78-85`) — *szukano w docs*: `nomatch` występuje tylko jako alias „never-firing”;
- powód odrzucenia targetu `relabeling`/`missing scrape URL`/`duplicate`/`sharding` (`lib/promscrape/targetstatus.go:351-358`) — *nie w próbce docs*;
- generacje IndexDB `indexDBTypePt`/`LegacyPrev`/`LegacyCurr` (`lib/storage/storage.go:1104-1114`) — *nie w próbce docs*;
- klasa rozmiaru partu `partInmemory/partSmall/partBig` (`lib/storage/partition.go:1346-1352`) — *nie w próbce docs*;
- znaczniki backupu `backup_complete.ignore`, `restore-in-progress`, `backup_locked.ignore` (`lib/backup/backupnames/filenames.go:8-20`) — *nie w próbce docs*;
- jednostka migracji vmctl `migrationstate.Unit` (`app/vmctl/migrationstate/state.go:18-22`) — *nie w próbce docs*;
- `Stabilizing` jako czwarta nazwa stanu keep-firing (`app/vmalert/rule/web.go:168-170`) — *nie w próbce docs*.

## Wiele znaczeń i granice kontekstów

| id | słowo | znaczenie A (kontekst, źródło) | znaczenie B (kontekst, źródło) | proponowane nazwy |
|---|---|---|---|---|
| B-01 | deduplication | **Storage**: największy timestamp na interwał, przy remisie największa wartość, w czasie merge i zapytania (`vm/README.md:1386-1395,1421-1422`; `lib/storage/dedup.go`) | **Stream Aggregation**: ostatnia próbka, starsze od już przyjętych są ignorowane (`vm/stream-aggregation/README.md:374`; `lib/streamaggr/deduplicator.go:18`) | „storage dedup” vs „stream dedup” |
| B-02 | replication / replicationFactor | **Storage cluster**: N kopii na N węzłach (`vm/Cluster-VictoriaMetrics.md:348`) | **Collection**: vmagent replikuje do każdego `-remoteWrite.url` (`vm/vmagent.md:141`); **Scraping**: `promscrape.cluster.replicationFactor` (`lib/promscrape/config.go:83`) | „storage replication”, „remote-write fan-out”, „scrape replication” |
| B-03 | tenant | **Storage cluster**: izolowana przestrzeń `accountID:projectID` (`vm/Cluster-VictoriaMetrics.md:453-460`) | **Single-node query**: tenant emulowany etykietą i `extra_label` (`vm/README.md:1760`, `:469`); **vmalert**: parametr grupy `tenant` (`vm/vmalert.md:528`) | „tenant” (klaster) vs „visibility scope” (single-node) |
| B-04 | AuthToken / Token | **Tenancy**: `accountID[:projectID]` (`lib/auth/auth.go:10-19`) | **Access proxy**: poświadczenie użytkownika `auth_token` (`app/vmauth/auth_config.go:72-76`); **JWT**: `jwt.Token` | „tenant token” vs „credential” |
| B-05 | MetricName | **Storage engine**: pełna tożsamość serii, `MetricGroup` + `Tags` (`lib/storage/metric_name.go:136-142`) | **Usage stats / vmctl**: sama wartość `__name__` (`lib/storage/metricnamestats/tracker.go:498`; `app/vmctl/migrationstate/state.go:21`) | „series name” vs „metric name” |
| B-06 | group | **Alerting**: grupa reguł (`app/vmalert/config/config.go:25`) | **Query topology**: vmstorage group (`vm/Cluster-VictoriaMetrics.md:197`); **Scraping**: `scraperGroup`; **Storage**: `MetricGroup` = `__name__` (`lib/storage/metric_name.go:138`) | „rule group”, „storage group”, „metric name” |
| B-07 | Type (vmalert) | **Datasource**: `prometheus`/`graphite`/`vlogs` (`app/vmalert/rule/web.go:40-41`) | **Rule kind**: `recording`/`alerting` (`app/vmalert/rule/web.go:106-107`) | „datasource type” vs „rule kind” |
| B-08 | cluster | **Storage cluster** vminsert/vmselect/vmstorage (`vm/Cluster-VictoriaMetrics.md:50-54`) | **Scraping**: klaster vmagentów (`lib/promscrape/config.go:66`); **Alerting**: tryb klastra Alertmanagera (`vm/vmalert.md:699`) | „storage cluster”, „scraper cluster” |
| B-09 | staleness | **Collection**: znacznik stale wysyłany na drucie (`vm/vmagent.md:841-846`; `decimal.IsStaleNaN`) | **Stream Aggregation**: `staleness_interval`, reset stanu serii (`lib/streamaggr/streamaggr.go:194`) | „stale marker” vs „staleness interval” |
| B-10 | block / part / row | **Storage**: blok wartości jednego TSID, part LSM, wiersz = próbka (`lib/storage/block.go:21`, `part.go:30`, `raw_row.go:36`) | **Delivery**: blok wysyłki remote write i blok kolejki (`app/vmagent/remotewrite/pendingseries.go:28`); **Backup**: part = zakres bajtów (`lib/backup/common/part.go:14-17`); **vmimport**: wiersz = cała seria (`lib/protoparser/vmimport/parser.go:41-45`) | kwalifikować kontekstem |
| B-11 | retention | **Lifetime**: jak długo dane są trzymane (`vm/README.md:1564`) | **Acceptance window**: „future retention” to okno przyjmowania (`vm/README.md:1591`) | „retention” vs „future acceptance window” |
| B-12 | rate | **Query**: `rate()` w MetricsQL (`vm/keyConcepts/keyConcepts.md:925`) | **Stream Aggregation**: wyjścia `rate_sum`/`rate_avg` (`vm/stream-aggregation/configuration.md:227-228`) | kwalifikować kontekstem |
| B-13 | Target | **Scraping**: endpoint scrape (`lib/promscrape/targetstatus.go:306`) | **Alerting**: endpoint notifiera (`app/vmalert/notifier/init.go:246-251`); **Relabeling**: `target_label` | „scrape target”, „notifier target” |
| B-14 | match | **Stream Aggregation**: selektor serii (`lib/streamaggr/streamaggr.go:174`) | **Relabeling**: szablon Graphite dla `action: graphite` (`lib/promrelabel/config.go:30-36`) | kwalifikować kontekstem |

Do tego dochodzą dwie nazwy jednego pojęcia, bez granicy kontekstu:
- **label/tag** (`prompb.Label` vs `storage.Tag`; w `lib/storage` 533 identyfikatory `Tag` na 213 `Label`);
- **sample/row/point** (`prompb.Sample`, `MetricRow`, `rawRow`, `WriteDataPoint`).

## Subdomeny

| subdomena | klasa | pojęcia | uzasadnienie |
|---|---|---|---|
| Przechowywanie szeregów (tożsamość serii, okno przyjmowania, retencja, dedup, kardynalność, usuwanie, partycje/party/IndexDB) | **Core** | T-01…T-23 | "fast, cost-effective, and scalable solution for monitoring and managing time series data" (`README.md:17`); "optimized for timeseries data, even when old time series are constantly replaced by new ones at a high rate" (`README.md:37`); "Long-term storage for Prometheus" (`README.md:39`) |
| Zapytania (MetricsQL/PromQL, limity zapytań, rollup cache, widoczność `extra_*`) | **Core** | T-24…T-30 | "Supports both PromQL and the more performant MetricsQL" (`README.md:42`); "Global query view … queried via a single query" (`README.md:44`) |
| Koszt przechowywania (Enterprise: downsampling, retention filters, series updates) | **Core** (kod poza drzewem) | T-32…T-34 | "Multiple retentions: Reducing storage costs" / "Downsampling: Reducing storage costs" (`README.md:66-67`) |
| Ingestion (protokoły push, limity etykiet, relabeling przy zapisie, metadata) | Supporting | T-31, T-37 | Lista "Various Protocols" (`README.md:45`): potrzebne do bycia "drop-in replacement" (`README.md:39`), ale protokoły należą do ekosystemu |
| Zbieranie i przekazywanie (vmagent: scrape, kolejka, sharding, MDX) | Supporting | T-38, T-42…T-44, T-61, T-62 | Komponent ekosystemu (`vm/README.md:100-102`); sens produktu leży w magazynie, do którego dane trafiają |
| Stream aggregation | Supporting | T-39…T-41 | "Powerful stream aggregation: Can be used as a StatsD alternative" (`README.md:40`) |
| Tenancy i widoczność | Supporting | T-35, T-36, T-30 | Prawdziwa izolacja tylko w klastrze; tenanci "automatically created" (`vm/Cluster-VictoriaMetrics.md:465`), reszta "stored in a separate relational database" (`:460-462`) |
| Topologia klastra (replikacja, re-routing, grupy, partial response) | Supporting (kod poza drzewem) | T-45…T-49 | "Scalability and cluster version" (`vm/README.md:1790`); kod vminsert/vmselect w tym drzewie to wersja single-node |
| Alerting i recording rules (vmalert) | Supporting | T-50…T-59 | "a service for processing Prometheus-compatible alerting and recording rules" (`vm/README.md:103`) |
| Backup/restore, snapshoty | Supporting | T-22, T-60 | Zależy od formatu snapshotów tego silnika; cel: "protect against hardware failures and accidental data loss" (`vm/vmbackup.md:17`) |
| Migracja (vmctl) | Supporting | — | Obniża koszt przejścia na produkt; wspiera hasło "drop-in replacement" (`README.md:39`) |
| Proxy dostępu (vmauth: użytkownicy, routing, JWT/OIDC, load balancing) | Generic | — | "HTTP proxy, which can authorize, route, and load balance requests" (`vm/vmauth.md:16`); to samo rozwiązuje każdy reverse proxy z auth |
| Platforma (flagi, HTTP server, logowanie, fs, encoding, SD providers) | Generic | — | Narzędzia procesu; non-goal "Adding unnecessary abstractions" (`vm/goals.md:39`) |

`vm/goals.md` opisuje cele procesu rozwoju, nie kryteria sukcesu produktu. Rdzeń oceniono więc z propozycji wartości w `README.md`.

## Niezmienniki i polityki

Statusy: **enforced** / **declared** / **ignored** / **contradicted** / **undocumented**.

### Seria czasowa i okno przyjmowania próbek (aggregate candidate, Core)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-01 | Raw sample | "rejects samples with timestamps before `1970-01-02T00:00:00.000Z`" / "doesn't accept samples with timestamps bigger than `now+2d`" / `-maxBackfillAge` | `vm/README.md:1586-1591,1604-1605` | enforced | `lib/storage/storage.go:1904-1923`, `lib/storage/table.go:439-454` | brak twardego progu w danych; `Storage.RegisterMetricNames` (`storage.go:1738`) tworzy partycję dla dowolnego timestampu (`table.go:586-600`), bez próbek |
| R-02 | Retention | "The **minimum retention** period is 24h or 1d." / "does not support indefinite retention" | `vm/README.md:1565,1585` | enforced | `app/vmstorage/main.go:141-144`; limit 100 lat `lib/storage/storage.go:39,189-191` | górny limit jest korygowany po cichu, bez logu |
| R-03 | Time series | "If any of these limits is reached, then incoming samples for new time series are dropped." | `vm/README.md:2178` | enforced | `lib/storage/storage.go:2120-2137` (add i RegisterMetricNames) | — |
| R-04 | Time series (kształt) | "time series that are hitting the limits will be dropped instead" (`-maxLabelsPerTimeseries`, `-maxLabelValueLen`) | `vm/changelog/CHANGELOG_2024.md:36` (nowsze niż `vm/keyConcepts/keyConcepts.md:345`) | declared | `app/vminsert/common/insert_ctx.go:115-128` → `lib/timeserieslimits/timeseries_limits.go:134-153` | pomijają: `app/vminsert/zabbixconnector/request_handler.go:40-61` (`WriteDataPoint` bez `TryPrepareLabels`) i wyjście agregacji `app/vminsert/common/streamaggr.go:254-280`; influx bez relabelingu przepuszcza N+1 etykiet (inference, `app/vminsert/influx/request_handler.go:120-147`) |
| R-05 | Deduplication | "leaves a single raw sample with the biggest timestamp" / "the sample with **the biggest value** is kept. Numerical values are preferred over stale markers." | `vm/README.md:1386-1395` | enforced | `lib/storage/dedup.go:48-49,74-75,112-113,138-139`; merge `lib/storage/block.go:166-176` | — |
| R-06 | Time series (usuwanie) | "Delete API doesn't support the deletion of specific time ranges" | `vm/README.md:685` | enforced | `app/vmselect/prometheus/prometheus.go:552-554` | — |
| R-07 | Time series (usuwanie) | "`-search.maxDeleteSeries` limits the number of unique time series that can be deleted by a single … call"; komentarz w kodzie: "If the number of the series exceeds maxMetrics, no series will be deleted and an error will be returned." | `vm/README.md:1226-1229`; `lib/storage/storage.go:1369-1370` | **contradicted** | limit per IndexDB partycji `lib/storage/index_db.go:1767-1777`; pętla po partycjach `lib/storage/storage.go:1395-1404` | test przypina limit per partycja (`lib/storage/storage_test.go:840-857`); błąd na późniejszej partycji zostawia wcześniejsze usunięcia (inference z kolejności); `/tags/delSeries` używa limitu 0 → `maxUniqueTimeseries` (`app/vmstorage/vmstorage.go:437-441`) → D-01 |
| R-08 | Delete / admin | "state-changing HTTP endpoints … no longer accept `GET` requests" | `vm/changelog/CHANGELOG.md:29,35` | enforced | `app/vmselect/main.go:404-418` (`CheckAuthFlag` + `CheckCSRF`); `app/vmstorage/main.go:318-369` | `/-/reload` w vmalert/vmauth nie robi CSRF (`app/vmalert/web.go:232-239`, `app/vmauth/main.go:167-176`); nie ma ich na liście w CHANGELOG |
| R-09 | IndexDB mode | "The flag must not change during the deployment's lifetime or else some or all of historical data will not be searchable." | `vm/README.md:1548-1551`; `vm/changelog/CHANGELOG.md:33` | **ignored** | — (szukano `disablePerDayIndex` w app/, lib/: tylko definicja `app/vmstorage/main.go:98,162` i gałęzie w `lib/storage/storage.go`; nic nie zapisuje trybu w katalogu danych) | zmiana flagi nie jest wykrywana → D-08 |
| R-10 | Storage (readonly) | "the storage stops accepting new data" | `app/vmstorage/main.go:78` (tekst flagi); `vm/Cluster-VictoriaMetrics.md:806-807` | declared | `app/vmstorage/vmstorage.go:134-136,151-153` | `DeleteSeries` i `RegisterMetricNames` (`app/vmstorage/vmstorage.go:433-458`), `/snapshot/create`, `/internal/force_merge` piszą mimo readonly → D-09 |
| R-11 | Rollup cache | "automatically resets response cache when samples with timestamps older than `now - search.cacheTimestampOffset` are ingested" | `vm/README.md:2481-2482` | enforced | wpięcie `app/victoria-metrics/main.go:99`; wywołanie przy zapisie `app/vmstorage/vmstorage.go:137` | Graphite `/tags/delSeries` nie resetuje cache po usunięciu (`app/vmselect/graphite/tags_api.go:33-75`) |

### Widoczność odczytu (policy, Core/Supporting)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-12 | Read visibility (`extra_label`/`extra_filters`) | "This functionality can be used for limiting the scope of time series visible to the given tenant." / "prevent clients from reading time series outside the extra filters enforced by an auth proxy" / "additional args can only narrow down the set of visible time series" | `vm/README.md:469,476-477`; `vm/changelog/CHANGELOG.md:37` | declared | merge AND `app/vmselect/searchutil/searchutil.go:173-246`; wywołania w query/query_range/export/labels i części Graphite (`app/vmselect/graphite/tags_api.go:39,187,275,356`) | pomijają filtr: `/api/v1/series/count` (`app/vmselect/prometheus/prometheus.go:752`, `SeriesCount(ctx, nil)`), `/api/v1/metadata` (`:728`), Graphite `/tags/<tag>` i `/tags` (`tags_api.go:424`, `:457`), `/metrics/index.json` (`metrics_api.go:205-211`, `NewSearchQuery(0, math.MaxInt64, nil, 0)`), `/metrics/find|expand` (`metrics_api.go:27,123`), `/api/v1/status/metric_names_stats` (`app/vmselect/stats/stats.go:16`); flaga `-search.ignoreExtraFiltersAtLabelsAPI` wyłącza filtr dla labels API (`prometheus.go:66-69`) → D-03 |

### Tenant (Supporting)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-13 | Tenant | "Each `accountID` and `projectID` is identified by an arbitrary 32-bit integer in the range `[0 .. 2^32)`. If `projectID` is missing, then it is automatically assigned to `0`." | `vm/Cluster-VictoriaMetrics.md:459-460` | declared | `lib/auth/auth.go:46-66` (uint32); JWT `vm_access` `lib/jwt/jwt.go:723-737` (uint32) | przestarzały claim `tenant_id` ma `int32` (`lib/jwt/jwt.go:527-531`), więc nie wyrazi `accountID ≥ 2^31` → D-13 |
| R-14 | Tenant (etykiety) | "These labels are automatically removed from samples before forwarding them to `vmstorage`." / "If `vm_account_id` or `vm_project_id` labels are missing or invalid, then … set to 0." | `vm/Cluster-VictoriaMetrics.md:521-522` | enforced | vmagent: etykiety klienta nadpisywane `app/vmagent/remotewrite/relabel.go:285-311` | po stronie vminsert klastra brak kodu w drzewie (Q-10) |

### Stream aggregation — polityka wejścia (Supporting)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-15 | Input policy | "Now, only input samples matching any aggregation are retained; all others are dropped." (oba `keepInput` i `dropInput` = true) | `vm/changelog/CHANGELOG_2025.md:129` | **contradicted** | vmagent `app/vmagent/remotewrite/remotewrite.go:529-534` | vminsert: `dropInput` jest sprawdzany tylko przy `keepInput=false` (`app/vminsert/common/insert_ctx.go:280-283,303-313`), więc trafia całe wejście → D-02 |
| R-16 | Aggregation config | "This option can't be enabled together with `-streamAggr.keepInput`" (`keep_metric_names`) | `vm/stream-aggregation/configuration.md:144-145` | declared | `lib/streamaggr/streamaggr.go:609-622` (przy `Options.KeepInput`) | vminsert nie przekazuje `KeepInput` w `Options` (`app/vminsert/common/streamaggr.go:59-65`) → D-12 |
| R-17 | Sharding ↔ aggregation | "Labels configured in `-remoteWrite.shardByURL.labels` must be a subset of the labels listed in `by`." / "…`ignoreLabels` must be a superset of the labels listed in `without`." | `vm/stream-aggregation/README.md:640,643` | **ignored** | — (szukano `shardByURL` w `lib/streamaggr`, `app/vmagent/remotewrite`: jest tylko wykluczenie `labels`/`ignoreLabels`, `remotewrite.go:225-228`) | → D-11 |

### Dostarczanie vmagent (Supporting)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-18 | Persistent queue | "When this limit is reached, `vmagent` drops the oldest data from disk in order to save newly ingested data." | `vm/vmagent.md:1052-1053` | enforced | `lib/persistentqueue/persistentqueue.go:358-385` | blok większy niż cały limit znika bez licznika (`:381-384`), reguła tylko w kodzie |
| R-19 | Cardinality (vmagent) | "These limits are applied globally, before workload is aggregated, replicated or sharded." | `vm/vmagent.md:1248` | enforced | `app/vmagent/remotewrite/remotewrite.go:525` (przed `sas.Push` w `:527`) | — |
| R-20 | Sharding | "`-remoteWrite.shardByURL.labels` and `-remoteWrite.shardByURL.ignoreLabels` are mutually exclusive." | `vm/vmagent.md:196` | enforced | `app/vmagent/remotewrite/remotewrite.go:225-228` | — |
| R-21 | Relabeling | "All labels that start with the `__` prefix are automatically removed from metrics after relabeling." | `vm/relabeling.md:1124-1125` | enforced | `FinalizeLabels` `lib/promrelabel/relabel.go:148-157`; wywołania `app/vminsert/relabel/relabel.go:152`, `app/vmagent/remotewrite/relabel.go:244`, `lib/promscrape/scrapework.go:1193` | — |

### vmalert (Supporting)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-22 | Rule group | "The name of the group. Must be unique within a file." | `vm/vmalert.md:119` | enforced | `app/vmalert/config/config.go:281-284` | — |
| R-23 | Rule group | "`vmalert` forbids defining duplicates - rules with the same combination of name, expression and labels within one group." | `vm/vmalert.md:231` | enforced | `app/vmalert/config/config.go:100-107` | — |
| R-24 | Rule | "The name of the alert. Must be a valid metric name." / "The name of the time series to output to. Must be a valid metric name." | `vm/vmalert.md:238,294` | **ignored** | — (`Rule.Validate` `app/vmalert/config/config.go:218-228` sprawdza tylko `record`/`alert`, `expr`, `__name__`; szukano walidacji nazwy w `app/vmalert`, `lib/promutil`, `lib/promrelabel`) | → D-10 |
| R-25 | Alert | "If exceeded, the rule will be marked with an error and all its results will be discarded." | `vm/vmalert.md:142-143` | enforced | `app/vmalert/rule/alerting.go:607-611` | skutek tylko w kodzie: alerty FIRING znikają bez przejścia do INACTIVE, więc bez powiadomienia „resolved” (inference) |
| R-26 | Alert | "If evaluation returns error … alert state doesn't change. If at least one evaluation returns no data, then alert's `for` state resets." | `vm/vmalert.md:1084-1085` | enforced | błąd → return przed zmianą stanu `app/vmalert/rule/alerting.go:460-462`; PENDING bez danych → usunięty `:562-570` | — |
| R-27 | Recording rule | "For recording rules to work `-remoteWrite.url` must be specified." | `vm/vmalert.md:324` | enforced | `app/vmalert/manager.go:144-149` | — |

### vmauth (Generic)

| id | kandydat | niezmiennik (cytat) | źródło | status | pilnowane w | luka |
|---|---|---|---|---|---|---|
| R-28 | JWT user | "`vmauth` selects the user whose `match_claims` map contains the **greatest number of entries**." | `vm/vmauth.md:463-465` | enforced | sortowanie `app/vmauth/jwt.go:203-207`, pierwszy pasujący `:288-292` | — |
| R-29 | Routing | "A request matching `deny_paths` is rejected with `403 Forbidden`" | `vm/vmauth.md:983` | enforced | `app/vmauth/main.go:439-452` | — |

**Reguły tylko w kodzie** (wiedza biznesowa, której dokumenty nie opisują):
- próbki NaN inne niż stale marker są odrzucane bez licznika (`lib/storage/storage.go:1897-1902`);
- usunięta seria wraca po ponownym zapisie (`lib/storage/storage.go:1777-1780`);
- znacznik `backup_complete.ignore` jest kasowany na starcie i tworzony na końcu (`lib/backup/actions/backup.go:72-83`); restore odmawia niekompletnego backupu (`lib/backup/actions/restore.go:90-99`); blokada `restore-in-progress` zatrzymuje start magazynu (`lib/storage/storage.go:230-234`);
- `-snapshotsMaxAge` (domyślnie 3d) może skasować snapshot, który vmbackup jeszcze czyta; ostrzega przed tym tylko tekst flagi (`app/vmstorage/vmstorage.go:34,99-116`);
- vmauth kieruje żądanie z nieprawidłowym tokenem do `unauthorized_user`, jeśli ten ma trasy (`app/vmauth/main.go:868-873`; pośrednio `vm/vmauth.md:1519`);
- JWT bez `exp` jest traktowany jako wygasły (`lib/jwt/jwt.go:622-624`); `vm_access.mode` (`CanRead`/`CanWrite`, `lib/jwt/jwt.go:631-655`) nie ma wywołań;
- seria jest oznaczana jako „zagregowana” przed `input_relabel_configs` i filtrami NaN/old (`lib/streamaggr/streamaggr.go:1077-1091`);
- scrape one-shot sprawdza złą zmienną błędu, więc licznik `label_limit` nie rośnie (`lib/promscrape/scrapework.go:604-609`);
- vmctl potwierdza migrację automatycznie, gdy stdout nie jest terminalem (`app/vmctl/utils.go:23-26`);
- nieaktywne alerty są usuwane po 15 min (`app/vmalert/rule/alerting.go:436,508-513`).

Żadna reguła nie dostała statusu **undocumented**. Najbliżej jest trasowanie nieprawidłowego tokenu do `unauthorized_user`, ale `vm/vmauth.md:1519` pośrednio je opisuje. Pytanie o `vm_access.mode` to Q-09.

## Rozjazdy MODEL vs KOD

| id | dokumenty mówią (najnowsze) | kod robi | dowód (path:line) | konsekwencja | naprawa |
|---|---|---|---|---|---|
| D-01 | `-search.maxDeleteSeries` ogranicza liczbę serii usuwanych przez jedno wywołanie (`vm/README.md:1226-1229`); komentarz w kodzie: przy przekroczeniu "no series will be deleted" (`lib/storage/storage.go:1369-1370`) | limit jest liczony osobno w IndexDB każdej partycji; partycje są przetwarzane po kolei i każda zapisuje usunięcia od razu | `lib/storage/storage.go:1395-1404`; `lib/storage/index_db.go:1767-1777`; test `lib/storage/storage_test.go:840-857` | usunięcie może objąć wielokrotność limitu (miesiące × limit); błąd w połowie zostawia częściowe usunięcie i zwraca `0, err` | **decision** (Q-01) |
| D-02 | oba `keepInput` i `dropInput` = true → "only input samples matching any aggregation are retained" (`vm/changelog/CHANGELOG_2025.md:129`) | vminsert (single-node) zapisuje całe wejście; vmagent zgodnie z dokumentacją | `app/vminsert/common/insert_ctx.go:280-283,303-313` vs `app/vmagent/remotewrite/remotewrite.go:529-534` | single-node zapisuje dane, które według dokumentacji mają być odrzucone | **code** (decyzja: CHANGELOG v1.129.0; plan `context/changes/refactor-opportunities/plan.md`) |
| D-03 | `extra_label`/`extra_filters` ograniczają zakres serii widocznych dla tenanta; dodatkowe argumenty mogą tylko zawężać (`vm/README.md:469,476-477`; `vm/changelog/CHANGELOG.md:37`) | sześć ścieżek odczytu w ogóle nie stosuje filtrów | `app/vmselect/prometheus/prometheus.go:728,752`; `app/vmselect/graphite/tags_api.go:424,457`; `app/vmselect/graphite/metrics_api.go:205-211`; `app/vmselect/stats/stats.go:16` | użytkownik ograniczony przez proxy widzi nazwy metryk, wartości etykiet, metadane i liczniki spoza swojego zakresu, chyba że vmauth zablokuje te ścieżki osobno | **code** (Q-02: czy któraś ścieżka jest celowo wyłączona) |
| D-04 | `keyConcepts`: "limits the number of labels per measurement to `40` and drops other labels" (`vm/keyConcepts/keyConcepts.md:345`) | cała seria jest odrzucana ("Samples with exceeding amount of labels are ignored") | `lib/timeserieslimits/timeseries_limits.go:27-30,134-153`; `app/vminsert/main.go:71` | czytelnik oczekuje obcięcia etykiet, a traci całą serię | **docs** (decyzja: `vm/changelog/CHANGELOG_2024.md:36` Update note 1) |
| D-05 | serie przekraczające limity etykiet są odrzucane (`vm/changelog/CHANGELOG_2024.md:36,43` — "Single-node VictoriaMetrics and `vminsert`") | handler zabbixconnector zapisuje przez `WriteDataPoint` bez `TryPrepareLabels`, więc bez limitów | `app/vminsert/zabbixconnector/request_handler.go:40-61`; `app/vminsert/common/insert_ctx.go:115-133` | przez jeden protokół przechodzi dowolna liczba i długość etykiet | **code** |
| D-06 | jak D-05 | wyjście stream aggregation w vminsert omija relabeling, limity etykiet i rate limiter oraz dostaje znacznik czasu flushu | `app/vminsert/common/streamaggr.go:254-280` | agregaty nie podlegają limitom (inference: zwykle mniej etykiet, ale dłuższa nazwa) | **decision** (Q-07) |
| D-07 | README: per-day index "stores entries for the same data as the global index" (`vm/README.md:1540-1541`) | przy włączonym per-day index indeks globalny nie jest zapisywany | `lib/storage/index_db.go:422-424`; `lib/storage/storage.go:2115-2118` | operator źle szacuje miejsce na dysku i zachowanie przy zmianie flagi | **docs** (decyzja: `vm/changelog/CHANGELOG.md:33` Update Note 3; commit `ffaddf71c` "lib/storage: disable global index") |
| D-08 | `-disablePerDayIndex` "must not change during the deployment's lifetime" (`vm/README.md:1548-1551`) | nic tego nie pilnuje; tryb nie jest zapisany w katalogu danych | `app/vmstorage/main.go:98,162`; `lib/storage/storage.go:273` | po zmianie flagi część historii przestaje być wyszukiwalna, bez żadnego komunikatu | **decision** (Q-03) |
| D-09 | readonly: "the storage stops accepting new data" (`app/vmstorage/main.go:78`) | readonly sprawdzają tylko `WriteRows`/`WriteMetadata`; usuwanie, rejestracja nazw, snapshot i force merge piszą dalej | `app/vmstorage/vmstorage.go:134-136,151-153` vs `:433-458` | zapisy indeksu przy zapełnionym dysku | **decision** (Q-04) |
| D-10 | nazwa alertu i rekordu "Must be a valid metric name" (`vm/vmalert.md:238,294`) | brak walidacji | `app/vmalert/config/config.go:218-228` | błędna nazwa przechodzi przez konfigurację i psuje serie `ALERTS`/rekordy dopiero w runtime (inference) | **decision** (Q-05) |
| D-11 | `shardByURL.labels` ⊂ `by`, `ignoreLabels` ⊇ `without` (`vm/stream-aggregation/README.md:640,643`) | brak walidacji | `app/vmagent/remotewrite/remotewrite.go:225-228` (sprawdzane jest tylko wzajemne wykluczenie) | po cichu niepoprawne agregaty przy shardingu | **decision** (Q-06) |
| D-12 | `keep_metric_names` "can't be enabled together with `-streamAggr.keepInput`" (`vm/stream-aggregation/configuration.md:144-145`) | single-node nie przekazuje `KeepInput`, więc walidacja nie zadziała | `app/vminsert/common/streamaggr.go:59-65`; `lib/streamaggr/streamaggr.go:609-622` | kolizja serii (agregat ma tę samą nazwę co wejście) | **code** (plan N3 w `context/changes/refactor-opportunities/plan-brief.md`) |
| D-13 | `accountID`/`projectID` z zakresu `[0 .. 2^32)` (`vm/Cluster-VictoriaMetrics.md:459`) | przestarzały claim JWT `tenant_id` ma typ `int32` | `lib/jwt/jwt.go:527-531` | tenanta ≥ 2^31 nie da się wyrazić w starym claimie | **decision** (Q-08) |

Status **contradicted** mają R-07 (D-01) i R-15 (D-02); oba mają tu wiersz.

## Nieaktualne dokumenty

- `vm/keyConcepts/keyConcepts.md:345` ("drops other labels") → zastąpione przez `vm/changelog/CHANGELOG_2024.md:36` (seria odrzucana w całości). Patrz D-04.
- `vm/README.md:1540-1541` (per-day index obok globalnego) → zastąpione przez `vm/changelog/CHANGELOG.md:33`. Patrz D-07.
- `vm/FAQ.md:561` (`indexdb` w `<-storageDataPath>/indexdb`) → zastąpione przez `vm/README.md:1533` ("Every data partition has its own indexDB") i per-partition index od v1.133.0.
- `vm/Cluster-VictoriaMetrics.md:473` (`/admin/tenants` zwraca wszystkich tenantów) → zastąpione przez `vm/changelog/CHANGELOG.md:139` (bez `start`/`end` zwraca tylko bieżący dzień).
- `vm/Cluster-VictoriaMetrics.md:591` ("previously `OR`" także dla `extra_label`) → sprzeczne z `vm/changelog/CHANGELOG.md:37` ("`extra_label` args were already merged with `and` logic").
- Komentarz w kodzie `lib/storage/storage.go:1369-1370` ("no series will be deleted") przeczy testowi `lib/storage/storage_test.go:840-857`. To pozycja dokumentacyjna po stronie kodu; zależy od Q-01.

## Ranking

Kolejność bazowa: status (contradicted > ignored > declared > enforced), potem subdomena (Core > Supporting > Generic). Odstępstwa mają opisany powód.

| # | kandydat | rodzaj | subdomena | status | powiązane ID | powód | gotowe, gdy… |
|---|---|---|---|---|---|---|---|
| 1 | Widoczność odczytu (`extra_label`/`extra_filters`) | policy | Core (zapytania) | declared | R-12, D-03, Q-02 | **przesunięte w górę: ekspozycja danych** — sześć ścieżek odczytu ignoruje filtr wstrzyknięty przez proxy, a producent traktuje naruszenia tej reguły jak advisory bezpieczeństwa (GHSA w `vm/changelog/CHANGELOG.md:37`) | test w `apptest/tests`, który dla każdej trasy odczytu z `app/vmselect/main.go` wysyła `extra_filters={team="a"}`, nie dostaje żadnej nazwy metryki, wartości etykiety, metadanej ani licznika pochodzącego z serii `team="b"` (albo trasa jest na liście wyjątków w docs zgodnie z Q-02) |
| 2 | Time series — usuwanie | aggregate | Core | contradicted | R-07, D-01, Q-01 | rdzeniowa operacja na serii; dokumentacja, komentarz w kodzie i test mówią trzy różne rzeczy | `DeleteSeries` z N seriami rozłożonymi na ≥ 2 partycje i `maxMetrics < N` daje wynik zgodny z odpowiedzią na Q-01, przypięty testem, a `rg -n "no series will be deleted" lib/storage` zwraca tylko zdanie zgodne z tym testem |
| 3 | Polityka wejścia stream aggregation | policy | Supporting | contradicted | R-15, R-16, D-02, D-12 | dwie implementacje jednej polityki rozjechały się; zmiana jest już zaplanowana (`context/changes/refactor-opportunities`) | przy `-streamAggr.keepInput=true -streamAggr.dropInput=true` single-node zapisuje tylko próbki dopasowane (test w `app/vminsert/common` przechodzi), a `keep_metric_names` + `keepInput` w single-node kończy się błędem konfiguracji |
| 4 | IndexDB — tryb indeksu | aggregate | Core | ignored | R-09, D-07, D-08, Q-03 | reguła z „must not change” nie ma żadnej ochrony; skutkiem jest niewyszukiwalna historia | start magazynu na istniejącym katalogu danych z inną wartością `-disablePerDayIndex` niż ta, z którą katalog powstał, jest wykrywany zgodnie z Q-03 (test przechodzi), a `vm/README.md:1540` nie twierdzi już, że oba indeksy są zapisywane |
| 5 | Time series — kształt (limity etykiet) | aggregate | Core | declared | R-04, D-04, D-05, D-06, Q-07 | **przesunięte nad #6–#7: zasięg** — dotyczy każdej przyjmowanej serii; jedna ścieżka protokołu omija gardę bez śladu w liczniku | seria z 41 etykietami wysłana przez zabbixconnector zwiększa `vm_rows_ignored_total{reason="too_many_labels"}` i nie trafia do magazynu; `vm/keyConcepts/keyConcepts.md` mówi „series dropped” |
| 6 | Rule (vmalert) — nazwa | aggregate | Supporting | ignored | R-24, D-10, Q-05 | reguła z dokumentacji bez walidacji | `TestParse_Failure` w `app/vmalert/config` zawiera przypadek `alert: "bad name!"`, który kończy się błędem (albo docs nie mówią już „Must be a valid metric name”, zgodnie z Q-05) |
| 7 | Sharding ↔ agregacja | policy | Supporting | ignored | R-17, D-11, Q-06 | błąd konfiguracji daje ciche, złe wyniki | vmagent z `shardByURL.labels=[pod]` i agregacją `by: [job]` nie startuje (albo docs opisują to jako zalecenie, nie „must”) |
| 8 | Storage — readonly | aggregate | Core | declared | R-10, D-09, Q-04 | dotyczy tylko zapisów indeksu przy pełnym dysku | w trybie readonly każda mutująca metoda `VMStorage` zwraca `errReadOnly`, chyba że jest wymieniona w docs jako wyjątek (test w `app/vmstorage/vmstorage_test.go`) |
| 9 | Tenant | aggregate | Supporting | declared | R-13, D-13, Q-08 | dotyczy tylko przestarzałego claimu | `rg -n 'AccountID int32\|ProjectID int32' lib app` nic nie zwraca |

**#1:** Przesunięte z miejsca 6 (declared, Core) do 1 z powodu ekspozycji danych.
- Reguła „extra filters mogą tylko zawężać zbiór widocznych serii” jest jedynym mechanizmem izolacji tenantów w single-node. Producent już raz naprawiał jej naruszenie jako lukę bezpieczeństwa.
- Kod pilnuje jej w zapytaniach, ale sześć tras odczytu buduje zapytanie z `nil` filtrami. Zwracają wtedy nazwy metryk, wartości etykiet, metadane i liczniki całej bazy.
- Wartość jest wysoka (Core, odczyt), a ryzyko rozproszone: każda nowa trasa musi pamiętać o `GetExtraTagFilters` sama, bo nic w warstwie wspólnej tego nie wymusza.

## Pytania

| id | pytanie | kto odpowie | odblokowuje |
|---|---|---|---|
| Q-01 | Czy `-search.maxDeleteSeries` ma działać per wywołanie (jak w README i komentarzu), czy per partycja miesięczna (jak w teście)? Czy nieudane usuwanie ma wycofać partycje usunięte wcześniej? | maintainer `lib/storage` | D-01, R-07, ranking #2 |
| Q-02 | Czy `/api/v1/series/count`, `/api/v1/metadata`, Graphite `/tags*`, `/metrics/*` i `metric_names_stats` są celowo wyłączone z `extra_label`/`extra_filters`? | maintainer vmselect / osoba od security advisories | D-03, R-12, ranking #1 |
| Q-03 | Czy magazyn ma wykrywać zmianę `-disablePerDayIndex` na istniejącym katalogu danych (odmowa startu albo ostrzeżenie)? | maintainer `lib/storage` | D-08, R-09, ranking #4 |
| Q-04 | Czy zapisy samego indeksu (usuwanie serii, `RegisterMetricNames`, snapshot, force merge) mają być blokowane w trybie readonly? | maintainer `lib/storage` / operator | D-09, R-10 |
| Q-05 | Czy vmalert ma walidować `alert`/`record` jako poprawne nazwy metryk, czy docs są tu za ostre? | maintainer vmalert | D-10, R-24 |
| Q-06 | Czy reguła `shardByURL.labels ⊂ by` ma być walidowana przy starcie, czy zostaje instrukcją dla użytkownika? | właściciel stream aggregation | D-11, R-17 |
| Q-07 | Czy wyjście stream aggregation w single-node ma celowo omijać relabeling, limity etykiet i rate limiter oraz dostawać czas flushu? | maintainer ingestion (vminsert) | D-06 |
| Q-08 | Czy przestarzały claim JWT `tenant_id` (int32) jest jeszcze obsługiwany i kiedy zostanie usunięty? | maintainer vmauth / `lib/jwt` | D-13, R-13 |
| Q-09 | Czy vmauth ma egzekwować `vm_access.mode` (read/write)? `CanRead`/`CanWrite` nie mają wywołań, a docs opisują `mode` tylko dla vmgateway (`vm/vmgateway.md:81`). | maintainer vmauth / product owner | reguły tylko w kodzie (JWT) |
| Q-10 | Gdzie żyje kod klastra: replikacja i re-routing vminsert, routing tenantów i partial response w vmselect, grupy vmstorage? (W tym drzewie `app/vminsert`/`app/vmselect`/`app/vmstorage` to pakiety single-node.) | właściciel repozytorium / release | T-45…T-48, R-14, ograniczenia |

## Niewiadome i ograniczenia

- **Brak PRD.** Reguły pochodzą z dokumentacji użytkownika, więc opisują zachowanie, a nie wymagania zatwierdzone przez właściciela. `vm/goals.md` mówi o procesie, nie o kryteriach sukcesu.
- **Kod Enterprise i klastra jest poza drzewem.** Dotyczy downsamplingu, retention filters, series updates, vmgateway, vmbackupmanager, replikacji, re-routingu i partial response. Reguły R29–R36 z `evidence/1-docs-language.md` i reguły klastra (R56–R61, R70–R74) nie dały się sprawdzić.
- **Próbka narracji:** CHANGELOG 2020–2024 przeczytany tylko celowanym `grep`. Dokumenty engineering (CONTRIBUTING, BestPractices, Troubleshooting, Release-Guide) nieprzeczytane.
- **Nie przeszukano:** 22 providerów service discovery, składni parserów protokołów, zdalnych backendów backupu (s3/gcs/azure), większości komponentów vmui.
- **Reguł nie rozstrzygnięto (nie mają statusu):**
  - atomowość partów ("storage never contains partially created parts", `vm/README.md:1489`);
  - nieujawnianie TSID (`vm/README.md:1527`);
  - FIFO kolejki vmagent (`vm/vmagent.md:1127-1128`);
  - odrzucanie ujemnych `for`/`keep_firing_for`.
- **Inference, nie test:**
  - częściowe usunięcie przy błędzie (D-01);
  - przepuszczanie N+1 etykiet przez influx;
  - utrata danych przy oznaczaniu serii jako „zagregowana” przed relabelingiem w streamaggr.
- **RPC vmselect** (`deleteSeries_v5`, `resetMetricNamesStats_v1`) chroni tylko handshake. Kto ma dostęp sieciowy do tego portu, to konfiguracja poza repozytorium.
