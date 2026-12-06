# Evidence: rules guarded in the code (group: ingestion)

Scope searched: `app/vminsert` (all), `app/vmagent` (all, incl. `remotewrite`), `lib/protoparser`, `lib/promrelabel`, `lib/streamaggr`, `lib/promscrape` (config, scrapework, scraper; SD providers not read), `lib/persistentqueue`, `lib/ingestserver`, `lib/writeconcurrencylimiter`, `lib/ratelimiter`, `lib/consistenthash`, `lib/vminsertapi`, `lib/tenantmetrics`. Read outside scope only to settle a cited rule: `lib/timeserieslimits/timeseries_limits.go`, `lib/auth/auth.go`, `lib/httpserver/path.go`, `lib/bloomfilter/limiter.go`, `app/vmstorage/vmstorage.go`, `app/victoria-metrics/main.go` (flag only).

Layers searched: flag definitions and their start-up validation, config parsers (`relabel_configs`, stream aggregation, `scrape_configs`), HTTP/TCP handlers, insert context (`InsertCtx`), remote-write fan-out/sharding, queues, limiters, tests next to code and `apptest/tests`.

Patterns used: `flag.(Int|Duration|Bool|String)`, `flagutil.New*`, `logger.Fatalf`, `return nil, fmt.Errorf`, `TryPrepareLabels`, `timeserieslimits.`, `IsExceeding`, `Dropped|dropped|ignored`, `TryPush|ErrQueueFullHTTPRetry`, `StatusCode`, `Timestamp == 0`, `IsReadOnly`, `^func Test`.

Not covered: service-discovery providers (`lib/promscrape/discovery/*`), per-protocol parser syntax rules (line formats), `lib/prompb` marshalling, vmui. There is no database: "hard (data)" does not occur in this group; the nearest equivalent is the storage read-only guard in `app/vmstorage` (storage group).

Important context (evidence): `app/vminsert` in this tree is the **single-node insert path**: it writes directly to `vmstorage.VMInsertAPI` (`app/vminsert/common/insert_ctx.go:292`), has no `netstorage` package, and `lib/vminsertapi/api.go:26-30` only declares `WriteRows`, `WriteMetadata`, `IsReadOnly`. Replication factor / storage-node sharding for vminsert was not found in this tree (searched `app/vminsert`, `lib/vminsertapi`). Sharding and replication in this group exist only in vmagent (`-remoteWrite.shardByURL*`, `-promscrape.cluster.*`).

## Guarded rules

### Series shape limits (labels per series, label name/value length)

| rule (inference, plain words) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| A series with more than N labels, or a label name/value longer than the limit, is not ingested. Source wording: "Series with superfluous labels are ignored" (`app/vminsert/main.go:71`). | app: `lib/timeserieslimits/timeseries_limits.go:134-152` (`IsExceeding`) | — | — | logs (throttled, 1 per 5s per reason, `:85-121`) and continues; counter `vm_rows_ignored_total{reason="too_many_labels"|"too_long_label_name"|"too_long_label_value"}` (`:52-60`) |
| vminsert enforces it with defaults 40 labels / 256 / 4096 bytes; values must be "in range 1..65535" | app: `app/vminsert/main.go:71-75`, start-up check `lib/timeserieslimits/timeseries_limits.go:34-43` (`logger.Fatalf("incorrect limit ...")`) | all vminsert protocol handlers via `InsertCtx.TryPrepareLabels` (`app/vminsert/common/insert_ctx.go:115-128`): graphite, opentsdb, opentsdbhttp, datadogv1/v2/sketches, prometheusimport, prompush (scrape), promremotewrite, vmimport, newrelic, csvimport, opentelemetry, native, influx (grep list) | **soft**: `app/vminsert/zabbixconnector/request_handler.go:51-59` applies relabeling and writes without `TryPrepareLabels` or `timeserieslimits` (bypass); aggregated output `app/vminsert/common/streamaggr.go:254-280` writes straight to `WriteRows` | ignored row, request succeeds |
| vmagent: same limits but **disabled by default** (0) and no range check | app: `app/vmagent/main.go:84-86`, `:123` (`timeserieslimits.Init`, not `MustInit`); applied after global relabeling in `app/vmagent/remotewrite/remotewrite.go:515-523` | every `TryPush`/`PushDropSamplesOnFailure` caller (one central path) | hard (app) for incoming data; output of global stream aggregation goes via `pushTimeSeriesToRemoteStoragesTrackDropped` (`remotewrite.go:576-585`) which skips this filter | ignored row |
| Influx without relabeling: label count is checked on tags before the metric-name label is added, then on the name label alone | `app/vminsert/influx/request_handler.go:120-147` | influx (vminsert) | inference: a row with exactly N tags + `__name__` (N+1 labels) passes; soft by one | — |
| Metric metadata whose `help`, metric family name or `unit` exceeds 65535 bytes is skipped (`metricMetadataMaxFieldValueSize = math.MaxUint16`) | `lib/timeserieslimits/timeseries_limits.go:166-206`; called at `app/vminsert/common/insert_ctx.go:180,213`, `app/vmagent/remotewrite/remotewrite.go:599-606` | vminsert + vmagent metadata paths | hard (app) (not configurable) | logs (throttled) and continues; `vm_rows_ignored_total{reason="too_long_metric_metadata_value"}` |
| Labels with empty value are dropped from a series ("Skip labels without values, since they have no sense") | `app/vminsert/common/insert_ctx.go:236-249,254-267`; pushgateway path labels `lib/protoparser/protoparserutil/extra_labels.go:76-79` | vminsert | hard (app) | silently corrects |
| A series left with no labels (e.g. after relabeling) is skipped | `app/vminsert/common/insert_ctx.go:119-121`; `app/vminsert/zabbixconnector/request_handler.go:54-57`; scrape `lib/promscrape/scrapework.go:1194-1197` | vminsert, scrape | hard (app) | swallowed silently (no counter found at these lines) |

