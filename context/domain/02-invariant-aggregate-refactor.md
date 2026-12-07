---
title: "Niezmiennik #1 i agregat-strażnik: zakres widoczności odczytu (VisibilityScope)"
created: 2026-12-06
type: refactor-plan
repo_root: /home/gpietrusza/workspace/10x-devs/module-4/VictoriaMetrics
head: f92dc7dea
inputs: context/domain/01-domain-distillation.md, context/domain/glossary.md, context/domain/evidence/3-code-rules-query-access.md
status: proposal (kod produkcyjny nie był zmieniany)
---

# Niezmiennik #1 i agregat-strażnik: zakres widoczności odczytu

Konwencja: `vm/` = `docs/victoriametrics/`. Każde `plik:linia` w tym dokumencie zostało sprawdzone (`sed -n`/`grep -n`) na `HEAD f92dc7dea`. Gdzie wniosek nie wynika wprost z kodu, stoi przy nim **(inference)**.

---

## Krok 0 — Kontekst

### Dokumenty wymagań

- **Brak `prd.md` i `tech-stack.md`.** `context/foundation/` zawiera tylko `README.md`. Wizję produktu biorę więc z `README.md`:
  - „VictoriaMetrics is a fast, cost-effective, and scalable solution for monitoring and managing time series data” (`README.md:17`);
  - „Supports both PromQL and the more performant MetricsQL” (`README.md:42`);
  - „Global query view” (`README.md:44`).
- Reguły biznesowe pochodzą z dokumentacji użytkownika (`docs/victoriametrics/**`) i z CHANGELOG. Mapę domeny, języka i niezmienników zbudowała już `context/domain/01-domain-distillation.md`. Ten dokument z niej korzysta, ale ranking i wybór robi od nowa, na trzech osiach z zadania.

### Stack i warstwy, w których żyje logika biznesowa

Go, monorepo z binariami w `app/` i bibliotekami w `lib/`. Testy: `make test` = `go test -tags 'synctest' ./lib/... ./app/...` (`Makefile:491-492`), integracyjne `make apptest` (`Makefile:513-515`). Ścieżka odczytu w single-node:

| warstwa | rola | gdzie |
|---|---|---|
| **Klient zaufany (proxy)** | vmauth/vmgateway wstrzykują `extra_label`/`extra_filters` i odrzucają kolidujące argumenty klienta | `app/vmauth/target_url.go:36-45`; `vm/vmauth.md:1487` |
| **Routing HTTP** | `RequestHandler` mapuje ścieżki na handlery | `app/vmselect/main.go` (np. `:212`, `:239`, `:348`, `:443`) |
| **Handlery API** | parsują wejście i budują zapytanie | `app/vmselect/prometheus/prometheus.go`, `app/vmselect/graphite/*.go`, `app/vmselect/stats/stats.go` |
| **Parsowanie zakresu** | `GetExtraTagFilters`, `JoinTagFilterss` | `app/vmselect/searchutil/searchutil.go:173`, `:281` |
| **Silnik zapytań** | `EvalConfig`, cache wyników | `app/vmselect/promql/eval.go:145-153`, `rollup_result_cache.go` |
| **Fasada magazynu („repozytorium”)** | `netstorage.*` → `vmstorage.VMSelectAPI` | `app/vmselect/netstorage/netstorage.go`; interfejs `lib/vmselectapi/api.go:13` |
| **Magazyn** | `lib/storage` (IndexDB, partycje) | `lib/storage/*.go` |

W tej ścieżce nie ma bazy relacyjnej ani transakcji. Odpowiednikiem „klienta/UI jako jedynego strażnika” jest **proxy uwierzytelniające**. Dokumentacja wprost przerzuca na nie egzekucję: „It is expected that the `extra_label` query args are automatically set by auth proxy sitting in front of VictoriaMetrics” (`vm/README.md:471`).

---

## Krok 1 — Niezmienniki biznesowe

| id | niezmiennik (zawsze prawdziwe) | źródło w dokumentach | źródło w kodzie |
|---|---|---|---|
| INV-01 | **Zakres widoczności:** odczyt z `extra_label`/`extra_filters` zwraca wyłącznie dane serii pasujących do tych filtrów; dodatkowe argumenty mogą zakres tylko **zawęzić**. | „This functionality can be used for limiting the scope of time series visible to the given tenant.” (`vm/README.md:470`, `:476-477`); „additional args can only narrow down the set of visible time series” (`vm/changelog/CHANGELOG.md:37`, wpis SECURITY z GHSA) | `searchutil.go:157-173` (komentarz „can only narrow down”); merge `:218` |
| INV-02 | **Limit usuwania:** jedno wywołanie delete usuwa najwyżej `-search.maxDeleteSeries` serii, a po przekroczeniu nie usuwa nic. | `vm/README.md:1226` | komentarz `lib/storage/storage.go:1369-1370`; flaga `app/vmselect/prometheus/prometheus.go:57` |
| INV-03 | Seria może być usunięta tylko w całości, nie fragmentem czasu. | `vm/README.md:685` | `app/vmselect/prometheus/prometheus.go:552-554` |
| INV-04 | Okno przyjmowania próbek: nic sprzed retencji / `-maxBackfillAge`, nic po `now+2d`. | `vm/README.md:1590` | `lib/storage/storage.go:1904` |
| INV-05 | Retencja ≥ 1 dzień. | `vm/README.md:1567` | `app/vmstorage/main.go:141-144` (`logger.Fatalf`) |
| INV-06 | Tryb indeksu (`-disablePerDayIndex`) nie zmienia się przez całe życie wdrożenia. | `vm/README.md:1548`; `vm/changelog/CHANGELOG.md:33` | flaga `app/vmstorage/main.go:98`, przekazanie `:162`; brak strażnika |
| INV-07 | Readonly: magazyn przestaje przyjmować nowe dane. | (01-distillation R-10) | `app/vmstorage/vmstorage.go:134`; bez sprawdzenia w `DeleteSeries` `:433` i `RegisterMetricNames` `:453` |
| INV-08 | Limity kształtu serii (liczba/długość etykiet): seria spoza limitów jest odrzucana. | (01-distillation R-04, `vm/changelog/CHANGELOG_2024.md:36`) | omija zabbixconnector `app/vminsert/zabbixconnector/request_handler.go:59` |
| INV-09 | Limiter kardynalności: po przekroczeniu próbki **nowych** serii są odrzucane. | `vm/README.md:2178` | `lib/storage/storage.go:2120` |
| INV-10 | keepInput+dropInput → zapisywane są tylko próbki dopasowane do agregacji. | (01-distillation R-15) | vminsert `app/vminsert/common/insert_ctx.go:280-283` sprawdza tylko `keepInput` |

