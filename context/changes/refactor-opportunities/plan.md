# C2: jedna polityka filtrowania wejścia stream aggregation — Implementation Plan

## Overview

Plan realizuje wyłącznie kandydata **C2** z `context/changes/refactor-opportunities/research.md` (ranking #1). Polityka „co zostaje z wejścia po `Aggregators.Push`” dla flag `streamAggr.keepInput` / `streamAggr.dropInput` jest dziś zaimplementowana trzy razy (vminsert, vmagent globalnie, vmagent per URL) i daje rozbieżny wynik. Plan:

- wprowadza jedną generyczną funkcję polityki w `lib/streamaggr`, używaną przez oba binaria;
- wyrównuje single-node (vminsert) do semantyki już opublikowanej w docs, CHANGELOG (#9724) i pomocy flagi;
- usuwa dwie dodatkowe rozbieżności tej samej polityki: N4 (sam dedup + `keepInput`) i N3 (`Options.KeepInput` nieprzekazywane w vminsert).

Zasady przyjęte dla tego planu (decyzja użytkownika):

- wąski zakres, bez redefinicji flag;
- przed zmianą nietestowanego kodu najpierw test charakteryzujący, który przypina dzisiejsze zachowanie;
- każda faza to osobny commit; fazy zmieniające zachowanie (4, 5, 7) wycofuje się czysto pojedynczym `git revert` w odwrotnej kolejności (7 → 5 → 4);
- pierwsza faza jest najtańsza i od niczego nie zależy;
- każda faza ma kryteria automatyczne i ręczne;
- **nowa walidacja trafia do kodu wyłączona, a włącza ją osobna faza** (dotyczy N3: fazy 6 i 7).

## Current State Analysis

- **vminsert** (`app/vminsert/common/insert_ctx.go:275-319`):
  - filtr jest w `FlushBufs` → `dropAggregatedRows`;
  - usuwanie siedzi pod `if !*streamAggrKeepInput`, więc przy `keepInput=true` flaga `dropInput` jest ignorowana i zostaje **wszystko**.
- **vmagent globalnie** (`app/vmagent/remotewrite/remotewrite.go:526-535`) i **per URL** (`:1144-1166`):
  - przy keep+drop zostają **tylko dopasowane** (`dropUnaggregatedSeries`, `:1206-1218`);
  - helpery `dropAggregatedSeries` / `dropUnaggregatedSeries` (`:1190-1218`) mają wyłącznie te 4 wywołania.
- **Wspólny kontrakt** `Aggregators.Push(tss, matchIdxs) []uint32` (`lib/streamaggr/streamaggr.go:403-425`) wpisuje 1 lub 0 per seria. `lib/streamaggr` nie zawiera dziś żadnego filtra.
- **Tabela zachowań dziś** (wejście: 2× `metric{env="dev"}` dopasowane, 2× `metric{env="bar"}` niedopasowane):

  | keepInput | dropInput | vminsert zapisuje | vmagent wysyła | docs / CHANGELOG |
  |---|---|---|---|---|
  | false | false | 2 (niedopasowane) | 2 | 2 |
  | false | true | 0 | 0 | 0 |
  | true | false | 4 (wszystko) | 4 | 4 |
  | true | true | **4** | **2 (dopasowane)** | 2 |

- **N4, sam dedup** (`-streamAggr.dedupInterval` bez `-streamAggr.config`):
  - vminsert oznacza wszystkie wiersze jako dopasowane (`app/vminsert/common/streamaggr.go:241-246`), więc przy `keepInput=true` zapisuje surowe **i** zdeduplikowane dane;
  - vmagent po `deduplicatorGlobal.Push` zawsze opróżnia blok (`remotewrite.go:537-540`);
  - docs: „leave only the last sample” (`docs/victoriametrics/stream-aggregation/README.md:391-395`).
- **N3:**
  - `newStreamAggrOptions` w vminsert (`app/vminsert/common/streamaggr.go:58-66`) nie ustawia `KeepInput`, więc walidacja `keep_metric_names` + `keepInput` (`lib/streamaggr/streamaggr.go:609-612`) działa tylko w vmagent;
  - docs mówią, że kombinacja jest niedozwolona dla obu binariów (`docs/victoriametrics/stream-aggregation/configuration.md:144`);
  - `Options.KeepInput` nie ma w `lib/streamaggr` innego zastosowania niż ta walidacja.
- **Testy:**
  - `app/vminsert/common` nie ma żadnego pliku testowego;
  - vmagent per URL ma 4 kombinacje przypięte w `app/vmagent/remotewrite/remotewrite_test.go:65-209` (`TestRemoteWriteContext_TryPushTimeSeries`);
  - globalny `TryPush` jest bez testu.
- **Toolchain:**
  - `go` nie jest na PATH; SDK jest w `$HOME/sdk/go1.27.4/bin`;
  - `golangci-lint` nie jest zainstalowany, a instalacja przez `make install-golangci-lint` wymaga sieci;
  - testy pakietów działają offline (vendor).

## Desired End State

- **Jedna polityka.** `lib/streamaggr` eksportuje jedną generyczną funkcję polityki filtrowania wejścia. Wszystkie 3 miejsca (vminsert `FlushBufs`, vmagent globalny `tryPush`, vmagent per URL `TryPushTimeSeries`) używają jej zamiast własnych pętli. `dropAggregatedRows`, `dropAggregatedSeries` i `dropUnaggregatedSeries` nie istnieją.
- **vminsert przy keep+drop** zapisuje tylko dopasowane wejście, tak jak vmagent i docs.
- **vminsert przy samym dedupie** nie zapisuje surowego wejścia niezależnie od `keepInput` / `dropInput`, tak jak vmagent.
- **vminsert odrzuca config** z `keep_metric_names: true` przy `-streamAggr.keepInput`:
  - start kończy się błędem;
  - reload po SIGHUP jest odrzucony i zostaje poprzedni config;
  - zachowanie jest takie jak w vmagent.
- **CHANGELOG** `## tip` zawiera wpisy BUGFIX i Update Note dla każdej z trzech zmian zachowania.
- **Testy:**
  - tabela zachowań jest przypięta dla vminsert i globalnego vmagent;
  - funkcja polityki ma test tabeli prawdy;
  - `go test` dla `./app/vminsert/common/`, `./app/vmagent/remotewrite/` i `./lib/streamaggr/` przechodzi.

### Key Discoveries:

- `cleanMetricRow` (`app/vminsert/common/insert_ctx.go:91-93`) zeruje tylko `MetricNameRaw`. `clear(tail)` na `[]storage.MetricRow` jest jego nadzbiorem, więc jedna generyczna funkcja z `clear` obsłuży oba typy elementu.
- Per URL vmagent kopiuje `tss` (`copyTimeSeriesIfNeeded`) **tylko wtedy, gdy filtr coś usuwa** (`remotewrite.go:1148-1162`). Polityka musi więc wystawić predykat „czy filtr może coś usunąć”, żeby zachować tę optymalizację i nie modyfikować wejścia współdzielonego z innymi `-remoteWrite.url`.
- `Aggregators.Reload` używa zapamiętanych `opts` (`lib/streamaggr/streamaggr.go:81-83`). Po włączeniu N3 nieprawidłowy config na reloadzie daje błąd reloadu i zostaje stary config, a przy starcie `logger.Fatalf` (`app/vminsert/common/streamaggr.go:101-103`).
- `vmstorage.VMInsertAPI` (`app/vmstorage/main.go:214`) to interfejs `vminsertapi.API` z 3 metodami (`WriteRows`, `WriteMetadata`, `IsReadOnly`). To gotowy szew do testów vminsert bez `vmstorage.Init`. `ingestionRateLimiter.Register` jest bezpieczne przy nil (`lib/ratelimiter`).
- Gałąź `cluster` nie ma stream aggregation w vminsert (research N7), więc nie ma czego portować.

## What We're NOT Doing

- Redefinicja znaczenia flag: zakaz keep+drop (#9724, pierwotna propozycja), `keepInput` per reguła (#4383).
- Zmiany tekstów pomocy flag, `docs/victoriametrics/*_flags.md` i docs stream aggregation, które już opisują stan docelowy. Jedyna zmiana dokumentacji to CHANGELOG.
- Przenoszenie definicji flag `streamAggr.*` do `lib/` ani ujednolicanie inicjalizacji streamaggr między binariami.
- Interakcja `-streamAggr.dedupInterval` + `-streamAggr.config` w vmagent (deduplikator globalny obok agregatorów). N4 dotyczy wyłącznie trybu „sam dedup” w vminsert.
- Usunięcie przełącznika walidacji N3 po fazie 7. Ewentualne sprzątanie to osobna zmiana po wydaniu.
- Apptesty (żaden nie używa `-streamAggr`), port na gałąź `cluster`, kandydaci C1, C3, C4 i C5.
- Instalacja `golangci-lint` w sandboxie. Lint pełnym zestawem zostaje dla CI i sprawdzenia ręcznego.

## Implementation Approach

Kolejność: najpierw osłony, potem refaktor bez zmiany zachowania, na końcu zmiany zachowania, każda osobno.

1. **Fazy 1–2** dodają tylko testy charakteryzujące, czyli przypinają dzisiejsze zachowanie, także to niezgodne z docs. Faza 1 (vminsert) jest najtańsza: jeden nowy plik w pakiecie bez testów, prosty szew `VMInsertAPI`, bez zależności od innych faz.
2. **Faza 3** wprowadza funkcję polityki i przepina na nią tylko vmagent, którego zachowanie już jest docelowe. Testy z fazy 2 i istniejący test per URL muszą zostać zielone **bez zmiany oczekiwań**.
3. **Fazy 4–5** to zmiany zachowania vminsert. Każda aktualizuje dokładnie te oczekiwania testu z fazy 1, które dotyczą jej przypadku, i dodaje własne wpisy w CHANGELOG.
4. **Fazy 6–7** realizują N3 według zasady „sprawdzenie najpierw wyłączone”:
   - faza 6 dodaje kod walidacji za nieeksportowanym przełącznikiem pakietowym (nie flagą CLI) z wartością `false`;
   - faza 7 to jednolinijkowe włączenie plus aktualizacja testu i CHANGELOG.

Zmiany zachowania (fazy 4, 5, 7) wycofują się czysto pojedynczym `git revert` w odwrotnej kolejności: 7 → 5 → 4. Rewert poza tą kolejnością (np. sama faza 4 przy obecnych 5 i 7) wymaga ręcznego rozwiązania konfliktów: w CHANGELOG (sąsiednie linie BUGFIX, ręcznie numerowane Update Notes 4–6 do przenumerowania), w `FlushBufs` (faza 5 ląduje w bloku przepisanym przez fazę 4) i w tabeli testów `streamaggr_test.go` (fazy 4 i 5 zmieniają tę samą tabelę).

## Critical Implementation Details

- **Globalny stan w testach.** Oba pakiety trzymają stan w zmiennych pakietowych (`sasGlobal`, `deduplicator`, `deduplicatorGlobal`, `rwctxsGlobal`, `allRelabelConfigs`, wskaźniki flag, `vmstorage.VMInsertAPI`, rejestr `metrics`). Każdy test zapisuje poprzednie wartości i przywraca je przez `defer`. Bez `t.Parallel`. Wzorzec: `remotewrite_test.go:65-120`, w tym `metrics.UnregisterAllMetrics`.
- **Toolchain.** Wszystkie komendy automatyczne uruchamiamy z `PATH=$HOME/sdk/go1.27.4/bin:$PATH`. Pakiet `lib/streamaggr` testujemy i vetujemy z `-tags synctest`, tak jak `Makefile:482-491`.
- **Zliczanie w testach.** Agregaty trafiają do `pushFunc` dopiero przy flushu interwału. Test z `interval: 1m` i `pushNoop` liczy więc wyłącznie **surowe wejście** przekazane dalej: do `WriteRows` w vminsert albo do `pss[0].wr.tss` w vmagent. Tak liczy też istniejący test per URL.

## Faza 1: Testy charakteryzujące vminsert (keep/drop, sam dedup, walidacja N3)

### Overview

Przypina dzisiejsze zachowanie filtra wejścia w vminsert, zanim ktokolwiek dotknie `insert_ctx.go` lub `streamaggr.go`. Zmienia tylko testy, kod produkcyjny zostaje bez zmian. Faza jest najtańsza i od niczego nie zależy.

### Changes Required:

#### 1. Nowy plik testów vminsert

**File**: `app/vminsert/common/streamaggr_test.go` (nowy)

**Intent**: Pierwszy test w pakiecie `app/vminsert/common`. Wiersze wpisane przez `InsertCtx` i `FlushBufs` z podmienionym `vmstorage.VMInsertAPI` (fake zliczający wiersze przekazane do `WriteRows`) mają dać dzisiejsze liczby z tabeli w „Current State Analysis”. Niezgodne z docs oczekiwania (keep+drop → 4; sam dedup + keep → 4) dostają komentarz z odnośnikiem do #9724 / research N4, który mówi, że są przypięte celowo i zmienią się w fazie 4 / 5.

**Contract**:
- Test tabelaryczny w stylu `f := func(...)` z repo, dla config `- match: '{env="dev"}'`, `interval: 1m`, `outputs: [sum_samples]` załadowanego przez `streamaggr.LoadFromData(..., pushNoop, &streamaggr.Options{}, ...)` do `sasGlobal`. Wejście to 4 wiersze jak w `remotewrite_test.go:155-160`. Oczekiwania: (false,false)→2, (false,true)→0, (true,false)→4, (true,true)→4.
- Przypadki „sam dedup”: `sasGlobal` puste, `deduplicator = streamaggr.NewDeduplicator(noop, false, time.Hour, nil, ...)`. Oczekiwania: (false,false)→0, (false,true)→0, (true,false)→4, (true,true)→4.
- Test pinujący N3: przy `*streamAggrKeepInput = true` config z `keep_metric_names: true` (pojedynczy output, np. `total`) **ładuje się bez błędu** przez `streamaggr.LoadFromData(..., newStreamAggrOptions(), ...)`.
- Przywracanie: `sasGlobal`, `deduplicator` (z `MustStop`), `vmstorage.VMInsertAPI` i wartości flag po każdym przypadku.

### Success Criteria:

#### Automated Verification:

- Testy pakietu vminsert przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vminsert/common/ -count=1`
- Vet pakietu przechodzi: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vminsert/common/`
- Formatowanie jest czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH gofmt -l -s app/vminsert/common` zwraca pustą listę
- Zmiana fazy dotyka wyłącznie plików `app/vminsert/common/*_test.go`: `git status --porcelain -- app lib docs` (przed commitem) lub `git show --name-only --format= HEAD` (po commicie)

#### Manual Verification:

- Oczekiwania testu zgadzają się z kolumną „vminsert zapisuje” tabeli w „Current State Analysis”, a przypadki niezgodne z docs mają komentarz z odnośnikiem
- Test liczy tylko surowe wejście (agregaty nie wpływają na wynik) i przywraca cały stan globalny

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 2: Test charakteryzujący globalnego `TryPush` w vmagent

### Overview

Przypina zachowanie globalnej ścieżki `-streamAggr.*` w vmagent (`tryPush`), która dziś nie ma testu, zanim faza 3 ją przepnie. Ścieżka per URL jest już przypięta (`TestRemoteWriteContext_TryPushTimeSeries`). Zmienia tylko testy.

### Changes Required:

#### 1. Nowy test w pakiecie remotewrite

**File**: `app/vmagent/remotewrite/remotewrite_test.go`

**Intent**: Dodać test globalnego `TryPush(nil, wr)` dla 4 kombinacji `-streamAggr.keepInput` / `-streamAggr.dropInput` oraz dla trybu „sam dedup”. Harness: jeden `remoteWriteCtx` jak w istniejącym teście per URL (fastqueue w katalogu tymczasowym testu, `pendingSeries`, liczniki), osadzony w `rwctxsGlobal`.

**Contract**:
- Nowa funkcja testowa (np. `TestTryPush_StreamAggrGlobalInputFilter`). Wymaga ustawienia `rwctxsGlobal`, `allRelabelConfigs` (z `perURL` długości 1), `sasGlobal` lub `deduplicatorGlobal` oraz `*streamAggrGlobalKeepInput` / `*streamAggrGlobalDropInput`, z przywróceniem wszystkiego przez `defer`.
- Wynik to `len(pss[0].wr.tss)`. Oczekiwania dla tego samego configu i wejścia co w fazie 1: (false,false)→2, (false,true)→0, (true,false)→4, (true,true)→2. Sam dedup: 0 dla wszystkich kombinacji flag.
- Istniejące testy pliku są bez zmian.

### Success Criteria:

#### Automated Verification:

- Testy pakietu przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vmagent/remotewrite/ -count=1`
- Vet pakietu przechodzi: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vmagent/remotewrite/`
- Formatowanie jest czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH gofmt -l -s app/vmagent/remotewrite` zwraca pustą listę
- Zmiana fazy dotyka wyłącznie `app/vmagent/remotewrite/remotewrite_test.go`: `git status --porcelain -- app lib docs` (przed commitem) lub `git show --name-only --format= HEAD` (po commicie)

#### Manual Verification:

- Oczekiwania testu zgadzają się z kolumną „vmagent wysyła” tabeli w „Current State Analysis”
- Test nie zostawia katalogu fastqueue w drzewie roboczym (`git status` czysty po `go test`)

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 3: Funkcja polityki w `lib/streamaggr` i przepięcie vmagent (bez zmiany zachowania)

### Overview

Wprowadza jedną implementację polityki filtra wejścia obok kontraktu `matchIdxs` i przepina na nią obie ścieżki vmagent. Zachowanie vmagent już jest docelowe, więc wszystkie testy vmagent zostają zielone bez zmiany oczekiwań.

### Changes Required:

#### 1. Funkcja polityki

**File**: `lib/streamaggr/input_filter.go` (nowy), `lib/streamaggr/input_filter_test.go` (nowy)

**Intent**: Jedno miejsce definiujące, co zostaje z wejścia po `Aggregators.Push`, zgodnie z opublikowaną semantyką. Test tabeli prawdy (4 kombinacje dla `matchIdxs = [1,0,1,0]`) sprawdza zachowanie kolejności, wyzerowanie odrzuconego ogona i pusty input.

**Contract** (od tych nazw zależą fazy 3–5):

```go
// InputFilterRequired reports whether FilterInput may drop any input entries for the given flags.
// It returns false only for keepInput && !dropInput.
func InputFilterRequired(keepInput, dropInput bool) bool

// FilterInput returns the entries of src retained after Aggregators.Push according to keepInput/dropInput:
//
//	!keepInput && !dropInput -> unmatched entries (matchIdxs[i] == 0)
//	!keepInput &&  dropInput -> no entries
//	 keepInput && !dropInput -> all entries (src is returned unchanged)
//	 keepInput &&  dropInput -> matched entries (matchIdxs[i] == 1)
//
// Retained entries are compacted to the front of src in their original order;
// the dropped tail is zeroed with clear(). len(matchIdxs) must equal len(src).
func FilterInput[T any](src []T, matchIdxs []uint32, keepInput, dropInput bool) []T
```

#### 2. Przepięcie vmagent

**File**: `app/vmagent/remotewrite/remotewrite.go`

**Intent**: Globalna ścieżka (`:526-535`) i ścieżka per URL (`:1144-1166`) wołają `streamaggr.FilterInput`. Per URL kopiuje `tss` przed filtrowaniem tylko wtedy, gdy `streamaggr.InputFilterRequired(...)` zwraca true, tak jak dziś. Helpery `dropAggregatedSeries` i `dropUnaggregatedSeries` zostają usunięte.

**Contract**: Brak zmian sygnatur publicznych. Niezmiennik: wejście współdzielone między `-remoteWrite.url` nie jest modyfikowane, gdy filtr nic nie usuwa.

### Success Criteria:

#### Automated Verification:

- Testy polityki przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test -tags synctest ./lib/streamaggr/ -count=1`
- Testy vmagent przechodzą bez zmiany plików testowych: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vmagent/remotewrite/ -count=1` oraz `git status --porcelain -- app/vmagent/remotewrite/` (przed commitem) lub `git show --name-only --format= HEAD` (po commicie) nie zawiera `*_test.go`
- Stare helpery zniknęły: `grep -rn "dropAggregatedSeries\|dropUnaggregatedSeries" app/` nic nie zwraca
- Vet przechodzi: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet -tags synctest ./lib/streamaggr/ && PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vmagent/...`
- Formatowanie jest czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH gofmt -l -s lib/streamaggr app/vmagent/remotewrite` zwraca pustą listę

#### Manual Verification:

- Przegląd diffu `remotewrite.go`: logika zastąpiona 1:1, kopia przed filtrowaniem per URL zachowana tylko dla przypadków, w których filtr usuwa wpisy
- Komentarz `FilterInput` zgadza się z tabelą w `docs/victoriametrics/stream-aggregation/configuration.md:30-39`

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 4: vminsert używa polityki (keep+drop → tylko dopasowane)

### Overview

Pierwsza zmiana zachowania. Przy `-streamAggr.keepInput` + `-streamAggr.dropInput` single-node przestaje zapisywać niedopasowane wejście, zgodnie z docs, pomocą flagi i CHANGELOG #9724. Pozostałe kombinacje i tryb „sam dedup” pozostają bez zmian.

### Changes Required:

#### 1. FlushBufs na polityce

**File**: `app/vminsert/common/insert_ctx.go`

**Intent**: `FlushBufs` (`:275-286`) zastępuje warunek `if !*streamAggrKeepInput { ctx.dropAggregatedRows(...) }` wywołaniem `streamaggr.FilterInput(ctx.mrs, matchIdxs.B, *streamAggrKeepInput, *streamAggrDropInput)`. `dropAggregatedRows` (`:303-319`) zostaje usunięty.

**Contract**: Sygnatura `FlushBufs` bez zmian. W trybie „sam dedup” `matchIdxs` to dalej same jedynki, więc wynik tego trybu się nie zmienia (keep+drop zostawia wszystkie dopasowane, czyli wszystkie). Jego naprawa należy do fazy 5.

#### 2. Aktualizacja testu charakteryzującego

**File**: `app/vminsert/common/streamaggr_test.go`

**Intent**: Zmienia się tylko oczekiwanie (true,true) z configiem aggr: 4 → 2. Komentarz przypinający „celowo niezgodne z docs” znika.

**Contract**: Pozostałe oczekiwania z fazy 1 są nietknięte.

#### 3. CHANGELOG

**File**: `docs/victoriametrics/changelog/CHANGELOG.md` (sekcja `## tip`)

**Intent**: Wpis `* BUGFIX: [vmsingle](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/): ...` mówiący, że przy obu flagach `true` zachowywane są tylko próbki dopasowane do agregacji, jak w vmagent i zgodnie z #9724. Do tego osobne **Update Note**: użytkownicy single-node z oboma flagami przestaną zapisywać niedopasowane serie.

**Contract**: Format i miejsce zgodne z istniejącymi wpisami `## tip`: Update Note numerowane kolejno po istniejących, BUGFIX w liście `*`. Wpisy tej fazy to osobne linie.

### Success Criteria:

#### Automated Verification:

- Testy vminsert przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vminsert/common/ -count=1`
- Stary filtr zniknął: `grep -rn "dropAggregatedRows" app/` nic nie zwraca
- Testy polityki i vmagent nadal przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test -tags synctest ./lib/streamaggr/ -count=1 && PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vmagent/remotewrite/ -count=1`
- Vet i formatowanie są czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vminsert/...` i `gofmt -l -s app/vminsert` zwraca pustą listę
- CHANGELOG zawiera wpis: `sed -n '/^## tip/,/^## \[/p' docs/victoriametrics/changelog/CHANGELOG.md | grep -n "9724"` zwraca linię (sekcja `## tip`; dziś 0 trafień)

#### Manual Verification:

- Smoke test single-node:
  1. zbuduj binarium do scratchpadu (`go build -o <scratch>/vm ./app/victoria-metrics`);
  2. uruchom z `-streamAggr.config` (config z fazy 1), `-streamAggr.keepInput` i `-streamAggr.dropInput`;
  3. wyślij 4 próbki przez `/api/v1/import/prometheus`;
  4. `/api/v1/export?match[]={__name__="metric"}` pokazuje surowe próbki tylko dla `env="dev"`.
- Treść BUGFIX i Update Note jest zrozumiała dla operatora i mówi, co się zmienia w zapisywanych danych

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 5: N4 — sam dedup w vminsert zawsze odrzuca surowe wejście

### Overview

Druga zmiana zachowania. W trybie `-streamAggr.dedupInterval` bez `-streamAggr.config` single-node zapisuje tylko wynik deduplikacji, niezależnie od `keepInput` / `dropInput`, tak jak vmagent (`remotewrite.go:537-540`) i docs.

### Changes Required:

#### 1. Ścieżka „sam dedup”

**File**: `app/vminsert/common/insert_ctx.go` i/lub `app/vminsert/common/streamaggr.go`

**Intent**: Gdy agregatory są wyłączone, a `deduplicator != nil`, po `deduplicator.Push` całe surowe wejście jest odrzucane, bez konsultowania flag keep/drop. Gdzie dokładnie to wyrazić (w `streamAggrCtx.push` czy w `FlushBufs`), wybiera implementujący.

**Contract**: Niezmiennik: w trybie „sam dedup” `FlushBufs` przekazuje do `WriteRows` 0 surowych wierszy. Ścieżka z configiem aggr (faza 4) bez zmian.

#### 2. Aktualizacja testu charakteryzującego

**File**: `app/vminsert/common/streamaggr_test.go`

**Intent**: Oczekiwania „sam dedup” dla `keepInput=true`, (true,false) i (true,true), zmieniają się z 4 na 0. Komentarz o N4 znika.

**Contract**: Pozostałe oczekiwania są nietknięte.

#### 3. CHANGELOG

**File**: `docs/victoriametrics/changelog/CHANGELOG.md` (sekcja `## tip`)

**Intent**: Osobny wpis BUGFIX dla vmsingle: przy samym `-streamAggr.dedupInterval` flaga `-streamAggr.keepInput` nie powoduje już zapisu surowych próbek obok zdeduplikowanych. Do tego osobne Update Note dla użytkowników tej kombinacji.

**Contract**: Osobne linie, format jak w fazie 4.

### Success Criteria:

#### Automated Verification:

- Testy vminsert przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vminsert/common/ -count=1`
- Vet i formatowanie są czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vminsert/...` i `gofmt -l -s app/vminsert` zwraca pustą listę
- CHANGELOG zawiera wpis o dedup: `sed -n '/^## tip/,/^## \[/p' docs/victoriametrics/changelog/CHANGELOG.md | grep -n "streamAggr.dedupInterval.*streamAggr.keepInput"` zwraca linię BUGFIX (sekcja `## tip`; dziś 0 trafień, a samo `dedupInterval` trafia 6× w starszych wydaniach)

#### Manual Verification:

- Smoke test single-node:
  1. uruchom z `-streamAggr.dedupInterval=1m -streamAggr.keepInput`;
  2. wyślij kilka próbek tej samej serii w ciągu minuty;
  3. `/api/v1/export` po upływie interwału pokazuje tylko próbki zdeduplikowane, bez surowych duplikatów.
- Treść BUGFIX i Update Note jest zrozumiała dla operatora

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 6: N3 — walidacja `keepInput` w vminsert dodana jako wyłączona

### Overview

Dodaje kod przekazywania `Options.KeepInput` w vminsert za nieeksportowanym przełącznikiem pakietowym z wartością `false`. Zachowanie produkcyjne się nie zmienia. Test pinujący z fazy 1 zostaje bez zmian, a nowy test pokazuje, że po włączeniu przełącznika walidacja działa.

### Changes Required:

#### 1. Przełącznik i przekazanie KeepInput

**File**: `app/vminsert/common/streamaggr.go`

**Intent**: Nowa nieeksportowana zmienna pakietowa (np. `streamAggrValidateKeepInput = false`, **nie flaga CLI**) z komentarzem, że włącza walidację `keep_metric_names` + `-streamAggr.keepInput` jak w vmagent. `newStreamAggrOptions` ustawia `KeepInput: *streamAggrKeepInput` tylko wtedy, gdy przełącznik jest `true`.

**Contract**: Przy wartości domyślnej wynik `newStreamAggrOptions()` jest identyczny jak dziś. Przełącznik to `var`, żeby test mógł go ustawić.

#### 2. Test stanu włączonego

**File**: `app/vminsert/common/streamaggr_test.go`

**Intent**: Nowy przypadek ustawia przełącznik na `true` (z przywróceniem) i sprawdza, że `streamaggr.LoadFromData(..., newStreamAggrOptions(), ...)` dla configu z `keep_metric_names: true` przy `*streamAggrKeepInput = true` zwraca błąd wskazujący na `keep_metric_names`. Bez `keepInput` ten sam config ładuje się poprawnie.

**Contract**: Przypadek pinujący z fazy 1 (przełącznik w wartości domyślnej, config się ładuje) zostaje bez zmian.

### Success Criteria:

#### Automated Verification:

- Testy vminsert przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vminsert/common/ -count=1`
- Przełącznik jest domyślnie wyłączony: `grep -n "streamAggrValidateKeepInput *= *false" app/vminsert/common/streamaggr.go` zwraca linię (albo równoważna nazwa wybrana przez implementującego)
- Przełącznik nie jest flagą CLI: `grep -n "flag\.\(Bool\|String\).*[Vv]alidate" app/vminsert/common/streamaggr.go` nic nie zwraca
- Vet i formatowanie są czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vminsert/...` i `gofmt -l -s app/vminsert` zwraca pustą listę

#### Manual Verification:

- Przegląd diffu: brak wpisu w CHANGELOG (zmiana niewidoczna dla użytkownika); domyślna ścieżka `newStreamAggrOptions` daje dokładnie te same opcje co przed fazą
- Smoke test: single-node z configiem `keep_metric_names: true` i `-streamAggr.keepInput` nadal startuje (walidacja wyłączona)

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie, zanim przejdziesz do kolejnej fazy.

---

## Faza 7: N3 — włączenie walidacji `keepInput` w vminsert

### Overview

Osobny krok włączający sprawdzenie z fazy 6. Single-node zaczyna odrzucać config z `keep_metric_names` przy `-streamAggr.keepInput`, tak jak vmagent i docs. Rewert tego commita wyłącza walidację bez cofania fazy 6.

### Changes Required:

#### 1. Włączenie przełącznika

**File**: `app/vminsert/common/streamaggr.go`

**Intent**: Zmiana wartości domyślnej przełącznika z fazy 6 na `true`.

**Contract**: Jednolinijkowa zmiana wartości. Logika z fazy 6 bez zmian.

#### 2. Aktualizacja testu pinującego

**File**: `app/vminsert/common/streamaggr_test.go`

**Intent**: Przypadek z fazy 1 („config się ładuje przy keepInput”) oczekuje teraz błędu. Test stanu włączonego z fazy 6 zostaje.

**Contract**: Pozostałe przypadki są nietknięte.

#### 3. CHANGELOG

**File**: `docs/victoriametrics/changelog/CHANGELOG.md` (sekcja `## tip`)

**Intent**: Osobny wpis BUGFIX dla vmsingle (odrzucenie `keep_metric_names` + `-streamAggr.keepInput`, jak w vmagent) i osobne Update Note: taki config zatrzyma start (a reload po SIGHUP zostanie odrzucony z zachowaniem poprzedniego configu), a `-dryRun` (`CheckStreamAggrConfig`, wywoływane z `app/victoria-metrics/main.go`) zakończy się błędem — dotyczy to też walidacji configów w CI. Przed aktualizacją usuń `keep_metric_names` albo `-streamAggr.keepInput`.

**Contract**: Osobne linie, format jak w fazie 4.

### Success Criteria:

#### Automated Verification:

- Testy vminsert przechodzą: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test ./app/vminsert/common/ -count=1`
- Przełącznik jest włączony: `grep -n "streamAggrValidateKeepInput *= *true" app/vminsert/common/streamaggr.go` zwraca linię (albo równoważna nazwa z fazy 6)
- Pełny zestaw pakietów zmiany przechodzi: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go test -tags synctest ./lib/streamaggr/ ./app/vminsert/... ./app/vmagent/... -count=1`
- Vet i formatowanie są czyste: `PATH=$HOME/sdk/go1.27.4/bin:$PATH go vet ./app/vminsert/... ./app/vmagent/...` i `gofmt -l -s app lib/streamaggr` zwraca pustą listę
- CHANGELOG zawiera wpis: `sed -n '/^## tip/,/^## \[/p' docs/victoriametrics/changelog/CHANGELOG.md | grep -n "keep_metric_names"` zwraca linię (sekcja `## tip`; dziś 0 trafień)

#### Manual Verification:

- Smoke test single-node:
  - config z `keep_metric_names: true` + `-streamAggr.keepInput` → proces kończy start z błędem o `keep_metric_names`;
  - bez `-streamAggr.keepInput` startuje poprawnie;
  - podmiana configu na niedozwolony i SIGHUP → błąd reloadu w logu, poprzedni config dalej działa;
  - `-dryRun` z tym configiem i `-streamAggr.keepInput` → niezerowy kod wyjścia i błąd o `keep_metric_names`; bez `-streamAggr.keepInput` → kod 0.
- `make check-all` (z `golangci-lint`) przechodzi lokalnie albo w CI na PR
- Przegląd całości: 7 commitów, każdy z jednym celem; na tymczasowej gałęzi `git revert` faz 7, 5, 4 w tej kolejności przechodzi bez konfliktów (CHANGELOG, kod i testy)

**Implementation Note**: Po przejściu weryfikacji automatycznej zatrzymaj się na ręczne potwierdzenie przed scaleniem.

---

## Testing Strategy

### Unit Tests:

- `lib/streamaggr/input_filter_test.go`: tabela prawdy `FilterInput` dla 4 kombinacji, kolejność zachowana, ogon wyzerowany, pusty input, `keep && !drop` zwraca `src` bez zmian. `InputFilterRequired` dla 4 kombinacji.
- `app/vminsert/common/streamaggr_test.go`:
  - 4 kombinacje z configiem aggr;
  - 4 kombinacje „sam dedup”;
  - walidacja N3 w stanie wyłączonym i włączonym.
- `app/vmagent/remotewrite/remotewrite_test.go`: nowy test globalnego `TryPush` (4 kombinacje i sam dedup) oraz istniejący `TestRemoteWriteContext_TryPushTimeSeries` bez zmian.

### Integration Tests:

- Brak nowych apptestów (zakres wąski; żaden apptest nie używa `-streamAggr`). Ścieżkę end-to-end pokrywają ręczne smoke testy single-node.

### Manual Testing Steps:

1. Faza 4: single-node z keep+drop. Eksport pokazuje tylko surowe `env="dev"`.
2. Faza 5: single-node z samym dedupem + keepInput. Eksport pokazuje tylko próbki zdeduplikowane.
3. Faza 7: start z `keep_metric_names` + keepInput kończy się błędem, a SIGHUP z takim configiem jest odrzucony.

## Performance Considerations

Bez istotnego wpływu. `FilterInput` wykonuje tę samą pojedynczą pętlę co dzisiejsze helpery. Generyk jest instancjonowany dla dwóch typów elementu. Optymalizacja „nie kopiuj, gdy filtr nic nie usuwa” w vmagent per URL zostaje zachowana dzięki `InputFilterRequired`.

## Migration Notes

Nie ma migracji danych. Zmiany zachowania dotyczą tylko konfiguracji single-node i są ogłoszone w Update Notes:

- keep+drop zostawia teraz tylko dopasowane wejście;
- sam dedup + keepInput nie zapisuje już surowych próbek obok zdeduplikowanych;
- `keep_metric_names` + keepInput blokuje start.

Rollback to `git revert` odpowiednich commitów w odwrotnej kolejności (7 → 5 → 4); wycofanie pojedynczej fazy poza tą kolejnością wymaga ręcznego rozwiązania konfliktów i przenumerowania Update Notes (patrz „Implementation Approach”).

## References

- Research: `context/changes/refactor-opportunities/research.md` (sekcje C2, #1 rankingu, N3, N4, N7)
- Źródło problemu: `context/changes/remote-write-flow/research.md` (TD2, V24)
- Filtr vminsert: `app/vminsert/common/insert_ctx.go:275-319`
- Opcje i dedup vminsert: `app/vminsert/common/streamaggr.go:58-66,241-246`
- Filtry vmagent: `app/vmagent/remotewrite/remotewrite.go:526-540,1144-1218`
- Kontrakt `matchIdxs`, `Options.KeepInput`, walidacja: `lib/streamaggr/streamaggr.go:155-158,403-425,609-612`
- Wzorzec testu: `app/vmagent/remotewrite/remotewrite_test.go:65-209`
- Opublikowana semantyka: `docs/victoriametrics/stream-aggregation/configuration.md:30-39,144`, `docs/victoriametrics/changelog/CHANGELOG_2025.md:129`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Testy charakteryzujące vminsert (keep/drop, sam dedup, walidacja N3)

#### Automated

- [ ] 1.1 Testy pakietu vminsert przechodzą
- [ ] 1.2 Vet pakietu przechodzi
- [ ] 1.3 Formatowanie jest czyste
- [ ] 1.4 Commit fazy zmienia wyłącznie pliki app/vminsert/common/*_test.go

#### Manual

- [ ] 1.5 Oczekiwania testu zgadzają się z kolumną „vminsert zapisuje”, przypadki niezgodne z docs mają komentarz
- [ ] 1.6 Test liczy tylko surowe wejście i przywraca cały stan globalny

### Phase 2: Test charakteryzujący globalnego TryPush w vmagent

#### Automated

- [ ] 2.1 Testy pakietu przechodzą
- [ ] 2.2 Vet pakietu przechodzi
- [ ] 2.3 Formatowanie jest czyste
- [ ] 2.4 Commit fazy zmienia wyłącznie app/vmagent/remotewrite/remotewrite_test.go

#### Manual

- [ ] 2.5 Oczekiwania testu zgadzają się z kolumną „vmagent wysyła”
- [ ] 2.6 Test nie zostawia katalogu fastqueue w drzewie roboczym

### Phase 3: Funkcja polityki w lib/streamaggr i przepięcie vmagent (bez zmiany zachowania)

#### Automated

- [ ] 3.1 Testy polityki przechodzą
- [ ] 3.2 Testy vmagent przechodzą bez zmiany plików testowych
- [ ] 3.3 Stare helpery zniknęły
- [ ] 3.4 Vet przechodzi
- [ ] 3.5 Formatowanie jest czyste

#### Manual

- [ ] 3.6 Przegląd diffu remotewrite.go: logika 1:1, kopia per URL zachowana
- [ ] 3.7 Komentarz FilterInput zgadza się z docs

### Phase 4: vminsert używa polityki (keep+drop → tylko dopasowane)

#### Automated

- [ ] 4.1 Testy vminsert przechodzą
- [ ] 4.2 Stary filtr zniknął
- [ ] 4.3 Testy polityki i vmagent nadal przechodzą
- [ ] 4.4 Vet i formatowanie są czyste
- [ ] 4.5 CHANGELOG zawiera wpis

#### Manual

- [ ] 4.6 Smoke test single-node z keep+drop
- [ ] 4.7 Treść BUGFIX i Update Note jest zrozumiała dla operatora

### Phase 5: N4 — sam dedup w vminsert zawsze odrzuca surowe wejście

#### Automated

- [ ] 5.1 Testy vminsert przechodzą
- [ ] 5.2 Vet i formatowanie są czyste
- [ ] 5.3 CHANGELOG zawiera wpis o dedup

#### Manual

- [ ] 5.4 Smoke test single-node z samym dedupem + keepInput
- [ ] 5.5 Treść BUGFIX i Update Note jest zrozumiała dla operatora

### Phase 6: N3 — walidacja keepInput w vminsert dodana jako wyłączona

#### Automated

- [ ] 6.1 Testy vminsert przechodzą
- [ ] 6.2 Przełącznik jest domyślnie wyłączony
- [ ] 6.3 Przełącznik nie jest flagą CLI
- [ ] 6.4 Vet i formatowanie są czyste

#### Manual

- [ ] 6.5 Przegląd diffu: brak wpisu w CHANGELOG, domyślne opcje bez zmian
- [ ] 6.6 Smoke test: single-node z keep_metric_names + keepInput nadal startuje

### Phase 7: N3 — włączenie walidacji keepInput w vminsert

#### Automated

- [ ] 7.1 Testy vminsert przechodzą
- [ ] 7.2 Przełącznik jest włączony
- [ ] 7.3 Pełny zestaw pakietów zmiany przechodzi
- [ ] 7.4 Vet i formatowanie są czyste
- [ ] 7.5 CHANGELOG zawiera wpis

#### Manual

- [ ] 7.6 Smoke test single-node: start z błędem, start bez keepInput, SIGHUP odrzucony, -dryRun z błędem
- [ ] 7.7 make check-all (z golangci-lint) przechodzi lokalnie albo w CI
- [ ] 7.8 Przegląd całości: 7 commitów, rewert faz 7 → 5 → 4 bez konfliktów