### Series cardinality limits (vmagent and scrape)

| rule (inference) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| vmagent sends at most `-remoteWrite.maxHourlySeries` / `-remoteWrite.maxDailySeries` unique series; flag text: "The maximum number of unique series vmagent can send to remote storage systems during the last hour" | `app/vmagent/remotewrite/remotewrite.go:94-101` (flags), `:206-223` (limiter created), `:817-838` (`limitSeriesCardinality`), called at `:525` | all incoming data through `tryPush` | soft: aggregated output of global stream aggregation (`:576-585`) does not pass `limitSeriesCardinality` | logs (`logSkippedSeries`, throttled 5s, `:872-882`) and continues; counters `vmagent_hourly_series_limit_rows_dropped_total`, `vmagent_daily_series_limit_rows_dropped_total` (`:844-845`) |
| The "last hour/24 hours" window is a fixed window: the whole bloom filter is replaced every `refreshInterval` | `lib/bloomfilter/limiter.go:21-40` (`l.v.Store(newLimiter(maxItems))` on each tick) | — | inference: wording "during the last hour" vs fixed reset | — |
| `-1` or values above MaxInt32 mean MaxInt32 | `app/vmagent/remotewrite/remotewrite.go:1297-1313` | — | — | silently corrects |
| A scrape target may expose at most `series_limit` (`-promscrape.seriesLimitPerTarget`, per-job `series_limit`, label `__series_limit__`) unique series per 24h | `lib/promscrape/config.go:57,1005-1008,1313`; `lib/promscrape/scrapework.go:889-926` (`applySeriesLimit`, 24h limiter) | one-shot and stream-parse scrapes (`scrapework.go:633-636`, `:724-727`) | hard (app) | excess series dropped, count reported as `seriesLimitSamplesDropped` (`:646`, `:762`) |
| Pinned by tests: `apptest/tests/vmagent_remotewrite_test.go:367` (`TestSingleVMAgentCardinalityLimiter`), `lib/promscrape/scrapework_test.go:608-615` (SeriesLimit) | | | | |

