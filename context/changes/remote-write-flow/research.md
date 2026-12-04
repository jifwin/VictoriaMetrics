---
date: 2026-12-04T14:44:21+00:00
researcher: Claude Code (claude-opus-5-5); git user.name not set
git_commit: e1c2848e71f461d2562c7c2389689ca5fc8673a0
branch: docs/repo-map
repository: VictoriaMetrics (local fork; upstream VictoriaMetrics/VictoriaMetrics)
topic: "Prometheus remote write (POST /api/v1/write): e2e trace vminsert vs vmagent, luki w testach, blast radius"
tags: [research, ingestion, agent, promremotewrite, prompb, protoparserutil, vminsert, vmagent, remotewrite, storage]
status: complete
last_updated: 2026-12-04
last_updated_by: Claude Code (claude-opus-5-5)
---

# Research: przepływ Prometheus remote write (vminsert i bliźniak w vmagent)

**Date**: 2026-12-04T14:44:21+00:00
**Researcher**: Claude Code (claude-opus-5-5)
**Git Commit**: e1c2848e7 (gałąź `docs/repo-map`, kod = master @ 3018bde59 + commit z dokumentacją mapy)
**Repository**: VictoriaMetrics

## Research Question

Przeanalizować przepływ Prometheus remote write (`POST /api/v1/write` i aliasy) w odniesieniu do stref z `context/map/repo-map.md` (ingestion, risk zone 3; agent i relabel-aggr, watch). Trzy wymiary: (1) trace e2e z `file:line` i diagramem Mermaid, (2) luki w testach, (3) blast radius (statyczny graf + co-change z gita). Wymagane sekcje to **Feature overview** i **Technical debt**, z rozdzieleniem evidence / inference / unknown. Pytania z `change.md`:

