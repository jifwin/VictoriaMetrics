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
last_updated_note: "Weryfikacja 27 twierdzeń strukturalnych przez ast-grep 0.51.3 (+ grep dla zer); skorygowano liczności szwów w F7, kotwice klientów, zakres limitera współbieżności; dodano sekcję Weryfikacja strukturalna"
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
3. `app/vminsert/main.go:172`: `HandleVMProtoServerHandshake`. Przy `?get_vm_proto_version` odpowiada 200 z treścią "1" (`lib/protoparser/protoparserutil/vmproto_handshake.go:13-19`, oznaczone jako deprecated). Klient w repo już tego nie wywołuje: literał `get_vm_proto_version` występuje w `app/`, `lib/` i `apptest/` dokładnie raz, w `vmproto_handshake.go:15`, także licząc testy (ast-grep, V7).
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

**Szwy interfejsu [E]** (liczności zweryfikowane przez ast-grep z rozwiązywaniem importów, bez plików `_test.go` i `vendor/`; szczegóły w sekcji Weryfikacja strukturalna):

| Szew | Definicja | Użytkownicy poza tym przepływem |
|---|---|---|
| `stream.Parse(r, isVMRemoteWrite, cb)` | `streamparser.go:22` | brak: dokładnie 2 wywołania, `app/vminsert/promremotewrite/request_handler.go:29` i `app/vmagent/promremotewrite/request_handler.go:32` |
| `prompb.WriteRequest`, `TimeSeries`, `Label`, `Sample`, `MetricMetadata` | `lib/prompb/prompb.go:10/25/34/43/78` | **55 pakietów** nietestowych (+6 tylko w testach): 14 innych pakietów handlerów vmagent, 13 innych w vminsert (12 bliźniaków + `prompush`), vmalert (4 pakiety), vmalert-tool, promscrape, streamaggr, promrelabel, storage, storage/metricsmetadata, otel pb/stream, apptest; `vmselect/prometheus/metadata_response.qtpl` pośrednio. `prompb.MetricMetadata` używa 11 pakietów |
| `(*WriteRequest).MarshalProtobuf` | `lib/prompb/marshal.go:13` | 5 wywołań: `app/vmagent/remotewrite/pendingseries.go:315` (zapis do persistent queue), `app/vmalert/remotewrite/client.go:296`, `app/vmalert/remotewrite/debug_client.go:61`, `apptest/vmagent.go:211`, `apptest/client.go:707`. otel **nie** używa tej metody (ma własne `MetricsData.MarshalProtobuf`, `lib/protoparser/opentelemetry/pb/pb.go:68`) |
| `ReadUncompressedData` | `compress_reader.go:34` | 7 innych parserów (datadogsketches, datadogv1, datadogv2, influx, newrelic, opentelemetry, opentsdbhttp); remote write jest jedynym z 8, który podaje content type `""` (`streamparser.go:26`) |
| `writeconcurrencylimiter` (`IncConcurrency`, `GetReader`) | `concurrencylimiter.go:110`, `:44` | **15 parserów strumieniowych**: 8 przez `ReadUncompressedData` (`compress_reader.go:44`) i 8 bezpośrednio przez `GetReader` (csvimport, graphite, influx, native, opentsdb, prometheus, vmimport, zabbixconnector); influx korzysta z obu |
| `GetExtraLabels` | `extra_labels.go:16` | 24 inne handlery (12 vmagent + 12 vminsert); graphite i opentsdb go nie wołają |
| `remotewrite.TryPush` / `ErrQueueFullHTTPRetry` | `remotewrite.go:428`, `:133` | 14 innych pakietów handlerów vmagent; razem 16 wywołań w 15 pakietach (promremotewrite ma 2: `:73`, `:92`). Każde z 16 ma ten sam kształt `if !remotewrite.TryPush(…) { return remotewrite.ErrQueueFullHTTPRetry }` |
| `InsertCtx.{TryPrepareLabels,WriteDataPointExt,FlushBufs,WriteMetadata}` | `insert_ctx.go:115/143/275/172` | wywołania poza promremotewrite: `TryPrepareLabels` 14, `FlushBufs` 15, `WriteDataPointExt` 5 (datadogsketches, datadogv1, datadogv2, opentelemetry, prompush), `WriteMetadata` 2 (opentelemetry, prompush). `GetInsertCtx` ma 13 wywołań (native, vmimport, influx go nie wołają). `self_scraper` **nie** używa `InsertCtx`: woła `VMInsertAPI` wprost (`app/victoria-metrics/self_scraper.go:96,108`), z pominięciem relabelingu, streamaggr i limitów |
| `VMInsertAPI` (`WriteRows`, `WriteMetadata`) | `lib/vminsertapi/api.go:26` | 6 wywołań: `insert_ctx.go:193` (WriteMetadata), `:223` (WritePromMetadata), `:292` (FlushBufs), `common/streamaggr.go:278`, `self_scraper.go:96,108`; nazwy RPC `writeRows_v1`/`writeMetadata_v1` należą do protokołu klastra (gałąź `cluster`, **[U]**) |
| `promremotewrite.InsertHandler` (vminsert) | `request_handler.go:23` | `app/vmalert-tool/unittest/unittest.go:91` (in-process); poza tym tylko `app/vminsert/main.go:176`. Wariant vmagent: tylko `app/vmagent/main.go:328`, `:644` |