### Scrape rules (limits, timeouts, staleness, duplicates, cluster membership)

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| A scrape whose samples after relabeling exceed `sample_limit` is rejected whole ("exceeds sample_limit=%d") and `up` becomes 0 | `lib/promscrape/scrapework.go:598-602,604-618` (one-shot), `:717-721` (stream) | hard (app) | named error, `vm_promscrape_scrapes_skipped_by_sample_limit_total` (`:450`) |
| A scrape with any sample whose labels exceed `label_limit` is rejected | `lib/promscrape/scrapework.go:1202-1207` (`errLabelsLimitExceeded`), `:709-713` | hard (app) | named error |
| **Finding:** in one-shot mode the label-limit rewrite/counter tests `err` (scrape fetch error) instead of `scrapeErr`, so `vm_promscrape_scrapes_skipped_by_label_limit_total` is not incremented there | `lib/promscrape/scrapework.go:604-609` vs `:708-710` | evidence of the variable; effect is inference | scrape still fails with the raw `label_limit exceeded` error |
| Uncompressed scrape response bigger than `-promscrape.maxScrapeSize` (16MiB default) / `max_scrape_size` fails the scrape | `lib/promscrape/config.go:89`; `lib/promscrape/scrapework.go:549-563` | hard (app) | named error, `maxScrapeSizeExceeded` counter |
| `scrape_timeout` larger than `scrape_interval` is cut to `scrape_interval` ("Limit the `scrape_timeout` with `scrape_interval` like Prometheus does") | `lib/promscrape/config.go:934-939` | hard (app) | silently corrects |
| Sample timestamp from the target is used only with `honor_timestamps` and non-zero; otherwise scrape time | `lib/promscrape/scrapework.go:1208-1211` | hard (app) | silently corrects |
| When a target disappears (not on graceful shutdown), stale markers are sent for every series of the last scrape; disabled by `-promscrape.noStaleMarkers` / `no_stale_markers` | `lib/promscrape/scrapework.go:342-367`, `:930-960`; flag `lib/promscrape/config.go:56,1001-1004` | hard (app) | "Do not send staleness markers on graceful shutdown as Prometheus does" (`:347`) |
| Two targets with identical labels: the second is dropped | `lib/promscrape/scraper.go:380-393` | hard (app) | logs (`skipping duplicate scrape target`, suppressible by `-promscrape.suppressDuplicateScrapeTargetErrors`) and registers dropped target |
| `job_name` is required and unique across `scrape_configs` | `lib/promscrape/config.go:911`, `:558` | hard (app) at load | named error (startup fatal `scraper.go:120`; reload keeps previous config `scraper.go:184,202`) |
| Unknown YAML fields are rejected unless `-promscrape.config.strictParse=false` | `lib/promscrape/config.go:58,146` | hard (app) | named error |
| A target is skipped when relabeling removes all labels, when it belongs to another cluster member, or when no scrape URL can be built | `lib/promscrape/config.go:1239-1264` | hard (app) | dropped target registered with reason (relabeling / sharding / missing URL) |
| Bad target-level overrides (`__tenant_id__`, `__scrape_interval__`, `__scrape_timeout__`, `__max_scrape_size__`, `__series_limit__`, `__sample_limit__`, `__label_limit__`, `__stream_parse__`) skip only that target | `lib/promscrape/config.go:1270-1343`; caller logs and continues `:1090-1108`, `:1164-1168` | hard (app) per target | logs and continues |
| Cluster of scrapers: `memberNum` must be in `[0..membersCount)` and `membersCount >= 1`; a target goes to `replicationFactor` consecutive members by hash of (sharding) labels | `lib/promscrape/config.go:106-117`, `:1177-1222`, `:1249-1257` | hard (app) at start-up (`logger.Fatalf`) | named fatal error |
| `replicationFactor > membersCount` is not rejected; member list then wraps and contains duplicates | `lib/promscrape/config.go:83` (flag), `:1204-1222` (no upper-bound check); searched `lib/promscrape` for other uses of `clusterReplicationFactor`: only `:1252` | inference | — |
| Pinned by tests: `lib/promscrape/scrapework_test.go:546-615` (SampleLimit/LabelLimit/SeriesLimit) | | | |

### Ingestion back-pressure (concurrency, rate, request size)

| rule (inference) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| At most `-maxConcurrentInserts` (2x CPU) insert requests are processed at once; others wait up to `-insert.maxQueueDuration` (1m) | `lib/writeconcurrencylimiter/concurrencylimiter.go:20-27,110-135` | stream parsers: prometheus, graphite, zabbixconnector, influx, opentsdb, csvimport, vmimport, native (`GetReader`); block protocols via `protoparserutil.ReadUncompressedData` (`lib/protoparser/protoparserutil/compress_reader.go:44-47`) | hard (app) for parsed requests (both vminsert and vmagent share the parsers) | named error, HTTP 503 ("cannot process insert request for %.3f seconds because %d concurrent insert requests are executed") |
| Ingestion rate limit `-maxIngestionRate` samples/s: ingestion "is paused when the limit is exceeded" (blocks, does not reject) | `lib/ratelimiter/ratelimiter.go:49-78`; vmagent `app/vmagent/remotewrite/remotewrite.go:102,363-370,497`; single-node `app/victoria-metrics/main.go:38,102` -> `app/vminsert/common/insert_ctx.go:28-35,286` | vmagent: before relabeling, every `tryPush` block; vminsert: in `FlushBufs` after stream aggregation dropped rows | soft on vminsert: aggregated output `streamaggr.go:278` writes without `Register` (inference: not counted) | blocks; counters `vmagent_max_ingestion_rate_limit_reached_total` / `vm_max_ingestion_rate_limit_reached_total` |
| Request size caps: `-maxInsertRequestSize` 32MiB (remote write), `-opentelemetry.maxRequestSize` 64MiB, `-datadog.maxInsertRequestSize` 64MiB, `-newrelic.maxInsertRequestSize` 64MiB, `-opentsdbhttp.maxInsertRequestSize` 32MiB, `-influx.maxRequestSize` 64MiB / `-influx.maxLineSize` 256KiB, `-import.maxLineLen` 10MiB, `-zabbixconnector.maxLineLen` 32MiB | `lib/protoparser/*/stream/streamparser.go` (see grep list), check in `lib/protoparser/protoparserutil/compress_reader.go:92-94,100-110` | per protocol | hard (app) | named error ("too big decompressed data size exceeding -%s=%d bytes") |

