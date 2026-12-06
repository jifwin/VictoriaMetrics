# Evidence: rules guarded in the code (group: storage)

Scope searched: `lib/storage` (incl. `metricsmetadata`), `lib/mergeset`, `app/vmstorage`, `app/victoria-metrics/main.go`, `lib/snapshot` (+ `snapshotutil`), `lib/fs` (flock only), `lib/backup/{actions,backupnames,common}`, `app/vmbackup`, `app/vmrestore`, `lib/timeserieslimits`, `lib/vminsertapi`, `lib/vmselectapi`. HEAD 5aa7c41a9.
Layers searched: entry points (flag definitions + startup validation, HTTP handlers in `app/vmstorage/main.go`, RPC server `lib/vmselectapi/server.go`), application layer (`app/vmstorage/vmstorage*.go`), domain/persistence (`lib/storage`, `lib/mergeset`), background jobs (watchers/tickers), backup/restore tools. There is no SQL database: every guard is *hard (app)* at best — the on-disk format accepts anything the Go code writes.
Patterns used: flag declarations and their `Fatalf/Panicf` checks; `if ... { continue }` / `return` guards on write paths; drop counters (`*.Add(1)` near `continue`); `Errorf` returns; `IsReadOnly`; tenant checks; tickers/`wg.Go` for scheduled work; `_test.go` names that pin rules.
Not covered: query-side rules in `app/vmselect` and ingestion-side rules in `app/vminsert` / `app/vmagent` (other groups) — only noted where a storage guard surfaces there. `lib/backup/*remote` providers not inspected. HTTP routing for `/api/v1/admin/tsdb/delete_series` lives in `app/vmselect` (not chased).

Labels: **E** = evidence (read in code this session), **I** = inference, **U** = unknown.

## Guarded rules

### Retention window (past and future)

| rule (inference, my words) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| Retention must be at least one day. Flag text: "Data with timestamps outside the retentionPeriod is automatically deleted. The minimum retentionPeriod is 24h or 1d." (`app/vmstorage/main.go:30`) | startup: `app/vmstorage/main.go:141-144` (`"-retentionPeriod cannot be smaller than a day"`) | process start (single-node binary) | hard (app) | named error, process exits (Fatalf) |
| Retention is capped at 100 years; non-positive means max | domain: `lib/storage/storage.go:39` (`retentionMax = 100 * 12 * retention31Days`), `:189-191` | `MustOpenStorage` | hard (app) | **silently corrects** (clamps, no log) |
| Future retention must be at least 2 days. Flag: "Data with timestamps bigger than now+futureRetention is automatically deleted. The minimum futureRetention is 2 days." (`main.go:32-33`) | startup `app/vmstorage/main.go:145-148`; domain `lib/storage/storage.go:192` (`max(opts.FutureRetention, retention2Days)`) | process start; any `MustOpenStorage` caller | hard (app) | Fatalf at app; silently corrects in lib |
| Ingested samples older than now-maxBackfillAge are rejected. Flag: "Samples with timestamps older than now-maxBackfillAge are rejected during data ingestion. By default, or when set to 0, -maxBackfillAge equals to -retentionPeriod" (`main.go:34-38`) | domain: `lib/storage/storage.go:193-196` (clamp to retention), `lib/storage/table.go:439-441` (`getMinMaxIngestionTimestamps`), `lib/storage/storage.go:1904-1913` | `Storage.add` (all `AddRows` writers) | hard (app) on `add`; see soft note on `RegisterMetricNames` | **logs and continues** (row dropped; first error logged throttled at `storage.go:2099-2101`, `logger.WithThrottler(...5s)` at `:2108`; counter `vm_rows_ignored_total{reason="small_timestamp"}` `app/vmstorage/main.go:501`) |
| Ingested samples later than now+futureRetention are rejected: "cannot insert row with too big timestamp %d exceeding the current time" | `lib/storage/table.go:443-454`; `lib/storage/storage.go:1915-1923` | `Storage.add` | hard (app) on `add` | logs and continues; counter `reason="big_timestamp"` `main.go:500` |
| Absolute timestamp bounds: `minUnixMilli` "corresponds to the first millisecond of the second day of the Unix Epoch … Negative timestamps aren't supported"; `maxUnixMilli` = 2262-03-31T23:59:59.999Z | `lib/storage/time.go:122-148`, applied in `table.go:445-448` | `add`, `searchAndMerge` (`storage.go:1142-1144` clamps query start) | hard (app) | dropped as too-small (add); query range silently corrected |
| Race safety net: rows that reach partition creation outside the window are dropped — "Silently skip row outside retention, since it should be deleted anyway." | `lib/storage/table.go:385-392` | `table.MustAddRows` slowest path | hard (app) | **swallowed silently** (no counter, no log) |
| Data outside retention is removed: whole monthly partitions dropped | `lib/storage/table.go:460-499` (`retentionWatcher`, drops `pt.tr.MaxTimestamp < now-retention` or `MinTimestamp > now+futureRetention`) | background | hard (app), eventual | n/a (deletion) |
| …parts entirely older than retention removed | `lib/storage/partition.go:1584-1616` (`removeStaleParts`) | background | hard (app), eventual | counted in `*RowsDeleted` |
| …blocks/samples older than retention dropped during merges: "Skip blocks out of the given retention." | `lib/storage/merge.go:85-90`, `:205-219` (`skipSamplesOutsideRetention`), deadline from `lib/storage/partition.go:1428` | every part merge | hard (app), eventual | counted in `rowsDeleted` |
| …blocks older than retention hidden on read: "Skip the block, since it contains only data outside the configured retention." | `lib/storage/search.go:228`, `:285-288` | `Search.NextMetricBlock` (data reads) | hard (app) for data blocks | silently filtered |
| Optional: queries outside the retention window are refused: "the given time range %s is outside the allowed -retentionPeriod=%s, -futureRetention=%s according to -denyQueriesOutsideRetention" | flag `app/vmstorage/main.go:66-68`; `lib/storage/storage.go:1268-1282`; called only at `:1294` (`SearchTSIDs`) and `:1333` (`SearchMetricNames`) | data search, metric-name search | **soft** — see below | named error |

