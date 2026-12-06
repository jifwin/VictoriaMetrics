---
artifact: domain-glossary
title: "Słownik domeny: VictoriaMetrics"
created: 2026-12-06
type: domain-glossary
source: context/domain/01-domain-distillation.md
---

# Słownik domeny: VictoriaMetrics

Używaj tych słów w kodzie, testach, commitach i rozmowach. Jeśli nazwa w kodzie różni się od terminu, w nowym kodzie wygrywa termin. Zmiana nazw w starym kodzie to osobna decyzja. Dowody i cytaty są w `01-domain-distillation.md`.

## Przechowywanie szeregów (Storage)

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| time series | Jedna seria wartości, identyfikowana nazwą metryki i zbiorem etykiet | `TSID`, `MetricName` | "metric" (to słowo ma 4 znaczenia), "timeseries row" |
| metric name | Wartość specjalnej etykiety `__name__` | `MetricName.MetricGroup` | "MetricName" (w `lib/storage` to cała tożsamość serii), "MetricGroup", "measurement", "metric family" |
| label | Para nazwa=wartość opisująca serię | `prompb.Label` (ingest), `storage.Tag` (silnik) | "tag" w nowym kodzie poza Graphite |
| raw sample | Para (timestamp ms, wartość float64) jednej serii | `rawRow`, `prompb.Sample`, `MetricRow` | "row", "data point", "point", "metric" |
| TSID | Wewnętrzny identyfikator serii, nigdy nie trafia do klienta | `TSID`, `MetricID` | "series id" w API |
| cardinality | Liczba unikalnych serii | `TSDBStatus` | "TSDB status" w języku domeny |
| active time series | Seria, która dostała próbkę w ostatniej godzinie | `currHourMetricIDs` | "live series", "hot series" |
| churn rate | Tempo, w jakim nowe serie zastępują stare | *brak w kodzie* | "series turnover" |
| slow insert | Zapis próbki dla serii spoza cache, wymagający odczytu z dysku | `SlowRowInserts` | — |
| partition | Miesięczny wycinek danych wraz z własnym IndexDB | `partition`, nazwa `YYYY_MM` | "shard" (to vmagent) |
| part | Niezmienny plik LSM z danymi, łączony w tle (merge) | `part` | "chunk", "backup part" |
| block | Do 8K posortowanych próbek jednej serii | `Block` | "remote-write block", "queue block" |
| IndexDB | Indeks odwrócony (nazwa, etykiety → serie) w każdej partycji | `indexDB` | "index" bez kwalifikatora |
| per-day index / global index | Dwa tryby indeksu; tryb jest ustalony raz na całe życie wdrożenia | `createPerDayIndexes` / `createGlobalIndexes`, flaga `-disablePerDayIndex` | "partition index" jako synonim trybu |
| retention | Jak długo dane są trzymane; partycje poza nią są usuwane | `retentionMsecs`, `-retentionPeriod` | "TTL" |
| future retention | Jak daleko w przyszłość mogą sięgać przyjmowane próbki (okno przyjmowania, nie usuwanie) | `futureRetentionMsecs` | "retention" bez kwalifikatora |
| max backfill age | Najstarszy dozwolony timestamp przy zapisie; nie większy niż retention | `-maxBackfillAge` | — |
| storage deduplication | Zostawia jedną próbkę na interwał: najnowszą, przy remisie największą wartość | `-dedup.minScrapeInterval`, `dedup.go` | "dedup" bez kwalifikatora (stream dedup działa inaczej) |
| cardinality limiter | Odrzuca próbki nowych serii po przekroczeniu limitu godzinowego/dobowego | `registerSeriesCardinality`, `-storage.maxHourlySeries` | "series limit" bez zakresu (to też target, vmagent i zapytanie) |
| label limits | Seria z za dużą liczbą lub długością etykiet jest odrzucana w całości | `timeserieslimits.IsExceeding`, `TryPrepareLabels` | "truncation", "dropping labels" (stare zachowanie) |
| delete series | Oznaczenie całych serii jako usuniętych; bez zakresów czasu | `DeleteSeries`, `/api/v1/admin/tsdb/delete_series` | "delete range", "purge" |
| readonly mode | Stan magazynu przy małej ilości wolnego miejsca; odrzuca zapisy | `IsReadOnly`, `errReadOnly` | "maintenance mode" |
| snapshot | Spójna kopia katalogu danych z hard-linków, wejście do backupu | `CreateSnapshot` | "backup" |
| staleness marker | Specjalny NaN oznaczający zniknięcie serii | `decimal.StaleNaN`, `IsStaleNaN` | "NaN" (zwykłe NaN są odrzucane) |
| metric metadata | TYPE/HELP/UNIT metryki, przyjmowane niezależnie od próbek | `prompb.MetricMetadata`, `metricsmetadata` | "metric type" jako właściwość serii |
| downsampling (Enterprise) | Zostawianie jednej próbki na interwał dla starszych danych | *brak w kodzie* | "rollup" |
| retention filters (Enterprise) | Różne retencje dla różnych zbiorów serii | *brak w kodzie* | "multiple retention" bez filtra |
| series update (Enterprise) | Seria z etykietą rewizji, która zastępuje próbki oryginału w zapytaniu | *brak w kodzie* | "update" próbki w magazynie (nieobsługiwane) |