### Timestamps

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| A sample without timestamp gets the current server time | graphite `lib/protoparser/graphite/stream/streamparser.go:166-171` (also `-1`), opentsdb `lib/protoparser/opentsdb/stream/streamparser.go:159-164`, opentsdbhttp `lib/protoparser/opentsdbhttp/stream/streamparser.go:56-61`, newrelic `lib/protoparser/newrelic/stream/streamparser.go:46-51`, datadogv1 `lib/protoparser/datadogv1/parser.go:36-42`, datadogv2 `lib/protoparser/datadogv2/parser.go:41-48` (`<= 0`), prometheus text `lib/protoparser/prometheus/stream/streamparser.go:186-195`, csv `lib/protoparser/csvimport/stream/streamparser.go:184-191`, influx `lib/protoparser/influx/stream/streamparser.go:267,306,317` | hard (app) per protocol | silently corrects |
| Timestamps are truncated to protocol-specific precision (`-graphiteTrimTimestamp` 1s, `-opentsdbTrimTimestamp` 1s, `-influxTrimTimestamp`/`-csvTrimTimestamp`/`-opentsdbhttpTrimTimestamp` 1ms) | flags in `lib/protoparser/*/stream/streamparser.go` (grep list) | hard (app) | silently corrects |
| No check for too-old / future sample timestamps was found in the ingestion layer | searched `lib/protoparser`, `app/vminsert`, `app/vmagent` for `tooOld|too old|future|Timestamp (==|<=) 0` | unknown here (retention checks, if any, are in storage group) | — |
| Aggregated series written by vminsert stream aggregation carry the flush wall-clock time, not the aggregate's own timestamp | `app/vminsert/common/streamaggr.go:255,269-270` (`ts.Samples[0].Timestamp` not used) | hard (app) | silently corrects (inference on intent) |

### Tenants (multitenancy)

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| vmagent accepts tenant-scoped data only under `/insert/{tenant}/...` and only with `-enableMultitenantHandlers` | `app/vmagent/main.go:597-619`, flag `app/vmagent/remotewrite/remotewrite.go:46` | hard (app) | non-`insert` prefix: path not handled (`:610-614`) |
| Tenant format `accountID[:projectID]`, both uint32; `multitenant` = no token | `lib/auth/auth.go:38-66` | hard (app) | named error, HTTP error (`app/vmagent/main.go:615-618`) |
| If the path has no valid tenant segment and headers are enabled (`-enableMultitenancyViaHeaders`, default true), tenant comes from `AccountID`/`ProjectID` headers, defaulting to `0:0` | `lib/httpserver/path.go:90-105,140-160`; `app/vmagent/main.go:88,236-241` | hard (app) | silently corrects (default tenant) |
| Tenant becomes labels `vm_account_id`/`vm_project_id`; any client-supplied labels with those names are discarded and replaced | `app/vmagent/remotewrite/relabel.go:285-311`, applied `app/vmagent/remotewrite/remotewrite.go:506-508` | hard (app) | silently corrects |
| Metadata gets the tenant from the token | `app/vmagent/remotewrite/remotewrite.go:592-598` | hard (app) | — |
| Scrape target tenant via `__tenant_id__` | `lib/promscrape/config.go:1269-1277` | vmagent only: vminsert scrape callback discards the token (`app/vminsert/main.go:108-110`, `func(_ *auth.Token, ...)`) and metadata tenant is reset to 0 (`app/vminsert/common/insert_ctx.go:100-101`) | ignored silently in vminsert |
| Per-tenant inserted-rows counters | `lib/tenantmetrics/counter_map.go:29-52`; e.g. `app/vmagent/promremotewrite/request_handler.go:20-21,77-80` | observability only | — |