Tests pinning: `lib/storage/storage_synctest_test.go:994` (`TestStorage_futureAndHistoricalRetention`), `:1077` (`TestStorage_defaultFutureRetention`), `:1135` (`TestStorage_partitionsOutsideRetentionAreRemoved`), `:1234` (`TestStorage_denyQueriesOutsideRetention`), `:1499` (`TestStorageAddRows_MaxBackfillAge`); `apptest/tests/max_backfill_age_test.go:12,32`; `lib/storage/storage_test.go:4187` (`TestStorage_futureTimestamps`).

### Sample validity on write

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| NaN values other than the Prometheus staleness marker are not stored: "Skip NaNs other than Prometheus staleness marker, since the underlying encoding doesn't know how to work with them." | `lib/storage/storage.go:1897-1902` | `Storage.add` | hard (app) | **swallowed silently** (no dedicated counter, no log; only visible as `rowsReceivedTotal - rowsAddedTotal`, `storage.go:1697-1701`) |
| Metric names that cannot be parsed are dropped | `lib/storage/storage.go:1956-1963`, `:1988-1995`, `:2020-2026` (`s.invalidRawMetricNames.Add(1)`) | `add`, `RegisterMetricNames` (`:1783-1822`) | hard (app) | logs and continues; counter `reason="invalid_raw_metric_name"` `app/vmstorage/main.go:502` |
| Value precision must be in [1..64] bits: "precisionBits must be in the range [1...64]" | `app/vmstorage/vmstorage.go:41-43` → `lib/encoding/encoding.go:69-74` | process start | hard (app) | Fatalf |
| Index entries longer than 64 KiB are dropped: "skipping adding too long item to indexdb" | `lib/mergeset/table.go:264-270`, limit `lib/mergeset/encoding.go:181-184` | all indexdb writes | hard (app) | logs (throttled 5s, `table.go:282`) and continues; counter `TooLongItemsDroppedTotal` `table.go:661`. **I:** the data row is still written (`storage.go:2103`), so such a series may be stored but not findable — not verified by a test. |
| Labels per series / label name / label value length limits: "Samples with exceeding amount of labels are ignored." (`lib/timeserieslimits/timeseries_limits.go:27-30`) | check `timeseries_limits.go:134-153`; range validation `:34-43` (name/value len 1..65535; **maxLabelsPerTimeseries is not range-checked**); call sites are outside this group: `app/vminsert/common/insert_ctx.go:122`, `app/vminsert/influx/request_handler.go:126,141`, `app/vmagent/remotewrite/remotewrite.go:515-518` | ingestion (other groups) | soft from storage's view: `Storage.AddRows` does not check it (I, no call in `lib/storage`) | logs (throttled) and continues; counters `vm_rows_ignored_total{reason="too_many_labels"…}` registered in `Init` `:46-63` |
| Metric metadata fields > 64 KiB (`math.MaxUint16`) are ignored | `lib/timeserieslimits/timeseries_limits.go:167-205`; call sites `app/vminsert/common/insert_ctx.go:180`, `app/vmagent/remotewrite/remotewrite.go:601` | ingestion (other groups) | soft (storage `AddMetadataRows` `storage.go:2664-2666` does not check) | logs and continues |