## Zapytania (Query)

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| instant query / range query | Wyliczenie wyrażenia w jednej chwili / w punktach start+k·step | `/api/v1/query`, `/api/v1/query_range` | — |
| MetricsQL | Język zapytań zgodny wstecz z PromQL | `metricsql.Expr` | "PromQL" jako synonim |
| series selector | Filtr etykiet w nawiasach klamrowych | `TagFilters`, `metricsql.LabelFilter` | "match" (w streamaggr i relabel znaczy co innego) |
| lookbehind window | Okno wstecz, nad którym działa funkcja rollup | `window`, `lookbackDelta` | "step" |
| ephemeral data point | Punkt wyliczony w zapytaniu, powtarzający ostatnią surową próbkę | *brak w kodzie* | "sample" |
| rollup result cache | Cache wyników zapytań, resetowany przy backfillu i usuwaniu | `ResetRollupResultCacheIfNeeded` | "query cache" |
| visibility scope (`extra_label` / `extra_filters`) | Filtry wstrzykiwane przez proxy, które mogą tylko zawęzić widoczne serie; jedyna izolacja tenantów w single-node | `GetExtraTagFilters`, `etfs` | "tenant" (to pojęcie klastra) |
| query resource limits | Limity czasu, serii, próbek, punktów i pamięci dla zapytania | `-search.max*`, `searchutil` | — |

## Tenancy

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| tenant | Izolowana przestrzeń `accountID:projectID` (uint32), tworzona przy pierwszym zapisie | `auth.Token` | "AuthToken" (w vmauth to poświadczenie), "namespace", `jwt.TenantID` (przestarzałe, int32) |
| multitenant endpoint | Ścieżka przyjmująca/odpytująca wielu tenantów naraz | literał `"multitenant"`, `IsMultiTenant` | — |
| tenant labels | Etykiety `vm_account_id`/`vm_project_id` niosące tenanta; usuwane przed zapisem | `tenantToLabels` | "tenant tags" |

## Zbieranie i przekazywanie (vmagent, scraping, relabeling)

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| scrape target | Endpoint HTTP, z którego pobierane są metryki | `ScrapeWork`, `targetStatus` | "target" bez kwalifikatora (notifier też ma target) |
| relabeling | Reguły zmieniające etykiety przed zapisem; etykiety `__*` (poza `__name__`) są potem usuwane | `RelabelConfig`, `FinalizeLabels` | "rewrite rules" |
| remote storage | Docelowy `-remoteWrite.url` z własną kolejką | `remoteWriteCtx` | "backend" (to vmauth) |
| persistent queue | Kolejka danych oczekujących na dysku; przy pełnym limicie gubi najstarsze | `FastQueue`, `queue` | "buffer" |
| remote-write fan-out | Wysyłka każdej serii do każdego `-remoteWrite.url` | `remoteWriteCtx` (bez shardingu) | "replication" (to magazyn klastra) |
| sharding (vmagent) | Rozdzielanie serii między remote storage według hasha etykiet | `shardByURL`, `tryShardingTimeSeriesAmongRemoteStorages` | "partition" |
| scraper cluster | vmagenty dzielące się targetami (`memberNum`, `membersCount`) | `-promscrape.cluster.*` | "cluster" bez kwalifikatora |
| HA pair | Dwie identycznie skonfigurowane instancje; deduplikacja po stronie magazynu | *brak w kodzie* | — |
| MDX | Filtr przekazujący dalej tylko metryki usług VictoriaMetrics | `lib/mdx`, `-remoteWrite.mdx.enable` | — |