### Relabeling and stream-aggregation configuration validity

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Each relabel `action` requires/forbids specific fields (e.g. "missing `target_label` for `action=replace`", "`source_labels` must contain at least two entries for `action=keep_if_equal`", hashmod "`modulus` ... must be greater than 0", unknown action rejected) | `lib/promrelabel/config.go:263-400` | hard (app) at load | named error; startup fatal (`app/vminsert/relabel/relabel.go:35`, `app/vmagent/remotewrite/relabel.go:66`); on reload "preserving the previous config" (`app/vminsert/relabel/relabel.go:59`, `app/vmagent/remotewrite/relabel.go:151`) |
| `-remoteWrite.urlRelabelConfig` / `-remoteWrite.streamAggr.config` / `-remoteWrite.queuePath` counts must not exceed / must match `-remoteWrite.url` count | `app/vmagent/remotewrite/relabel.go:172`, `app/vmagent/remotewrite/streamaggr.go:80`, `app/vmagent/remotewrite/remotewrite.go:310-312,944-947` | hard (app) | named error / fatal |
| Aggregation `interval` required and >= 1s; `dedup_interval` <= `interval` and `interval` a multiple of it; `staleness_interval` >= `interval` | `lib/streamaggr/streamaggr.go:524-564` | hard (app) | named error |
| `by` and `without` exclusive; `outputs` non-empty, no duplicates, known names; `quantiles()` phi in [0..1] | `lib/streamaggr/streamaggr.go:597,652,773-844` | hard (app) | named error |
| `keep_metric_names` needs exactly one single-series output and cannot be combined with `-streamAggr.keepInput` ("as it may result in time series collision") | `lib/streamaggr/streamaggr.go:609-622` | hard (app) | named error |
| Test claims "staleness_interval should be multiple of interval" but the config used (`outputs: ["quantiles"]`) is invalid anyway; no multiple-of check exists in code | `lib/streamaggr/streamaggr_test.go:109-114` vs `lib/streamaggr/streamaggr.go:557-565` | inference: test does not pin the rule it names | — |
| Pinned by tests: `lib/promrelabel/config_test.go:201` (`TestParseRelabelConfigsFailure`), `lib/streamaggr/streamaggr_test.go:16` (`TestAggregatorsFailure`), `:326` (reload failure) | | | |

### Stream aggregation input handling

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| NaN samples (incl. Prometheus stale markers) are not aggregated | `lib/streamaggr/streamaggr.go:1108-1112` | hard (app) | counter `vm_streamaggr_ignored_samples_total{reason="nan"}` |
| With `ignore_old_samples` or windows, samples older than the current interval are not aggregated | `lib/streamaggr/streamaggr.go:1114-1119` | hard (app) | counter `...{reason="too_old"}` |
| **Finding:** a series is marked "matched/aggregated" before `input_relabel_configs` and before NaN/old-sample filtering, so it is removed from the pass-through output (when `keepInput=false`) even when the aggregator then discards it | `lib/streamaggr/streamaggr.go:1077-1091` (mark at `:1080`, relabel drop at `:1087-1091`); consumers `app/vmagent/remotewrite/remotewrite.go:526-536,1146-1167`, `app/vminsert/common/insert_ctx.go:277-285` | evidence of order; data loss is inference | swallowed silently (only `reason="nan"/"too_old"` counters; no counter for relabel-deleted) |
| **vminsert vs vmagent drift:** `keepInput=true` + `dropInput=true`: vmagent keeps only aggregated series ("if both keep_input and drop_input are true, we keep only the aggregated series"); vminsert keeps all input (dropInput is only consulted when keepInput is false) | `app/vmagent/remotewrite/remotewrite.go:529-534`, `:1149-1164` vs `app/vminsert/common/insert_ctx.go:280-283,303-313` | evidence | — |

### Remote write delivery (vmagent)