### Read-only mode (free disk space)

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| Storage stops accepting new data below the free-space threshold. Flag: "The minimum free disk space at -storageDataPath after which the storage stops accepting new data" (`app/vmstorage/main.go:78`) | state: `lib/storage/storage.go:288` (at open), `:758-795` (watcher, 1s ticker; logs "switching the storage at %s to read-only mode") | — | — | — |
| …writes of samples and metadata are refused: `errReadOnly = "the storage is in read-only mode; check -storage.minFreeDiskSpaceBytes command-line flag value"` | `app/vmstorage/vmstorage.go:134-136` (`WriteRows`), `:151-153` (`WriteMetadata`), `:158` | all `VMInsertAPI.WriteRows/WriteMetadata` callers found: `app/vminsert/common/insert_ctx.go:193,223,292`, `app/vminsert/common/streamaggr.go:278`, `app/victoria-metrics/self_scraper.go:96,108` | **soft** — `lib/storage.Storage.AddRows` (`storage.go:1679`) has no read-only check; other mutating paths skip it (below) | named error → HTTP 503 at `app/vminsert/common/insert_ctx.go:296-300` (other group) |
| …background merges stop | `lib/storage/partition.go:538,571,604`; `lib/mergeset/table.go:1092,1125`; resume via `notifyReadWriteMode` `storage.go:775-779,797-800` | background | hard (app) | silent stop |
| Exposed as gauge `vm_storage_is_read_only` | `app/vmstorage/main.go:419-423` | — | — | — |

### Series cardinality limits

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| At most N new unique series per hour / per 24h. Flag: "The maximum number of unique series can be added to the storage during the last hour. Excess series are logged and dropped." (`app/vmstorage/main.go:69-76`); `-1` means `math.MaxInt32` (tracking without enforcing) `:654-670` | limiter init `lib/storage/storage.go:241-246`; check `:2120-2137` | `add` slow path `:1971-1975`; `RegisterMetricNames` `:1757-1760` | hard (app) on both writers found. **I:** the check sits after the "same name as previous row" fast path (`:1940-1969`), so only first occurrence per batch is counted — consistent with "unique series" | logs (once per 5s, `:2139-2150`) and continues; counters `reason="hourly_limit_exceeded"/"daily_limit_exceeded"` `main.go:503-508` |

Test: `lib/storage/storage_test.go:2010` (`TestStorageRowsNotAdded_SeriesLimitExceeded`).

### Deduplication

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| "Leave only the last sample in every time series per each discrete interval equal to -dedup.minScrapeInterval > 0" (`app/vmstorage/main.go:57-58`); "De-duplication is disabled if dedupInterval is 0" (`lib/storage/dedup.go:9-27`) | merge time: `lib/storage/block.go:166-176` (`deduplicateSamplesDuringMerge`), `dedup.go:96-158` | every part merge (`block_stream_writer.go:140`) | hard (app), eventual (only after merge) | silently corrects (by design); counter `dedupsDuringMerge` |
| Tie-break: "if multiple samples have the same timestamp, choose the maximum value … always prefer a non-decimal.StaleNaN value" | `lib/storage/dedup.go:48-49,74-75,112-113,138-139` | query-time and merge-time dedup | hard (app) | silently corrects |
| Historical (non-current-month) partitions get a final dedup pass when their parts were merged with a smaller interval; current month is skipped ("Do not run force merge for the current month") | `lib/storage/table.go:506-582`, `lib/storage/partition.go:1199-1206` (`isFinalDedupNeeded`: `dedupInterval > minDedupInterval`), part header stamped `partition.go:1439` | background | hard (app), eventual | errors logged `table.go:551-553` and continue |
| Final-dedup check interval ≥ 1h: "-storage.finalDedupScheduleCheckInterval cannot be smaller than 1 hour" | `app/vmstorage/main.go:130-132` | process start | hard (app) | Fatalf |

Query-time dedup is applied in `app/vmselect/netstorage/netstorage.go:454,640` (other group, not chased). Tests: `lib/storage/dedup_test.go:56,97,216,293`.