- **Q1.** Czy różnice między bliźniaczymi handlerami są celowe?
- **Q2.** Czy ta ścieżka ma testy?
- **Q3.** Jak kończy się uszkodzone lub niekompletne body (tło: #11424)?
- **Q4.** Kto spoza repo zależy od endpointu?

Legenda: **[E]** to evidence (widziane w kodzie, git lub wyniku testu pod podaną kotwicą). **[I]** to inference. **[U]** to unknown.

## Summary

- **Q1 (bliźniaki).** Z 13 różnic między `app/vminsert/promremotewrite/request_handler.go` a `app/vmagent/promremotewrite/request_handler.go` 8 wynika z różnego downstreamu: storage kontra kolejka i fan-out. 5 wygląda na dryf; szczegóły w tabeli w sekcji Feature overview, F3. Najważniejsza rozbieżność semantyczna leży poza handlerami. Przy `-streamAggr.keepInput=true` razem z `-streamAggr.dropInput=true` vminsert zachowuje wszystkie wiersze, a vmagent zachowuje tylko serie zagregowane:
  - vminsert: `app/vminsert/common/insert_ctx.go:280-283`, `:303-306`;
  - vmagent: `app/vmagent/remotewrite/remotewrite.go:529-534` **[E]**.

  Historia gita potwierdza dryf. Bliźniaki zmieniły się razem w 7 z 27 niemechanicznych commitów. W ostatnich 12 miesiącach handler vmagent zmienił się 4 razy, a handler vminsert ani razu **[E]**.
- **Q2 (testy).** `make test` dociera do handlera vminsert tylko pośrednio, przez `app/vmalert-tool/unittest`, i tylko ścieżką sukcesu ze snappy. Handler vmagent, globalny `TryPush`, timeout limitera współbieżności oraz fallbacki dekompresji zstd↔snappy nie mają testów jednostkowych **[E]**, co potwierdza pomiar pokrycia. `make apptest` testuje ścieżki 204 na vmsingle i zstd przez vmagent→vmsingle. Pomija za to (`-skip="^Test(Cluster|Mixed|Legacy).*"`) jedyny test, który POST-uje do `/api/v1/write` vmagenta, oraz jedyne testy sprawdzające status inny niż 204 **[E]**.
- **Q3 (uszkodzone body).** Na zbadanej ścieżce każdy błąd odczytu, dekompresji lub protobuf kończy się odpowiedzią 400 (domyślny status w `lib/httpserver/httpserver.go:779`). Parser `easyproto` zwraca błąd przy niekompletnym varincie, a każda pętla `for len(src) > 0` w `lib/prompb/write_request_unmarshaler.go` kończy się po błędzie **[E]**. Odpowiednika pętli z Firehose #11424 nie znaleziono **[I]**, bo przegląd był statyczny i bez fuzzingu. Dwie konsekwencje dla klienta **[I]**:
  - 400 od serwera VM przełącza vmagent na stałe (do restartu) z protokołu VM na snappy, jeśli żadna flaga `-remoteWrite.force*Proto` nie jest ustawiona (`app/vmagent/remotewrite/client.go:470-483`);
  - blok snappy z odpowiedzią 400/415 jest porzucany (`:494-499`).
- **Q4 (konsumenci).** W repo zależą od endpointu: vmagent (klient), vmalert (`app/vmalert/remotewrite/client.go`), vmalert-tool (importuje handler in-process) i apptest. Klienci zewnętrzni (Prometheus, Grafana Agent/Alloy, kolektory OTel, Vector) to **[U] unknown (external)**. Remote Write 2.0 nie jest obsługiwany (`docs/victoriametrics/integrations/prometheus.md:81-83`) **[E]**.

## Feature overview

### F1. Ścieżka A: single-node / vminsert (ingress → storage → odpowiedź) [E]

1. `app/victoria-metrics/main.go:99-110`: `vmstorage.Init`, `StartIngestionRateLimiter`, `vminsert.Init` (relabel, stream aggregation, timeserieslimits; `app/vminsert/main.go:91-115`), `httpserver.Serve`. Na `:193` `vminsert.RequestHandler` dostaje żądanie przed vmselect.
2. `app/vminsert/main.go:171`: 4 aliasy (`/prometheus/api/v1/write`, `/api/v1/write`, `/api/v1/push`, `/prometheus/api/v1/push`). Trasa nie sprawdza metody HTTP.
3. `app/vminsert/main.go:172`: `HandleVMProtoServerHandshake`. Przy `?get_vm_proto_version` odpowiada 200 z treścią "1" (`lib/protoparser/protoparserutil/vmproto_handshake.go:13-19`, oznaczone jako deprecated). Klient w repo już tego nie wywołuje; jedynym wystąpieniem `get_vm_proto_version` poza testami jest `vmproto_handshake.go:15`.
4. `app/vminsert/main.go:175-176`: `vm_http_requests_total{path="/api/v1/write",protocol="promremotewrite"}`, potem `promremotewrite.InsertHandler(r)`.
5. `app/vminsert/promremotewrite/request_handler.go:24-29`:
   - `GetExtraLabels` (`?extra_label=` i etykiety ścieżki pushgateway);
   - `isVMRemoteWrite := Content-Encoding == "zstd"`;
   - `stream.Parse`.
6. `lib/protoparser/promremotewrite/stream/streamparser.go:22-33`: `ReadUncompressedData(r, "", maxInsertRequestSize, …)`. Content type to zawsze `""`, więc dekompresję robi parser, a nie util.
7. `lib/protoparser/protoparserutil/compress_reader.go:35-47`:
   - czeka na pierwszy bajt;
   - `writeconcurrencylimiter.IncConcurrency()` (`lib/writeconcurrencylimiter/concurrencylimiter.go:110-135`; `-maxConcurrentInserts`, `-insert.maxQueueDuration`; timeout daje `ErrorWithStatusCode{503}`);
   - token jest trzymany przez cały odczyt i przetwarzanie.
8. `compress_reader.go:100-114`: `readFull` z limitem `-maxInsertRequestSize` (domyślnie 32 MiB, `streamparser.go:17`). Przekroczenie daje 400, nie 413.
9. `streamparser.go:42-79`: dekompresja.
   - Nagłówek zstd: `DecompressZSTDLimited`, z fallbackiem na snappy.
   - W przeciwnym razie `snappy.Decode`, z fallbackiem na zstd.
   - Fallbacki istnieją dla zgodności wstecznej z blokami z persistent queue (#5301, #8650).
   - Potem kontrola rozmiaru po rozpakowaniu.
10. `streamparser.go:80-86`: `prompb.WriteRequestUnmarshaler.UnmarshalProtobuf`.
    - Pola obsługiwane w `lib/prompb/write_request_unmarshaler.go:66-112`: TimeSeries=1, Metadata=3.
    - Native histograms są konwertowane na `_count`, `_sum` i `_bucket{vmrange}` (`:207-334`, `:374-422`).
    - Samples i histogramy w jednej serii dają błąd (`:175`).
11. `streamparser.go:97`: callback jest synchroniczny, żeby dało się zwrócić 503 (komentarz `:37-39`, #896).
12. `request_handler.go:35-60`:
    - `GetInsertCtx` (`app/vminsert/common/insert_ctx_pool.go:12-34`);
    - `AddLabel` odrzuca etykiety z pustą wartością (`insert_ctx.go:254-267`);
    - `TryPrepareLabels` (`insert_ctx.go:115-128`) robi relabeling (`app/vminsert/relabel/relabel.go:97-137`), pomija serie bez etykiet i ponad limit `timeserieslimits` oraz sortuje etykiety (`-sortLabels`).
13. `request_handler.go:64-69`: `WriteDataPointExt` (`insert_ctx.go:143-169`) marshaluje `MetricNameRaw` raz na serię.
14. `request_handler.go:72-73`: `vm_rows_inserted_total{type="promremotewrite"}` jest liczony **przed** flushem.
15. `request_handler.go:75`: `FlushBufs` (`insert_ctx.go:275-301`):
    - stream aggregation lub dedup (`common/streamaggr.go:183-251`);
    - `ingestionRateLimiter.Register` blokuje, ale nie zwraca błędu;
    - `vmstorage.VMInsertAPI.WriteRows`; błąd jest opakowywany w 503.
16. `app/vmstorage/vmstorage.go:130-141`: tryb read-only zwraca `errReadOnly`; w przeciwnym razie `s.AddRows`.
17. `lib/storage/storage.go:1679-1704` → `add()` `:1858-2105`:
    - wiersze z NaN niebędącym znacznikiem staleness, z nieprawidłowymi timestampami i ponad limit kardynalności są pomijane, a nie zwracane jako błąd (`:1899-1963`);
    - TSID pochodzi z poprzedniego wiersza, z tsidCache albo z indexDB `getTSIDByMetricName`, a w ostateczności `generateTSID` i `createAllIndexesForMetricName` (`:1946-2043`);
    - na końcu `s.tb.MustAddRows` (`:2101`) → `partition.go:455-474` (rawRows).
18. `request_handler.go:78-83`: przy `-enableMetadata` (domyślnie `true`, `lib/prommetadata/metadata.go:5`) wywoływane jest `WriteMetadata` (`insert_ctx.go:172-201`; błąd daje 503) → `vmstorage.go:147-156` → `storage.go:2664`.
19. `app/vminsert/main.go:176-182`:
    - błąd: `vm_http_request_errors_total` i `httpserver.Errorf`, czyli 400, chyba że łańcuch `%w` zawiera `ErrorWithStatusCode` (`httpserver.go:760-797`);
    - sukces: **204**.

```mermaid
sequenceDiagram
  participant C as Client (vmagent / Prometheus / vmalert)
  participant VM as app/victoria-metrics
  participant VI as app/vminsert (main)
  participant H as vminsert/promremotewrite
  participant SP as protoparser/promremotewrite/stream
  participant PU as protoparserutil + writeconcurrencylimiter
  participant PB as lib/prompb
  participant IC as vminsert/common (+relabel, streamaggr)
  participant ST as app/vmstorage
  participant LS as lib/storage
  C->>VM: POST /api/v1/write (snappy | zstd)
  VM->>VI: RequestHandler (main.go:193)
  VI->>VI: handshake? / requests_total++ (171-175)
  VI->>H: InsertHandler(r) (176)
  H->>SP: Parse(body, isZstd)
  SP->>PU: ReadUncompressedData: 1st byte, IncConcurrency (503), readFull ≤ maxInsertRequestSize (400)
  PU-->>SP: raw bytes
  SP->>SP: snappy/zstd decode + fallback, unpacked size check (400)
  SP->>PB: UnmarshalProtobuf (400)
  SP->>H: callback(tss, mms) [sync]
  H->>IC: AddLabel, TryPrepareLabels (relabel/limits/sort), WriteDataPointExt
  H->>IC: FlushBufs: streamaggr/dedup, ingestion rate limiter
  IC->>ST: VMInsertAPI.WriteRows (read-only → 503)
  ST->>LS: AddRows → add(): TSID cache/indexDB → MustAddRows → rawRows
  H->>IC: WriteMetadata (if -enableMetadata, error → 503)
  IC->>ST: WriteMetadata → metadataStorage.Add
  H-->>VI: nil | error
  VI-->>C: 204 | 400 (default) | 503 (status from %w chain)
```

### F2. Ścieżka B: vmagent (ingress → kolejka → wyjście) [E]

1. `app/vmagent/main.go:323-333`: te same 4 aliasy, handshake na `:324`, `InsertHandler(nil, r)`, 204.

   Wariant wielodzierżawny działa tylko z `-enableMultitenantHandlers` (`:597-599`). `processMultitenantRequest` (`:604`) tworzy token, a `:642` obsługuje `prometheus/`, `prometheus` i `prometheus/api/v1/{write,push}` z `InsertHandler(at, r)`, **bez kontroli handshake**.
2. `app/vmagent/promremotewrite/request_handler.go:27-34`: kroki 5–11 z F1 bez zmian, wspólny parser, te same limity.
3. Fast path `insertRowsFast` (`:38-40`, `:86-98`) działa tylko wtedy, gdy nie ma extra labels, metadata jest wyłączona i `at == nil`. **[I]** Przy domyślnym `-enableMetadata=true` (`lib/prommetadata/metadata.go:5`) fast path jest nieaktywny.
4. Slow path (`:41-72`): `common.GetPushCtx` (`app/vmagent/common/push_ctx.go:37-50`) kopiuje etykiety bez filtrowania pustych wartości, a metadane tylko przy włączonym `-enableMetadata`.
5. `:73-75`: `remotewrite.TryPush`; wynik `false` daje `ErrQueueFullHTTPRetry`, czyli **429** (`remotewrite.go:133-138`). Liczniki są inkrementowane dopiero po sukcesie (`:76-82`).
6. `app/vmagent/remotewrite/remotewrite.go:428-544`:
   - `getEligibleRemoteWriteCtxs`: `false` tylko przy `-remoteWrite.disableOnDiskQueue` i zablokowanej kolejce (`:552-574`);
   - najpierw metadane (`:587-633`);
   - potem dla każdego bloku: rate limiter, tenant → `vm_account_id`/`vm_project_id`, globalny relabel, timeserieslimits, sortLabels, limiter serii, globalny streamaggr i dedup;
   - na końcu `tryPushTimeSeriesToRemoteStorages`: jeden URL, replikacja albo `-remoteWrite.shardByURL` (`:635-699`).
7. `remotewrite.go:1088-1281`: per-URL relabel i streamaggr, `-remoteWrite.label` → `pendingseries.go:240-261` (bufor i flush) → `:306-414`:
   - `MarshalProtobuf`, potem zstd (protokół VM) albo snappy;
   - za duży blok jest dzielony rekurencyjnie.
8. `lib/persistentqueue/fastqueue.go:229-271`: kanał w pamięci albo kolejka na dysku. **Tu dane liczą się jako przyjęte.**
9. Wyjście: `client.go:393-525`.
   - Kodowanie jest wykrywane z magic bytes zstd (`:406-411`). Dla zstd idą nagłówki `Content-Encoding: zstd` i `X-VictoriaMetrics-Remote-Write-Version: 1`, dla snappy `X-Prometheus-Remote-Write-Version: 0.1.0`.
   - 2xx oznacza OK, a 409 drop.
   - 400 lub 415 na bloku zstd: blok jest przepakowywany do snappy i ponawiany, a klient jednorazowo i trwale przechodzi na snappy (`:470-490`; zachowanie zależy od `-remoteWrite.force{VM,Prom}Proto`, `:181-191`).
   - 400 lub 415 na bloku snappy: blok jest porzucany.
   - Pozostałe kody: retry z backoffem i obsługą `Retry-After`.

```mermaid
flowchart LR
  A["vmagent/main :323 (at=nil)<br/>or :642 (at, no handshake)"] --> B[vmagent/promremotewrite.InsertHandler]
  B --> P["stream.Parse<br/>+ protoparserutil + prompb<br/>(same as F1 steps 5–11)"]
  P --> F{"fast path?<br/>no extra labels,<br/>!enableMetadata, at==nil"}
  F -->|yes| R
  F -->|no: PushCtx copy| R["remotewrite.TryPush<br/>metadata → tenant labels → relabel<br/>→ limits → streamaggr/dedup → shard/replicate"]
  R -->|false| E["429 ErrQueueFullHTTPRetry"]
  R --> W["rwctx per URL:<br/>relabel/streamaggr → pendingSeries"]
  W --> Q["marshal + zstd|snappy<br/>→ FastQueue (memory / disk)"]
  Q --> O["client.sendBlockHTTP<br/>retry/backoff, 409 drop,<br/>400/415: zstd→snappy downgrade or drop"]
```

### F3. Bliźniacze handlery: porównanie (Q1) [E] dla różnic, werdykt [I]

| # | Różnica (vminsert ↔ vmagent) | Werdykt |
|---|---|---|
| 1 | `InsertHandler(req)` vs `InsertHandler(at *auth.Token, req)` (`:23` / `:26`) | celowa: tenanci w vmagent |
| 2 | `InsertCtx` → storage vs `PushCtx` → `TryPush` | celowa |
| 3 | relabel, limity i sortowanie w handlerze (vminsert) vs w `remotewrite` (vmagent) | celowa |
| 4 | puste wartości etykiet odrzucane (`insert_ctx.go:255`) vs kopiowane (`:53-54`) | możliwy dryf; nieszkodliwy, bo downstream VM je odrzuca |
| 5 | `rowsInserted` liczone przed flushem (`:72`, a flush na `:75`) vs po udanym pushu (`:76`) | dryf: przy 503 vminsert zawyża licznik |
| 6 | metadane po wierszach (`:78`) vs przed seriami (`remotewrite.go:453`) | celowa, wynika z downstreamu |
| 7 | AccountID/ProjectID w metadanych nie są ustawiane vs nadpisywane z `at` | celowa (single-node bez tenantów) |
| 8 | `insertRowsFast` tylko w vmagent | celowa optymalizacja (c82127b6d), domyślnie nieaktywna **[I]** |
| 9 | liczniki per tenant tylko w vmagent | celowa |
| 10 | `vm_metadata_rows_inserted_total` vs `vmagent_metadata_inserted_total` | dryf nazewniczy |
| 11 | przeciążenie: 503 (limiter/storage) vs 429 (kolejka) | celowa |
| 12 | błąd flusha opakowany (`:76`) vs zwracany gołym | kosmetyka |
| 13 | trasa `:642` w vmagent nie ma handshake'u, a `:324` i vminsert `:172` mają | możliwy dryf; mały wpływ, bo handshake jest deprecated |

Poza handlerami: **semantyka `keepInput && dropInput` w stream aggregation jest różna** (patrz Summary) **[E]**. Czy to zamierzone, **[U]**: brak testu i brak zbadanej dokumentacji.

### F4. Błędy i odpowiedzi [E]

| Warunek | Miejsce | Efekt | Metryka |
|---|---|---|---|
| `?get_vm_proto_version` | vminsert `main.go:172`, vmagent `:324` | 200 "1" | brak (wyjście przed `requests_total`) |
| zły `extra_label` | `protoparserutil/extra_labels.go:19,28` | 400 | `*_http_request_errors_total` |
| timeout limitera współbieżności | `writeconcurrencylimiter/concurrencylimiter.go:125-133` | **503** | `vm_concurrent_insert_limit_timeout_total` |
| surowe body > limit | `compress_reader.go:113-114` | 400 (nie 413) | `vm_protoparser_read_errors_total` |
| zerwane połączenie / urwany strumień | `compress_reader.go:108-110` | 400 | read_errors |
| niepoprawne snappy i zstd (w tym gzip lub surowy protobuf) | `streamparser.go:54-56`, `:71-74` | 400 | read_errors |
| za duże po rozpakowaniu | `streamparser.go:77-79` | 400 | read_errors |
| błąd protobuf (urwany varint, zły wire type) | `write_request_unmarshaler.go:77-110` | 400 | `vm_protoparser_unmarshal_errors_total` |
| storage read-only | `vmstorage.go:134-136` → `insert_ctx.go:297-300` | 503; `vm_rows_inserted_total` już podbity | http errors |
| błąd zapisu metadanych | `insert_ctx.go:193-199` | 503 **po** zapisaniu wierszy | http errors |
| zły timestamp / NaN / kardynalność | `storage.go:1899-1963` | wiersz pominięty, **204** | `vm_rows_ignored_total{reason}` |
| relabel drop / timeserieslimits | `insert_ctx.go:115-124` | seria pominięta, 204 | brak w handlerze |
| `-maxIngestionRate` | `insert_ctx.go:286`, `remotewrite.go:497` | blokuje (bez błędu) | `*_max_ingestion_rate_limit_reached_total` |
| kolejka vmagent zablokowana (`-remoteWrite.disableOnDiskQueue`) | `remotewrite.go:560-569` | **429**, możliwe częściowe przyjęcie (`:425`) | `vmagent_http_request_errors_total` |

### F5. Uszkodzone lub niekompletne body (Q3)

- **[E]** `easyproto` v1.2.0 (`go.mod:11`) zwraca błąd przy `binary.Uvarint` z `offset <= 0` dla tagu i długości oraz przy krótkich polach, zbyt krótkich polach i64/i32, nieznanym wire type i pustym źródle (`vendor/github.com/VictoriaMetrics/easyproto/reader.go:62-141`).
- **[E]** Każde udane `NextField` zużywa co najmniej 1 bajt. 7 pętli `for len(src) > 0` w `write_request_unmarshaler.go` (`:77,129,240,349,582,611,656`) zwraca błąd od razu. W `lib/prompb` ani w pakiecie stream nie ma ręcznych pętli `binary.Uvarint` (grep).
- **[E]** Pętle po bucketach native histograms są ograniczone przez `len(deltas)` i `len(floatCounts)` (`:449-462`).
- **[I]** Na tej ścieżce nie widać odpowiednika nieskończonej pętli z Firehose #11424. Ograniczenie: przegląd statyczny, bez fuzzingu, a testy negatywne nie istnieją (F6).
- **[I]** Rekurencja dzielenia bloku po stronie wyjścia vmagent (`pendingseries.go:353-377`) zapętliłaby się dla pojedynczej serii bez sampli, która przekracza `maxBlockSize`. Parser takich serii nie emituje (`write_request_unmarshaler.go:180-192`), więc ryzyko jest niskie.

### F6. Pokrycie testami (Q2)

Pomiar: go1.27.4 z vendored modules, offline. Polecenia są na końcu sekcji. Procenty dotyczą pokrycia instrukcji.

| Element (kotwica) | Stan | Pokrycie / test |
|---|---|---|
| trasa vminsert `main.go:171-181` | częściowe | brak testu jednostkowego; apptest Single pokrywa tylko 204 |
| trasa vmagent `main.go:323`, multitenant `:604-649` | **brak** w domyślnych przebiegach | jedyny test to `TestClusterVMAgentForwardMetricsMetadata` (`apptest/tests/vmagent_remotewrite_test.go:508`), pomijany |
| vminsert `request_handler.go:23`, `:34` | częściowe | 83.3% / 83.8% przez vmalert-tool; niepokryte: błąd extra labels, pominięcie serii, błędy write/flush/metadata |
| vmagent `request_handler.go` (cały plik) | **brak** | brak pakietu testowego; `insertRowsFast` nigdy nieuruchomiony |
| `streamparser.go:22` `Parse` / `:36` `parseRequestBody` | częściowe | 75% / 65.7%, tylko snappy-sukces; niepokryte fallbacki `:53-57`, `:70-74`, limit `:77-79`, błąd protobuf `:84-86`, błąd callbacku `:97-99`; zstd-sukces tylko w apptest `TestSingleVMAgentZstdRemoteWrite` |
| `compress_reader.go:100` `readFull` | częściowe | 75%; **surowe body > limit (`:113-115`) i błąd odczytu niepokryte** |
| `writeconcurrencylimiter.IncConcurrency` | częściowe | 30%, brak pliku testowego; **timeout → 503 nigdy nieuruchomiony** |
| `prompb` `UnmarshalProtobuf` i pochodne | częściowe | 77–85%; **wszystkie gałęzie błędów niepokryte**, poza samples+histogram (`write_request_unmarshaler_test.go:438`) |
| `InsertCtx.FlushBufs` / `dropAggregatedRows` / `streamaggr.push` | częściowe / **0%** / **0%** | żaden apptest nie używa `-streamAggr` |
| `InsertCtx.WriteMetadata` | 10% (vat) | sukces tylko w apptest `TestSingleMetricsMetadata` |
| `vmstorage.WriteRows` | 85.7% | gałąź read-only niepokryta |
| `remotewrite.TryPush` / `tryPush` | **0%** | w tym `tenantToLabels`, globalny relabel, streamaggr i dedup |
| `remoteWriteCtx.TryPushTimeSeries` | 76.7% | keep/drop input per URL (`remotewrite_test.go:65`) |
| `client.sendBlockHTTP` | 0% jednostkowo | apptest vmagent z fake serwerem (Downgrade, UnsupportedMediaType, DropOnOverload) |
| `lib/persistentqueue` | 77.3% | — |

Uruchamianie testów:

- `make test` = `go test -tags 'synctest' ./lib/... ./app/...` (`Makefile:491-492`), **bez `apptest/`**.
- `make apptest` (`Makefile:513-515`, osobny job CI) = `-skip="^Test(Cluster|Mixed|Legacy).*"`. Pomija `TestClusterVmstoragePrometheusRemoteWrite*` (`apptest/tests/vmstorage_remotewrite_test.go:14,45,117,152,175`), czyli **jedyne testy sprawdzające status ≠ 204**, oraz jedyny POST do `/api/v1/write` vmagenta.

Polecenia pomiaru (env `GOFLAGS=-mod=vendor GOTOOLCHAIN=local GOPROXY=off`; profile w scratchpadzie sesji):

- `go test -cover` na `./lib/prompb/`, `./lib/protoparser/protoparserutil/`, `./app/vmagent/remotewrite/`, `./lib/persistentqueue/`;
- `go test -coverpkg=<9 pakietów ścieżki> ./app/vmalert-tool/unittest/`.

`lib/storage` nie był mierzony.

### F7. Blast radius

**Szwy interfejsu [E]** (liczba importerów z grep, bez `vendor/`):

| Szew | Definicja | Użytkownicy poza tym przepływem |
|---|---|---|
| `stream.Parse(r, isVMRemoteWrite, cb)` | `streamparser.go:22` | brak (tylko 2 handlery) |
| `prompb.WriteRequest`, `TimeSeries`, `Label`, `Sample`, `MetricMetadata` | `lib/prompb/prompb.go:10/25/34/43/78` | **55 pakietów** nietestowych: 13 innych handlerów vmagent, 15 vminsert, vmalert, vmalert-tool, promscrape, streamaggr, promrelabel, storage/metricsmetadata, otel, apptest, `vmselect/prometheus/metadata_response.qtpl` (pośrednio) |
| `(*WriteRequest).MarshalProtobuf` | `lib/prompb/marshal.go:13` | `pendingseries.go:315` (zapis do persistent queue), vmalert remotewrite, otel, apptest |
| `ReadUncompressedData` + `writeconcurrencylimiter` | `compress_reader.go:34` | 7 innych parserów (datadog ×3, influx, newrelic, otel, opentsdbhttp) |
| `GetExtraLabels` | `extra_labels.go:16` | 24 inne handlery |
| `remotewrite.TryPush` / `ErrQueueFullHTTPRetry` | `remotewrite.go:428`, `:133` | 14 innych handlerów vmagent |
| `InsertCtx.{TryPrepareLabels,WriteDataPointExt,FlushBufs,WriteMetadata}` | `insert_ctx.go:115/143/275/172` | 13–14 innych handlerów vminsert, `victoria-metrics/self_scraper` |
| `VMInsertAPI` (`WriteRows`, `WriteMetadata`) | `lib/vminsertapi/api.go:26` | `self_scraper`; nazwy RPC `writeRows_v1`/`writeMetadata_v1` należą do protokołu klastra (gałąź `cluster`, **[U]**) |
| `promremotewrite.InsertHandler` (vminsert) | `request_handler.go:23` | `app/vmalert-tool/unittest/unittest.go:91` (in-process) |

**Warstwy generowane i model [E]:**

- `lib/prompb` jest pisany ręcznie (easyproto od c00524574; `marshal.go` to pozostałość gogoproto przeniesiona w b98e59275). Nie ma `.proto` ani `//go:generate`, więc **nic nie trzeba regenerować**.
- Generowane są natomiast:
  - quicktemplate (`make quicktemplate-gen`), gdy `MetricType` dociera do `metadata_response.qtpl`;
  - `dashboards/vm/*` (`make dashboards-sync`);
  - flag docs (`make docs-update-flags`, przy release).
- **Migracje:** na tej ścieżce `lib/storage` nie ma frameworka migracji. Persistent queue zapisuje bloki jako 8-bajtowa długość + skompresowane bajty `WriteRequest`, **bez wersji formatu**. **[I]** Każda zmiana kodowania musi dalej dekodować bloki ze starszych vmagentów; z tego samego powodu istnieją fallbacki z F1, krok 9.

**Co-change [E]** (`git log --no-merges`, wykluczone sweepy: > 40 plików albo temat `go fix`/vendor/lint/typo/gofmt/modernize/`^all:`):

- **Bliźniaki:** 7 commitów razem vs 20 osobno (vminsert sam 8, vmagent sam 12). **W ostatnich 12 miesiącach: 0 razem, vmagent 4** (1ca4b3ba3, c82127b6d, b77b63277, 8b6544846), **vminsert 0**; jego ostatnia zmiana to 5a587f200 (2025-11-14).
- Najczęściej współzmieniane pliki:

  | Plik | Top co-changers |
  |---|---|
  | handler vminsert (15) | `vminsert/{vmimport,influx}` 8, `vminsert/common/insert_ctx.go` 8, bliźniak 7 |
  | handler vmagent (19) | `vmagent/remotewrite/remotewrite.go` 10, `prometheusimport` 9, bliźniak 7 |
  | `lib/prompb` (23) | `prompb_test.go` 8, CHANGELOG 6, `protoparser/prometheus/parser.go` 5, `promscrape/scrapework*` 5+4 |

- **Bliźniacze klienty** `vmagent/remotewrite/client.go` ↔ `vmalert/remotewrite/client.go`: 10 razem, 109 tylko vmagent, 24 tylko vmalert. Logika nagłówków i kodowania jest zduplikowana (`vmalert/remotewrite/client.go:385-419`).

**Checklista „zmieniasz X → dotknij Y”** (typ dowodu w nawiasie):

- Handler w jednym binarium → bliźniak w drugim, z ręczną weryfikacją parytetu (co-change + graf).
- Pola i typy `prompb` → do 55 pakietów; zwykle otel, promscrape, metricsmetadata, `metadata_response.qtpl` + `make quicktemplate-gen`, `apptest/tests/metricsmetadata_test.go` (co-change 4ac40d955, d1680063f).
- `marshal.go` lub kodowanie → `pendingseries.go`, `remotewrite.go` i zgodność ze starymi blokami w kolejce (co-change c82127b6d + inference).
- `ReadUncompressedData` lub limiter → 8 innych parserów strumieniowych (graf; co-change d107dee9c, ad34a5eb5).
- `TryPush` / `PushCtx` → 15 handlerów vmagent (graf).
- Kompresja, nagłówki lub downgrade 400/415 → klient vmalert, `debug_client.go`, fallback w `streamparser.go` (co-change 9479007c1 / 8e9af3911).
- Metryki ścieżki → `dashboards/*.json` + `make dashboards-sync`, `deployment/docker/rules/alerts-{single-node,vmagent,health}.yml` (grep).
- Zmiana widoczna dla użytkownika → `docs/victoriametrics/changelog/CHANGELOG.md` (konwencja, linter CI), `docs/victoriametrics/vmagent.md`.

## Technical debt

Każda pozycja: dowód, a potem interpretacja. Kolejność według wpływu na dane użytkownika **[I]**.

| # | Dług | Evidence | Inference (wpływ) |
|---|---|---|---|
| TD1 | **Ręcznie utrzymywane bliźniacze handlery, które już się rozjechały** | 7 commitów razem / 20 osobno; 12 mies.: vmagent 4, vminsert 0; różnice 4, 5, 10, 13 z F3 | poprawka w jednym binarium nie dociera do drugiego; brak testów parytetu (TD3) |
| TD2 | **Rozbieżna semantyka `streamAggr.keepInput && dropInput`** | `insert_ctx.go:280-283,303-306` vs `remotewrite.go:529-534` | ta sama konfiguracja daje różne dane w single-node i vmagent; brak testu (0% pokrycia `dropAggregatedRows`) |
| TD3 | **Brak testów ścieżek błędów i handlera vmagent** | F6: fallbacki dekompresji, limity rozmiaru, timeout limitera (503), błędy protobuf, read-only (503), `TryPush` (0%), handler vmagent (brak testów) | regresje zgodności z persistent queue (#5301) i backpressure nie zostaną wykryte; jedyne testy statusu ≠ 204 są pomijane |
| TD4 | **Testy integracyjne vmagent → `/api/v1/write` i klastra wyłączone** | `Makefile:515` `-skip="^Test(Cluster\|Mixed\|Legacy).*"`; `vmagent_remotewrite_test.go:508`, `vmstorage_remotewrite_test.go` | trasa multitenant i 4xx/5xx nie mają żadnego testu w CI tego repo |
| TD5 | **Trwały downgrade protokołu po dowolnym 400** | `client.go:470-483` (`canDowngradeVMProto.Swap(false)`); serwer zwraca 400 dla każdego błędu domyślnie (`httpserver.go:779`) | jeden błędny blok (np. za duże body, zły `extra_label`) przełącza vmagent na snappy do restartu, bez flagi `force*` |
| TD6 | **Niespójne liczniki i kody** | `vm_rows_inserted_total` przed flushem (`request_handler.go:72` vs `:75`); metadane zapisywane po wierszach, a błąd daje 503 po zapisaniu wierszy (`insert_ctx.go:193-199`); przekroczenie rozmiaru = 400 zamiast 413; nazwy `vm_metadata_rows_inserted_total` vs `vmagent_metadata_inserted_total` | zawyżone metryki przy 503; klient ponawia już zapisane wiersze (duplikaty deduplikowane w storage **[U]**) |
| TD7 | **Wsteczna kompatybilność bez wersjonowania** | fallbacki zstd↔snappy (`streamparser.go:42-76`); persistent queue bez wersji formatu; handshake `get_vm_proto_version` deprecated, nieużywany przez klienta, ale nadal wystawiany (i pominięty na `:642`) | kodu nie da się bezpiecznie usunąć bez wiedzy, które wersje vmagent są w użyciu; trasa multitenant ma niespójne API |
| TD8 | **Niedokończona poprawka data race (#11507)** | 9479007c1 zmienił 9 plików; rewert 8e9af3911 cofnął 5. W `lib/httputil/transport_lb.go` (+test), `lib/promauth/config.go` i `lib/awsapi/config_test.go` zmiany zostały; w `app/vmalert/remotewrite/client.go` rewert odwrócił 2 z 13 zmienionych linii | wyścig w wysyłce nie jest jawnie rozwiązany; pozostałe fragmenty mogą być zamierzone **[U]** |
| TD9 | **Martwy fast path w vmagent** | `request_handler.go:38-40` wymaga `!prommetadata.IsEnabled()`, a domyślnie `true` (`metadata.go:5`); brak testu | optymalizacja c82127b6d nie działa w domyślnej konfiguracji i jest nietestowana (aliasuje bufory parsera) |
| TD10 | **Duplikacja klienta remote write vmagent / vmalert** | logika nagłówków w obu (`vmagent/.../client.go:405-411`, `vmalert/.../client.go:385-419`); 10 commitów razem vs 133 osobno | zmiana protokołu wymaga dwóch niezależnych implementacji |
| TD11 | **Brak Remote Write 2.0** | `docs/victoriametrics/integrations/prometheus.md:81-83` | ciało RW 2.0 zostanie odrzucone jako 400 albo zdekodowane jako v1 (brak 415 po stronie serwera) **[I]** |

## Code References

- `app/vminsert/main.go:171-182`: trasa remote write, handshake, 204 / `Errorf`.
- `app/vmagent/main.go:323-333`, `:604-649`: trasy vmagent (zwykła i multitenant bez handshake'u).
- `app/vminsert/promremotewrite/request_handler.go:23-85`: handler vminsert.
- `app/vmagent/promremotewrite/request_handler.go:26-98`: handler vmagent, fast path.
- `lib/protoparser/promremotewrite/stream/streamparser.go:17-101`: limit, dekompresja z fallbackami, unmarshal.
- `lib/protoparser/protoparserutil/compress_reader.go:34-114`: limiter współbieżności, `readFull`.
- `lib/protoparser/protoparserutil/vmproto_handshake.go:13-19`: przestarzały handshake.
- `lib/writeconcurrencylimiter/concurrencylimiter.go:110-135`: timeout daje 503.
- `lib/prompb/write_request_unmarshaler.go:66-701`: ręczny unmarshal, native histograms.
- `app/vminsert/common/insert_ctx.go:115-306`: etykiety, flush, streamaggr, metadane.
- `app/vmstorage/vmstorage.go:130-156`, `lib/storage/storage.go:1679-2105`: zapis.
- `app/vmagent/remotewrite/remotewrite.go:133`, `:428-699`, `:1088-1281`: TryPush, fan-out.
- `app/vmagent/remotewrite/pendingseries.go:240-414`, `lib/persistentqueue/fastqueue.go:229-271`: kolejka.
- `app/vmagent/remotewrite/client.go:181-191`, `:393-525`: negocjacja protokołu, retry, downgrade.
- `lib/httpserver/httpserver.go:760-797`: mapowanie błędów na status.
- `Makefile:491-492`, `:513-515`: `test` vs `apptest` (skip).

## Architecture Insights

- **[E]** Parser i typy przewodowe są wspólne (`stream`, `prompb`, `protoparserutil`). Handler i downstream są zduplikowane per binarium, bez wspólnego interfejsu „sink”. Synchroniczny callback (`streamparser.go:37-39`) pozwala przekazać backpressure jako 503 (vminsert) albo 429 (vmagent).
- **[E]** Kontrola zasobów działa warstwowo: pierwszy bajt, potem token współbieżności, limit surowego body, limit po rozpakowaniu, rate limiter (blokujący) i na końcu limity kardynalności w storage, które **pomijają** dane zamiast zwracać błąd.
- **[I]** Protokół VM (zstd) jest wykrywany wyłącznie po `Content-Encoding`. Tolerancja na błędne nagłówki to świadomy kompromis na rzecz bloków z persistent queue.

## Historical Context (from prior changes)

- `context/changes/` i `context/archive/` nie zawierają wcześniejszych badań tej ścieżki (archive ma tylko `README.md`). `context/foundation/lessons.md` nie istnieje.
- Twierdzenia z `context/map/repo-map.md`, oceniane osobno:

  | Twierdzenie | Ocena |
  |---|---|
  | „16 handler packages duplicated; neither imports the other” | **potwierdzone** dla `promremotewrite` (różne pakiety `common`) |
  | „`lib/prompb` 54 importers” | **częściowe**: grep daje 55 pakietów nietestowych; różnica metody (grep vs `go list`), nie zmiana kodu **[I]** |
  | „52 of 75 ingestion packages have no tests” | **potwierdzone dla tej ścieżki**: oba pakiety `promremotewrite` i pakiet `stream` nie mają `_test.go` |
  | „almost never co-change” (twins) | **potwierdzone**: 26% razem, 0 w ostatnich 12 miesiącach |
  | „data-race fix reverted; whether a complete fix landed is unknown” | **potwierdzone i uzupełnione**: rewert był częściowy (TD8); pełna poprawka nadal **[U]** |
  | Firehose infinite loop #11424 jako tło ryzyka | **nie dotyczy tej ścieżki** w zakresie przeglądu statycznego (F5) |

## Related Research

- `context/map/repo-map.md` i `context/map/evidence/{1-history,2-discussion,3-structure,4-people}.md` (mapa źródłowa). Innych `research.md` brak.

## Open Questions

1. **[U]** Czy rozbieżność `keepInput && dropInput` (TD2) jest zamierzona? Dokumentacja stream aggregation nie była sprawdzana.
2. **[U]** Czy trwały downgrade po dowolnym 400 (TD5) jest akceptowany przez maintainerów (por. PR #8462)?
3. **[U]** Czy pozostałości po 9479007c1 (TD8) to zamierzona część poprawki?
4. **[U]** Pusty POST: 204 czy 400? Zależy od zachowania zstd/snappy dla pustego wejścia (build tags `zstd_cgo` / `zstd_pure`); niesprawdzone.
5. **[U]** Czy klient, który wyśle pierwszy bajt i zamilknie, trzyma token limitera bez końca? Timeouty odczytu serwera HTTP nie były badane.
6. **[U]** Strona klastrowa (vminsert → vmstorage RPC, gałąź `cluster`) i klienci zewnętrzni są poza repo. Nie mierzono też pokrycia `lib/storage` ani pokrycia apptest (binaria).
7. Ograniczenie metody: agent blast-radius nie miał `go` w PATH i oparł graf na grep (aliasy i dot-importy niezweryfikowane). Agent testów użył SDK go1.27.4 z `~/sdk`.
