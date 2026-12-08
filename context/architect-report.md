# Raport architektoniczny: moduł 4 (10xArchitect)

2026-12-07. Źródła to wyłącznie artefakty L2–L5. Skróty: **[L2]** `context/map/repo-map.md`, **[L3]** `context/changes/remote-write-flow/research.md`, **[L4]** `context/changes/refactor-opportunities/plan.md`, **[L5-1/2/3/G]** `context/domain/01…`, `02…`, `03…`, `glossary.md`.

## 1. Opisane projekty

Wszystkie artefakty powstały na **jednym** repozytorium: **VictoriaMetrics**, lokalnym forku upstreamu `VictoriaMetrics/VictoriaMetrics`.

- **Stack:** monorepo w Go (`app/` to binarki, `lib/` to biblioteki, zależności są vendorowane, go1.27.4) oraz vmui w React/TypeScript [L2].
- **Skala:** w całej historii 13 231 commitów. W oknie 12 miesięcy policzono 1 462 commity od 119 autorów-ludzi. Mapa wyróżnia 13 capabilities, a repo buduje 8 binarek VM [L2; L5-3 §7.1]. Liczby linii kodu (LOC) nie podaje żaden artefakt (**BRAK artefaktu**).

| Artefakt | Repo @ commit |
|---|---|
| L2 mapa | VictoriaMetrics, master @ `3018bde59` |
| L3 research | VictoriaMetrics @ `e1c2848e7` (= `3018bde59` + commit z dokumentacją) |
| L4 plan | VictoriaMetrics: wynika ze ścieżek i z odwołania do L3 (TD2, V24). Commita w nagłówku brak (**BRAK w artefakcie**) |
| L5 destylacja + glosariusz / niezmiennik / ACL | VictoriaMetrics @ `5aa7c41a9` / `f92dc7dea` / `43c036de0` |

## 2. Mapa projektu (L2)