---

## Krok 2 — Klasyfikacja i wybór #1

Osie:
- **(a) rdzeniowość:** 3 = bezpośrednio realizuje obietnicę z `README.md:17/42/44`, 1 = wspiera;
- **(b) rozsmarowanie:** liczba plików i warstw, w których reguła żyje;
- **(c) egzekucja:** enforced / declared / violable / contradicted / ignored.

| id | (a) | (b) pliki / warstwy | (c) | uwagi |
|---|---|---|---|---|
| **INV-01** | **3**: Core (zapytania); jedyna izolacja tenantów w single-node; naruszenia producent łata jako advisory bezpieczeństwa (`vm/changelog/CHANGELOG.md:37`) | **≥ 12 plików / 6 warstw**: proxy, routing, 3 rodziny handlerów, searchutil, promql (2 pola + cache), netstorage, interfejs vmselectapi | **violable**: każdy handler musi sam pamiętać o `GetExtraTagFilters`; 9 tras odczytu ją pomija (Krok 3) | brak awarii: naruszenie jest ciche (fail-open) |
| INV-02 | 3: Core (usuwanie) | 5 plików / 3 warstwy | **contradicted**: limit per partycja, nie per wywołanie | operacja admina chroniona auth key + CSRF; **treść reguły sporna** (01-distillation Q-01), więc nie ma czego jeszcze strzec |
| INV-03 | 3 | 1 plik | enforced | — |
| INV-04 | 3 | 2 pliki / 1 warstwa | enforced | — |
| INV-05 | 2 | 1 plik | enforced (fatal) | — |
| INV-06 | 3 | 2 pliki / 1 warstwa | ignored | naprawa to marker w katalogu danych, nie agregat; mała powierzchnia |
| INV-07 | 2 | 1 plik | declared | dotyczy tylko zapisów indeksu przy pełnym dysku |
| INV-08 | 2: Supporting (ingestion) | wiele handlerów protokołów | declared | wysoki zasięg, ale skutek to nadmiar danych, nie ich ujawnienie |
| INV-09 | 3 | 1 plik | enforced | — |
| INV-10 | 1: Supporting | 3 pliki | contradicted | już zaplanowane w `context/changes/refactor-opportunities/plan.md` |

### Wybór: INV-01, zakres widoczności odczytu

Uzasadnienie:

1. **Najbardziej rdzeniowy.** Zapytania to połowa rdzenia (`README.md:42,44`). Ten niezmiennik decyduje, *czyje* dane zapytanie widzi. W single-node to jedyny mechanizm izolacji („limiting the scope of time series visible to the given tenant”, `vm/README.md:470`). Producent traktuje jego naruszenia jako luki bezpieczeństwa (GHSA w `vm/changelog/CHANGELOG.md:37`).
2. **Najsłabiej egzekwowany wśród reguł Core.** Ma dziś trzy cechy, które razem dają najgorszy profil:
   - nie ma jednego miejsca egzekucji: każdy handler opcjonalnie woła helper;
   - wartość „brak filtrów” (`nil`) znaczy jednocześnie „nieograniczony zakres” i „zapomniałem nałożyć zakres”, więc pomyłka jest niewidoczna dla kompilatora i testów;
   - naruszenie jest ciche: zamiast błędu zwracane są dane całej bazy.
3. **Najbardziej rozsmarowany.** Reguła żyje w dokumentacji, w proxy, w 12+ plikach i w 6 warstwach (Krok 3). Zakres jest nawet kopiowany do dwóch pól `EvalConfig`, które trzeba trzymać w zgodzie ręcznie.
4. **Da się go strzec od razu.** INV-02 jest równie rdzeniowy i sprzeczny, ale najpierw właściciel musi rozstrzygnąć, *jaka* jest reguła (Q-01). Treść INV-01 jest jednoznaczna i potwierdzona przez CHANGELOG. Brakuje tylko egzekucji.

---

## Krok 3 — Diagnoza INV-01

### 3.1 Gdzie dziś żyje reguła

**Dokumenty (deklaracja):**
- `vm/README.md:470` i `:476-477`: zakres widoczności dla tenanta;
- `vm/README.md:471`: egzekucję przejmuje proxy;
- `vm/changelog/CHANGELOG.md:37`: „can only narrow down”;
- `vm/changelog/CHANGELOG.md:238`: puste wartości `extra_*` są ignorowane, żeby proxy mogło wyczyścić argument klienta;
- `vm/vmauth.md:878-885`: przykład „adds `extra_label` to **all the requests**” do single-node, czyli bez ograniczenia ścieżek;
- `vm/vmauth.md:1487`: kolidujące argumenty klienta są odrzucane „for security”.

**Proxy (klient zaufany):** `app/vmauth/target_url.go:36-45`. Odrzuca argument klienta, który koliduje z `url_prefix` („Skip clashed client query params for security reasons”). Proxy pilnuje więc, *jakie* filtry dotrą do vmselect, ale nie może pilnować, *czy vmselect je zastosuje*.