### Series deletion

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| Deletion requires at least one tag filter: "missing tag filters" | `app/vmstorage/vmstorage.go:447-449`; lib returns 0 silently for empty filters `lib/storage/storage.go:1379-1381` | `VMStorage.DeleteSeries` (HTTP via vmselect, RPC `deleteSeries_v5` `lib/vmselectapi/server.go:580`) | hard (app) at app layer; lib no-ops | named error / no-op |
| Deletion is refused when the filter matches more than maxMetrics series. Doc: "If the number of the series exceeds maxMetrics, no series will be deleted and an error will be returned." (`storage.go:1369-1370`) | `lib/storage/index_db.go:1767-1778` (`searchMetricIDs` → `errTooManyTimeseries` `:2745-2750`) | `Storage.DeleteSeries` `storage.go:1375-1414` | **soft — the limit is per indexDB (per monthly partition), not per request.** Pinned by `lib/storage/storage_test.go:790-857`: "the number of metrics to delete at once (999) is applied per partition index, the DeleteSeries() must succeed" | named error. See Atomicity for partial deletion. |
| Deleted series disappear from merged data: "Skip blocks for deleted metrics." | `lib/storage/merge.go:79-83` | merges | hard (app), eventual | silent drop |
| Deletion is by series, not by time range (I) | `vmstorage.go:433-450` computes `tr` but `s.DeleteSeries(ctx, qt, tfss, maxMetrics)` gets no range; `index_db.go:1771` searches `db.tr` (whole partition) | — | I | — |
| Deleted series re-ingested later are re-registered: "If the TSID is deleted, we re-register time series." | `lib/storage/storage.go:1777-1780`; `add` checks `deletedMetricIDs.Has` at `:1948,1980` | add, RegisterMetricNames | hard (app) | — |

Tests: `lib/storage/storage_test.go:533,725,790,858,937,1347`; `lib/storage/index_db_test.go:2223`.

### Query resource limits (storage side)

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| A query may not match more than `-search.maxUniqueTimeseries` series: "the number of matching timeseries exceeds %d; either narrow down the search or increase -search.max* command-line flag values" | flag `app/vmstorage/vmstorage.go:27-28`; default computed `:45-48,63-76`; request limit capped `:196-204`; enforced `lib/storage/index_db.go:1981-1984,2745-2750` | all searches via `setupTfss` | **soft (I)**: enforced per indexDB; `searchAndMerge` (`storage.go:1138-1224`) merges per-partition results without re-checking, although `SearchTSIDs` doc says "The method will fail if the number of found TSIDs exceeds maxMetrics" (`storage.go:1288`) | named error |
| Label names / values results capped at `-search.maxTagKeys` / `-search.maxTagValues` (100e3) | `vmstorage.go:29-32`, `:337-339`, `:384-386`; truncation `lib/storage/storage.go:1226-1258` ("If result contains more than maxResults elements, it is truncated") | label APIs | hard (app) | **silently corrects** (truncates, no error) |
| Graphite `/metrics/find` suffixes: "more than -search.maxTagValueSuffixesPerSearch=%d suffixes returned" | `vmstorage.go:33`, `:363-375` | TagValueSuffixes | hard (app) | named error |
| Graphite `__graphite__` filter: "more than %d time series match Graphite query %q" | `vmstorage.go:489-493` | setupTfss | hard (app) | named error |
| Concurrency: requests beyond `-search.maxConcurrentRequests` wait up to `-search.maxQueueDuration`, then "couldn't start executing the request in %.3f seconds" | `lib/vmselectapi/server.go:535-558`; flags `app/victoria-metrics/main.go:40-45` | vmselect RPC server (enabled by `-vmselectAddr`, `app/vmstorage/main.go:39-42,185-196`) | hard (app) for RPC; HTTP path is other group | named error; counters `concurrencyLimitReached/Timeout` `server.go:119-120` |
| RPC payload bounds: "too many metric names in a single request; got %d; mustn't exceed %d" (1024*1024); "too big data size" | `lib/vmselectapi/server.go:597-610`, `:398-400` | RPC | hard (app) | named error |

Tests: `app/vmstorage/vmstorage_test.go:16,42,67`; `lib/vmselectapi/server_test.go:48-1454` (per-RPC tests).