1. **Strefy ryzyka:** **storage** (17,9% zmian kodu, 23 z 67 bugów otwarte, jedna osoba ma 52% commitów), **query** (163 issues, 29 otwartych bugów, 2 reverty), **ingestion** (19,8% fix share, 16 pakietów handlerów w dwóch kopiach: vmagent i vminsert), **auth-proxy** (obejście autoryzacji JWT #11500). Watch: stream aggregation (najwyższy fix share, 23,5%) i zrewertowana poprawka race w remote write vmagenta (#11507).
2. **Lokalne centra:** `lib/prompb` (54 importerów, 7 capabilities, 110 pakietów tranzytywnie), `lib/promauth` (7 z 8 binarek), `lib/httpserver/httpserver.go` (wspólny hub runtime), `netstorage.go` (najsilniejszy kontrakt query → storage).
3. **Entry pointy:** `app/victoria-metrics/main.go` (cienkie okablowanie single-node), `app/vmselect/main.go` (29 tras), `app/vminsert/main.go` (trasy protokołów), `app/vmagent/remotewrite/remotewrite.go` (fan-out).
4. **Unknowns:** drift gałęzi `cluster` (klient RPC poza repo), 48% commitów bez PR, czy race #11507 naprawiono do końca, ręcznie utrzymywane pary (vmui ↔ API, dashboardy ↔ metryki, handlery vmagent ↔ vminsert), zewnętrzni konsumenci API.

## 3. Analiza ficzera (L3)

**Przepływ:** Prometheus remote write (`POST /api/v1/write` i 3 aliasy) w vminsert (single-node) oraz jego bliźniak w vmagent. **Dlaczego:** to wprost strefa ryzyka #3 z mapy (ingestion: wspólne parsery, zduplikowane handlery, `lib/prompb`). Ścieżka przechodzi też przez obie strefy watch: agent i relabel-aggr.

**Feature overview.** Wejściem jest protobuf skompresowany snappy albo zstd: czyta go `ReadUncompressedData` (token limitera współbieżności, limit 32 MiB), a dekoduje `lib/prompb`. W vminsert stan zmienia `InsertCtx` (relabeling, limity, stream aggregation i dedup w `FlushBufs`), a potem `lib/storage` (`add()`: TSID z cache lub IndexDB, zapis do rawRows). W vmagent dane trafiają do `pendingSeries` każdego URL-a i do persistent queue, gdzie liczą się jako przyjęte. Klient dostaje **204** przy sukcesie, **400** przy każdym błędzie odczytu, dekompresji lub protobuf, **503** przy timeoucie limitera albo storage w trybie read-only i **429** z vmagenta przy pełnej kolejce; wiersze odrzucone w storage (NaN, zły timestamp, kardynalność) znikają po cichu mimo 204.

**Technical debt (top 3):**
1. **Rozbieżna polityka `streamAggr.keepInput && dropInput` (TD2).** Ta sama konfiguracja daje różne dane: vminsert zapisuje całe wejście, a vmagent tylko serie dopasowane. **Potwierdzone ast-grepem (V24):** `dropUnaggregatedSeries` występuje tylko w vmagent (`remotewrite.go:533`, `:1163`), a vminsert ma jedno wywołanie `dropAggregatedRows` (`insert_ctx.go:282`) o pokryciu 0%. Ten punkt stał się tematem L4.
2. **Bliźniacze handlery dryfują, a testy tego nie wyłapią (TD1/TD3/TD4).** Zmieniały się razem w 7 commitach, osobno w 20; w 12 miesięcy vmagent 4 razy, vminsert ani razu; 5 z 13 różnic to dryf. ast-grep: 15 par pakietów bez wzajemnych importów (V20), 6 pakietów ścieżki bez żadnego `_test.go` (V26). `TryPush` ma 0% pokrycia, a jedyne testy statusu ≠ 204 i jedyny POST do vmagenta `make apptest` pomija.
3. **Blast radius wspólnych szwów.** ast-grep skorygował szacunki. Limiter współbieżności obsługuje **15** parserów, nie 8 (V3). `lib/prompb` ma 55 importerów nietestowych (V14; mapa podaje 54, różnica wynika z metody liczenia).

## 4. Plan refaktoryzacji (L4)

**Co refaktoryzujemy:** kandydata **C2** (#1 w rankingu z researchu tej zmiany), czyli jedną politykę filtrowania wejścia stream aggregation.

**Docelowy kształt:**
- `lib/streamaggr` dostaje generyczne `FilterInput[T](src, matchIdxs, keepInput, dropInput)` i predykat `InputFilterRequired`. Predykat zachowuje w vmagent optymalizację „nie kopiuj, gdy filtr nic nie usuwa” na ścieżce per URL.
- Funkcji używają wszystkie 3 miejsca: `FlushBufs` w vminsert oraz vmagent globalnie i per URL. Trzy lokalne helpery znikają.
- Single-node zostaje wyrównany do opublikowanej semantyki (#9724). Przy okazji plan naprawia N4 (sam dedup z `keepInput`) i N3 (walidacja `keep_metric_names` z `keepInput` w vminsert nie działa).

**Świadomie NIE robimy:** redefinicji flag (zakaz keep+drop, keepInput per reguła #4383); zmian w docs i pomocy flag (zmienia się tylko CHANGELOG); przenoszenia flag do `lib/` ani ujednolicania inicjalizacji; interakcji dedup + config w vmagent; usuwania przełącznika N3; apptestów, portu na `cluster`, kandydatów C1 i C3–C5; instalacji `golangci-lint` w sandboxie.

| Faza | Jedna linia | Auto | Ręcznie |
|---|---|---|---|
| 1 | Testy charakteryzujące vminsert: przypinają dzisiejsze 2/0/4/**4** dla 4 kombinacji flag, dedup 0/0/4/4 i ładowanie configu N3 | test, vet, gofmt; diff dotyka tylko `*_test.go` | oczekiwania zgodne z tabelą stanu |
| 2 | Test charakteryzujący globalnego `TryPush` w vmagent (2/0/4/2, dedup 0) | j.w. | zgodność z tabelą, brak śmieci po fastqueue |
| 3 | `FilterInput` w `lib/streamaggr` i przepięcie vmagent bez zmiany zachowania | testy zielone **bez zmian w testach**; grep: stare helpery = 0 | diff 1:1, komentarz zgodny z docs |
| 4 | vminsert przy keep+drop zapisuje tylko dopasowane (4 → 2), wpis w CHANGELOG | test; grep `dropAggregatedRows` = 0; grep `9724` | smoke test single-node, czytelność Update Note |
| 5 | N4: sam dedup w vminsert odrzuca surowe wejście (4 → 0), wpis w CHANGELOG | test, grep w CHANGELOG | smoke test dedup |
| 6 | N3: walidacja dodana za nieeksportowanym przełącznikiem `= false` | test; grep `= false`; to nie flaga CLI | bez wpisu w CHANGELOG, start działa |
| 7 | N3: przełącznik włączony, wpis w CHANGELOG | pełny zestaw testów; grep `= true`, grep `keep_metric_names` | błąd startu, SIGHUP odrzucony, `-dryRun`; `make check-all`; revert 7 → 5 → 4 bez konfliktów |

Stan: żadna pozycja w sekcji Progress nie jest odhaczona.

## 5. Domena wg DDD (L5)

**Ubiquitous language [L5-G]:**
- **time series:** nazwa plus etykiety (`TSID`, `MetricName`); nie nazywać jej „metric”, bo to słowo ma 4 znaczenia.
- **raw sample:** para (timestamp, wartość). W kodzie występuje pod trzema nazwami: `rawRow`, `prompb.Sample`, `MetricRow`.
- **visibility scope** (`extra_label`/`extra_filters`): jedyna izolacja w single-node. To nie to samo co **tenant**, który jest pojęciem klastra.
- **input policy** (`keepInput`/`dropInput`): przy obu flagach = true zostaje tylko wejście dopasowane.
- **series selector:** ma dwie implementacje, `storage.TagFilters` i `metricsql.LabelFilter`.

**Najważniejsze rozjazdy model-vs-kod.** Jest ich 13 (do naprawy: kod 4, docs 2, decyzja 7). 11 z 62 terminów nie ma w kodzie.
- **D-03:** 6 ścieżek odczytu ignoruje filtr widoczności. [L5-2] rozbija je na 8 tras, do tego labels API omija filtr przez flagę. To ekspozycja danych, ranking #1.
- **D-01:** `-search.maxDeleteSeries` w docs działa per wywołanie, a w kodzie i teście per partycja miesięczna.
- **D-02:** keep+drop w single-node. To ten sam dług co TD2 w L3, zaplanowany w L4.
- **Polisemia:** „deduplication” (storage vs stream), „MetricName” (pełna tożsamość serii vs sam `__name__`), „replication” (3 konteksty).

**Niezmiennik #1 (INV-01) [L5-2].** Odczyt z `extra_label`/`extra_filters` zwraca wyłącznie serie pasujące do filtrów, a dodatkowe argumenty mogą zakres tylko zawęzić. Dziś każdy handler musi sam pamiętać o `GetExtraTagFilters`, a `nil` znaczy jednocześnie „wszystko widoczne” i „zapomniałem filtra”, więc pomyłka kończy się cichym fail-open; reguła żyje w ≥ 12 plikach i 6 warstwach. **Agregat:** proponowany `visibility.Scope`, niezmienny root z jawnymi stanami `Unrestricted`/`Restricted`. `ScopedQuery` jest jedynym typem zapytania, który przyjmuje `netstorage`, `Require(op)` daje 403 dla operacji, których magazyn nie umie zawęzić, a granicą atomowości jest request. To propozycja; kodu nie zmieniano.

**Anti-Corruption Layer [L5-3].** Przecieka `metricsql` (v0.87.6, wersja 0.x). Poza silnikiem zapytań zna ją 14 plików .go i 1 szablon w 13 pakietach, przez **7 warstw**: od persystencji (`lib/storage`, w tym parsowanie pliku `min_dedup_interval` z dysku) po szablon HTML. Tranzytywnie linkuje ją **8 z 8 binarek**, także vmauth, vmbackup i vmrestore, które nie wykonują zapytań. Skutki potwierdzone w runtime: `5i` i `$__interval` parsują się do 0 w każdym wrapperze czasu trwania; vmalert-tool gubi `!=` i `=~`; vmalert `match[]` ma inną semantykę regexpa niż storage; zerowy interwał scrape z relabelingu kończy vmagenta panikiem (faza F-SEC, do zgłoszenia kanałem bezpieczeństwa). Projekt: value object `lib/seriesselector` i port z adapterem `lib/querylang`; silnik `promql` zostaje *conformist* z jednym mostem. Prototyp nie ma cykli importów, a przepięcie 6 plików usuwa bibliotekę z 3 binarek.

## 6. Decyzje, które należą do mnie

AI zaproponowało rankingi (C2 jako refaktor #1, INV-01 jako niezmiennik #1, `metricsql` jako przeciek #1) oraz rekomendacje dla pytań Q-V1–Q-V6 i Q-A1–Q-A5; pytania badawcze L3 (Q1–Q4) pochodzą z `change.md` zmiany, nie z researchu. Zasady planu L4 plan oznacza jako „decyzja użytkownika”: wąski zakres bez redefinicji flag, test charakteryzujący przed dotknięciem nietestowanego kodu, jedna faza = jeden commit z czystym revertem 7 → 5 → 4, kryteria auto i ręczne w każdej fazie, nowa walidacja najpierw wyłączona i włączana osobno. Powód zapisany w planie: zmiany zachowania dotykają konfiguracji użytkowników single-node, więc każda musi dać się wycofać osobno i być ogłoszona w Update Note. Wybór C2 pokrywa się z #1 rankingu AI, a uzasadnienia odrzucenia C1 i C3–C5 artefakty wejściowe nie zawierają (**BRAK artefaktu**). Otwarte pozostają Q-V1–Q-V6 i Q-A1–Q-A5 (w tym zgłoszenie panic vmagenta), a plany z L5-2 i L5-3 przed przebiegiem unattended trzeba przenieść do `context/changes/<id>/plan.md` i zatwierdzić.
