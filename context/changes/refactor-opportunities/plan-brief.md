# C2: jedna polityka filtrowania wejścia stream aggregation — Plan Brief

> Full plan: `context/changes/refactor-opportunities/plan.md`
> Research: `context/changes/refactor-opportunities/research.md`

## What & Why

Flagi `streamAggr.keepInput` / `streamAggr.dropInput` decydują, co zostaje z surowego wejścia po stream aggregation. Ich polityka jest zaimplementowana 3 razy: w vminsert, w vmagent globalnie i w vmagent per URL. Przy obu flagach `true` single-node zapisuje wszystko, a vmagent tylko dopasowane. Zachowanie vmagent opisują docs, CHANGELOG #9724 i pomoc flagi single-node. Research ustalił, że to niedokończona poprawka #9877 (ranking #1). Plan robi z tego jedną funkcję polityki i wyrównuje single-node do opublikowanej semantyki.

## Starting Point

- Filtry siedzą w `app/vminsert/common/insert_ctx.go:275-319` oraz `app/vmagent/remotewrite/remotewrite.go:526-535,1144-1218`.
- Wszystkie działają na wspólnym kontrakcie `Aggregators.Push(tss, matchIdxs)` z `lib/streamaggr`, który sam nie ma żadnego filtra.
- `app/vminsert/common` nie ma testów, a globalny `TryPush` vmagent też jest bez testu.
- Dwie dodatkowe rozbieżności:
  - N4: sam dedup + keepInput zapisuje w vminsert surowe i zdeduplikowane dane;
  - N3: vminsert nie przekazuje `Options.KeepInput`, więc nie odrzuca `keep_metric_names` + keepInput.

## Desired End State

- Jedna funkcja `streamaggr.FilterInput[T]` (+ `InputFilterRequired`) w `lib/streamaggr` jest używana w 3 miejscach. Stare helpery są usunięte.
- Single-node zachowuje się jak vmagent i docs w trzech przypadkach:
  - keep+drop → tylko dopasowane;
  - sam dedup → nigdy surowe;
  - `keep_metric_names` + keepInput → błąd configu.
- Każda zmiana zachowania ma wpis BUGFIX i Update Note w CHANGELOG oraz osobny, odwracalny commit.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
|---|---|---|---|
| Zakres | Tylko C2 (+ N3, N4 jako ta sama polityka) | C2 to ranking #1: udokumentowany bug przy najniższym koszcie | Research / Plan |
| Semantyka keep+drop w vminsert | Opublikowana: tylko dopasowane | Single-node przeczy dziś własnej pomocy flagi, docs i CHANGELOG | Plan |
| N3 (`Options.KeepInput`) | W zakresie: walidacja dodana jako wyłączona (faza 6), włączona osobno (faza 7) | Ta sama polityka co vmagent; zasada „nowe sprawdzenie najpierw wyłączone” | Plan |
| Mechanizm wyłączenia N3 | Nieeksportowana zmienna pakietowa, nie flaga CLI | Wąski zakres, brak nowego publicznego API; rewert włączenia to 1 linia | Plan |
| N4 (sam dedup + keepInput) | Wyrównać do vmagent: surowe wejście zawsze odrzucane | Zgodne z docs („leave only the last sample”), usuwa podwójny zapis | Plan |
| Ogłoszenie zmian | BUGFIX + Update Note per zmiana, osobne linie | Operator widzi zmianę danych i ryzyko błędu startu; rewert jednej fazy nie rusza innych wpisów | Plan |
| Kształt polityki | Generyczna funkcja w `lib/streamaggr` z `clear(tail)` | Filtry różnią się tylko typem elementu; `cleanMetricRow` to podzbiór `clear` | Research / Plan |
| Kolejność | Najpierw testy charakteryzujące, potem refaktor bez zmiany zachowania, potem zmiany zachowania pojedynczo | Każda faza to osobny commit do wycofania; pierwsza najtańsza i niezależna | Plan (feedback użytkownika) |

## Scope

**In scope:**

- testy charakteryzujące vminsert i globalnego vmagent;
- `lib/streamaggr/input_filter.go` + test;
- przepięcie 3 miejsc;
- N4, N3 (wyłączone, potem włączone);
- CHANGELOG `## tip`.

**Out of scope:**

- redefinicja flag (#4383, zakaz kombinacji);
- teksty pomocy flag i docs streamaggr (już docelowe);
- przenoszenie flag do `lib/`;
- dedup+aggr w vmagent;
- usunięcie przełącznika N3;
- apptesty, gałąź `cluster`;
- C1, C3, C4, C5;
- instalacja `golangci-lint`.

## Architecture / Approach

`Aggregators.Push` dalej wypełnia `matchIdxs`. Każde binarium woła potem `streamaggr.FilterInput(rows, matchIdxs, keepInput, dropInput)` na swoim typie wiersza: `storage.MetricRow` w vminsert, `prompb.TimeSeries` w vmagent. vmagent per URL sprawdza `InputFilterRequired`, zanim skopiuje współdzielone wejście. Flagi zostają per binarium. Tryb „sam dedup” w vminsert omija politykę i zawsze odrzuca wejście, jak vmagent.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Testy charakteryzujące vminsert | Przypięte 4 kombinacje, sam dedup, ładowanie configu N3 | Globalny stan pakietu źle przywrócony między przypadkami |
| 2. Test globalnego `TryPush` vmagent | Przypięta ścieżka globalna (4 kombinacje + dedup) | Harness globali (`rwctxsGlobal`, `allRelabelConfigs`) |
| 3. Polityka w `lib/streamaggr` + vmagent | Jedna implementacja; vmagent bez zmiany zachowania | Utrata optymalizacji kopii per URL / modyfikacja współdzielonego wejścia |
| 4. vminsert na polityce | keep+drop → tylko dopasowane (+ CHANGELOG) | Widoczna zmiana danych u użytkowników keep+drop |
| 5. N4: sam dedup | Surowe wejście zawsze odrzucane (+ CHANGELOG) | Efekt dziś nieuruchomiony; test z fazy 1 go najpierw przypina |
| 6. N3 wyłączone | Kod walidacji za przełącznikiem `false` | Przypadkowa zmiana domyślnych opcji |
| 7. N3 włączone | Odrzucanie `keep_metric_names` + keepInput (+ CHANGELOG) | Single-node z takim configiem nie wystartuje |

**Prerequisites:** Go z `$HOME/sdk/go1.27.4/bin` (nie na PATH); testy działają offline (vendor); bez sieci i sekretów.
**Estimated effort:** ~1–2 sesje; 7 małych commitów, w tym 2 tylko testowe i 1 jednolinijkowy.

## Open Risks & Assumptions

- Efekt N4 (surowe + zdeduplikowane) wynika z kodu, ale nie był uruchomiony. Faza 1 go potwierdzi albo obali, zanim faza 5 coś zmieni.
- `golangci-lint` nie jest dostępny offline. Pełny lint jest sprawdzeniem ręcznym lub CI (7.7).
- Numeracja Update Note zakłada, że po istniejących 1–3 nikt nie doda nowych przed scaleniem.

## Success Criteria (Summary)

- Te same flagi dają ten sam wynik w single-node i vmagent, zgodny z docs, przypięty testami w obu binariach.
- Jedna implementacja polityki w `lib/streamaggr`, a w `app/` nie ma już własnych pętli filtra.
- Każda z 3 zmian zachowania jest ogłoszona w CHANGELOG i da się ją wycofać jednym `git revert`.