**Parsowanie zakresu:** `app/vmselect/searchutil/searchutil.go`
- `:173` `GetExtraTagFilters(r) ([][]storage.TagFilter, error)`: typ zwracany to goła lista. `nil` = „wszystko widoczne”;
- `:176-183`: argument z URL ma pierwszeństwo przed formularzem („in order to simplify security enforcement policy”);
- `:172`, `:185-187`: puste wartości są pomijane (#11618, celowo);
- `:218`: merge AND;
- `:233-236` `removeImpossibleTagFilterss`: „an empty result means "no filters", e.g. "match all the time series"”. Kod sam przyznaje, że pusta lista oznacza pełną widoczność;
- `:281-297` `JoinTagFilterss`: przy `len(etfs) == 0` zwraca `src` bez zmian.

**Macierz tras odczytu** (`app/vmselect/main.go`):

| trasa | handler | jak (nie) stosuje zakresu | status |
|---|---|---|---|
| `/api/v1/query` | `prometheus.go:814` | `GetExtraTagFilters` `:843` → `EvalConfig.EnforcedTagFilterss` `:935` i `CacheTagFilters` `:936` → join `promql/eval.go:1824` → `NewSearchQuery` `:1834`; szybka ścieżka selektora `:866` | enforced |
| `/api/v1/query_range` | `prometheus.go:981` | `:1005` → `:1048-1049` → `eval.go:1824` | enforced |
| `/api/v1/export*`, `/federate`, `/api/v1/status/tsdb`, `/api/v1/admin/tsdb/delete_series` | `prometheus.go:128,193,287,349,542,619` | `getCommonParams` `:1291` → `getCommonParamsInternal` `:1295` → join `:1322-1332` (zawsze, bo `isLabelsAPI=false`) → `NewSearchQuery` `:148,210,297,446,555,660` | enforced |
| `/api/v1/series`, `/api/v1/labels`, `/api/v1/label/*/values` | `prometheus.go:771,681,572` | `getCommonParamsForLabelsAPI` `:1271-1272` → **warunek** `:1322`: `if len(filterss) > 0 \|\| !isLabelsAPI \|\| !*ignoreExtraFiltersAtLabelsAPI` | **niespójnie**: flaga `-search.ignoreExtraFiltersAtLabelsAPI` (`:66-69`: „superfluous labels or series could be returned”) wyłącza zakres dla labels API bez `match[]` |
| `/render` | `graphite/render_api.go:27` | `:91` → `etfs` w `evalConfig` `:108` → join `graphite/eval.go:175-176` | enforced |
| `/tags/findSeries`, `/tags/autoComplete/{tags,values}`, `/tags/delSeries` | `graphite/tags_api.go:347,263,171,33` | `:356`, `:275`, `:187`, `:39`; szybka ścieżka bez zakresu tylko przy `len(etfs) == 0` (`:194-199`, `:281-287`); osobny helper `joinTagFilterss` `:538-540` | enforced (warunkowo, poprawnie) |
| **`/tags`** | `graphite/tags_api.go:457` | `netstorage.GraphiteTags(ctx, nil, …)` `:466` → `NewSearchQuery(0, 0, nil, 0)` `netstorage.go:819` | **NIE**: magazyn umie filtrować, handler nie podaje zakresu |
| **`/tags/<tag>`** | `graphite/tags_api.go:424` (routing `main.go:200-203`) | `GraphiteTagValues` `:433` → `netstorage.go:902` `nil` | **NIE**: jak wyżej |
| **`/metrics/index.json`** | `graphite/metrics_api.go:205` | `NewSearchQuery(0, math.MaxInt64, nil, 0)` `:210` | **NIE**: jak wyżej |
| **`/metrics/find`, `/metrics/expand`** | `graphite/metrics_api.go:27,123` | `metricsFind` `:82,160` → `netstorage.TagValueSuffixes` `:233,253` → `VMSelectAPI.TagValueSuffixes(…, accountID, projectID, tr, …)` `lib/vmselectapi/api.go:26` | **NIE**: API magazynu **nie ma** parametru filtra |
| **`/api/v1/series/count`** | `prometheus.go:747` | `netstorage.SeriesCount(ctx, nil)` `:752` → `VMSelectAPI.SeriesCount(ctx, qt, 0, 0)` `netstorage.go:959`; sygnatura `api.go:32` | **NIE**: API bez filtra |
| **`/api/v1/metadata`** | `prometheus.go:714` | `GetMetricsMetadata` `:728` → `GetMetadataRecords(ctx, qt, nil, …)` `netstorage.go:877`; `api.go:53` przyjmuje tylko `TenantToken` | **NIE**: API bez filtra serii |
| **`/api/v1/status/metric_names_stats`** | `stats/stats.go:16` | `netstorage.GetMetricNamesStats` `:48` → `GetMetricNamesUsageStats(ctx, qt, nil, …)` `netstorage.go:1298`; `api.go:47` | **NIE**: API bez filtra |
| `/api/v1/status/active_queries`, `/top_queries` | `main.go:557-562` | zwraca tekst zapytań wszystkich klientów (`promql/active_queries.go:28`) | poza zakresem serii; ujawnia selektory innych tenantów **(inference)** → Q-V6 |

Razem **8 tras** omija zakres bezwarunkowo, a labels API **warunkowo**, przez flagę.

**Silnik zapytań: zakres w dwóch kopiach.** `promql/eval.go:145-153` ma `EnforcedTagFilterss` (filtrowanie) i `CacheTagFilters` (klucz cache, `rollup_result_cache.go:298`, `:562-568`). Oba pola są ustawiane ręcznie na tę samą wartość (`prometheus.go:935-936`, `:1048-1049`) i kopiowane osobno (`eval.go:181-182`). Gdy przyszły wywołujący ustawi tylko pierwsze pole, cache wyników zacznie się dzielić między zakresami **(inference)**.

### 3.2 Wnioski diagnostyczne

| pytanie z zadania | odpowiedź |
|---|---|
| Które warstwy nie egzekwują? | **Fasada magazynu (`netstorage`) i interfejs `VMSelectAPI`** przyjmują `nil` jako poprawny argument i nie wiedzą o zakresie. Robią to cztery funkcje (`GraphiteTags`, `GraphiteTagValues`, `SeriesCount`, `GetMetricsMetadata`, `netstorage.go:813,893,953,873`) i dwie gałęzie (`TagValueSuffixes` `:922`, `GetMetricNamesStats` `:1295`). Warstwa routingu (`main.go`) też niczego nie wymusza. |
| Gdzie niespójnie? | Labels API (flaga, `prometheus.go:1322`). Dwa helpery join (`searchutil.go:281`, `tags_api.go:538`). Dwie kopie zakresu w `EvalConfig`. Szybkie ścieżki Graphite są strzeżone warunkiem `len(etfs) == 0` w autocomplete (`tags_api.go:194`, `:281`), ale nie w `/tags` i `/tags/<tag>` (`:466`, `:433`). |
| Gdzie klient jest jedynym strażnikiem? | Na 8 trasach z macierzy jedyną ochroną jest to, że proxy **zablokuje ścieżkę** (url_map). Udokumentowana konfiguracja proxy przepuszcza jednak wszystkie ścieżki (`vm/vmauth.md:878-885`). Proxy z kolei nie może sprawdzić, czy backend zastosował filtr. |
| Gdzie błąd jest „połykany”? | Nie ma tu klasycznego `log-and-continue`. Jest coś gorszego: **brak zakresu nie jest błędem**. `nil` jest poprawną wartością oznaczającą „wszystko” (`searchutil.go:233-236`, `:284-286`). Operacja, której nie da się ograniczyć (`SeriesCount`, `TagValueSuffixes`), wykonuje się na całej bazie, zamiast odmówić. To fail-open. |

---

## Krok 4 — Projekt agregatu-strażnika

### 4.1 Model

- **Agregat (root): `visibility.Scope`.** Zbiór serii, które jeden request odczytu może zobaczyć. Niezmienny po utworzeniu. To **jedyne** miejsce, które:
  - parsuje `extra_label`/`extra_filters`;
  - buduje zapytanie do magazynu;
  - decyduje, czy operację da się wykonać w tym zakresie.
- **Stany (jawne, zamiast `nil`):**
  - `Unrestricted`: request bez argumentów `extra_*`;
  - `Restricted(filterSets)`: co najmniej jeden zestaw filtrów;
  - `Restricted` z samymi niemożliwymi zestawami (dziś `removeImpossibleTagFilterss` zwraca pierwszy z nich): zostaje `Restricted` i nadal nic nie pasuje. Nigdy nie degraduje się do `Unrestricted`.
- **Value object `visibility.ScopedQuery`.** `storage.SearchQuery`, którego nie da się zbudować poza pakietem `visibility` (nieeksportowane pole). Funkcje odczytu `netstorage` przyjmują **wyłącznie** `*ScopedQuery`.
- **Repozytorium: `netstorage` jako `ScopedReader`.** Każda funkcja odczytu dostaje `*Scope` albo `*ScopedQuery`. Wariantu z `nil` nie ma.
- **Granica atomowości = request.** Transakcji bazodanowych tu nie ma. Odpowiednikiem „jednej transakcji” jest reguła: `Scope` powstaje **raz**, przed pierwszym dostępem do magazynu, a wszystkie odczyty w tym requeście dostają **ten sam** obiekt. Dotyczy to też operacji wieloetapowych:
  - `metricsFind` z rekurencją (`metrics_api.go:267`, `:291`);
  - render Graphite (`graphite/eval.go:175`);
  - podzapytania PromQL;
  - metadata z filtrem po nazwach (4.4).

  Zakresu nie da się poszerzyć w trakcie requestu, bo nie ma metody, która by to robiła.

Nazwa jest zgodna z językiem domeny: w `context/domain/glossary.md:56` termin to już „visibility scope”.

### 4.2 Błędy domenowe

```go
package visibility // app/vmselect/visibility

var (
    // ErrInvalidScope: extra_label/extra_filters nie dają się sparsować albo dają > 1000 zestawów.
    ErrInvalidScope = errors.New("invalid visibility scope")
    // ErrScopeNotEnforceable: operacji nie da się ograniczyć do zakresu, więc jest odrzucana.
    ErrScopeNotEnforceable = errors.New("operation cannot be restricted to the visibility scope")
)

type Operation string

const (
    OpSeriesCount      Operation = "series_count"       // /api/v1/series/count
    OpMetricNamesStats Operation = "metric_names_stats" // /api/v1/status/metric_names_stats
    OpTagValueSuffixes Operation = "tag_value_suffixes" // /metrics/find, /metrics/expand
    OpMetadata         Operation = "metadata"           // /api/v1/metadata (do decyzji Q-V2)
)

// NotEnforceableError wraps ErrScopeNotEnforceable; errors.Is(err, ErrScopeNotEnforceable) == true.
type NotEnforceableError struct{ Op Operation }
```

### 4.3 Root i jego metody (sygnatury + pseudokod)

```go
type Policy struct {
    // Jedyny udokumentowany wyjątek (dziś -search.ignoreExtraFiltersAtLabelsAPI).
    // Ustalany przy starcie, nie per request. Zob. Q-V3.
    LabelsAPIMayIgnoreScope bool
}

type Scope struct {
    restricted bool
    filterss   [][]storage.TagFilter // głęboka kopia; len > 0 <=> restricted
    policy     Policy
}

// FromRequest to jedyny konstruktor dla ruchu HTTP. Zastępuje searchutil.GetExtraTagFilters.
func FromRequest(r *http.Request, p Policy) (*Scope, error) {
    etfs, err := parseExtraFilters(r) // dzisiejsza logika searchutil.go:173-225, przeniesiona bez zmian:
                                      // URL > form, puste wartości pomijane (#11618), merge AND, limit 1000
    if err != nil {
        return nil, fmt.Errorf("%w: %w", ErrInvalidScope, err)
    }
    if len(etfs) == 0 {
        return &Scope{policy: p}, nil // Unrestricted: jawny stan, nie nil
    }
    return &Scope{restricted: true, filterss: deepCopy(etfs), policy: p}, nil
}

func (s *Scope) IsRestricted() bool

// Query buduje zapytanie zawężone do zakresu. Precondition: s != nil (panic "BUG:" — błąd programisty).
// Postcondition: przy restricted KAŻDY zwrócony zestaw zawiera wszystkie filtry jednego z s.filterss.
func (s *Scope) Query(start, end int64, user [][]storage.TagFilter, maxMetrics int) *ScopedQuery {
    if s == nil {
        logger.Panicf("BUG: visibility scope must be resolved before any storage read")
    }
    tfss := user
    if s.restricted {
        tfss = join(user, s.filterss) // len(user)==0 -> s.filterss; nigdy "match all"
    }
    return &ScopedQuery{sq: storage.NewSearchQuery(start, end, tfss, maxMetrics)}
}

// QueryForLabelsAPI: jedyne miejsce, gdzie wyjątek z Policy może zadziałać, i to jawnie.
func (s *Scope) QueryForLabelsAPI(start, end int64, user [][]storage.TagFilter, maxMetrics int) *ScopedQuery {
    if s.restricted && len(user) == 0 && s.policy.LabelsAPIMayIgnoreScope {
        scopeWidenedTotal.Inc() // vm_visibility_scope_widened_total: operator wybrał to świadomie
        return &ScopedQuery{sq: storage.NewSearchQuery(start, end, nil, maxMetrics)}
    }
    return s.Query(start, end, user, maxMetrics)
}

// Require zatrzymuje operację, której magazyn nie umie ograniczyć. Fail-fast, bez cichego wyniku.
func (s *Scope) Require(op Operation) error {
    if !s.restricted {
        return nil
    }
    scopeRejectedTotal(op).Inc() // vm_visibility_scope_rejected_total{op}: obserwowalność, nie kontynuacja
    return &NotEnforceableError{Op: op}
}

// CacheKey zastępuje EvalConfig.CacheTagFilters: klucz cache wynika z zakresu, nie z drugiej kopii.
func (s *Scope) CacheKey(dst []byte) []byte

// Brak metod Widen/Set/Merge-OR: zakresu nie da się poszerzyć.
```

```go
type ScopedQuery struct{ sq *storage.SearchQuery } // pole nieeksportowane: poza pakietem nie da się go zbudować
func (q *ScopedQuery) SearchQuery() *storage.SearchQuery // tylko dla netstorage
```

### 4.4 Repozytorium (`netstorage` jako ScopedReader)

Zmiana sygnatur. To one wymuszają niezmiennik w kompilatorze:

| dziś | po zmianie | zachowanie przy `Restricted` |
|---|---|---|
| `ProcessSearchQuery(ctx, qt, sq *storage.SearchQuery)` | `(ctx, qt, q *visibility.ScopedQuery)` | filtrowane (bez zmian) |
| `LabelNames`, `LabelValues`, `SearchMetricNames`, `TSDBStatus`, `ExportBlocks`, `DeleteSeries` | j.w. | filtrowane (bez zmian) |
| `GraphiteTags(ctx, qt, filter, limit)` `:813` | `(ctx, qt, scope *Scope, filter, limit)` → `LabelNames(scope.Query(0, 0, nil, 0))` | **filtrowane** (zmiana) |
| `GraphiteTagValues(…)` `:893` | j.w. → `LabelValues(…, scope.Query(…))` | **filtrowane** (zmiana) |
| `SeriesCount(ctx, qt)` `:953` | `(ctx, qt, scope)`: `if err := scope.Require(OpSeriesCount); err != nil { return 0, err }` | **403** |
| `TagValueSuffixes(…)` `:922` | `(ctx, qt, scope, …)`: `scope.Require(OpTagValueSuffixes)` | **403** |
| `GetMetricNamesStats(…)` `:1295` | `(ctx, qt, scope, …)`: `scope.Require(OpMetricNamesStats)` | **403** |
| `GetMetricsMetadata(…)` `:873` | `(ctx, qt, scope, …)`: wariant A (zalecany): `names := LabelValues("__name__", scope.Query(now-1d, now, nil, 0))`, potem filtr wierszy po `MetricFamilyName ∈ names`; wariant B: `scope.Require(OpMetadata)` | **filtrowane** albo **403** (Q-V2) |

Wariant A dla metadanych to dwa odczyty pod **tym samym** `Scope`. Nazwa metryki może pojawić się między odczytami, ale wynik może być wtedy tylko węższy, nigdy szerszy. Taka rozbieżność jest bezpieczna (fail-closed).

**Silnik zapytań:** `promql.EvalConfig` dostaje jedno pole `Scope *visibility.Scope` w miejsce `EnforcedTagFilterss` i `CacheTagFilters` (`eval.go:145-153`):
- `eval.go:1824-1834` → `ec.Scope.Query(minTimestamp, ec.End, tfss, ec.MaxSeries)`;
- klucze cache (`rollup_result_cache.go:235,266,274,298,320,426`) → `ec.Scope.CacheKey(...)`.

Analogicznie `graphite.evalConfig.etfs` (`render_api.go:108`, `graphite/eval.go:39`) → `scope`.

### 4.5 Cienkie API

Schemat każdego handlera odczytu: **parse → `visibility.FromRequest` → metoda agregatu/repozytorium → mapowanie błędu.**

```go
// Mapowanie błędów domenowych na HTTP (jedno miejsce, app/vmselect/visibility/http.go).
func HTTPError(err error) error {
    switch {
    case errors.Is(err, ErrInvalidScope):
        return httpserver.InvalidParamError(err)                                         // 400
    case errors.Is(err, ErrScopeNotEnforceable):
        return &httpserver.ErrorWithStatusCode{Err: err, StatusCode: http.StatusForbidden} // 403
    }
    return err
}
```

`httpserver.SendError` i `SendPrometheusError` już honorują `ErrorWithStatusCode` przez `errors.As` (`lib/httpserver/httpserver.go:777-783`, `lib/httpserver/prometheus.go:20-26`). Zmiana routingu w `main.go` nie jest więc potrzebna.

Przykład before/after (`SeriesCountHandler`, `prometheus.go:747-752`):

```go
// BEFORE
n, err := netstorage.SeriesCount(ctx, nil)            // cała baza, niezależnie od extra_filters

// AFTER
scope, err := visibility.FromRequest(r, scopePolicy)
if err != nil { return visibility.HTTPError(err) }
n, err := netstorage.SeriesCount(ctx, nil, scope)     // Restricted -> NotEnforceableError
if err != nil { return visibility.HTTPError(err) }    // -> 403, zero danych
```

**Gdzie przenosi się egzekucja:** dziś na 8 trasach strzeże tylko proxy, i to wyłącznie blokadą ścieżki. Po zmianie strzeże serwer, a proxy robi tylko to, co mu zostaje: **dostarcza** zakres (`target_url.go:36-45`). Konfiguracja z `vm/vmauth.md:878-885`, która przepuszcza wszystkie ścieżki, staje się bezpieczna.

### 4.6 Strażnik architektury (żeby „jedyne miejsce” zostało jedynym)

Test w `app/vmselect/visibility/arch_test.go` parsuje (`go/parser`) nie-testowe pliki `app/vmselect/**` i kończy się błędem, gdy:
- `storage.NewSearchQuery(` występuje poza pakietem `visibility`;
- `searchutil.GetExtraTagFilters` lub `searchutil.JoinTagFilterss` jest wołany poza `visibility` (helpery zostają usunięte albo nieeksportowane).

Ręczna kontrola tym samym wzorcem: `ast-grep --lang go -p '$X := storage.NewSearchQuery($$$)' app/vmselect`. Wzorzec musi być instrukcją; samo wywołanie w Go niczego nie dopasuje.

---

## Krok 5 — Before/after, plan, testy

### 5.1 Before/after per miejsce reguły

| miejsce | before | after |
|---|---|---|
| `searchutil.go:173` `GetExtraTagFilters` | eksportowany helper, `nil` = wszystko | logika przeniesiona do `visibility.FromRequest`; helper usunięty |
| `searchutil.go:233-236` `removeImpossibleTagFilterss` | „empty result means match all” | stan `Restricted` nie może stać się `Unrestricted`; komentarz i zachowanie spójne |
| `searchutil.go:281` + `graphite/tags_api.go:538-540` | dwa helpery join | jeden prywatny `join` w `visibility` |
| `prometheus.go:1322-1332` | warunkowe dołączenie, flaga w środku parsowania | `scope.QueryForLabelsAPI`: wyjątek jawny, w agregacie, liczony metryką |
| `prometheus.go:843,935-936,1005,1048-1049` | `etfs` kopiowane do dwóch pól | `EvalConfig.Scope = scope` (jedno pole) |
| `promql/eval.go:1824,1834` + `rollup_result_cache.go:*` | join + `NewSearchQuery` + osobny klucz cache | `ec.Scope.Query(...)`, `ec.Scope.CacheKey(...)` |
| `graphite/render_api.go:91,108`, `graphite/eval.go:175-176` | `etfs` w `evalConfig` | `scope` w `evalConfig` |
| `graphite/tags_api.go:39,187,275,356` | `GetExtraTagFilters` + `joinTagFilterss` | `visibility.FromRequest` + `scope.Query` |
| `graphite/tags_api.go:433,466` (`/tags/<tag>`, `/tags`) | `nil` → cała baza | `scope` → filtrowane |
| `graphite/metrics_api.go:210` (`/metrics/index.json`) | `nil` → cała baza | `scope.Query(0, MaxInt64, nil, 0)` → filtrowane |
| `graphite/metrics_api.go:233,253` (`/metrics/find|expand`) | bez filtra | `Require(OpTagValueSuffixes)` → 403 przy restricted |
| `prometheus.go:752` (`/api/v1/series/count`) | `SeriesCount(ctx, nil)` | `Require(OpSeriesCount)` → 403 przy restricted |
| `prometheus.go:728` (`/api/v1/metadata`) | bez filtra | filtr po widocznych nazwach (A) albo 403 (B) |
| `stats/stats.go:48` (`metric_names_stats`) | bez filtra | `Require(OpMetricNamesStats)` → 403 przy restricted |
| `netstorage.go:813,873,893,922,953,1295` | przyjmują brak zakresu | wymagają `*Scope`/`*ScopedQuery` (kompilator) |
| `vm/README.md:465-479` | opis tylko dla query | lista tras: filtrowane / 403 przy zakresie |
| `vm/vmauth.md:878-885` | — | dopisek: backend sam egzekwuje zakres na wszystkich trasach odczytu |
| `app/vmauth/target_url.go:36-45` | strażnik dostarczenia zakresu | bez zmian |

Requesty **bez** `extra_*` (`Unrestricted`) zachowują się na każdej trasie tak samo jak dziś. Zmiana zachowania dotyczy tylko requestów z zakresem, i tylko tam, gdzie dziś zakres jest łamany.

### 5.2 Fazy refaktoru

Dyscyplina projektu: najpierw testy charakteryzujące, potem refaktor bez zmiany zachowania, potem zmiany zachowania pojedynczo, każda jako osobny, odwracalny commit z wpisem w CHANGELOG (`context/changes/refactor-opportunities/plan-brief.md`, wiersz „Kolejność”). Runner: `make test`, `make apptest`. Istniejące punkty zaczepienia:
- `TestGetExtraTagFilters` (`app/vmselect/searchutil/searchutil_test.go:16`);
- `apptest.QueryOpts.ExtraFilters/ExtraLabels` (`apptest/model.go:88-89`, `:125-126`);
- wzorzec testu `extra_filters` w `apptest/tests/multitenant_test.go:153`.

| faza | zakres | test-first? | zmiana zachowania | commit |
|---|---|---|---|---|
| **F0** | Test akceptacyjny w trybie „zapadki”: `apptest/tests/visibility_scope_test.go`. Zapisuje serie `team="a"` i `team="b"`, a potem odpytuje **każdą** trasę odczytu z `extra_filters={team="a"}`. Lista `knownBypass` zawiera dziś 8 tras (+ labels API z flagą); dla nich test **przypina obecny wyciek** (charakteryzacja). Dla pozostałych tras sprawdza, że w odpowiedzi nie ma śladu `team="b"`. | **tak** (sam jest testem) | nie | `test(vmselect): characterize visibility scope per read route` |
| **F1** | Pakiet `app/vmselect/visibility`: `Scope`, `ScopedQuery`, błędy, `FromRequest` (przeniesiona logika `GetExtraTagFilters`), `Query`, `QueryForLabelsAPI`, `Require`, `CacheKey`, `HTTPError`. Testy jednostkowe z 5.3 (U1–U14) piszemy **przed** implementacją. | **tak** | nie (kod nieużywany) | `feat(vmselect): add visibility.Scope aggregate` |
| **F2** | Przepięcie tras już egzekwujących na `Scope`: `EvalConfig.Scope`, `getCommonParamsInternal`, Graphite tags/render. Zmiana sygnatur `netstorage` na `*ScopedQuery`. `GetExtraTagFilters`, `JoinTagFilterss` i `joinTagFilterss` usunięte. Test architektury z 4.6. | test architektury tak; reszta to refaktor pod zielonym F0 i istniejącymi testami (`promql/eval_test.go`, `rollup_result_cache_test.go`, `exec_test.go`) | nie | `refactor(vmselect): route scoped reads through visibility.Scope` |
| **F3** | `/tags`, `/tags/<tag>`, `/metrics/index.json` → filtrowane. **Najpierw** usunąć je z `knownBypass` (czerwone), potem wpiąć `scope`. | **tak** | tak (tylko przy zakresie) | `fix(vmselect): apply visibility scope to graphite tags and metrics index` + CHANGELOG `SECURITY` |
| **F4** | `/api/v1/series/count`, `/metric_names_stats`, `/metrics/find`, `/metrics/expand` → `Require` → 403 przy zakresie. Najpierw czerwony test (oczekiwane 403 i zero danych). | **tak** | tak | `fix(vmselect): reject unscopable reads under visibility scope` + CHANGELOG `SECURITY` + Update Note (klienci z zakresem dostaną 403) |
| **F5** | `/api/v1/metadata` wg Q-V2 (A: filtr, B: 403). | **tak** | tak | osobny commit + CHANGELOG |
| **F6** | `-search.ignoreExtraFiltersAtLabelsAPI` → `Policy.LabelsAPIMayIgnoreScope`, metryka `vm_visibility_scope_widened_total`, ostrzeżenie przy starcie, jeśli flaga jest włączona. Zachowanie bez zmian, dopóki Q-V3 nie zdecyduje inaczej. | **tak** (U12–U13) | nie | `refactor(vmselect): make labels API scope exception explicit` |
| **F7** | Dokumentacja: `vm/README.md:465-479` (tabela tras), dopisek w `vm/vmauth.md:878-885`. Lista `knownBypass` w F0 jest **pusta** i usunięta z kodu. | — | nie | `docs: document visibility scope enforcement per read route` |

Kryterium „gotowe”, zgodne z rankingiem #1 w `01-domain-distillation.md`: test F0 bez listy `knownBypass` przechodzi dla każdej trasy odczytu z `app/vmselect/main.go`, a test architektury nie znajduje `storage.NewSearchQuery` poza `visibility`.

Poza zakresem:
- INV-02 (atomowość usuwania między partycjami). Osobny plan po odpowiedzi na Q-01. Ten plan tylko zapewnia, że delete idzie przez `scope.Query`.
- Zmiana protokołu RPC `lib/vmselectapi` (np. parametr filtra w `TagValueSuffixes`/`SeriesCount`). Zmienia format na drucie klastra.
- vmauth, vmui, gałąź `cluster` (Q-V5).

### 5.3 Przypadki testowe niezmiennika

**Jednostkowe (`app/vmselect/visibility/scope_test.go`, F1):**

| # | wejście | oczekiwane | legalne / nielegalne |
|---|---|---|---|
| U1 | request bez `extra_*` | `Unrestricted`; `Query(user)` = `user` | legalne |
| U2 | `extra_label=team=a` | `Restricted`; każdy zestaw `Query({__name__="x"})` zawiera `team="a"` | legalne |
| U3 | `extra_filters={env="prod" or env="dev"}` + `extra_label=t=1` | 2 zestawy, oba z `t="1"` (zgodnie z komentarzem `searchutil.go:163-168`) | legalne |
| U4 | `Restricted(team=a)`, `user={team="b"}` | zestaw zawiera **oba** filtry, czyli nic nie pasuje; **nie** poszerza | próba poszerzenia → zawężenie |
| U5 | `Restricted(team=a)`, `user=nil` | `Query` = filtry zakresu, **nie** „match all” | regresja `JoinTagFilterss` |
| U6 | URL `extra_label=team=a`, formularz POST `extra_label=team=b` | zakres tylko `team="a"` | nielegalne nadpisanie przez klienta |
| U7 | `extra_label=` (puste) i brak innych | `Unrestricted` (#11618, `vm/changelog/CHANGELOG.md:238`) | legalne (BC) |
| U8 | `extra_label=foo` (bez `=`) | `errors.Is(err, ErrInvalidScope)`; `HTTPError` → 400 | nielegalne |
| U9 | `extra_filters` dające > 1000 zestawów | `ErrInvalidScope` | nielegalne |
| U10 | wszystkie zestawy niemożliwe (`{a="1",a="2"}`) | `IsRestricted()==true`; `Query` nie zwraca pustej listy | nielegalna degradacja do `Unrestricted` |
| U11 | `Require(OpSeriesCount)`: `Unrestricted` / `Restricted` | `nil` / `NotEnforceableError{OpSeriesCount}`, `errors.Is(…, ErrScopeNotEnforceable)`, `HTTPError` → 403, licznik +1 | legalne / nielegalne |
| U12 | `QueryForLabelsAPI`, `Restricted`, `user=nil`, `Policy.LabelsAPIMayIgnoreScope=false` | filtry zakresu | legalne |
| U13 | j.w., ale `true` | `nil` filtry + `vm_visibility_scope_widened_total` +1 | jawny wyjątek operatora |
| U14 | mutacja slice'a wejściowego po `FromRequest` | `Scope` bez zmian (głęboka kopia) | nielegalna mutacja |
| U15 | `CacheKey` dla `Restricted(a)` vs `Restricted(b)` vs `Unrestricted` | trzy różne klucze | nielegalne współdzielenie cache |
| U16 | `(*Scope)(nil).Query(...)` | panic `BUG:` | błąd programisty |

**Akceptacyjne (`apptest/tests/visibility_scope_test.go`, F0 → F3–F5):** dane: `m1{team="a",secret_a="x"}`, `m2{team="b",secret_b="y"}`. Request z `extra_filters={team="a"}` (i osobno z `extra_label=team=a`):

| trasa | oczekiwane po refaktorze |
|---|---|
| `/api/v1/query`, `/query_range`, `/export`, `/export/csv`, `/export/native`, `/federate`, `/api/v1/series`, `/api/v1/labels`, `/api/v1/label/__name__/values`, `/api/v1/status/tsdb` | brak `m2`, `team="b"`, `secret_b` (regresja, dziś zielone) |
| `/render`, `/tags/findSeries`, `/tags/autoComplete/tags`, `/tags/autoComplete/values` | brak `m2`/`secret_b` (regresja) |
| `/tags`, `/tags/secret_b`, `/metrics/index.json` | brak `secret_b` / `m2` (F3; dziś czerwone) |
| `/api/v1/series/count`, `/api/v1/status/metric_names_stats`, `/metrics/find?query=*`, `/metrics/expand?query=*` | HTTP 403, treść bez danych (F4) |
| `/api/v1/metadata` | tylko metadane `m1` (A) albo 403 (B) (F5) |
| `/api/v1/admin/tsdb/delete_series?match[]={__name__=~".+"}` | usunięte tylko `m1`; `m2` dalej odpytywalne (regresja, legalne zawężenie) |
| dowolna trasa **bez** `extra_*` | odpowiedź identyczna jak przed refaktorem (regresja `Unrestricted`) |
| `/api/v1/labels` z `-search.ignoreExtraFiltersAtLabelsAPI` i bez `match[]` | zachowanie wg Q-V3; do decyzji pozostaje jak dziś + metryka |

**Architektury (F2):** brak `storage.NewSearchQuery(`, `GetExtraTagFilters`, `JoinTagFilterss` poza `app/vmselect/visibility` w nie-testowych plikach `app/vmselect/**`.

### 5.4 Nowe nazwy „load-bearing” do zarejestrowania

Projekt nie prowadzi osobnego rejestru kontraktów: nie ma go w `context/foundation/` ani w drzewie kodu. Rolę rejestru języka pełni `context/domain/glossary.md`. Wiersz „visibility scope” w `glossary.md:56` trzeba zaktualizować (kolumna „nazwa w kodzie”) i dopisać:

| nazwa | rodzaj | kontrakt |
|---|---|---|
| `visibility.Scope` | aggregate root | jedyne źródło zakresu odczytu; niezmienny; nie da się go poszerzyć |
| `visibility.ScopedQuery` | value object | jedyny typ zapytania przyjmowany przez funkcje odczytu `netstorage` |
| `visibility.FromRequest` | factory | jedyny konstruktor z HTTP; zastępuje `searchutil.GetExtraTagFilters` |
| `visibility.Policy.LabelsAPIMayIgnoreScope` | policy | jedyny dozwolony wyjątek poszerzający; mapuje `-search.ignoreExtraFiltersAtLabelsAPI` |
| `visibility.ErrInvalidScope` | domain error | → HTTP 400 |
| `visibility.ErrScopeNotEnforceable` / `NotEnforceableError{Op}` | domain error | → HTTP 403; operacja nie wykonuje się |
| `visibility.Operation` (`series_count`, `metric_names_stats`, `tag_value_suffixes`, `metadata`) | enum | wartości etykiety `op` w metryce |
| `vm_visibility_scope_rejected_total{op}` | metryka | liczba odmów fail-fast |
| `vm_visibility_scope_widened_total` | metryka | liczba poszerzeń przez wyjątek operatora |
| `EvalConfig.Scope` | pole | zastępuje `EnforcedTagFilterss` + `CacheTagFilters` |

---

## Decyzje dla właściciela

| id | pytanie | rekomendacja | blokuje |
|---|---|---|---|
| Q-V1 (= Q-02 z 01-distillation) | Czy któraś z 8 tras jest **celowo** wyłączona z zakresu? | Nie. W docs nie ma takiego wyjątku, a CHANGELOG:37 mówi o „visible time series” ogólnie | F3, F4 |
| Q-V2 | `/api/v1/metadata` przy zakresie: filtr po widocznych nazwach (A) czy 403 (B)? | A. Grafana woła metadata przy autouzupełnianiu, więc 403 psuje UX | F5 |
| Q-V3 | `-search.ignoreExtraFiltersAtLabelsAPI` przy `Restricted`: zostawić, ignorować przy zakresie czy wycofać? | Zostawić jako jawny wyjątek + metryka + ostrzeżenie (F6); deprecjacja w kolejnym wydaniu | F6 |
| Q-V4 | Kod statusu dla `ErrScopeNotEnforceable`: 403 czy 422 (domyślny dla Prometheus API, `lib/httpserver/prometheus.go:18-22`)? | 403: odmowa wynika z uprawnień, nie z treści zapytania | F4 |
| Q-V5 | Czy port na gałąź `cluster` (vmselect z RPC per tenant) idzie w tym samym wydaniu? | Tak, bo trasy i handlery są tam te same **(inference: kodu klastra nie ma w drzewie)** | wydanie |
| Q-V6 | Czy `/api/v1/status/active_queries` i `/top_queries` mają ukrywać zapytania spoza zakresu? | Osobna zmiana: ujawniają tekst zapytań, nie dane serii | — |

---

## Podsumowanie

Z dziesięciu zidentyfikowanych niezmienników wybrałem **INV-01: zakres widoczności odczytu** (`extra_label`/`extra_filters` mogą tylko zawęzić widoczne serie, `vm/README.md:470`, `vm/changelog/CHANGELOG.md:37`). Jest jednocześnie najbardziej rdzeniowy (Core zapytań i jedyna izolacja tenantów w single-node), najbardziej rozsmarowany (≥ 12 plików w 6 warstwach) i najsłabiej egzekwowany. INV-02 (limit usuwania) przegrał, bo jego treść jest wciąż sporna (Q-01). Diagnoza potwierdziła w kodzie 8 tras odczytu, które bezwarunkowo omijają zakres: `/tags`, `/tags/<tag>`, `/metrics/index.json`, `/metrics/find`, `/metrics/expand`, `/api/v1/series/count`, `/api/v1/metadata`, `metric_names_stats`. Do tego labels API omija go warunkowo, przez flagę. Przyczyną jest typ: `nil` znaczy „wszystko widoczne”, więc zapomniany filtr daje fail-open, a nie błąd. Dodatkowo zakres jest kopiowany do dwóch pól `EvalConfig`, które trzeba zsynchronizować ręcznie. Projekt wprowadza agregat `visibility.Scope` z jawnymi stanami. `netstorage` przyjmuje wyłącznie `ScopedQuery`, więc kompilator i test architektury wymuszają jedno miejsce egzekucji. Operacje, których magazyn nie umie ograniczyć, kończą się nazwanym błędem `ErrScopeNotEnforceable` (403) zamiast zwracać całą bazę. Granicą atomowości jest request: jeden niezmienny `Scope` na wszystkie odczyty. Plan ma 8 faz (F0–F7), z czego 6 idzie test-first, z testem-zapadką `knownBypass` i 16 przypadkami jednostkowymi. Requesty bez zakresu nie zmieniają zachowania. Kod produkcyjny nie był modyfikowany.