| rule (inference) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| At least one `-remoteWrite.url`, scheme http/https only | `app/vmagent/remotewrite/remotewrite.go:191-193`, `:1002-1007` | hard (app) | fatal |
| Data is replicated to every `-remoteWrite.url`, unless `-remoteWrite.shardByURL`, then each series goes to `shardByURLReplicas` URLs chosen by consistent hash of (selected) labels; if replicas >= URL count, it replicates | `app/vmagent/remotewrite/remotewrite.go:635-697,724-777`; `lib/consistenthash/consistent_hash.go:17-53` | hard (app) | — |
| `shardByURL.labels` and `shardByURL.ignoreLabels` are exclusive; `mdx.enable` and `shardByURL` are exclusive; with `shardByURL` all URLs must share the same `disableOnDiskQueue` | `app/vmagent/remotewrite/remotewrite.go:225-228`, `:336-338`, `:194-204` | hard (app) | fatal |
| Shard identity includes URL position (`"%d:%s", i+1, url`), so reordering URLs re-shards | `app/vmagent/remotewrite/remotewrite.go:341-345` | inference | — |
| Inference: with `shardByURL` the "skip unhealthy shard" branch is not reached, because `getEligibleRemoteWriteCtxs` returns all URLs when `shardByURL` is set ("always use all configured remote writes to preserve stable metrics distribution") | `app/vmagent/remotewrite/remotewrite.go:553-557`, `:701-721,728` | inference | — |
| A block is retried forever with exponential back-off (`retryMinInterval`..`retryMaxInterval`, `Retry-After` honoured) except: 409 -> dropped; 400/415 -> zstd block re-packed to snappy and protocol downgraded, snappy block dropped | `app/vmagent/remotewrite/client.go:426-525` | hard (app) | 409/400/415: logs (throttled) and drops, `vmagent_remotewrite_packets_dropped_total` |
| Persistent queue size `-remoteWrite.maxDiskUsagePerURL`: oldest blocks are dropped to make room; minimum rounded up to chunk size | `lib/persistentqueue/persistentqueue.go:358-385`; `app/vmagent/remotewrite/remotewrite.go:952-957` | hard (app) | `vm_persistentqueue_blocks_dropped_total`/`bytes_dropped_total`; min value: logs and silently corrects |
| **Finding:** a single block larger than `maxPendingBytes` is dropped without incrementing any dropped counter | `lib/persistentqueue/persistentqueue.go:381-384` ("The block is too big to put it into the queue. Drop it.") | evidence | swallowed silently |
| With `-remoteWrite.disableOnDiskQueue`, a full in-memory queue makes `TryPush` fail -> client gets HTTP 429 ("remote storage systems cannot keep up with the data ingestion rate; retry the request later") | `lib/persistentqueue/fastqueue.go:131-139,229-260`; `app/vmagent/remotewrite/remotewrite.go:132-138,436-449`; every vmagent handler (`TryPush` grep: 16 call sites return `ErrQueueFullHTTPRetry`) | hard (app) | named error 429 |
| ... unless `-remoteWrite.dropSamplesOnOverload` or several URLs with any `disableOnDiskQueue`: then samples for the blocked URL are dropped and the request succeeds | `app/vmagent/remotewrite/remotewrite.go:249-253,559-573,1178-1185` | hard (app) | `vmagent_remotewrite_samples_dropped_total` |
| Scraped data in vmagent is always pushed with drop-on-failure | `app/vmagent/main.go:173` -> `app/vmagent/remotewrite/remotewrite.go:413-420` | hard (app) | dropped, counted per URL |
| A single sample/metadata bigger than `-remoteWrite.maxBlockSize` after splitting is dropped | `app/vmagent/remotewrite/pendingseries.go:345-374` | hard (app) | logs (`Warnf`, not throttled) and drops |
| `-remoteWrite.queues` capped at 16x CPUs and >= 1 | `app/vmagent/remotewrite/remotewrite.go:161-163,959-966` | applies to pending-series count and HTTP connections; sender workers use the uncapped flag (`app/vmagent/remotewrite/client.go:213-227`) — inference | silently corrects |
| On start, queues under `-remoteWrite.tmpDataPath` not matching a current URL are deleted (unless `-remoteWrite.keepDanglingQueues` or `-remoteWrite.queuePath`) | `app/vmagent/remotewrite/remotewrite.go:273-304` | hard (app) | logs ("removing dangling queue") — pending data of renamed URLs is discarded |
| `-remoteWrite.significantFigures` / `-remoteWrite.roundDigits` round sample values before sending | `app/vmagent/remotewrite/pendingseries.go:176-189` | hard (app), config-driven | silently corrects (by design) |
| Pinned by tests: `app/vmagent/remotewrite/remotewrite_test.go:211` (`TestShardAmountRemoteWriteCtx`), `:342`; `lib/persistentqueue/persistentqueue_test.go:318` (`TestQueueLimitedSize`); `lib/persistentqueue/fastqueue_test.go:291,327,368` (disabled PQ); `app/vmagent/remotewrite/client_test.go:15,74,93`; `lib/consistenthash/consistent_hash_test.go:9` | | | |

### Storage availability as seen from vminsert

| rule | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Writes fail with 503 when storage rejects them (e.g. read-only mode: "the storage is in read-only mode; check -storage.minFreeDiskSpaceBytes") | `app/vmstorage/vmstorage.go:130-158` (storage group); mapped in `app/vminsert/common/insert_ctx.go:292-300`, metadata `:193-199,223-229` | hard (app) | named error, HTTP 503 |

## Soft and client-only rules

No UI in this group; no client-only rules.