### Tenancy (single-node acting as vmstorage)

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| A single-node holds one tenant: flags "The accountID of the stored data" / "The projectID of the stored data"; must fit uint32 | `app/vmstorage/vmstorage_with_tenant_id.go:19-20`, `:24-29` | process start | hard (app) | Fatalf |
| Requests for another tenant see nothing / delete nothing: "the method will return an interator that will return no data" (`:55-57`); "no metrics will be deleted and the method will return 0" (`:221-223`) | `hasValidTenantID` `:269-271`, `isValidTenantID` `:281-283`; applied at `:63,119,150,163,176,193,212,225,244,261` | InitSearch, SearchMetricNames, LabelValues, TagValueSuffixes, LabelNames, SeriesCount, TSDBStatus, DeleteSeries, GetMetricNamesUsageStats, GetMetadataRecords | **soft**: `RegisterMetricNames` (`:233-235`) and `ResetMetricNamesUsageStats` (`:251-253`) have no tenant check; multitenant queries bypass (`sq.IsMultiTenant ||` `:270`), so a multitenant DeleteSeries deletes this node's data; `tt == nil` passes (`:276`) | **swallowed silently** (empty result, no error, no counter) |
| Metadata kept per tenant | `lib/storage/metricsmetadata/storage.go:294-304` (`perTenantStorage[tenantID]`) | metadata add | hard (app) | — |

Test: `apptest/tests/vmsingle_vmselect_rpc_test.go:115` (`TestMixedDeleteSeries`, tenants `12:34`, `56:78`, `multitenant`).

### Admin endpoints (snapshots, force merge, force flush)

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| `/internal/force_merge`, `/internal/force_flush`, `/internal/log_new_series` require their authKey and pass CSRF check | `app/vmstorage/main.go:252-257`, `:274-279`, `:286-291`; flags `:45-47,112` | HTTP | hard (app) | handled by `httpserver.CheckAuthFlag/CheckCSRF` (not read) |
| `/snapshot/*` (and Prometheus `/api/v1/admin/tsdb/snapshot`) require `-snapshotAuthKey`; create/delete/delete_all also CSRF | `app/vmstorage/main.go:310-388` (auth `:318`, CSRF `:325,355,369`) | HTTP | hard (app) | as above |
| Snapshot names must match `^[0-9]{14}-[0-9A-Fa-f]+$` (timestamp YYYYMMDDhhmmss) | `lib/snapshot/snapshotutil/snapshotutil.go` (`snapshotNameRegexp`, `Time`); `lib/storage/storage.go:506-509` ("invalid snapshotName"); listing skips others `:495-498` | delete, list, stale cleanup | hard (app) | named error; non-matching dirs silently ignored |
| Only an existing snapshot can be deleted: "cannot find snapshot %q" | `app/vmstorage/vmstorage.go:515-526` | `/snapshot/delete` | hard (app) | named error (JSON) `main.go:361-365` |
| Snapshots older than `-snapshotsMaxAge` (default 3d) are deleted automatically. Flag: "Make sure that backup process has enough time to finish the backup before the corresponding snapshot is automatically deleted" | `app/vmstorage/vmstorage.go:34`, `:99-116`; `lib/storage/storage.go:530-549` | background | hard (app); **no link to running backups** (I: nothing in scope checks whether a snapshot is being backed up) | Panicf on unexpected error |
| Force merge may target a partition prefix | `app/vmstorage/main.go:260-271`; `lib/storage/table.go:292-310` | HTTP | — | runs in background; error only logged (`main.go:266-268`), HTTP already returned |

### Backup and restore

| rule | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| A backup is complete only when the `backup_complete.ignore` marker exists; marker is deleted first and created last | `lib/backup/actions/backup.go:72-83`; `lib/backup/actions/copy.go:36-46`; name `lib/backup/backupnames/filenames.go:19-20` | vmbackup (both modes) | hard (app) | named error |
| Restore refuses incomplete backups: "cannot find %s file in %s; this means either incomplete backup or old backup; pass -skipBackupCompleteCheck" | `lib/backup/actions/restore.go:90-99`; bypass flag `app/vmrestore/main.go:34` | vmrestore | hard (app), with explicit override | named error |
| Storage refuses to start after an interrupted restore: "FATAL: incomplete vmrestore run; run vmrestore again or remove lock file %q" | lock created `lib/backup/actions/restore.go:79-81,425-431`; removed only on success `:259`; checked `lib/storage/storage.go:230-234` | restore → storage open | hard (app) | Panicf (process stops) |
| One process per data directory (storage and vmrestore use the same `flock.lock`) | `lib/fs/fs.go:284-294`; `lib/storage/storage.go:228`; `lib/backup/actions/restore.go:76` | open/restore | hard (OS lock) | Panicf "make sure a single process has exclusive access" |
| Backup destination must not be inside `-storageDataPath`: "-dst=%q can not point to the directory with VictoriaMetrics data" | `app/vmbackup/main.go:222-224`, helper `:228-255` | vmbackup | hard (app) | named error → Fatalf |
| `-snapshotName` and `-snapshot.createURL` are mutually exclusive; snapshot name validated; `-origin` required when neither is set | `app/vmbackup/main.go:78-80`, `:188-189`, `:269-271` | vmbackup | hard (app) | Fatalf / named error |
| Parts may not escape the destination dir: "refusing to write part %q outside destination directory %q" | `lib/backup/actions/util.go:198-206`; called `restore.go:112`, `backup.go:136-140` | restore, backup with remote fs | hard (app) | named error |
| Partial restore (`-restoreSince` / `-restorePartitions`) restores whole monthly partitions and skips the legacy non-partitioned IndexDB; refused unless `-allowPartialRestoreWithoutLegacyIndex`: "data written before the upgrade to v1.133.0 won't be searchable after the restore" | `lib/backup/actions/restore.go:115-131`, `:362-421`; flag sanity `app/vmrestore/main.go:66-68` | vmrestore | hard (app), explicit override | named error; override logs Warn `:125-126` |
| Partial restore must select at least one partition: "-restoreSince and -restorePartitions don't select any of %d partitions" | `lib/backup/actions/restore.go:416-418` | vmrestore | hard (app) | named error |