**Warstwy generowane i model [E]:**

- `lib/prompb` jest pisany ręcznie (easyproto od c00524574; `marshal.go` to pozostałość gogoproto przeniesiona w b98e59275). Nie ma `.proto` ani `//go:generate` w `app/` i `lib/` (ast-grep i grep: 0), więc **nic nie trzeba regenerować**.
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

- **Bliźniacze klienty** `vmagent/remotewrite/client.go` ↔ `vmalert/remotewrite/client.go`: 10 razem, 109 tylko vmagent, 24 tylko vmalert. Ustawianie nagłówków protokołu istnieje w **3 kopiach**: `app/vmagent/remotewrite/client.go:407-411`, `app/vmalert/remotewrite/client.go:384-388`, `app/vmalert/remotewrite/debug_client.go:80-83` (ten ostatni zawsze zstd).

**Checklista „zmieniasz X → dotknij Y”** (typ dowodu w nawiasie):

- Handler w jednym binarium → bliźniak w drugim, z ręczną weryfikacją parytetu (co-change + graf).
- Pola i typy `prompb` → do 55 pakietów; zwykle otel, promscrape, metricsmetadata, `metadata_response.qtpl` + `make quicktemplate-gen`, `apptest/tests/metricsmetadata_test.go` (co-change 4ac40d955, d1680063f).
- `marshal.go` lub kodowanie → `pendingseries.go`, `remotewrite.go` i zgodność ze starymi blokami w kolejce (co-change c82127b6d + inference).
- `ReadUncompressedData` → 7 innych parserów; `writeconcurrencylimiter` → 14 innych parserów strumieniowych (8 + 8 z jednym wspólnym, influx) (ast-grep; co-change d107dee9c, ad34a5eb5).
- `TryPush` → 15 pakietów handlerów vmagent, 16 wywołań; `GetPushCtx` → 14 pakietów (influx go nie woła) (ast-grep).
- Kompresja, nagłówki lub downgrade 400/415 → klient vmalert (`client.go:384-388`), `debug_client.go:80-83`, fallback w `streamparser.go` (co-change 9479007c1 / 8e9af3911).
- Metryki ścieżki → `dashboards/*.json` + `make dashboards-sync`, `deployment/docker/rules/alerts-{single-node,vmagent,health}.yml` (grep).
- Zmiana widoczna dla użytkownika → `docs/victoriametrics/changelog/CHANGELOG.md` (konwencja, linter CI), `docs/victoriametrics/vmagent.md`.

## Technical debt

Każda pozycja: dowód, a potem interpretacja. Kolejność według wpływu na dane użytkownika **[I]**.