## Stream aggregation

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| stream aggregation | Liczenie agregatów na strumieniu próbek przed zapisem | `streamaggr.Config`, `Aggregators` | "recording rule" |
| aggregation output | Funkcja agregująca w `outputs` (np. `total`, `rate_sum`) | `outputs` | "rate" bez kwalifikatora |
| input policy (keepInput / dropInput) | Co zostaje z surowego wejścia; oba = true → tylko dopasowane | `-streamAggr.keepInput`, `-streamAggr.dropInput`, `matchIdxs` | "drop rule" |
| stream deduplication | Ostatnia próbka na `dedup_interval`; starsze od przyjętej ignorowane | `Deduplicator`, `dedup_interval` | "dedup" bez kwalifikatora |
| staleness interval | Czas bez próbek, po którym stan serii w agregatorze jest resetowany | `staleness_interval` | "staleness marker" |

## Alerting (vmalert)

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| rule group | Nazwana grupa reguł z interwałem; nazwa unikalna w pliku | `config.Group`, `rule.Group` | "group" bez kwalifikatora |
| alerting rule | Reguła, której niepusty wynik tworzy alerty | `AlertingRule` | — |
| recording rule | Reguła zapisująca wynik wyrażenia jako nową serię | `RecordingRule` | "stream aggregation" |
| rule kind | Recording albo alerting | `ApiRule.Type` ("recording"/"alerting"), `record`/`alert` w configu | "Type" (w vmalert to też typ datasource) |
| alert | Instancja reguły dla jednego zestawu etykiet; stany inactive → pending → firing | `notifier.Alert`, `AlertState` | "notification" |
| keep firing | Czas, przez który alert zostaje FIRING po zniknięciu wyniku | `KeepFiringFor`, `KeepFiringSince` | "Stabilizing" (nazwa w API) |
| datasource | Backend zapytań reguł (prometheus/graphite/vlogs) | `config.Type` | "Type" bez kwalifikatora |
| notifier | Odbiorca alertów (Alertmanager) | `Notifier`, `AlertManager` | "target" bez kwalifikatora |
| replay | Ponowne wyliczenie reguł dla przeszłego zakresu | `replay.go` | "backfilling" (to import danych) |
| never-firing alert | Reguła, której wyrażenie nie pasuje do żadnej serii | stan `nomatch` | "noData" (alias Grafany) |
| flapping alert | Alert zbyt często przechodzący inactive ↔ firing | *brak w kodzie* | — |
| data delay | Opóźnienie danych kompensowane przesunięciem ewaluacji | `EvalDelay`, `eval_delay` | — |

## Backup i migracja

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| backup | Kopia snapshotu; kompletna dopiero ze znacznikiem `backup_complete.ignore` | `actions.Backup` | "snapshot" |
| restore | Odtworzenie danych z backupu; do zakończenia blokuje start magazynu | `actions.Restore`, `restore-in-progress` | — |
| migration unit | Jednostka pracy vmctl (tenant, metryka, zakres czasu) | `migrationstate.Unit` | "MetricName" (tu znaczy tylko `__name__`) |

## Klaster (kod poza tym drzewem)

| termin | co znaczy | nazwa w kodzie | jak tego NIE nazywać |
|---|---|---|---|
| storage replication | N kopii każdej próbki na N węzłach vmstorage | *brak w kodzie* | "replication" bez kwalifikatora |
| re-routing | Przekierowanie zapisów z niedostępnych węzłów na zdrowe | *brak w kodzie* | — |
| vmstorage group | Grupa węzłów vmstorage z własnym replication factor | *brak w kodzie* | "group" bez kwalifikatora |
| partial response | Wynik zapytania z części węzłów, oznaczony `isPartial` | *brak w kodzie* (konsument w vmalert: `IsPartial`) | — |
