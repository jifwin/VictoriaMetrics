---
date: 2026-12-05T07:50:35+00:00
researcher: Claude Code (claude-opus-5-5); git user.name not set
git_commit: 9f8ca32e5929a62e11faaeb8def45fdce11e62a9
branch: docs/repo-map
repository: VictoriaMetrics (local fork; upstream VictoriaMetrics/VictoriaMetrics)
topic: "Które problemy z analizy remote write warto naprawić strukturalnie, w jakim docelowym kształcie i w jakiej kolejności"
tags: [research, refactor-opportunities, ingestion, agent, streamaggr, remotewrite, vminsert, vmagent, vmalert, persistentqueue]
status: complete
last_updated: 2026-12-05
last_updated_by: Claude Code (claude-opus-5-5)
---

# Research: refactor opportunities z długu ścieżki remote write

**Date**: 2026-12-05T07:50:35+00:00
**Researcher**: Claude Code (claude-opus-5-5)
**Git Commit**: 9f8ca32e5 (gałąź `docs/repo-map`; kod = master @ 3018bde59 + commity z dokumentacją)
**Branch**: docs/repo-map
**Repository**: VictoriaMetrics

## Research Question

Analiza `context/changes/remote-write-flow/research.md` (dalej: **RWF**) opisała dług i ryzyka ścieżki Prometheus remote write. Celowo nie odpowiedziała na pytanie, **które** z nich warto naprawić, w jakim docelowym kształcie i w jakiej kolejności. Ta analiza:

- wylicza każdy problem z RWF i klasyfikuje go jako KANDYDATA (naprawa zmienia strukturę kodu) albo jako wejście do oceny kosztu;
- bada każdego kandydata w trzech wymiarach: obecny kształt, historia i intencjonalność, wykonalność migracji;
- kończy rankingiem refactor opportunities z trade-offami.

To etap eksploracji. Nie ma tu refaktoru ani decyzji. Ranking jest propozycją dla osobnej sesji planowania.

Legenda: **[E]** evidence (kod, git, PR/issue pod podaną kotwicą), **[I]** inference, **[U]** unknown. Ustalenia RWF są przyjęte jako dowody i nie są wyprowadzane na nowo. Kotwice `RWF:TDn`, `RWF:Fn` i `RWF:Vn` odsyłają do tamtego raportu.

## 1. Inwentarz problemów i klasyfikacja (do audytu)

**KANDYDAT** to problem, którego naprawa zmieniłaby strukturę kodu. Pozostałe pozycje nie są kandydatami. Zostają jako wejście do oceny wykonalności i kosztu (kolumna „Rola”).