Tests: `lib/backup/actions/restore_test.go:41,197`, `lib/backup/actions/util_test.go:9`, `app/vmbackup/main_test.go:8`, `lib/snapshot/snapshotutil/snapshotutil_test.go` (`TestValidate_Failure`), `lib/storage/storage_test.go:1735,1830`.

### Legacy compatibility (`*_legacy.go`)

| rule | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Legacy (pre-partitioned) indexDBs are read-only: "BUG: registration of new series is disabled for indexDB %q" | opened with `noRegisterNewSeries=true` `lib/storage/index_db_legacy.go:86`; guards `lib/storage/index_db.go:418-420`, `:3135-3137` | hard (app) | Panicf |
| At most two legacy indexDBs (prev, curr) are kept; older ones and a "next" one are removed at startup | `lib/storage/storage_legacy.go:120-139` | hard (app) | silently corrects (logs Info, deletes dirs) |
| Legacy indexDBs are rotated out once per retention period (offset 4am UTC, `-retentionTimezoneOffset`), then disappear | `lib/storage/storage_legacy.go:186-203`, `:211-231`, `:259-283`; flag `app/vmstorage/main.go:54-56` | hard (app) | — |
| Deletes and snapshots also cover legacy indexDBs | `storage_legacy.go:233-257`, `:285-317`; `storage.go:1386-1404` | hard (app) | named error |

## Soft and client-only rules

No UI in scope; no client-only rules found.

1. **Read-only mode** — checked in `app/vmstorage/vmstorage.go:134,151` only. Bypasses (E): `VMStorage.RegisterMetricNames` (`vmstorage.go:453-458`, reached from `app/vmselect/graphite/tags_api.go:144` and RPC `registerMetricNames_v3` `lib/vmselectapi/server.go:582,633`) writes index entries; `VMStorage.DeleteSeries` (`vmstorage.go:433-450`) writes deleted-metricID entries; `/snapshot/create` and `/internal/force_merge` (`main.go:252-340`) have no read-only check. `lib/storage.Storage.AddRows` itself has no check (I: any future in-process caller bypasses).
2. **`-denyQueriesOutsideRetention`** — only `SearchTSIDs` (`storage.go:1294`) and `SearchMetricNames` (`:1333`). Not called by `SearchLabelNames` (`:1416`), `SearchLabelValues` (`:1432`), `SearchTagValueSuffixes` (`:1456`), `SearchGraphitePaths` (`:1470`), `GetTSDBStatus` (`:1554`) — E (grep of `checkTimeRange` in `lib/storage/*.go` finds only those two calls).
3. **Retention / maxBackfillAge on index registration** — `Storage.RegisterMetricNames` (`storage.go:1738-1856`) performs no timestamp-window check and calls `tb.MustGetPartition(mr.Timestamp)` (`:1771`), which creates a partition for any timestamp (`table.go:586-600`). E for the absence in that function; I that this can create a partition outside retention which the retention watcher then drops.
4. **maxMetrics per request** (deletion and search) — enforced per partition indexDB, not across the merged result (E for deletion via test `storage_test.go:844-857`; I for search).
5. **Tenant isolation** — `RegisterMetricNames`, `ResetMetricNamesUsageStats` unguarded; `IsMultiTenant` bypasses (`vmstorage_with_tenant_id.go:233-235,251-253,270`).
6. **Label/metadata size limits** — enforced at ingestion entry points of other groups only; storage accepts whatever it is given (I).