- **Label limits (vminsert)** — soft. Bypass: `app/vminsert/zabbixconnector/request_handler.go:40-61` (no `TryPrepareLabels`); `app/vminsert/common/streamaggr.go:254-280` (aggregates written directly). Influx no-relabel path lets N+1 labels through (`app/vminsert/influx/request_handler.go:120-147`, inference).
- **Label limits (vmagent)** — off by default (`app/vmagent/main.go:84-86`); aggregated global output bypasses them (`app/vmagent/remotewrite/remotewrite.go:576-585`).
- **vmagent hourly/daily series limits** — bypassed by global stream-aggregation output (`remotewrite.go:576-585`) and by per-URL aggregation output (`pushInternalTrackDropped`, `:1220-1230`).
- **Ingestion rate limit (single-node)** — registered in `FlushBufs` only (`insert_ctx.go:286`); aggregate writes (`streamaggr.go:278`) not registered (inference).

## Writers that work against a guard

- `app/vminsert/common/streamaggr.go:254-280` (`pushAggregateSeries`) writes to storage with `skipStreamAggr` and directly via `vmstorage.VMInsertAPI.WriteRows`, skipping relabeling, label limits, the rate limiter, and replacing timestamps with now.
- `app/vmagent/remotewrite/relabel.go:285-311` overwrites any client-sent `vm_account_id`/`vm_project_id`.
- `app/vmagent/remotewrite/remotewrite.go:273-304` deletes persisted queues of URLs no longer configured (opposes the persistence guarantee of the on-disk queue).
- `lib/persistentqueue/persistentqueue.go:358-379` drops oldest persisted blocks once `maxDiskUsagePerURL` is reached.

## Failure handling

Findings (logs and continues / swallowed silently / silently corrects):

- Swallowed silently: oversized block in persistent queue (`lib/persistentqueue/persistentqueue.go:381-384`); series deleted by stream-aggr `input_relabel_configs` but marked matched (`lib/streamaggr/streamaggr.go:1080-1091`); series with no labels (`app/vminsert/common/insert_ctx.go:119-121`, `lib/promscrape/scrapework.go:1194-1197`); scrape tenant in vminsert (`app/vminsert/main.go:108-110`).
- Logs and continues: label-limit rejections (throttled to 1 log per 5s per reason, `lib/timeserieslimits/timeseries_limits.go:85-121`); vmagent cardinality skips (`remotewrite.go:872-882`); vminsert scrape write errors (`app/vminsert/prompush/push.go:47-48,79-81,87-89`); vminsert aggregate write errors — remaining aggregates in the batch are abandoned (`app/vminsert/common/streamaggr.go:270-280`); remote storage 409/400/415 (`client.go:457-500`); bad targets (`lib/promscrape/config.go:1106-1108,1164-1168`); config reload failures keep previous config (relabel, stream aggr, scrape).
- Silently corrects: missing timestamps -> now; timestamp trimming; `scrape_timeout` capped; empty-value labels dropped; default tenant `0:0`; `maxDiskUsagePerURL`/`queues` clamped; series-limit `-1` -> MaxInt32.
- Counter accuracy (inference): vminsert `vm_rows_inserted_total` counts rows before the label-limit skip (`app/vminsert/promremotewrite/request_handler.go:47` vs `:58`; same pattern in other handlers); one-shot scrape label-limit counter not incremented (`lib/promscrape/scrapework.go:605`).
- Named errors: concurrency limit 503, queue full 429, storage unavailable 503, request too big, sample_limit/label_limit/max_scrape_size, config validation.

## Atomicity

There are no transactions; each operation below is a sequence of independent writes.

- **vminsert request** — rows are flushed to storage in chunks: per parser callback (`stream.Parse(..., func(rows) error { return insertRows(...) })`, e.g. `app/vminsert/zabbixconnector/request_handler.go:28-30`) and when the name buffer passes 16MiB (`app/vminsert/common/insert_ctx.go:163-167`). An error after an earlier flush returns an error to the client while earlier rows are already stored (partial write; inference: client retry duplicates them).
- **vminsert samples then metadata** — `FlushBufs` then `WriteMetadata` (`app/vminsert/promremotewrite/request_handler.go:75-83`); a metadata failure returns an error after samples were stored.
- **vmagent TryPush** — documented: "TryPush may send partial data from wr on unsuccessful attempt, so repeated call for the same wr may send the data multiple times" (`app/vmagent/remotewrite/remotewrite.go:424-425`). Blocks of `maxRowsPerBlock` are pushed one by one (`:483-544`); metadata pushed before series (`:453-455`); with replication, one URL may accept while another fails (`:660-670`).
- **Stream-parse scrape** — "Mark the scrape as failed even if it already read and pushed some samples to remote storage" (`lib/promscrape/scrapework.go:736-742`); `sample_limit` in stream mode fails after earlier chunks were pushed (`:716-729`).
- **Persistent queue** — block write and metainfo flush are separate (`lib/persistentqueue/persistentqueue.go:386-388`, metainfo flush `:107`, `:332`); on open, corrupted/unknown chunk files are removed or skipped (`:214-307`, `skipBrokenChunkFile`) — logs and continues, data loss on corruption.