| # | Problem z RWF (etykieta źródłowa) | Klasa | Rola / uzasadnienie klasyfikacji |
|---|---|---|---|
| P1 | Ręcznie utrzymywane bliźniacze handlery, które się rozjechały (TD1; mapa: „16 handler packages duplicated”, RWF:V20 → 15 par) | **KANDYDAT C1** | naprawa = wspólna warstwa protokołu i adaptery „sink” per binarium |
| P2 | Brak wspólnego interfejsu „sink” (Architecture Insights) | → C1 | ta sama przyczyna co P1 |
| P3 | 16 identycznych `if !TryPush {return ErrQueueFullHTTPRetry}` (RWF:F7, V6) | → C1 | objaw P1 |
| P4 | Puste wartości etykiet odrzucane tylko w vminsert (F3 #4, V25) | → C1 (objaw dryfu) | sama zmiana zachowania nie jest strukturalna; dowód kosztu długu C1 |
| P5 | `rowsInserted` liczone przed flushem w vminsert (F3 #5, TD6, V12) | → C1 (objaw dryfu) | jw. |
| P6 | Rozbieżna semantyka `streamAggr.keepInput && dropInput` (TD2, V24) | **KANDYDAT C2** | naprawa = jedna polityka filtrowania wejścia zamiast 3 implementacji |
| P7 | Duplikacja klienta remote write vmagent / vmalert, nagłówki ×3 (TD10, V23) | **KANDYDAT C3** | naprawa = wspólne helpery protokołu |
| P8 | Persistent queue bez wersji formatu bloku (TD7) | **KANDYDAT C4** | naprawa = wersjonowana koperta lub marker formatu |
| P9 | Fallbacki dekompresji zstd↔snappy jako substytut wersji (TD7, F1 krok 9) | → C4 | ta sama przyczyna |
| P10 | Martwy (domyślnie nieaktywny) fast path `insertRowsFast` (TD9, V11, V13) | **KANDYDAT C5** | naprawa = usunięcie lub przebudowa ścieżki |
| P11 | Brak testów ścieżek błędów i handlera vmagent (TD3, F6, V26) | nie-kandydat | **wejście**: koszt i ryzyko każdej migracji |
| P12 | Testy integracyjne vmagent → `/api/v1/write` i klastra pomijane (TD4) | nie-kandydat | **wejście**: brak osłony CI |
| P13 | Trwały downgrade protokołu po dowolnym 400 (TD5) | nie-kandydat | polityka zachowania; historia: 400 wybrany świadomie, bo spec v1 daje tylko 400 (#8462, komentarz 2786918054) [E] |
| P14 | Metadane zapisywane po wierszach, a błąd daje 503 po zapisaniu wierszy (TD6) | nie-kandydat | kolejność i semantyka odpowiedzi, nie struktura |
| P15 | 400 zamiast 413 dla za dużego body (TD6, V19) | nie-kandydat | zmiana kodu statusu |
| P16 | Dryf nazw metryk `vm_metadata_rows_inserted_total` vs `vmagent_metadata_inserted_total` (F3 #10, TD6) | nie-kandydat | zmiana publicznego API metryk (dashboardy, alerty) |
| P17 | Handshake `get_vm_proto_version` deprecated, nadal wystawiany, brak na trasie multitenant `:642` (F3 #13, TD7, V7, V8) | nie-kandydat | usunięcie API to decyzja o kompatybilności |
| P18 | Niedokończona poprawka data race #11507 (TD8) | nie-kandydat | poprawność; **nowe**: ryzyko świadomie zaakceptowane (C3, historia) |
| P19 | Brak Remote Write 2.0 (TD11) | nie-kandydat | nowa funkcja produktu |
| P20 | Rekurencja dzielenia bloku dla serii bez sampli > `maxBlockSize` (F5) | nie-kandydat | utajony błąd, niskie ryzyko |
| P21 | `self_scraper` omija `InsertCtx` (relabel, streamaggr, limity) (F7, V16) | nie-kandydat | RWF notuje fakt, nie defekt; brak dowodu, że to problem |
| P22 | Wiersze z NaN, złym timestampem lub ponad limit pomijane z 204 (F4) | nie-kandydat | decyzja projektowa storage |
| P23 | Pusty POST: 204 czy 400 (Open Q4) | nie-kandydat | [U], wymaga uruchomienia |
| P24 | Klient, który wyśle 1 bajt, może trzymać token limitera (Open Q5) | nie-kandydat | [U], potencjalny DoS; temat bezpieczeństwa, nie struktury |
| P25 | Pokrycie `lib/storage` i apptest niezmierzone (F6) | nie-kandydat | luka pomiaru |

**Nowe ustalenia tej analizy** (spoza RWF; wszystkie nie-kandydaci, ale zasilają ocenę):

| # | Ustalenie | Dowód |
|---|---|---|
| N1 | vminsert `zabbixconnector` inline'uje `TryPrepareLabels` **bez** kontroli `timeserieslimits` | `app/vminsert/zabbixconnector/request_handler.go:50-58` vs `app/vminsert/common/insert_ctx.go:122` [E]; intencja [U] |
| N2 | vminsert `influx` (ścieżka bez relabelingu) ręcznie powiela kontrolę limitów | `app/vminsert/influx/request_handler.go:120-148` [E] |
| N3 | vminsert nie przekazuje `Options.KeepInput` do streamaggr, więc walidacja `keepInput` + `keep_metric_names` działa tylko w vmagent | `app/vminsert/common/streamaggr.go:58-66` vs `app/vmagent/remotewrite/streamaggr.go:213,247`; `lib/streamaggr/streamaggr.go:609-612` [E] |
| N4 | Sam dedup (bez configu aggr) działa inaczej: vminsert oznacza wszystkie wiersze jako dopasowane (`app/vminsert/common/streamaggr.go:241-246`), vmagent po `deduplicatorGlobal.Push` zawsze opróżnia blok (`app/vmagent/remotewrite/remotewrite.go:537-540`) | [E] kod; efekt dla `keepInput=true` w vminsert (surowe + zdeduplikowane) [I], nieuruchomione |
| N5 | Downgrade zstd→snappy w vmalert jest bezwarunkowy, w vmagent chroniony flagami `-remoteWrite.force*Proto` | vmalert `app/vmalert/remotewrite/client.go:431` vs vmagent `app/vmagent/remotewrite/client.go:181-191,477-482` [E] |
| N6 | #11507 zamknięte jako zaakceptowane ryzyko („we decided to keep exist data race… impact… negligible”, f41gh7, 2026-09-28). Rewert 8e9af3911 nie przywrócił strażnika `sendFailed` z 7ba71f7f6; `app/vmalert/remotewrite/client.go:297-298` oddaje bufor do puli przez `defer` | [E]; czy utrata strażnika jest zamierzona: [U] |
| N7 | Gałąź `cluster` **jest** dostępna lokalnie (`origin/cluster`, tip dc9e6bf52, 2026-12-04). RWF oznaczał ją jako [U]. `app/vmagent` jest identyczny na master i cluster; `app/vminsert` różni się w 31 plikach (+2629/−1171), nie ma `common/` ani stream aggregation i pisze przez `netstorage.InsertCtx` | `git diff --stat master origin/cluster -- app/vmagent` (puste), `-- app/vminsert`; `git grep streamAggr origin/cluster -- app/vminsert` (0) [E] |
| N8 | Apptesty vmagent z fake serwerem sprawdzają `Content-Encoding`, ale nie nagłówek wersji protokołu | `apptest/tests/vmagent_remotewrite_test.go:165,223,280` [E, raport workera] |

## 2. Summary

- **Pięciu kandydatów (C1–C5)** z 25 pozycji RWF. Pozostałe 20 to braki testów, polityki zachowania, decyzje o API i niewiadome. Zasilają ocenę kosztu.
- **Intencjonalność** (C1 rozbity na dwie części):

  | Kandydat | Werdykt | Pewność |
  |---|---|---|
  | C1, podział handlerów | **świadomy**: wspólny kod jest na poziomie parsera (04762344c), handler to adapter do różnych „sinków”; na gałęzi `cluster` istnieje trzeci | średnia |
  | C1, dryf wewnątrz par | **przypadkowy** | wysoka |
  | C2 | **przypadkowy**: niedokończona poprawka #9877 | wysoka |
  | C3 | **przypadkowy**: dwa niezależne projekty z 2020, w historii brak próby połączenia | średnio-wysoka |
  | C4 | **świadomy, ale reaktywny**: wykrywanie po magic bytes udokumentowane w #8650; w przeszukanym zapisie (commity, `gh`) wersji nie rozważano | średnio-wysoka |
  | C5 | **świadomy zakres**: strażnik poprawności, martwy od dnia wejścia | wysoka co do kolejności zdarzeń, niska co do intencji |

- **Ranking (propozycja dla planowania):**
  1. **C2**: jedna polityka filtrowania wejścia streamaggr dla obu binariów. Udokumentowany bug przy niskim koszcie. Wstępem jest decyzja produktowa o semantyce, już zapisana w docs i CHANGELOG.
  2. **C1 (pilot)**: wspólna warstwa protokołu i cienkie adaptery sink. Dowody długu są tu największe, ale koszt też. Uzasadniony jest tylko pilot poprzedzony testami parytetu.
  3. **C3 (helpery)**: wspólne helpery nagłówków i repacku remote write v1. Tanie, bez ryzyka cykli, z istniejącymi osłonami.

  Odrzucone: **C4** (świadoma decyzja, droga i nieodwracalna migracja formatu na dysku, niski bieżący koszt długu) i **C5** (zbyt mały; to decyzja wydajnościowa, nie strukturalna).
- **Granica pojęć biznesowych:**
  - C2 dotyka znaczenia `keep_input`/`drop_input`, redefiniowanego 3 razy. Refaktor obejmuje wyłącznie ujednolicenie do semantyki już opublikowanej. Dalsza redefinicja (per-rule keepInput #4383, „zakazać kombinacji”) to osobna analiza.
  - C3 jako pełne scalenie klientów wymagałoby decyzji, czy vmalert ma gwarancje dostarczenia jak vmagent. Ta analiza się na tym zatrzymuje.

## 3. Wspólne osłony: CI i testy [E]

Dotyczy każdego kandydata.

- **Triggery.** `test.yml` uruchamia się na push i na PR do `master` **i `cluster`**, tylko gdy zmienią się `**.go`, `go.*` albo `Makefile` (`.github/workflows/test.yml:3-19`).
- **Lint.** `make check-all` (fmt, vet, golangci-lint v2.15.0 z dodatkowym `errorlint`), potem `git diff --exit-code` (`test.yml:66-68`, `Makefile:20,487,611`, `.golangci.yml:1-4`). `vet` używa tagu `synctest` tylko dla `./lib/...` (`Makefile:482-485`).
- **Testy jednostkowe.** Macierz `test`, `test-386` i `test-pure`, wszystkie z `-tags synctest` (`test.yml:79-82`, `Makefile:491-503`). **Bez race detectora**: `test-race` istnieje (`Makefile:494`), ale CI go nie wywołuje.
- **Apptest.** Uruchamiany na PR (`test.yml:109,129`), binaria `-race`, `GORACE=halt_on_error=1`, skip `^Test(Cluster|Mixed|Legacy).*` (`Makefile:514-515`). `apptest-legacy*` i `apptest-mixed` (`Makefile:517-560`) nie są wywoływane w `.github/`, więc **nie ma CI zgodności wersji**.
- **Wniosek [I].** Nowy `_test.go` w `app/` działa na każdym PR 3 razy (amd64, 386, bez CGO), ale bez race. Nowy apptest działa na PR tylko pod nazwą `TestSingle*`.
- **Harnessy sprawdzone sondą.** Worker wykonalności uruchomił 3 pojedyncze testy przez `go test -overlay` z plikami tylko w scratchpadzie; drzewo robocze pozostało bez zmian. Wyniki [E]:
  - handler vminsert da się wywołać in-process po podmianie eksportowanej zmiennej `vmstorage.VMInsertAPI` (`app/vmstorage/main.go:214`), bez `vmstorage.Init`;
  - handler vmagent da się wywołać przez `remotewrite.Init()` z fake serwerem `httptest`. Ten sam wzorzec ma `app/vmagent/prometheusimport/request_handler_test.go`.

  Ograniczenie [I]: oba harnessy zależą od globalnego stanu procesu, więc potrzebny jest jeden Init na binarium testowe i nie można używać `t.Parallel`.

## 4. Kandydaci: obecny kształt, intencjonalność, wykonalność

### C1. Bliźniacze handlery protokołów vminsert ↔ vmagent (15 par)

**Obecny kształt**

- **[E] Para remote write.**
  - Rozmiary: vminsert 85 linii, vmagent 98 (`app/{vminsert,vmagent}/promremotewrite/request_handler.go`).
  - Identyczny poza parametrem `at` jest `InsertHandler` (`GetExtraLabels`, detekcja zstd, `stream.Parse`): vminsert `:23-32`, vmagent `:26-35`, około 10 linii.
  - Ten sam kształt przy innych wywołaniach ma około 10 linii.
  - Kod specyficzny dla downstreamu: około 30 linii w vminsert (`TryPrepareLabels`, `WriteDataPointExt`, `FlushBufs`, `:38-77`) i około 35 linii w vmagent (kopiowanie do `PushCtx`, `TryPush`, liczniki tenantów, fast path).
- **[E] Wszystkie 15 par mają ten sam szkielet:** extraLabels → `stream.Parse(cb)` → budowa etykiet per wiersz → sink → liczniki.
  - vminsert: 12 handlerów woła `common.GetInsertCtx`; influx, native i vmimport opakowują `InsertCtx` lokalnym `pushCtx`.
  - vmagent: 14 handlerów woła `common.GetPushCtx`; influx osadza `PushCtx`.
  - Logika naprawdę protokołowa, czyli mapowanie wiersza na etykiety, jest zduplikowana w obu bliźniakach. Przykłady: datadogv2 vminsert `:51-64` vs vmagent `:51-76`, influx `:93-101` vs `:95-103`, prometheusimport `:51-55` vs `:57-67`.
- **[E] Precedens docelowego kształtu.** Parsery promremotewrite i opentelemetry już emitują `[]prompb.TimeSeries`; w nich pętla vmagent to czysta kopia (`app/vmagent/opentelemetry/request_handler.go:69-81`).
- **[E] Dryf w obrębie par.**
  - Licznik przed flushem w vminsert i po pushu w vmagent: we wszystkich 5 sprawdzonych parach (promremotewrite `:72/75`, prometheusimport `:67/69`, influx `:151/153`, datadogv2 `:83/85`, vmimport `:77/79`).
  - N1 (zabbix bez limitów) i N2 (influx z ręczną kopią limitów).
  - Różne sygnatury `InsertHandlerForReader` w influx (`app/vmagent/influx/request_handler.go:38` vs `app/vminsert/influx/request_handler.go:37`); vminsert opentelemetry nie ma `InsertHandlerForReader`.
- **[E] Brak wspólnej abstrakcji sinka.** Żaden typ nie jest spełniany jednocześnie przez `InsertCtx` i `PushCtx`/`TryPush`. Najbliższe istniejące kształty:
  - `promscrape.Init(pushData func(*auth.Token, *prompb.WriteRequest))` (`lib/promscrape/scraper.go:68`). Oba binaria już go spełniają: `prompush.Push` (`app/vminsert/main.go:108-110`, `app/vminsert/prompush/push.go:21-53`) i `remotewrite.PushDropSamplesOnFailure` (`app/vmagent/main.go:173`). Typ **nie zwraca błędu**, więc nie przeniesie 503 ani 429.
  - `streamaggr.PushFunc` (`lib/streamaggr/streamaggr.go:512`).
- **[E] Stan pakietowy.**
  - Metryki rejestrowane per pakiet z prefiksem binarium; duplikat nazwy wywołuje panic (`vendor/github.com/VictoriaMetrics/metrics/set.go:588`).
  - Flagi influx i `streamAggr.*` są zdefiniowane w obu binariach (`app/vminsert/influx:22-25`, `app/vmagent/influx:23-26`, `app/vminsert/common/streamaggr.go:23-42`, `app/vmagent/remotewrite/streamaggr.go:18-40`).
  - Żaden pakiet poza `app/vmagent` nie importuje `app/vmagent/*`.
  - [I] Wspólny pakiet nie może więc rejestrować metryk ani flag na poziomie pakietu.
- **[E] Gałąź `cluster` (N7).** vminsert pisze tam przez `netstorage.InsertCtx`, ma własny `AddLabel` z odrzucaniem pustych wartości (`origin/cluster:app/vminsert/netstorage/insert_ctx.go:103,121`) i również liczy wiersze przed flushem (`origin/cluster:app/vminsert/promremotewrite/request_handler.go:78,82`). To trzeci adapter sinka.

**Historia i intencjonalność**

- **[E] Powstanie podziału.** 04762344c (2020-02-23, „app/vmagent: initial implementation for vmagent”, bez treści commita) jednocześnie:
  - tworzy handlery vmagent;
  - przenosi parsery vminsert do `lib/protoparser/*`.

  Wspólny kod został więc wycięty na poziomie parsera, a handlery rozdzielone.
- **[E] Kolejne protokoły dodawano do obu binariów w jednym commicie:** csvimport 1fe66fb3c, native 95688cbfc, opentelemetry 46ecbbea2, newrelic f60c08a7b, datadog fb90a56de.
- **[E]** Nie znaleziono commita, issue ani PR proponującego ujednolicenie handlerów: grep commitów i `gh search` w 8 sformułowaniach dały 0 trafień.
- **[E] Puste etykiety.** Reguła powstała w 2f612e0c6 (2020-07-23) z komentarzem „Skip labels without values, since they have no sense” (issue #600), tylko w `InsertCtx` vminsert. vmagent usuwa puste etykiety tylko wewnątrz relabelingu (`lib/promrelabel/relabel.go:125`).
- **[E] Kolejność licznika.** W 2020 oba handlery liczyły przed zapisem. Kolejność „po pushu” w vmagent nabrała znaczenia dopiero z 090cb2c9d (2023-11-24, #5088, wczesny powrót `TryPush`).
- **Werdykt:**
  - podział na adaptery sinka to **świadome ograniczenie** (decyzja nośna: master single-node / cluster RPC / kolejka vmagent), niezapisana w żadnym znalezionym dokumencie ani commicie; pewność średnia [I];
  - dryf wewnątrz par jest **przypadkowy**, to efekt uboczny niezwiązanych funkcji; pewność wysoka.

**Wykonalność**

- **Abstrakcja.** Strona parsowania już jest wspólna. Sink z błędem zwrotnym byłby **nową** abstrakcją [I]. Najbliższy istniejący kształt (`pushData`) nie przenosi backpressure [E].
- **Blast radius:**
  - 30 pakietów handlerów;
  - trasy `app/vminsert/main.go:176`, `app/vmagent/main.go:328,644`;
  - `app/vmalert-tool/unittest/unittest.go:91`, który woła handler vminsert in-process, więc zmiana sygnatury go psuje;
  - nazwy metryk w `dashboards/victoriametrics.json` (3 trafienia), `victoriametrics-cluster.json` (4), `vmagent.json` (4) i `deployment/docker/rules/alerts-single-node.yml` (2);
  - gałąź `cluster` z trzecim adapterem: 31 różniących się plików w `app/vminsert` [E].
- **Osłony.**
  - 1 z 30 pakietów ma test: `app/vmagent/prometheusimport/request_handler_test.go`, jeden test logowania błędu [E].
  - apptest ma helpery 10 protokołów dla vmsingle, ale dla vmagent tylko 2 (`apptest/vmagent.go:85,207`) [E].
  - Harnessy parytetu są sprawdzone (sekcja 3).
- **Ryzyko wydajności [U].** vminsert dziś pisze wiersz po wierszu do `InsertCtx`, bez pośredniego `[]prompb.TimeSeries`. Koszt wprowadzenia warstwy pośredniej jest niezmierzony.
- **Koszt:** testy niskie; ujednolicenie wysokie.

### C2. Polityka `streamAggr.keepInput` / `dropInput` zaimplementowana trzykrotnie i rozbieżnie

**Obecny kształt [E]**

- **Flagi** są zdefiniowane osobno:
  - vminsert: `app/vminsert/common/streamaggr.go:26-31`;
  - vmagent globalnie: `app/vmagent/remotewrite/streamaggr.go:21-26`;
  - vmagent per URL: `:46-51`, kopiowane do `rwctx` w `:157-158`.

  `lib/streamaggr` nie definiuje żadnej z nich.
- **Wspólny kontrakt** to `Aggregators.Push(tss, matchIdxs) []uint32`, który wpisuje 1 lub 0 per seria (`lib/streamaggr/streamaggr.go:403-425`). Filtr na podstawie `matchIdxs` istnieje w kodzie `app/` (grep `dropAggregated*` w `lib/`: 0), w 3 implementacjach:
  - vminsert `dropAggregatedRows` (`app/vminsert/common/insert_ctx.go:303-319`, wołane z `:280-283`);
  - vmagent globalny (`app/vmagent/remotewrite/remotewrite.go:529-534`);
  - vmagent per URL (`:1144-1166`), z helperami `dropAggregatedSeries` `:1191-1204` i `dropUnaggregatedSeries` `:1207-1218`.
- **Zachowanie dla 4 kombinacji flag:**

  | keepInput | dropInput | vminsert zachowuje | vmagent zachowuje |
  |---|---|---|---|
  | false | false | niedopasowane | niedopasowane |
  | false | true | nic | nic |
  | true | false | wszystko | wszystko |
  | true | true | **wszystko** (`dropInput` ignorowany, bo drop jest pod `!keepInput`, `insert_ctx.go:280`) | **tylko dopasowane** (`remotewrite.go:531-533`, `:1156-1163`) |

- **Dodatkowe rozbieżności** to N3 (`Options.KeepInput` nieprzekazywane w vminsert) i N4 (sam dedup).
- **Gałąź `cluster`.** vminsert nie ma tam stream aggregation, więc rozbieżność dotyczy tylko single-node na master (N7).

**Historia i intencjonalność [E]**

| Data | Commit / PR | Co się stało |
|---|---|---|
| 2023-01-03 | fa13bbc48 | stream aggregation i `keepInput` w obu binariach |
| 2023-07-24 | 52c13e951 | „Backport the new stream aggregation behaviour from vmagent to single-node” |
| 2023-08-10 | a4a188423 (#4809) | „Sync behavior for dropInput and keepInput flags between single-node and vmagent”; **pierwszy re-sync** |
| 2025-09 | #9724 | Haleygo: „this combination is conflicted and confusing, so we dicided to change the behavior to disallowing setting both to true”. Zaimplementowano jednak inne zachowanie, „keep only matched” |
| 2025-10-28 | 0a194d067 (#9877) | zmienia logikę tylko w vmagent (`remotewrite.go`, `streamaggr.go`, test). W vminsert dotyka **wyłącznie tekstu pomocy flagi** w `app/vminsert/common/streamaggr.go`; `insert_ctx.go` bez zmian (`git show --stat 0a194d067`) |

- Wpis w CHANGELOG (`docs/victoriametrics/changelog/CHANGELOG_2025.md:129`) i docs (`docs/victoriametrics/stream-aggregation/configuration.md:32-39`) opisują zachowanie dla single-node i vmagent razem. Single-node przeczy więc własnej pomocy flagi, docs i CHANGELOG.
- Od #9877 logiki w vminsert nie zmienił żaden z 8 sprawdzonych późniejszych commitów. Żadne issue nie śledzi tej luki.
- **Werdykt:** **przypadkowa złożoność** (niedokończona poprawka, czyli utajony bug); pewność wysoka. Wzorzec „vmagent najpierw, ręczny backport” wymagał już jednego re-synca (a4a188423).
- **Granica pojęć biznesowych.** Znaczenie kombinacji redefiniowano 3 razy („keep wygrywa” → „zakazać” → „keep only matched”), a #4383 (otwarte) prosi o `keepInput` per reguła. **Ustalenie, co te flagi mają znaczyć, to redesign pojęć i temat osobnej analizy.** Kandydat strukturalny obejmuje tylko jedną implementację semantyki **już opublikowanej**.

**Wykonalność**

- **Abstrakcja.** Wystarcza istniejąca: kontrakt `matchIdxs` i `Options.KeepInput`, który już dociera do `lib/streamaggr`. Filtry różnią się tylko typem elementu (`storage.MetricRow` vs `prompb.TimeSeries`) [I].
- **Blast radius:**
  - kod: `app/vminsert/common/insert_ctx.go`, 2 miejsca w `app/vmagent/remotewrite/remotewrite.go`, ewentualnie `lib/streamaggr`;
  - użytkownicy single-node z oboma flagami ustawionymi na `true`: po zmianie przestaną zapisywać niedopasowane serie, więc zmiana danych jest widoczna i wymaga wpisu w CHANGELOG;
  - żaden apptest nie używa `-streamAggr` (grep: 0), a vmalert-tool nie ustawia streamaggr [E].
- **Osłony.**
  - vmagent per URL: 4 kombinacje przypięte w `app/vmagent/remotewrite/remotewrite_test.go:65-209`, przypadek keep+drop daje 3→1 (`:186-195`) [E].
  - vmagent globalnie (`TryPush`) i vminsert: 0% pokrycia (RWF:F6); `app/vminsert/common` nie ma plików testowych [E].
  - Testy pinujące nie wymagają nowych szwów: fake `VMInsertAPI` + `sasGlobal.Store(...)` w vminsert; `rwctxsGlobal` + `TryPush` w vmagent [E/I].
- **Koszt:** niski. Ryzykiem jest decyzja produktowa, nie inżynieria.

### C3. Zduplikowany klient remote write (vmagent ↔ vmalert ↔ DebugClient)

**Obecny kształt [E]**

| Odpowiedzialność | vmagent `client.go` | vmalert `client.go` | `debug_client.go` |
|---|---|---|---|
| kolejka | persistent queue / fastqueue `:320-364` | kanał w pamięci `:57,146-167` | brak |
| marshal + kompresja | poza klientem: `pendingseries.go:315-322` | w `flush` `:295-304` | zawsze zstd `:73` |
| nagłówki protokołu | `:403-411` | `:380-389` | `:80-83` |
| retry | nieograniczony backoff `:428-447,543-562` | ograniczony `retryMaxTime` `:306-361` | brak |
| Retry-After | `:552-556,589-604` | brak | brak |
| 400/415 | repack + trwały downgrade lub drop `:465-500` | repack + bezwarunkowy downgrade `:422-433` (N5) | zwraca błąd |
| rate limit, AWS sigv4, proxy | są | brak | brak |

- **Zduplikowane fragmenty (4):**
  - blok nagłówków, w 3 kopiach;
  - `repackBlockFromZstdToSnappy`: identyczne ciało w vmagent `:563-571` i vmalert `:468-476`;
  - gałąź 400/415, z identycznymi komunikatami logów: vmagent `:467-468,478-479`, vmalert `:424-425,429-430`;
  - marshal + kompresja.
- **Wspólne już dziś:** `promauth.Config.SetHeaders`, `httputil.NewTransport` / `NewLoadBalancerTransport`, `encoding.IsZstd` (`lib/encoding/util.go:10`), `zstd.CompressLevel`, `prompb.MarshalProtobuf`, `timeutil.NewBackoffTimer`. Nie ma pakietu „rw client” w `lib/`.
- `DebugClient` ma jednego użytkownika: `app/vmalert-tool/unittest/unittest.go:354`.

**Historia i intencjonalność [E]**

- Klient vmagent: 04762344c (2020-02-23, valyala).
- Klient vmalert: 3bfa41a95 (2020-04-27, #442, inny autor), napisany niezależnie, **nie skopiowany**. W review nikt nie wspomina o współdzieleniu kodu.
- Protokół VM (zstd):

  | Krok | Commit / PR |
  |---|---|
  | vmagent | 76f2c70be (2023-02) |
  | domyślny + downgrade | 2ab53acce (#8462, 2025-04) |
  | vmalert | 2d3349300 (#10929, 2026-05), **3 lata później**, bez dyskusji o współdzieleniu |

- **Werdykt:** **przypadkowa złożoność** (dwa niezależne projekty; w historii brak próby ich połączenia); pewność średnio-wysoka.
- **Granica.** Pełne scalenie klientów wymaga decyzji produktowej, czy vmalert ma mieć gwarancje dostarczenia jak vmagent (persistent queue). Tu się zatrzymuję. Kandydat dotyczy tylko helperów protokołu.

**Wykonalność**

- **Kierunek zależności [E].** `go list ./lib/...` pokazuje 0 importów `app/`, a `app/vmalert/remotewrite` nie zależy od vmagent. [I] Helper w `lib/` nie może utworzyć cyklu.
- **Blast radius:**
  - 3 miejsca wywołań;
  - vmalert-tool, który przez `DebugClient` i handler vminsert in-process jest niejawną osłoną ścieżki zstd [I];
  - nazwy metryk (`vmagent_remotewrite_*`, `vmalert_remotewrite_*`) nie są dotknięte, jeśli przenoszone są tylko helpery.
- **Osłony.**
  - vmalert: `app/vmalert/remotewrite/client_test.go:160-172` sprawdza `Content-Encoding: zstd` i nagłówek wersji.
  - vmagent: `TestRepackBlockFromZstdToSnappy(+InvalidBlock)` (`app/vmagent/remotewrite/client_test.go:74,93`). `sendBlockHTTP` ma 0% pokrycia jednostkowego. Apptesty nie sprawdzają nagłówka wersji (N8).
- **Koszt:** helpery niskie; pełne scalenie klientów wysokie, bo modele kolejki i flusha się różnią.

### C4. Blok persistent queue bez wersji formatu (+ fallbacki zstd↔snappy)

**Obecny kształt [E]**

- **Układ na dysku:**
  - `metainfo.json` = `{Name, ReaderOffset, WriterOffset}` (`lib/persistentqueue/persistentqueue.go:635-639`);
  - `flock.lock`;
  - chunki nazwane offsetem.
- **Blok:** 8-bajtowa długość plus nieprzezroczysty payload (`:404-414`). Odczyt sprawdza tylko długość (`:467-512`).
- **Brak pola wersji.** `metainfo.Name` jest zapisywane, ale grep znajduje tylko zapisy, bez walidacji przy odczycie. **Nieczytelny metainfo czyści katalog** (`:188-204`).
- **Typ bloku** jest rozpoznawany po magic bytes zstd (`app/vmagent/remotewrite/client.go:406-411`, `lib/encoding/util.go:10-11`); snappy to przypadek „else”.
- **Mieszane bloki.** `isVMRemoteWrite` może się przełączyć w trakcie działania (`client.go:481`), więc jedna kolejka może zawierać bloki zstd i snappy [I].
- **Jedyni użytkownicy** `lib/persistentqueue`: `app/vmagent/remotewrite/{client,pendingseries,remotewrite}.go`.

**Historia i intencjonalność [E]**

| Data | Commit / PR | Co się stało |
|---|---|---|
| 2023-11 | 0feaeca3c (#5301) | „The solution is to just fall back to Snappy decompression if zstd decompression fails” |
| 2023-11 | ae3107153 (#5344) | fallback odwrotny, snappy → zstd |
| 2025-04-08 | 3f5bf4bd0 (#8650) | „Content-Encoding header based on the actual request body… Detects Zstd compression via the Zstd magic number… **Persistent queue may now contain mixed-encoding content**” |

- Komentarz w kodzie: „The logic is preserved for backwards compatibility” (`lib/protoparser/promremotewrite/stream/streamparser.go:47-52`).
- Nie znaleziono propozycji wersjonowania kolejki (4 wyszukiwania w `gh`, grep commitów).
- **Werdykt:** **świadome, ale reaktywne**. Wykrywanie po treści wybrano i udokumentowano po dwóch incydentach; w przeszukanym zapisie wersji nie rozważano. Pewność średnio-wysoka.

**Wykonalność**

- **Nośnik markera.** `metainfo.json` to JSON, a `encoding/json` ignoruje nieznane pola, więc opcjonalne pole nie wyczyściłoby kolejki w starej wersji [I].
- **Rollback.** Stary vmagent traktuje każdy blok bez magic zstd jako snappy i porzuca bloki snappy na 400/415 (`client.go:409-412,493-499`) [E]. Nowe kodowanie bloku **nie jest więc bezpieczne przy rollbacku**. Jedyny odwracalny wzorzec to readers-first przez N wydań, z writerem za flagą domyślnie wyłączoną [I].
- **Osłony.**
  - `lib/persistentqueue` ma 19 testów [E].
  - Brak fixture'ów starych formatów (`testdata/`) [E].
  - Framework legacy apptest istnieje, ale nie obejmuje vmagent i nie działa w CI [E].
  - Fallbacki dekodera nie mają pokrycia (RWF:F6).
- **Koszt:** wysoki.

### C5. Fast path `insertRowsFast` w vmagent

**Obecny kształt [E]**

- **Warunek wejścia:** `len(extraLabels)==0 && !prommetadata.IsEnabled() && at==nil` (`app/vmagent/promremotewrite/request_handler.go:38-40`).
- **Domyślna konfiguracja.** `-enableMetadata` jest domyślnie włączone (`lib/prommetadata/metadata.go:5`), więc w niej fast path nie działa. Na trasie multitenant nie działa nigdy, bo `at != nil` (`app/vmagent/main.go:644`).
- **Co pomija:** tylko kopię do `PushCtx`. Przekazuje bufory parsera wprost do `TryPush`, a `TryPush` może je modyfikować w miejscu (`app/vmagent/remotewrite/relabel.go:237`, `remotewrite.go:808`, `:1191-1218`). [I] Wygląda to na bezpieczne, bo push jest synchroniczny.
- **Brak innych kopii:** nie ma innych ścieżek `*Fast` ani bramek `IsEnabled()` w handlerach vmagent.
- **Usunięcie** to 2 miejsca w 1 pliku, około 16 linii.

**Historia i intencjonalność [E]**

- 94622fef2 (2026-02-19, #10489) włączył metadane domyślnie.
- c82127b6d (2026-06-30, #11113, kontrybutor zewnętrzny) dodał fast path z bramką od pierwszego commita.
- Bramka chroni poprawność: `insertRowsFast` buduje `WriteRequest` bez `Metadata`.
- CHANGELOG przypisuje „10%” CPU całemu PR. Pozostałe 3 optymalizacje z tego PR nie są bramkowane.
- **Werdykt:** **świadomy zakres** (metadane wyłączone), nieaktywny domyślnie od dnia wejścia, czego nikt nie udokumentował. Pewność wysoka co do kolejności zdarzeń, niska co do intencji.

**Wykonalność**

- **Szew testowy istnieje:** `prommetadata.SetEnabled` (`lib/prommetadata/metadata.go:13-17`, używany w `app/vmagent/remotewrite/remotewrite_test.go:382`).
- **Wynik sondy [E]:**
  - `enableMetadata=true`: `insertRowsFast` 0%;
  - `enableMetadata=false`: `insertRowsFast` 88.9%.
- **Benchmarku ścieżki brak** [E]; wartość wydajnościowa to [U].
- **Koszt:** niski.

## 5. Refactor opportunities (ranking — propozycja dla planowania)

Kryterium: koszt długu, mierzony dowodem szkody lub dryfu, wobec kosztu i ryzyka zmiany, czyli blast radius, odwracalności i istniejących osłon. Kandydaci, których istniejący kształt jest decyzją nośną, spadają w rankingu.

### #1 — C2: jedna polityka filtrowania wejścia stream aggregation

- **Kształt obecny → docelowy:**
  - Dziś: 3 implementacje filtra wejścia w `app/` (`insert_ctx.go:280-283,303-319`; `remotewrite.go:529-534`; `:1144-1166`), 3 zestawy flag i rozbieżny wynik dla keep+drop.
  - Cel: jedna funkcja polityki „co zostaje z wejścia po `Aggregators.Push`” obok kontraktu `matchIdxs` w `lib/streamaggr`, wołana przez oba binaria, z semantyką już opublikowaną w docs i CHANGELOG (#9877).
- **Dlaczego #1:**
  - **Koszt długu udowodniony:**
    - single-node przeczy własnej pomocy flagi, docs i CHANGELOG [E];
    - to drugi re-sync tej samej logiki (a4a188423, potem niedokończony 0a194d067) [E];
    - dwie dodatkowe rozbieżności tej samej polityki (N3, N4).
  - **Koszt zmiany najniższy:**
    - istniejący kontrakt, bez nowej abstrakcji;
    - szwy testowe gotowe;
    - wzorzec testu do skopiowania (`app/vmagent/remotewrite/remotewrite_test.go:65-209`);
    - gałąź `cluster` nie ma stream aggregation w vminsert (N7).
- **Blast radius:**
  - `app/vminsert/common/insert_ctx.go`, `app/vmagent/remotewrite/remotewrite.go` (2 miejsca), `lib/streamaggr`;
  - CHANGELOG;
  - użytkownicy single-node z keep+drop: widoczna zmiana zapisywanych danych.
- **Szkic inkrementalnej ścieżki:**
  1. Test vminsert pinujący **dzisiejsze** zachowanie dla 4 kombinacji (`FlushBufs`, fake `VMInsertAPI`).
  2. Test globalnej ścieżki `TryPush` w vmagent dla 4 kombinacji.
  3. Wyodrębnienie funkcji polityki w `lib/streamaggr` i przepięcie na nią vmagent. Zachowanie się nie zmienia: przypięte testy per URL i globalne zostają zielone. Rewert to 1 commit.
  4. Przepięcie vminsert. To jedyny krok zmieniający zachowanie: osobny commit z aktualizacją testu z kroku 1 i CHANGELOG. Rewert to 1 commit.
  5. Osobno do decyzji w planie: N3 (`Options.KeepInput` w vminsert) i N4 (sam dedup).
- **Krok-prerekwizyt:** test w `app/vminsert/common` pinujący 4 kombinacje flag. Dziś ten pakiet nie ma żadnego pliku testowego.
- **Zastrzeżenie:** krok 4 wymaga decyzji produktowej, którą podejmuje planowanie, nie ta analiza. Dowody przemawiają za semantyką z docs i CHANGELOG. Dalsza redefinicja flag (#4383, „zakazać kombinacji”) jest poza zakresem.

### #2 — C1 (pilot): wspólna warstwa protokołu i cienkie adaptery sinka

- **Kształt obecny → docelowy:**
  - Dziś: 15 par handlerów z duplikatem mapowania wiersz → etykiety i systematycznym dryfem (licznik, puste etykiety, N1, N2). Sink jest wpleciony w handler.
  - Cel: mapowanie protokołu na `[]prompb.TimeSeries` współdzielone w `lib/protoparser/<proto>`, tak jak już robią promremotewrite i opentelemetry. Handlery stają się adapterami sinka per binarium, z błędem zwrotnym: kolejka vmagent, storage single-node, netstorage na gałęzi `cluster`. **Świadomy podział na sinki zostaje.**
- **Dlaczego #2, a nie #1:**
  - **Koszt długu największy w zbiorze:**
    - dryf licznika we wszystkich 5 sprawdzonych parach;
    - pominięcie limitów w zabbix (N1, intencja [U]);
    - 29 z 30 pakietów bez testów;
    - poprawka w jednym binarium nie dociera do drugiego (RWF:TD1).
  - **Koszt zmiany też największy:**
    - 30 pakietów;
    - nowa abstrakcja sinka;
    - trzeci adapter na gałęzi `cluster` (31 różnych plików);
    - nazwy metryk powiązane z dashboardami;
    - [U] koszt wydajności warstwy pośredniej w vminsert.
  - Częstotliwość zmian bliźniaków spada (commity `app/{vmagent,vminsert}`: 2 w 2025, 2 w 2026), co obniża bieżący koszt długu [E/I].
  - Uzasadniony jest więc pilot jednego protokołu, nie migracja 15 par.
- **Blast radius:**
  - handlery pilota w obu binariach;
  - nowy kod w `lib/protoparser/<proto>`;
  - `app/vmalert-tool/unittest/unittest.go:91`, jeśli pilotem będzie promremotewrite (zalecane jest zachowanie sygnatur);
  - port na gałąź `cluster` [E: CI uruchamia się też na PR do `cluster`].
- **Szkic inkrementalnej ścieżki:**
  1. Testy charakteryzujące parytet dla promremotewrite w obu binariach, z przypiętymi dzisiejszymi rozbieżnościami. Harness jest sprawdzony sondą.
  2. Te same testy dla jednego protokołu z realnym mapowaniem (np. datadogv2 albo prometheusimport). promremotewrite ma trywialne mapowanie, więc słabo pokazuje zysk [I].
  3. Pomiar wydajności ścieżki vminsert przed zmianą i po niej.
  4. Wyodrębnienie mapowania pilota do `lib/` za **niezmienionymi** sygnaturami handlerów. Rewert to 1 commit.
  5. Jawne decyzje o każdej rozbieżności (puste etykiety, kolejność licznika) przed objęciem kolejnych par.
- **Krok-prerekwizyt:** testy charakteryzujące oba handlery promremotewrite (fake `VMInsertAPI`; `remotewrite.Init` z fake serwerem). Pinują dzisiejsze zachowanie niezależnie od decyzji o refaktorze.

### #3 — C3 (zakres: helpery): wspólne helpery protokołu remote write v1

- **Kształt obecny → docelowy:**
  - Dziś: nagłówki ×3, repack ×2, gałąź 400/415 ×2, już z rozbieżną polityką downgrade (N5).
  - Cel: mały helper w `lib/`, który z kodowania wyznacza nagłówki i robi repack zstd→snappy. Kolejka, retry i polityka downgrade zostają per binarium.
- **Dlaczego #3:**
  - **Koszt zmiany najniższy po C2:**
    - 3 miejsca wywołań;
    - 0 ryzyka cyklu, bo `lib/` nie importuje `app/`;
    - istniejące osłony: vmalert `client_test.go:160-172`, vmagent `TestRepackBlockFromZstdToSnappy`.
  - **Koszt długu umiarkowany:**
    - protokół zmienia się rzadko (2023, 2025, 2026);
    - każda zmiana wymaga jednak N edycji;
    - vmalert dostał zstd 3 lata po vmagent i z inną polityką downgrade [E].
  - Niżej niż C1, bo szkoda jest mniejsza: dryf dotyczy wysyłki, nie zapisanych danych.
- **Blast radius:**
  - `app/vmagent/remotewrite/client.go`, `app/vmalert/remotewrite/{client,debug_client}.go`, nowy helper w `lib/`;
  - vmalert-tool jako niejawny test e2e zstd.
- **Szkic inkrementalnej ścieżki:**
  1. Test nagłówków `newRequest` w vmagent dla body zstd i snappy, lustro vmalert `:160-172`.
  2. Przeniesienie `repackBlockFromZstdToSnappy` do `lib/` razem z testem.
  3. Przeniesienie wyboru nagłówków do `lib/` i użycie w 3 miejscach.
  4. Stop. Polityka downgrade (N5) zostaje osobną decyzją.

  Każdy krok to osobny, odwracalny commit.
- **Krok-prerekwizyt:** test nagłówków w vmagent, który przypina wszystkie 3 kopie przed deduplikacją.

### Rozważone i odrzucone

| Kandydat | Dlaczego odrzucony |
|---|---|
| **C4**: wersja formatu persistent queue | Kształt jest **świadomą, udokumentowaną decyzją** (#8650, komentarz w `streamparser.go:47-52`). Bieżący koszt długu jest niski: fallbacki działają i są opisane. Zmiana formatu na dysku nie jest bezpieczna przy rollbacku, wymaga readers-first przez kilka wydań i nie ma CI zgodności wersji (`apptest-legacy*` poza CI). Dowody wspierają tylko działanie nierefaktoryzacyjne: test z golden fixture kolejki (zstd i snappy) oraz testy fallbacków dekodera. |
| **C5**: fast path `insertRowsFast` | Zbyt mały na osobną zmianę strukturalną: 1 plik, około 16 linii. Wybór między zostawieniem z dokumentacją, rozszerzeniem a usunięciem to **decyzja wydajnościowa**, a jej podstawa (10% CPU) jest niezmierzona [U]. Test obu ścieżek warto dołączyć do kroku 1 C1 (ten sam harness, `prommetadata.SetEnabled`). |
| C1 jako pełna migracja 15 par | Koszt i ryzyko nieproporcjonalne do dowodów: podział jest świadomy, trzeci adapter jest na gałęzi `cluster`, a wydajność jest [U]. Zostaje tylko pilot (#2). |
| C3 jako scalenie całych klientów | Wymaga decyzji produktowej o gwarancjach dostarczenia vmalert. To redesign pojęć, poza zakresem. |

## Code References

- `app/vminsert/common/insert_ctx.go:115-128,254-267,275-319`: etykiety, `FlushBufs`, `dropAggregatedRows`.
- `app/vminsert/common/streamaggr.go:23-91,183-254`: flagi streamaggr vminsert, opcje, dedup.
- `app/vmagent/remotewrite/remotewrite.go:126-159,418-552,1144-1218`: globalne `TryPush`, keep/drop global i per URL.
- `app/vmagent/remotewrite/streamaggr.go:18-51,140-158,213,247`: flagi i opcje streamaggr vmagent.
- `lib/streamaggr/streamaggr.go:155-158,403-425,512,609-612`: `Options.KeepInput`, `Push`/`matchIdxs`, `PushFunc`.
- `app/{vminsert,vmagent}/promremotewrite/request_handler.go`: para pilota C1.
- `app/vminsert/zabbixconnector/request_handler.go:50-58`, `app/vminsert/influx/request_handler.go:120-148`: N1, N2.
- `app/vminsert/prompush/push.go:21-53`, `lib/promscrape/scraper.go:68`: istniejący funkcyjny sink.
- `app/vmstorage/main.go:214`: `VMInsertAPI`, szew testowy.
- `app/vmagent/remotewrite/client.go:181-191,403-412,465-500,563-571`, `app/vmalert/remotewrite/client.go:295-304,380-389,419-440,468-476`, `app/vmalert/remotewrite/debug_client.go:73-83`: C3.
- `lib/persistentqueue/persistentqueue.go:188-204,404-414,467-512,635-670`, `lib/protoparser/promremotewrite/stream/streamparser.go:42-76`: C4.
- `app/vmagent/promremotewrite/request_handler.go:38-40,86-98`, `lib/prommetadata/metadata.go:5,13-17`: C5.
- `.github/workflows/test.yml:3-19,66-82,109,129`, `Makefile:482-515,517-560`: osłony CI.
- `docs/victoriametrics/stream-aggregation/configuration.md:32-39`, `docs/victoriametrics/changelog/CHANGELOG_2025.md:129`: opublikowana semantyka keep/drop.

## Architecture Insights

- **[E/I] Linia podziału kodu współdzielonego.** Kod współdzielony kończy się na parserze (`lib/protoparser/*`). Wszystko od mapowania wiersza w dół jest kopiowane per binarium. Precedensy przesunięcia tej linii w dół już istnieją: parsery promremotewrite i opentelemetry emitują `prompb.TimeSeries`.
- **[E] Wzorzec „vmagent najpierw, ręczny backport do single-node”** (52c13e951, a4a188423, 0a194d067) jest źródłem dryfu w stream aggregation, nie tylko w handlerach.
- **[E] Brak abstrakcji sinka z błędem zwrotnym.** Istniejące funkcyjne sinki (`pushData`, `PushFunc`) są „fire-and-forget”, więc backpressure (503, 429) przechodzi przez wartości zwrotne wołane w handlerach (`FlushBufs` → błąd, `TryPush` → `false`).
- **[E] Stan pakietowy blokuje proste współdzielenie.** Metryki i flagi rejestrowane na poziomie pakietu, z panic przy duplikacie, sprawiają, że wspólny kod musi dostawać metryki i flagi z zewnątrz.

## Historical Context (from prior changes)

Weryfikacja twierdzeń RWF, każde oceniane osobno:

| Twierdzenie RWF | Ocena |
|---|---|
| TD2: vminsert przy keep+drop zachowuje wszystko, vmagent tylko zagregowane | **potwierdzone**; rozszerzone o przyczynę (niedokończony #9877) i N3, N4 |
| Open Q1: czy rozbieżność keep/drop jest zamierzona | **rozstrzygnięte**: nie; docs, CHANGELOG i pomoc flagi opisują wariant vmagent |
| Open Q3 / TD8: pozostałości 9479007c1 | **częściowo rozstrzygnięte**: race zaakceptowany przez maintainerów (#11507); zmiany `Body.Close()` zgodne z kontraktem RoundTripper [I]; utrata strażnika `sendFailed` [U] (N6) |
| Open Q2 / TD5: trwały downgrade po 400 | **częściowo**: wybór 400 uzasadniony specyfikacją v1 (#8462); akceptacja trwałości [U] |
| TD9: martwy fast path | **potwierdzone**; doprecyzowane: martwy od dnia wejścia (94622fef2 przed c82127b6d) |
| TD10: duplikacja klientów | **potwierdzone i rozszerzone**: 4 zduplikowane fragmenty, rozbieżna polityka downgrade (N5) |
| F3 #4, #5: dryf etykiet i licznika | **potwierdzone**; przypadkowe (2f612e0c6, 090cb2c9d); licznik rozjechany w 5 sprawdzonych parach |
| Open Q6 / F7: gałąź `cluster` [U] | **obalone jako niewiadoma**: `origin/cluster` jest dostępna lokalnie (N7) |
| Mapa: „16 handler packages duplicated” | bez zmian względem RWF:V20 (15 par + `common`) |

`context/foundation/lessons.md` nie istnieje. `context/archive/` nie zawiera wcześniejszych analiz.

## Related Research

- `context/changes/remote-write-flow/research.md`: źródło problemów (TD1–TD11, F1–F7, V1–V27).
- `context/map/repo-map.md` i `context/map/evidence/{1-history,2-discussion,3-structure,4-people}.md`: priory (strefa ryzyka 3 ingestion; watch: relabel-aggr i agent).

## Open Questions

1. **[U]** Czy pominięcie `timeserieslimits` w vminsert `zabbixconnector` (N1) jest zamierzone? To kandydat na osobny bug, nie na refaktor.
2. **[U]** Koszt wydajności warstwy pośredniej `[]prompb.TimeSeries` w handlerach vminsert (C1, #2). Benchmarku brak.
3. **[U]** Czy utrata strażnika `sendFailed` w kliencie vmalert (N6) jest zamierzona?
4. **[U]** Wartość wydajnościowa fast path (C5). „10%” dotyczy całego PR #11113.
5. **[U]** Efekt sam-dedup + `keepInput=true` w vminsert (N4) nie był uruchomiony.
6. **[U]** System operacyjny self-hosted runnerów CI.
7. Zakres metody:
   - Worker „obecny kształt” w pełni scharakteryzował 6 z 15 par; 2 częściowo; 7 tylko liczeniem grepem.
   - Sondy wykonalności to 3 pojedyncze testy przez `-overlay` ze scratchpadu, nie przebiegi suite'ów; drzewo robocze bez zmian (`git status`).
   - Prywatne dyskusje maintainerów (rewert #11507 „after additional investigation”) są niedostępne.