| # | Dług | Evidence | Inference (wpływ) |
|---|---|---|---|
| TD1 | **Ręcznie utrzymywane bliźniacze handlery, które już się rozjechały** | 7 commitów razem / 20 osobno; 12 mies.: vmagent 4, vminsert 0; różnice 4, 5, 10, 13 z F3 | poprawka w jednym binarium nie dociera do drugiego; brak testów parytetu (TD3) |
| TD2 | **Rozbieżna semantyka `streamAggr.keepInput && dropInput`** | `insert_ctx.go:280-283,303-306` vs `remotewrite.go:529-534` (globalnie) i `:1155-1163` (per URL); `dropUnaggregatedSeries` jest wołane tylko w vmagent (`:533`, `:1163`), vminsert ma jedno wywołanie `dropAggregatedRows` (`insert_ctx.go:282`) | ta sama konfiguracja daje różne dane w single-node i vmagent; brak testu (0% pokrycia `dropAggregatedRows`) |
| TD3 | **Brak testów ścieżek błędów i handlera vmagent** | F6: fallbacki dekompresji, limity rozmiaru, timeout limitera (503), błędy protobuf, read-only (503), `TryPush` (0%), handler vmagent (brak testów) | regresje zgodności z persistent queue (#5301) i backpressure nie zostaną wykryte; jedyne testy statusu ≠ 204 są pomijane |
| TD4 | **Testy integracyjne vmagent → `/api/v1/write` i klastra wyłączone** | `Makefile:515` `-skip="^Test(Cluster\|Mixed\|Legacy).*"`; `vmagent_remotewrite_test.go:508`, `vmstorage_remotewrite_test.go` | trasa multitenant i 4xx/5xx nie mają żadnego testu w CI tego repo |
| TD5 | **Trwały downgrade protokołu po dowolnym 400** | `client.go:470-483` (`canDowngradeVMProto.Swap(false)`); serwer zwraca 400 dla każdego błędu domyślnie (`httpserver.go:779`) | jeden błędny blok (np. za duże body, zły `extra_label`) przełącza vmagent na snappy do restartu, bez flagi `force*` |
| TD6 | **Niespójne liczniki i kody** | `vm_rows_inserted_total` przed flushem (`request_handler.go:72` vs `:75`); metadane zapisywane po wierszach, a błąd daje 503 po zapisaniu wierszy (`insert_ctx.go:193-199`); przekroczenie rozmiaru = 400 zamiast 413; nazwy `vm_metadata_rows_inserted_total` vs `vmagent_metadata_inserted_total` | zawyżone metryki przy 503; klient ponawia już zapisane wiersze (duplikaty deduplikowane w storage **[U]**) |
| TD7 | **Wsteczna kompatybilność bez wersjonowania** | fallbacki zstd↔snappy (`streamparser.go:42-76`); persistent queue bez wersji formatu; handshake `get_vm_proto_version` deprecated, nieużywany przez klienta, ale nadal wystawiany (i pominięty na `:642`) | kodu nie da się bezpiecznie usunąć bez wiedzy, które wersje vmagent są w użyciu; trasa multitenant ma niespójne API |
| TD8 | **Niedokończona poprawka data race (#11507)** | 9479007c1 zmienił 9 plików; rewert 8e9af3911 cofnął 5. W `lib/httputil/transport_lb.go` (+test), `lib/promauth/config.go` i `lib/awsapi/config_test.go` zmiany zostały; w `app/vmalert/remotewrite/client.go` rewert odwrócił 2 z 13 zmienionych linii | wyścig w wysyłce nie jest jawnie rozwiązany; pozostałe fragmenty mogą być zamierzone **[U]** |
| TD9 | **Martwy fast path w vmagent** | `request_handler.go:38-40` wymaga `!prommetadata.IsEnabled()`, a domyślnie `true` (`metadata.go:5`); brak testu | optymalizacja c82127b6d nie działa w domyślnej konfiguracji i jest nietestowana (aliasuje bufory parsera) |
| TD10 | **Duplikacja klienta remote write vmagent / vmalert** | nagłówki protokołu w 3 kopiach (`vmagent/.../client.go:407-411`, `vmalert/.../client.go:384-388`, `vmalert/.../debug_client.go:80-83`); 10 commitów razem vs 133 osobno | zmiana protokołu wymaga dwóch niezależnych implementacji |
| TD11 | **Brak Remote Write 2.0** | `docs/victoriametrics/integrations/prometheus.md:81-83` | ciało RW 2.0 zostanie odrzucone jako 400 albo zdekodowane jako v1 (brak 415 po stronie serwera) **[I]** |

## Weryfikacja strukturalna (ast-grep)

Dodane 2026-12-04. Narzędzie: ast-grep 0.51.3, zakres `app/`, `lib/`, `apptest/` (bez `vendor/`), pliki `_test.go` pominięte, chyba że wiersz mówi inaczej.

**Metoda.** Wywołania dopasowuje reguła `kind: call_expression` z regexem na polu `function`. Kwalifikator pakietu jest rozwiązywany przez `import_spec` danego pliku, łącznie z aliasami. Bez tego `stream.Parse` łapałby 15 różnych pakietów `stream`, bo każdy protokół ma własny.

**Zera.** Każde zero z ast-grep sprawdziłem grepem:

- V10, V19, V22 (V22 też przez `find`): **realny brak**.
- `w.WriteHeader(http.StatusNoContent)`: **błąd wzorca**. Goły wzorzec wywołania w Go dał 0, a grep i reguła `kind` znalazły 6 wystąpień w `app/vminsert/main.go` i 12 w `app/vmagent/main.go`.

Wyniki surowe: `sgcheck.py` i `sgcheck.out` w scratchpadzie sesji (nietrwałe).

| ID | Twierdzenie z raportu | Werdykt | Dowód (ast-grep) |
|---|---|---|---|
| V1 | `stream.Parse` (promremotewrite) ma tylko 2 wywołania | **potwierdzone** | `app/vminsert/promremotewrite/request_handler.go:29`, `app/vmagent/promremotewrite/request_handler.go:32` |
| V2 | `ReadUncompressedData`: 7 innych parserów | **potwierdzone** | 8 wywołań w `lib/protoparser/{datadogsketches:19, datadogv1:20, datadogv2:20, influx:47, newrelic:26, opentelemetry:58, opentsdbhttp:31, promremotewrite:26}/stream/streamparser.go` |
| V3 | checklista: „limiter → 8 innych parserów” | **obalone → doprecyzowane** | limiter ma 2 wejścia: `IncConcurrency` przez `compress_reader.go:44` (8 parserów) i `GetReader` (`concurrencylimiter.go:44`) w 8 innych: `{csvimport:37, graphite:30, influx:64, native:23, opentsdb:30, prometheus:29, vmimport:26, zabbixconnector:29}/stream/streamparser.go`. Razem 15 parserów, influx w obu |
| V4 | content type zawsze `""` na tej ścieżce | **potwierdzone + doprecyzowane** | jedyne wywołanie z `""` jako 2. argumentem w repo: `lib/protoparser/promremotewrite/stream/streamparser.go:26` |
| V5 | `GetExtraLabels`: 24 inne handlery | **potwierdzone** | 26 wywołań: 13 w `app/vminsert/*` i 13 w `app/vmagent/*` (`promremotewrite` `:24` / `:27`); graphite i opentsdb nie wołają |
| V6 | `TryPush`: 14 innych handlerów / „15 handlerów” | **potwierdzone + doprecyzowane** | 16 wywołań w 15 pakietach (`promremotewrite:73`, `:92`); 16 identycznych `return remotewrite.ErrQueueFullHTTPRetry` (np. `promremotewrite:74`, `:93`, `influx:134`) |
| V7 | `get_vm_proto_version` jedyne poza testami w `vmproto_handshake.go:15` | **doprecyzowane** | jedyne wystąpienie literału w ogóle, testy włącznie |
| V8 | handshake tylko w `vminsert/main.go:172` i `vmagent/main.go:324`, brak na `:642` | **potwierdzone** | 2 wywołania `HandleVMProtoServerHandshake` |
| V9 | 7 pętli `for len(src) > 0` w `write_request_unmarshaler.go:77,129,240,349,582,611,656` | **potwierdzone** | dokładnie te 7 linii; w `lib/prompb` nie ma innych |
| V10 | brak ręcznych pętli `binary.Uvarint` w `lib/prompb` i `stream` | **potwierdzone** | ast-grep 0. Grep zero potwierdza: wszystkie nietestowe trafienia `Varint` to koder (14 linii w `lib/prompb/marshal.go`, `encodeVarint`) |
| V11 | `insertRowsFast` tylko w vmagent | **potwierdzone** | 1 deklaracja: `app/vmagent/promremotewrite/request_handler.go:86` |
| V12 | vminsert liczy wiersze przed flushem, vmagent po pushu | **potwierdzone** | vminsert `rowsInserted.Add` `:72` < `FlushBufs` `:75`; vmagent `TryPush` `:73` < `Add` `:76`, fast path `:92` < `:95` |
| V13 | fast path zależny od `prommetadata.IsEnabled()` | **potwierdzone** | `app/vmagent/promremotewrite/request_handler.go:38`, `:65`; łącznie 14 wywołań `IsEnabled` w repo |
| V14 | `prompb`: 55 importerów; „13 innych handlerów vmagent, 15 vminsert” | **55 potwierdzone; podział obalony** | 55 pakietów nietestowych, 61 z testami. Handlery: vmagent 15 pakietów (14 poza promremotewrite), vminsert 14 (13 poza promremotewrite, w tym `prompush`) |
| V15 | `MarshalProtobuf` używa m.in. otel | **obalone** | 5 wywołań na `prompb.WriteRequest`: `pendingseries.go:315`, `vmalert/remotewrite/client.go:296`, `debug_client.go:61`, `apptest/vmagent.go:211`, `apptest/client.go:707`. `apptest/client.go:812` to `otlppb.MetricsData` |
| V16 | `InsertCtx`: „13–14 innych handlerów, self_scraper” | **doprecyzowane, self_scraper obalony** | `TryPrepareLabels` 15 wywołań, `FlushBufs` 16, `WriteDataPointExt` 6, `InsertCtx.WriteMetadata` 3 (`opentelemetry:89`, `prompush/push.go:47`, `promremotewrite:79`). `self_scraper.go:96,108` woła `VMInsertAPI` wprost |
| V17 | `VMInsertAPI` używane w `insert_ctx.go:292`, `streamaggr.go:278`, self_scraper | **doprecyzowane** | 6 wywołań; dochodzą `insert_ctx.go:193` (WriteMetadata) i `:223` (WritePromMetadata) |
| V18 | `promremotewrite.InsertHandler` (vminsert) używany przez vmalert-tool | **potwierdzone** | `app/vminsert/main.go:176`, `app/vmalert-tool/unittest/unittest.go:91`; vmagent: `app/vmagent/main.go:328`, `:644` |
| V19 | 400 zamiast 413 przy za dużym body | **potwierdzone** | 0 użyć `http.StatusRequestEntityTooLarge` w `app/vminsert`, `lib/protoparser`, `lib/writeconcurrencylimiter`; grep (`413`): 0 |
| V20 | „16 zduplikowanych pakietów, bez wzajemnych importów” (mapa) | **doprecyzowane** | 15 par pakietów protokołów z `InsertHandler*` + `common`; 0 importów krzyżowych |
| V21 | 503 z limitera i storage | **potwierdzone** | 4 literały `ErrorWithStatusCode{…StatusServiceUnavailable}`: `concurrencylimiter.go:127`, `insert_ctx.go:195`, `:225`, `:297` |
| V22 | brak `.proto` i `//go:generate` | **potwierdzone** | ast-grep (`kind: comment`): 0; grep: 0; `find -name '*.proto'`: 0 |
| V23 | nagłówki protokołu zduplikowane w 2 klientach (`vmalert/.../client.go:385-419`) | **doprecyzowane** | 3 kopie: `vmagent/remotewrite/client.go:407-411`, `vmalert/remotewrite/client.go:384-388`, `vmalert/remotewrite/debug_client.go:80-83` |
| V24 | rozbieżność `keepInput && dropInput` | **potwierdzone + rozszerzone** | `dropUnaggregatedSeries` tylko w vmagent (`remotewrite.go:533` globalnie, `:1163` per URL); vminsert: jedno `dropAggregatedRows` (`insert_ctx.go:282`) |
| V25 | vminsert odrzuca puste wartości etykiet, vmagent nie | **potwierdzone** | `if len(value) == 0` w `AddLabel`: `app/vminsert/common/insert_ctx.go:255`. W `app/vmagent/promremotewrite` i `app/vmagent/common` brak takiego warunku (ast-grep 0; grep znajduje tylko złożony warunek fast path `:38`) |
| V26 | brak testów w pakietach ścieżki | **potwierdzone + rozszerzone** | 0 plików `_test.go` w 6 pakietach: oba `promremotewrite`, `promremotewrite/stream`, `writeconcurrencylimiter`, `prommetadata`, `app/vmagent/common` |
| V27 | `WriteRequestUnmarshaler` używany tylko przez stream (+ test vmalert) | **potwierdzone** | `streamparser.go:80`; testy: `lib/prompb/write_request_unmarshaler_test.go:439`, `_timing_test.go:59,91`, `app/vmalert/remotewrite/client_test.go:187` |

**Skutki dla wniosków.** Żadna korekta nie zmienia odpowiedzi na Q1–Q4. Najważniejsze zmiany:

- **V3.** Blast radius limitera współbieżności jest prawie dwa razy większy, niż podawał raport: 15 parserów zamiast 8.
- **V16.** `self_scraper` omija `InsertCtx`, więc nie dotyczy go zmiana relabelingu ani streamaggr w `insert_ctx.go`.
- **V15.** otel nie zależy od `prompb.(*WriteRequest).MarshalProtobuf`.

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
  | „16 handler packages duplicated; neither imports the other” | **doprecyzowane**: 15 par pakietów protokołów deklaruje `InsertHandler*` w obu binariach, a 16. katalog to `common` o różnej zawartości; między bliźniakami jest 0 importów krzyżowych (ast-grep) |
  | „`lib/prompb` 54 importers” | **częściowe**: ast-grep (`import_spec`) i grep dają 55 pakietów nietestowych i 61 z testami; różnica metody (`go list` vs analiza plików), nie zmiana kodu **[I]** |
  | „52 of 75 ingestion packages have no tests” | **potwierdzone dla tej ścieżki**: 0 plików `_test.go` w obu pakietach `promremotewrite`, w `promremotewrite/stream`, `writeconcurrencylimiter`, `prommetadata` i `app/vmagent/common` |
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