## Scheduled and asynchronous work

| rule depending on later work | trigger | handler reached? |
| --- | --- | --- |
| vmagent pending series flushed every `-remoteWrite.flushInterval` (1s) | ticker `app/vmagent/remotewrite/pendingseries.go:74-97`, started at `:51` from `newPendingSeries` | yes; failed periodic flush result ignored (`_ = ps.wr.tryFlush()` `:95`) but data kept for next tick (`:165-174`, reset only on success) |
| Remote write sending/retry | workers started in `client.init` `app/vmagent/remotewrite/client.go:213-227`, loop `sendBlockHTTP` `:426-525` | yes |
| Hourly/daily/series-limit window reset | ticker in `lib/bloomfilter/limiter.go:27-37`, created at `app/vmagent/remotewrite/remotewrite.go:207,216` and `lib/promscrape/scrapework.go:891` | yes |
| Stream aggregation flush every `interval` | `a.wg.Go(runFlusher)` `lib/streamaggr/streamaggr.go:763-765`, ticker `:891-894` | yes |
| Deduplication flush every `dedup_interval` | `lib/streamaggr/deduplicator.go:71,167` | yes |
| Scrape loop per target, stale markers on target removal | `lib/promscrape/scrapework.go:324-372` | yes |
| Config reload on SIGHUP (relabel, stream aggr, scrape) | `app/vmagent/remotewrite/remotewrite.go:237,258-270`; `app/vminsert/relabel/relabel.go:51-62`; `app/vminsert/common/streamaggr.go:100,113-122`; `lib/promscrape/scraper.go:184` | yes; plus `-promscrape.configCheckInterval` (`scraper.go:44`, handler `:202`) |
| In-memory queue flushed to file after 5s idle | `lib/persistentqueue/fastqueue.go:171-179` — called from `tryWriteBlock` (`:242`), i.e. on the next write, not by a timer | inference: no timer found in `fastqueue.go`; flush happens only when a new block arrives |
| On shutdown, readers get 5s to send stale markers; in-memory blocks persisted even with PQ disabled | `lib/persistentqueue/fastqueue.go:142-169,211-218`; `app/vmagent/remotewrite/client.go:527-550` | yes |

No handler without a trigger, and no trigger without a handler, was found in this scope.

## Unknowns

- Whether storage-side guards (retention window, `-storage.maxHourlySeries`, deduplication) apply to vminsert writes — storage group.
- Whether the influx N+1 label case and the vminsert zabbixconnector bypass are intentional (no test found; searched `app/vminsert/*/` for `_test.go` covering limits: none in those dirs).
- Whether `-remoteWrite.queues` above the 16x-CPU cap really starts that many workers (inference from `client.go:213` vs `remotewrite.go:961-966`).
- Whether the stream-aggr "marked matched before input relabel" behaviour is intended; the current branch has an open change named "C2 stream aggregation input filter" (commit `3618c9fe5`), not read here.
- Cluster-version vminsert (replication factor, storage-node hashing, `lib/vminsertapi` RPC handshake rules) is not in this tree beyond the API interface.

## Commands run

- `cat` brief and `context/domain/evidence/0-sources.md`
- `ls` of scope directories
- `grep -rn -E 'flag\.(Int|Duration|Bool|String|Uint|Float)|flagutil\.New'` over scope
- `grep -rn -E 'TryPrepareLabels|timeserieslimits\.'` over `app`, `lib`
- `grep -rn -E 'StartIngestionRateLimiter|maxIngestionRate|writeconcurrencylimiter\.(GetReader|IncConcurrency)'`
- `grep -rn -iE 'Timestamp (==|<=) 0|currentTimestamp|tooOld|future'` over `lib/protoparser`, `app/vminsert`, `app/vmagent`
- `grep -n -E 'return nil, fmt.Errorf|fmt.Errorf'` over `lib/promrelabel/config.go`, `lib/streamaggr/streamaggr.go`, `lib/promscrape/config.go`
- `grep -rn 'TryPush\(|PushDropSamplesOnFailure|ErrQueueFullHTTPRetry'` over `app/vmagent`
- `grep -n` for limits/staleness in `lib/promscrape/scrapework.go`; `errLabelsLimitExceeded`
- `grep -rn 'clusterReplicationFactor|shardByURLReplicas'`; `grep -rn 'IsReadOnly()'`
- `grep -n '^func Test'` over relevant `_test.go` files and `apptest/tests`
- `sed -n` / `nl` reads of the cited line ranges