## Writers that work against a guard

- `Storage.RegisterMetricNames` (`lib/storage/storage.go:1738`) — creates partitions/index entries without the retention or backfill checks that `add` applies (`:1904-1923`); not blocked by read-only (`app/vmstorage/vmstorage.go:453-458`).
- `MustOpenStorage` silently overrides `-maxBackfillAge` > retention and retention > 100y (`storage.go:189-196`) — the app layer validates the minimums but not these maximums.
- Stale-snapshot remover (`app/vmstorage/vmstorage.go:99-116`) can delete a snapshot that `vmbackup` is still reading; only flag help text warns (I).
- `/snapshot/delete_all` (`app/vmstorage/main.go:368-384`) deletes every snapshot including ones in use by a backup (I).

## Failure handling

| behaviour | where | label |
| --- | --- | --- |
| swallowed silently | non-stale NaN rows `storage.go:1897-1902`; rows outside retention at partition creation `table.go:390-392`; wrong-tenant requests return empty `vmstorage_with_tenant_id.go:63-64` etc.; empty tag filters in lib DeleteSeries `storage.go:1379-1381` | E |
| logs and continues | too-small/too-big timestamps, invalid metric names, per-day index errors (`storage.go:2086-2101`, only first error per batch, throttled 5s); cardinality drops (`:2139-2150`); too-long index items (`mergeset/table.go:264-270`); historical dedup errors (`table.go:551-553`); force-merge errors after HTTP 200 (`app/vmstorage/main.go:266-268`) | E |
| **logs, then empty HTTP response** | `/snapshot/create` on error: `if err != nil { return true }` with nothing written (`app/vmstorage/main.go:330-333`); error is logged by `Storage.CreateSnapshot` (`storage.go:431-439`). I: client receives status 200 with an empty body | E (code) / I (status) |
| silently corrects | retention/maxBackfill clamps (`storage.go:189-196`), label result truncation (`storage.go:1226-1258`), maxTagKeys/maxTagValues caps (`vmstorage.go:337-339,384-386`), dedup (by design) | E |
| named error | read-only (`vmstorage.go:158`), denyQueriesOutsideRetention (`storage.go:1280`), too many timeseries (`index_db.go:2745`), backup/restore guards above | E |
| process stops | startup flag checks (`app/vmstorage/main.go:130-150`, `vmstorage_with_tenant_id.go:24-29`), restore lock (`storage.go:233`), flock (`fs.go:288`) | E |

## Atomicity

- **Sample write** (`Storage.add`, `storage.go:1858-2106`): order is index entries (`createAllIndexesForMetricName` `:2052`) → per-day index (`:2093`) → data rows (`:2103`). No transaction; a crash in between leaves index entries without data (I: benign, series findable with no samples). Per-day index failures are logged and the rows are still written (`:2093-2097`). Rows are buffered in memory and only guaranteed on disk after `-inmemoryDataFlushInterval` (default 5s): "The saved data survives unclean shutdowns such as OOM crash…" (`app/vmstorage/main.go:59-63`) — I: up to that interval of acknowledged writes can be lost on crash.
- **Series deletion** (`storage.go:1375-1414`): legacy indexDBs first (`:1386`), then each partition indexDB in turn (`:1395-1410`); each persists its deletions immediately (`index_db.go:1776`). If a later partition returns `errTooManyTimeseries`, earlier partitions stay deleted and the call returns `0, err` — **partial deletion on failure** (I from code order; contradicts the doc comment "no series will be deleted" `storage.go:1369`). Ordering inside one indexDB is deliberate: "The order is important to exclude the possibility of the inconsistent state when the deleted metricIDs remain available in the persistent caches" (`index_db.go:1788-1791`).
- **Snapshot creation** (`storage.go:419-471`): serialized by `snapshotLock` (`:423`); partitions snapshotted one after another, each flushing its in-memory rows first (`partition.go:1826-1827`, `table.go:162-173`). On error the half-made snapshot is deleted (`storage.go:431-439`). I: no global write barrier, so the snapshot is not a single point in time across partitions.
- **Backup**: completion marker deleted first, created last (`backup.go:72-83`) — readers can detect partial backups. **Restore**: lock file created first, removed last (`restore.go:79,259`); storage refuses to open while it exists (`storage.go:230-234`).
- **vmbackup with `-snapshot.createURL`**: `deleteSnapshot()` runs before the backup error is checked (`app/vmbackup/main.go:117-120`) — the snapshot is cleaned up on both success and failure (E).

## Scheduled and asynchronous work

| rule | trigger | handler | reaches? |
| --- | --- | --- | --- |
| drop partitions outside retention | `table.go:132` → `:456-458` ticker 1 min + jitter `:461-462` | `retentionWatcher` `:460-499` | yes (E) |
| remove parts older than retention | `partition.go:234` → `:953-954` ticker 7 min + jitter `:1569-1570` | `removeStaleParts` `:1584` | yes (E) |
| final dedup of historical partitions | `table.go:133` → `:502-504`; ticker `finalDedupScheduleInterval` + 25% jitter `:567-582`; returns immediately if dedup disabled `:507-510` | `ForceMergeAllParts` `:550` | yes (E) |
| read-only switch | `storage.go:334` → `:781-794` ticker 1s | `f()` `:759-780` | yes (E) |
| stale snapshot cleanup | `app/vmstorage/vmstorage.go:57` → `:99-116` ticker 11s + jitter; disabled when `-snapshotsMaxAge<=0` `:100-102` | `MustDeleteStaleSnapshots` `storage.go:530` | yes (E) |
| legacy indexDB rotation | `storage.go:333` → `storage_legacy.go:179-184` (only if legacy indexDBs exist), timer to next deadline `:186-203` | `legacyMustRotateIndexDB` `:259` | yes (E) |
| metadata expiry (1h) and size eviction | `metricsmetadata/storage.go:57` (`s.wg.Go(s.cleaner)`), ticker 1 min `:185-198`; `metadataExpireDuration = time.Hour` `:28`; LRU eviction on add `:334-336` | `cleanByTimeout` `:339-351` | yes (E) |
| background merges (where retention, deletion and dedup are applied) | started per partition; stopped by read-only `partition.go:538,571,604` | `mergeParts` | yes (E); paused while read-only — I: retention/deletion/dedup via merges also pause, but `retentionWatcher` (partition drop) does not check read-only |

No handler without a trigger or trigger without a handler found in scope.

## Unknowns

- U: whether `/snapshot/create` failure really yields HTTP 200 to the client (depends on `net/http` default; not executed).
- U: HTTP routing and auth for delete-series and other admin APIs in `app/vmselect` (other group).
- U: whether any cluster vminsert→vmstorage RPC server exists in this tree: `lib/vminsertapi` is used only by `app/vmstorage/main.go` and `vmstorage.go` (grep over `app`, `lib`); no server implementation found in that scope.
- U: behaviour of `lib/backup/{s3remote,gcsremote,azremote,fsremote}` (e.g. `-deleteAllObjectVersions`, `lib/backup/common/flags.go:9`) — not read.
- U: `-maxIngestionRate` (`app/victoria-metrics/main.go:38-39`) is enforced in `app/vminsert/common` (`StartIngestionRateLimiter` `insert_ctx.go:28`, `ingestionRateLimiter.Register` `:286`) — other group.
- I to verify: maxUniqueTimeseries is per-indexDB for searches too (only deletion is pinned by a test).

## Commands run

- `cat` of the brief and `context/domain/evidence/0-sources.md`; `ls` of scope dirs; `wc -l`.
- `grep -nE 'flag\.(Bool|Int|Duration|String|…)|flagutil\.New…'` over scope files.
- `grep -nE 'Errorf|Panicf|Fatalf|Warnf|\.Inc\(\)|\.Add\(|continue$|IsReadOnly|retention|…'` on `lib/storage/storage.go`, `table.go`, `index_db.go`, `storage_legacy.go`, `index_db_legacy.go`, `lib/mergeset/table.go`, `lib/vmselectapi/server.go`, `lib/backup/actions/*.go`, `app/vmbackup/main.go`, `app/vmrestore/main.go`, `lib/timeserieslimits/*.go`, `lib/storage/metricsmetadata/storage.go`.
- `grep -rn` for callers: `registerSeriesCardinality`, `IsReadOnly`, `AddRows/WriteRows/WriteMetadata/RegisterMetricNames`, `checkTimeRange`, `DeduplicateSamples`, `startStalePartsRemover`, `noRegisterNewSeries`, `vminsertapi`, `timeserieslimits.`.
- `sed -n` reads of the cited line ranges; `grep -n '^func Test'` in `lib/storage`, `apptest/tests`, `lib/backup/actions`, `lib/vmselectapi`, `app/vmstorage`, `app/vmbackup`.
