---
title: "Przeciekająca zależność #1 i warstwa antykorupcyjna: metricsql poza silnikiem zapytań"
created: 2026-12-07
type: refactor-plan
repo_root: /home/gpietrusza/workspace/10x-devs/module-4/VictoriaMetrics
head: 43c036de0
inputs: go.mod, context/domain/01-domain-distillation.md, context/domain/glossary.md, context/domain/02-invariant-aggregate-refactor.md
status: proposal (kod produkcyjny nie był zmieniany)
updated: 2026-12-07 (weryfikacja w runtime na Go 1.27.4, sekcja 7)
---

# Przeciekająca zależność #1 i warstwa antykorupcyjna: `metricsql` poza silnikiem zapytań

Konwencja: `vm/` = `docs/victoriametrics/`, `mql/` = `vendor/github.com/VictoriaMetrics/metricsql/`. Każde `plik:linia` w tym dokumencie zostało sprawdzone (`grep -n` / `sed -n`) na `HEAD 43c036de0`. Wnioski, które nie wynikają wprost z kodu, oznaczam **(inference)**. Wnioski potwierdzone uruchomieniem oznaczam **[zweryfikowane §7]**. Pierwsza wersja dokumentu powstała bez toolchainu Go (graf liczony statycznie skryptem `context/domain/evidence/03-metricsql-deps.py`). Druga przeszła weryfikację na Go 1.27.4 (`~/sdk/go1.27.4`, `-mod=vendor`) w czystych kopiach `HEAD` w scratchpadzie, a wyniki i korekty są w **§7**. Źródła sond, benchmarki i diff prototypu leżą w `context/domain/evidence/03-go-probes/`.

---

## Krok 0 — Kontekst

### Dokumenty bazowe

- `prd.md` i `tech-stack.md` nie istnieją. `context/foundation/` zawiera tylko `README.md`. Za źródło wizji służą `README.md`, `docs/victoriametrics/**` oraz mapa domeny `context/domain/01-domain-distillation.md` z glosariuszem `context/domain/glossary.md`.
- Żaden dokument nie mówi wprost „biblioteka X ma być wymienialna”. Są za to deklaracje, które **oddzielają pojęcie domenowe od biblioteki**. Kod ich nie dotrzymuje (szczegóły w kroku 3.5):
  - „[Standalone MetricsQL package](https://godoc.org/github.com/VictoriaMetrics/metricsql) can be used for parsing MetricsQL in external apps.” (`vm/MetricsQL.md:24`). Parser jest więc osobnym, osobno wersjonowanym artefaktem: `github.com/VictoriaMetrics/metricsql v0.87.6` (`go.mod:14`), wersja przed 1.0.
  - *Series selector* jest pojęciem domenowym, zdefiniowanym w `keyConcepts` („specify the matching filter in curly braces”, `vm/keyConcepts/keyConcepts.md:800`). Relabeling (`vm/relabeling.md:146-148`) i stream aggregation (`vm/stream-aggregation/configuration.md:59-60`) odsyłają do tej definicji, a nie do gramatyki MetricsQL.
  - Glosariusz już zauważył dwie implementacje tego samego terminu: „series selector | Filtr etykiet w nawiasach klamrowych | `TagFilters`, `metricsql.LabelFilter`” (`context/domain/glossary.md:52`; też T-28 w `01-domain-distillation.md:69`).
  - Komentarze w kodzie obiecują format **Prometheus** dla czasów trwania: „ParseDuration parses duration string in Prometheus format” (`lib/timeutil/duration.go:15`), „Duration is duration, which must be used in Prometheus-compatible yaml configs.” (`lib/promutil/duration.go:9`).

### Stack, zależności, warstwy

Go, monorepo. Binarki są w `app/`, biblioteki w `lib/`, zależności są vendorowane. Testy: `make test` = `go test -tags 'synctest' ./lib/... ./app/...` (`Makefile:491-492`), integracyjne `make apptest` (`Makefile:513-515`).

Bezpośrednie zależności zewnętrzne: `go.mod:5-42`. Najważniejsze dla tej analizy: `metricsql` (`go.mod:14`), `prometheus/prometheus` (`go.mod:29`), `golang/snappy` (`go.mod:23`), `VictoriaLogs` (`go.mod:10`).

| warstwa | przykłady pakietów | rola |
|---|---|---|
| Persystencja / magazyn | `lib/storage` | IndexDB, partycje, nagłówki partów na dysku |
| Biblioteki domenowe wspólne | `lib/promrelabel`, `lib/streamaggr`, `lib/promscrape` | relabeling (`if:`), agregacja strumieniowa (`match:`), scrape |
| Biblioteki generyczne | `lib/timeutil`, `lib/flagutil`, `lib/promutil`, `lib/regexutil`, `lib/httputil`, `lib/bytesutil` | czas, flagi, YAML, regexpy |
| Fasada magazynu (vmselect) | `app/vmselect/netstorage`, `app/vmselect/searchutil` | „repozytorium” odczytu, parsowanie filtrów |
| Silnik zapytań | `app/vmselect/promql` | interpreter MetricsQL |
| API HTTP | `app/vmselect/prometheus`, `app/vmselect/graphite`, `app/vmalert/web.go` | handlery |
| UI (szablony quicktemplate) | `app/vmselect/prometheus/*.qtpl`, `app/vmalert/tpl` | HTML/JSON renderowany po stronie serwera |
| Narzędzia | `app/vmctl`, `app/vmalert-tool` | migracja danych, testy reguł |

---

## Krok 1 — Identyfikacja przeciekających zależności

Policzyłem nie-testowe pliki w `app/`, `lib/` i `apptest/`, które importują każdą bezpośrednią zależność. Poniżej są tylko kandydaci z sygnałami przecieku. Zależności użyte w jednym pliku-adapterze (np. SDK chmur w `lib/backup/*remote`) i biblioteki z natury przekrojowe (`VictoriaMetrics/metrics`: 149 plików z metrykami procesu) pominąłem, bo nie przenoszą typów domenowych.

| zależność | pliki / pakiety | sygnały przecieku |
|---|---|---|
| **`github.com/VictoriaMetrics/metricsql`** | **24 pliki .go + 1 .qtpl, 13 pakietów**: `lib/storage`, `lib/flagutil`, `lib/timeutil`, `lib/promutil`, `lib/promrelabel`, `app/vmselect/{promql,searchutil,netstorage,graphite,prometheus}`, `app/vmalert`, `app/vmalert/config`, `app/vmalert-tool/unittest` | ten sam pakiet w persystencji, bibliotekach generycznych, fasadzie magazynu, API, UI i narzędziach; zduplikowana rekonstrukcja `Parse` + asercja `*metricsql.MetricExpr` (5×); typy biblioteki w eksportowanych sygnaturach; tranzytywnie we **wszystkich 8** binarkach VictoriaMetrics w tym repo [zweryfikowane §7] |
| `github.com/prometheus/prometheus` | 11 plików, wszystkie w `app/vmctl` + `apptest/tests` | per-źródło adaptery już istnieją (`app/vmctl/{prometheus,thanos,mimir,remoteread}`); przeciek tylko do orkiestratorów `app/vmctl/prometheus.go:11-13`, `app/vmctl/thanos_processor.go:10-11`; jedna binarka-narzędzie |
| `github.com/golang/snappy` | 9 plików | ACL **istnieje** (`lib/encoding/snappy/snappy.go:6`), ale jest omijany: `app/vmagent/remotewrite/client.go:18`, `app/vmagent/remotewrite/pendingseries.go:22`, `app/vmalert/remotewrite/client.go:19`, `app/vmctl/remoteread/remoteread.go:16`. Format jest wymuszony protokołem remote write, więc wymiana nie jest celem |
| `github.com/VictoriaMetrics/VictoriaLogs` | 2 pliki | `app/vmalert/config/types.go:8,76`, `app/vmalert/rule/recording.go:9,354` (`logstorage.ParseStatsQuery`); jedna binarka, wąskie użycie |
| `github.com/valyala/fastjson` | 16 plików / 13 pakietów | typ biblioteki w eksportowanej sygnaturze `lib/protoparser/opentsdbhttp/parser.go:39` (`Rows.Unmarshal(av *fastjson.Value)`); w `lib/jwt/jwt.go:345,438,534,707-761` sygnatury nieeksportowane; parser jest lokalnym narzędziem każdego protokołu |
| `github.com/valyala/quicktemplate` | 34 pliki | warstwa UI z założenia (generowane szablony), to nie przeciek |

### 1.1 Wszystkie pliki, które dziś „znają” `metricsql` (nie-testowe)

**A. Silnik zapytań, interpreter MetricsQL (10 plików).** To relacja *conformist*, zamierzona; szczegóły w kroku 4.6:
`app/vmselect/promql/transform.go:15`, `parser.go:4`, `binary_op.go:11-12`, `eval.go:18`, `aggr.go:14`, `rollup.go:12`, `parse_cache.go:11`, `rollup_result_cache.go:25`, `exec.go:18`, `aggr_incremental.go:8`.

**B. Przecieki poza silnikiem (14 plików .go + 1 szablon):**

| # | plik:linia | co robi z `metricsql` | warstwa |
|---|---|---|---|
| L1 | `lib/storage/index_db.go:18,1378` | `metricsql.CompileRegexp(reStr)` dla zapytań Graphite w IndexDB | **persystencja** |
| L2 | `lib/timeutil/duration.go:7,17` | `metricsql.DurationValue(s, 0)` jako „Prometheus format” | generyczna |
| L3 | `lib/flagutil/duration.go:11,119,212` | `metricsql.PositiveDurationValue(value, 0)` dla flag retencji i `ExtendedDuration` | generyczna |
| L4 | `lib/promutil/duration.go:6,32` | `metricsql.DurationValue(s, 0)` w `UnmarshalYAML` | generyczna (YAML) |
| L5 | `lib/promrelabel/if_expression.go:10,69,200,204,218,282,326,413` | parsowanie selektora `if:`, eksportowane `ParseFromMetricExpr(me *metricsql.MetricExpr)` | domenowa wspólna |
| L6 | `app/vmselect/searchutil/searchutil.go:12,301,305,317,329` | `ParseMetricSelector`, eksportowane `ToTagFilterss(lfss [][]metricsql.LabelFilter)` | fasada odczytu |
| L7 | `app/vmselect/netstorage/netstorage.go:16,1276` | `metricsql.CompileRegexp` dla filtra Graphite | fasada magazynu |
| L8 | `app/vmselect/graphite/metrics_api.go:21,360` | `metricsql.CompileRegexp` pod własnym cache | API |
| L9 | `app/vmselect/prometheus/prometheus.go:19,113` | `metricsql.Prettify(query)` | API |
| L10 | `app/vmselect/prometheus/expand-with-exprs.qtpl:3,48,52,67,72` (generowany `.qtpl.go:10,82,93`) | `metricsql.Parse` + `metricsql.Optimize` + `expr.AppendString` **w szablonie widoku** | **UI** |
| L11 | `app/vmalert/config/types.go:9,72` | `metricsql.Parse(expr)` jako walidacja reguły | konfiguracja vmalert |
| L12 | `app/vmalert/web.go:14,340,343,347,349,353,390,484,489,499,506` | `match[]` → `[][]metricsql.LabelFilter` w polach structów i dopasowaniu | API vmalert |
| L13 | `app/vmalert-tool/unittest/recording.go:14,54,60` | `exp_samples.labels` → `Parse` + asercja | narzędzie |
| L14 | `app/vmalert-tool/unittest/input.go:18,62,70` | `input_series.series` → `Parse` + asercja | narzędzie |

**C. Pliki, które znają semantykę `metricsql` pośrednio, przez wrappery L2–L6.** Tego nie widać w imporcie, ale zmiana biblioteki zmienia ich zachowanie:
- `lib/storage/part_header.go:61`: `timeutil.ParseDuration` na pliku `min_dedup_interval` z dysku (**format persystencji parsowany lekserem języka zapytań**);
- `lib/promscrape/config.go:1282,1290` (`__scrape_interval__`, `__scrape_timeout__` z etykiet), `lib/httputil/duration.go:24` (argumenty URL), `app/vmalert/templates/template.go:262,271`;
- 20 nie-testowych użyć `promutil.Duration` i 5 konstruktorów `flagutil.New{Retention,Extended}Duration` (zliczone grepem);
- `app/vmctl/vm_native.go:544`, `app/vmselect/prometheus/prometheus.go:1186` (`searchutil.ParseMetricSelector`);
- `app/vmselect/promql/eval.go:1823`, `transform.go:249` (`searchutil.ToTagFilterss(me.LabelFilterss)`);
- `lib/streamaggr/streamaggr.go:174,447`, `lib/promscrape/targetstatus.go:530` (`promrelabel.IfExpression`).

**D. Testy spoza silnika:** `app/vmalert/web_test.go:395-403`, `app/vmalert/replay_test.go:37`.

---

## Krok 2 — Klasyfikacja i wybór #1

Osie: (a) zasięg, czyli warstwy, pliki i binarki; (b) ryzyko lub koszt wymiany biblioteki dziś; (c) rozjazd między deklaracją w dokumentach a kodem.

| zależność | (a) zasięg | (b) ryzyko / koszt wymiany dziś | (c) intencja vs kod | ocena |
|---|---|---|---|---|
| **metricsql** | 7 warstw (persystencja → UI), 14 plików przecieku, 13 pakietów, **8/8 binarek** (3.4, §7) | **wysokie**: wersja 0.x (semver nie chroni API); typy w eksportowanych sygnaturach (`if_expression.go:69`, `searchutil.go:317`); zmiana leksera zmienia składnię plików YAML, flag CLI, argumentów URL i formatu `min_dedup_interval` na dysku; jedna poprawka w parserze selektorów (`vm/changelog/CHANGELOG_2025.md:615`, metricsql#50) zmienia na raz relabeling, `match[]` vmalert, `extra_filters`, vmctl i vmalert-tool | **rozjazd**: „Prometheus format” (`timeutil/duration.go:15`) vs lekser MetricsQL z `Ni` i `$__interval`; „series selector” z `keyConcepts` vs 4 różne semantyki dopasowania (3.2); vmalert-tool dokumentuje tylko `=` (`vm/vmalert-tool.md:127,201`), a kod przyjmuje każdy operator i po cichu go gubi | **#1** |
| prometheus/prometheus | 1 binarka (vmctl) + testy | średnie: duże API, ale adaptery per źródło już istnieją | brak deklaracji | #3 |
| golang/snappy | 4 binarki | niskie: wąskie API, format wymuszony protokołem | wrapper `lib/encoding/snappy` istnieje, ale jest omijany | #2, mały porządkowy fix |
| VictoriaLogs | 1 binarka (vmalert) | średnie (cała biblioteka w vmalert), ale 2 pliki | brak | #4 |
| fastjson | parsery protokołów + JWT | niskie: lokalne parsery | brak | #5 |

### Wybór: `metricsql` poza silnikiem zapytań

Uzasadnienie:
1. **Jedyny kandydat, który przecina granicę persystencji i UI jednocześnie.** `lib/storage` importuje parser języka zapytań (`index_db.go:18`) i, przez `timeutil`, parsuje nim plik z dysku (`part_header.go:61`). Szablon HTML sam buduje i optymalizuje AST (`expand-with-exprs.qtpl:48-53`).
2. **Duplikacja z rozjechaną semantyką** (3.1–3.3). To nie jest kosmetyka: dwa miejsca gubią operatory, vmalert `match[]` ma inną semantykę regexpa niż storage i relabeling (§7.4), a przez lekser `5i` da się położyć vmagent (§7.5). W historii jest naprawiony bug wynikający z konwersji selektora w obie strony (`0dd2b2cee`, 3.3).
3. **Najszerszy promień rażenia aktualizacji.** Bump `go.mod:14` dotyka wszystkich 8 binarek, w tym `vmbackup`, `vmrestore` i `vmauth`, które w ogóle nie wykonują zapytań. Koszt nie leży w rozmiarze (linker zostawia w nich 1,6–3,9 KiB kodu `metricsql`, §7.2), tylko w inicjalizacji pakietu i powiązaniu semantyki.
4. `prometheus/prometheus` jest większą biblioteką, ale jest już zamknięty w adapterach jednego narzędzia. Ryzyko jest tam lokalne.

Zakres refaktoru: przecieki L1–L14 i pośrednie użycia z grupy C. Silnik `app/vmselect/promql` jest poza zakresem: interpretuje MetricsQL, więc AST biblioteki jest jego językiem wszechobecnym (*ubiquitous language*). Granicę wokół niego definiuje krok 4.6.

---

## Krok 3 — Diagnoza

### 3.1 Ta sama rekonstrukcja „selektor serii z tekstu”, 5 razy

Każde miejsce robi `metricsql.Parse(s)` → asercję `expr.(*metricsql.MetricExpr)` → własną walidację. Niezmienniki są za każdym razem inne:

| miejsce | parse / asercja | niezmiennik po parsowaniu |
|---|---|---|
| `app/vmselect/searchutil/searchutil.go:301,305` | ✓ | `len(me.LabelFilterss) == 0` → błąd (`:309`) |
| `lib/promrelabel/if_expression.go:200,204` | ✓ | brak sprawdzenia pustego `{}` |
| `app/vmalert/web.go:349,353` | ✓ | pusty → błąd (`:357`), komunikat z prefiksem `match[]` |
| `app/vmalert-tool/unittest/recording.go:54,60` | ✓ | `len(...) > 1` → błąd; 0 grup dozwolone (`:60`) |
| `app/vmalert-tool/unittest/input.go:62,70` | ✓ | `len(...) != 1` → błąd (`:71`) |

Do tego `app/vmctl/vm_native.go:544` dziedziczy wariant z `searchutil`.

### 3.2 Semantyka dopasowania selektora, czyli „który operator co znaczy”, 4 razy, w tym 2 razy błędnie

| miejsce | `=` / `!=` / `=~` / `!~` | regexp |
|---|---|---|
| `searchutil.go:329-337` → `storage.TagFilter` | flagi `IsNegative`/`IsRegexp` przepisane 1:1 | kompiluje `lib/storage` (`tag_filters.go:551,899`) |
| `if_expression.go:413-424` (`getFilterOp`) + `:326-340` | mapowanie na string `"="`, `"!~"` … | `regexutil.NewPromRegex` (`:333`), raz przy parsowaniu |
| `app/vmalert/web.go:499-512` (`isLabelFilterMatch`) | własny `if` na flagach | `metricsql.CompileRegexpAnchored` (`:506`): odczyt z globalnego cache biblioteki **przy każdym porównaniu każdej etykiety**; `.` **nie** łapie `\n` (inaczej niż relabeling i storage); przyjmuje niezbalansowane nawiasy (`a)(b`) [zweryfikowane §7.4]. Gałąź błędu → `false` (`:507-509`) jest martwa, bo zły regexp odrzuca już parser (400) [§7.3] |
| `vmalert-tool/unittest/recording.go:67-72`, `input.go:86-87` | **czyta tylko `Label` i `Value`**; `IsNegative`/`IsRegexp` ignorowane | — |

Skutek ostatniego wiersza: `exp_samples: labels: '{job!="x"}'` albo `series: 'm{job=~"a.*"}'` zostaną przyjęte jako etykieta `job="x"` lub `job="a.*"`, bez błędu. Kod czyta wyłącznie `l.Label`/`l.Value` (`recording.go:69-70`, `input.go:87`). Dokumentacja zna tylko `=` (`vm/vmalert-tool.md:127`, `:201`). **[zweryfikowane §7.3]**: `m{job!="x"}` w `input_series` tworzy serię z `job="x"`, a test reguły z `exp_samples: '{__name__="m", job!="x"}'` **przechodzi** wobec rzeczywistej serii `m{job="x"}`.

### 3.3 Kanonizacja `__name__` i serializacja: zduplikowane, raz już zepsute

- `__name__` → pusty klucz: `searchutil.go:330-335` oraz `if_expression.go:406-410` (`toCanonicalLabelName`).
- Serializacja selektora z powrotem do tekstu robiona jest ręcznie w `app/vmctl/vm_native.go:543-578` (`buildMatchWithFilter`). Funkcja parsuje selektor do `storage.TagFilter`, a potem składa string własnym `switch` na flagach (`:562-571`) i Go-owym `%q`. Commit `0dd2b2cee` („fix tenant filtering with long tenant regexp”) naprawił tu bug: wcześniej używany był `TagFilter.String()` (`lib/storage/search.go:401`), który skraca długie regexpy do `...`. Ten sam commit dodał `IfExpression.ParseFromMetricExpr(*metricsql.MetricExpr)` (`if_expression.go:68-77`), żeby ominąć ponowne parsowanie stringa. Biblioteczny AST stał się formatem wymiany między pakietami. W tym repo metoda **nie ma wywołań**. Potwierdził to kompilator: po usunięciu metody `go vet ./...` przechodzi w całym repo, łącznie z testami [§7.6].
- Czy Go-owy `%q` (`vm_native.go:563-569`) daje zawsze poprawny literał MetricsQL (np. dla znaków spoza ASCII), nie sprawdzałem — **(inference: ryzyko)**.

### 3.4 Przeciek przez granice binarek: „biblioteka serwerowa w bundlu klienta”

`go list -deps` (Go 1.27.4, z ograniczeniami build) pokazuje, przez które pakiety-importery `metricsql` trafia do każdej binarki [zweryfikowane §7.1]. W tym repo (single-node) `app/vminsert`, `app/vmselect` i `app/vmstorage` są pakietami składanymi w `victoria-metrics`, a nie osobnymi binarkami.

| binarka | wykonuje zapytania? | pakiety, które wnoszą `metricsql` |
|---|---|---|
| `vmauth` | nie | `lib/flagutil`, `lib/timeutil` (**tylko czasy trwania**) |
| `vmbackup` | nie | `lib/flagutil`, `lib/timeutil` (**tylko czasy trwania**) |
| `vmrestore` | nie | `lib/flagutil`, `lib/timeutil` (**tylko czasy trwania**) |
| `vmctl` | nie | `lib/flagutil`, `lib/timeutil`, `lib/storage`, `lib/promutil`, `lib/promrelabel`, `app/vmselect/searchutil` |
| `vmagent` | nie | `lib/flagutil`, `lib/timeutil`, `lib/promutil`, `lib/promrelabel`, `lib/storage` |
| `vmalert` | walidacja | `lib/flagutil`, `lib/timeutil`, `lib/promutil`, `lib/promrelabel`, `app/vmalert/config`, `app/vmalert` |
| `vmalert-tool` | testy reguł | j.w. + cały `app/vmselect/*` (wbudowany silnik) |
| `victoria-metrics` | tak | wszystkie 10 pakietów spoza `app/vmalert*` |
| `victoria-logs`, `vl*` | — | żaden (czyste) |

Najdziwniejsza krawędź: `lib/bytesutil/internstring.go:12` → `lib/timeutil`. Najbardziej podstawowy pakiet bajtowy ciągnie lekser języka zapytań.

Efekt uboczny jest widoczny z zewnątrz: `mql/regexp_cache.go:38-56` w inicjalizacji pakietu rejestruje gauge `vm_cache_requests_total{type="promql/regexp"}` i 4 pokrewne. **[zweryfikowane §7.2]**: uruchomiony `vmauth` z `HEAD` wystawia na `/metrics` wszystkie 5 metryk `promql/regexp`, choć nie ma PromQL.

### 3.5 Deklaracja vs kod: czasy trwania

Deklaracja: „Prometheus format” (`lib/timeutil/duration.go:15`), „Prometheus-compatible yaml configs” (`lib/promutil/duration.go:9`). Kod: lekser MetricsQL, którego kontrakt (`mql/lexer.go:566-616`, `:618-651`) obejmuje:
- `Ni`, czyli wielokrotność kroku zapytania: `case "i": mp = float64(step)` (`mql/lexer.go:646-647`); dokumentacja: `vm/MetricsQL.md:100-101`;
- `$__interval` = `step` (`mql/lexer.go:618-620`, `:684-686`);
- wartości ujemne i złożone `2h-5m` (`mql/lexer.go:568-571`, `:590-601`);
- liczbę bez jednostki = sekundy (`mql/lexer.go:575-582`; `vm/MetricsQL.md:105`).

Wszystkie wrappery wołają bibliotekę ze `step = 0` (`flagutil/duration.go:119,212`; `timeutil/duration.go:17`; `promutil/duration.go:32`). Wynika z tego, że `scrape_interval: 5i`, `__scrape_interval__="$__interval"` albo plik `min_dedup_interval` z treścią `3i` parsują się **bez błędu do 0 ms** **[zweryfikowane §7.3 dla `timeutil`, `promutil`, `flagutil.RetentionDuration` i `flagutil.ExtendedDuration`]**. Żaden format Prometheusa tego nie dopuszcza. Zakres sprawdzany przez `timeutil.ParseDuration` (`MinInt64/1e6 … MaxInt64/1e6`, `lib/timeutil/time.go:336,339`) przepuszcza zero i wartości ujemne.

**Skutek w runtime: panic vmagent [zweryfikowane §7.5].** Dokumentacja pozwala ustawić interwał per cel przez etykietę `__scrape_interval__` w relabelingu celów (`vm/sd_configs.md:1985-1986`). Wartość parsuje `timeutil.ParseDuration` (`lib/promscrape/config.go:1281-1286`) i trafia bez sprawdzenia `> 0` do `ScrapeInterval` (`:1370`). Pętla scrapowania liczy `uint64(time.Now().UnixNano()) % uint64(scrapeInterval)` (`lib/promscrape/scrapework.go:311`). Uruchomiony `vmagent` z `HEAD` z regułą `target_label: __scrape_interval__, replacement: '5i'` kończy się `panic: runtime error: integer divide by zero`. To samo dzieje się dla `'0s'`. Brak strażnika `> 0` jest więc błędem `lib/promscrape` niezależnym od `metricsql`, a `5i` tylko dokłada drugą, nieoczywistą drogę do zera. Jeśli konfiguracja kopiuje tę etykietę z metadanych SD (np. z adnotacji poda), proces może położyć każdy, kto ustawia te metadane **(inference: nie badałem, jak często ten wzorzec występuje w praktyce)**. Interwał na poziomie joba (`scrape_interval: 5i`) jest za to cicho zamieniany na wartość globalną lub domyślną (`lib/promscrape/config.go:920-926`).

**Drugi rozjazd: `M`** [zweryfikowane §7.3]. `RetentionDuration.Set("1M")` = 744h (miesiąc), a `ExtendedDuration.Set("1M")` = **1 minuta**, bo wartość jest zamieniana na małe litery przed wywołaniem biblioteki (`lib/flagutil/duration.go:211-212`). Dokumentacja `ExtendedDuration` w ogóle nie wymienia `M` (`:131-136`). `ExtendedDuration` nie ma dziś w repo żadnych użytkowników, więc problem jest uśpiony.

### 3.6 UI dostaje surowy obiekt biblioteki

`expand-with-exprs.qtpl:48-53` i `:67-74` robią w **szablonie widoku**, dwukrotnie (HTML i JSON): `metricsql.Parse` → `metricsql.Optimize` → `expr.AppendString`. Handler `prometheus.go:76` przekazuje do widoku surowy `query`. Widok wykonuje więc logikę domenową i zna AST biblioteki.

---

## Krok 4 — Projekt warstwy antykorupcyjnej

### 4.1 Mapa granic (context map)

```
                         ┌──────────────── Query engine (conformist) ────────────────┐
                         │ app/vmselect/promql  ── zna metricsql.Expr (język = AST)   │
                         └───────────────┬───────────────────────────────────────────┘
                                         │ querylang.SelectorFromMetricExpr (most, tylko dla silnika)
┌─────────────────────────── ACL: lib/querylang/** ──────────────────────────────────┐
│ port:    querylang.Dialect, duration.Parse(s, Policy)                              │
│ adapter: metricsql_adapter.go, duration/metricsql_adapter.go  ← JEDYNY import mql  │
└──────────┬───────────────────────────────┬─────────────────────────────────────────┘
           │ zwraca *seriesselector.Selector │ zwraca int64 ms / error
┌──────────▼───────────────┐   ┌───────────▼──────────────┐   ┌────────────────────────┐
│ lib/seriesselector (VO)  │   │ lib/timeutil, flagutil,  │   │ lib/regexutil          │
│ zero zależności zewn.    │   │ promutil (bez mql)       │   │ CompileCached (własne) │
└──────────────────────────┘   └──────────────────────────┘   └────────────────────────┘
   ▲ promrelabel, searchutil, vmalert, vmalert-tool, vmctl, storage (TagFilterssFromSelector)
```

Trzy decyzje:
1. **Selektor serii** to pojęcie domenowe (glosariusz T-28). Dostaje własny value object w `lib/seriesselector`, a jego parsowanie przechodzi przez port ACL.
2. **Czas trwania w konfiguracji i na dysku** nie jest pojęciem języka zapytań. Dostaje osobny, wąski port `lib/querylang/duration` z jawną polityką. Kontrakt biblioteki (`Ni`, `$__interval`) jest rozstrzygnięty w tym porcie (4.5).
3. **Kompilacja regexpa z cache** to nie MetricsQL, tylko `regexp.Compile` + cache (`mql/regexp_cache.go:18-30`). Nie należy do ACL: przechodzi do własnego `lib/regexutil` (pod-domena generyczna). Dzięki temu `lib/storage` przestaje zależeć od ACL języka.

### 4.2 Value object `seriesselector.Selector`: jedyne miejsce wiedzy o kształcie selektora

```go
package seriesselector // importuje tylko stdlib + lib/regexutil

type Op uint8
const (
    OpEqual Op = iota   // =
    OpNotEqual          // !=
    OpRegexp            // =~
    OpNotRegexp         // !~
)

// Matcher to jeden filtr etykiety. Postać kanoniczna: nazwa metryki ma name == "".
type Matcher struct{ name, value string; op Op }

func NewMatcher(label string, op Op, value string) Matcher // "__name__" → "" (zastępuje searchutil.go:330-335, if_expression.go:406-410)
func (m Matcher) Label() string       // "" → "__name__" (dla map i prompb)
func (m Matcher) StorageKey() []byte  // "" → nil (semantyka storage.Search, searchutil.go:333)
func (m Matcher) Op() Op
func (m Matcher) Value() string

// Selector: OR grup, w grupie AND matcherów. Niemutowalny.
type Selector struct{ groups [][]Matcher }

var ErrEmptySelector = errors.New("series selector must contain at least one label filter")
var ErrNotExactLabels = errors.New("series selector must contain a single group of `=` filters")

func New(groups [][]Matcher) (*Selector, error)       // niezmiennik: ≥1 grupa, każda grupa ≥1 matcher
func (s *Selector) Groups() [][]Matcher               // kopia
func (s *Selector) String() string                    // kanoniczna serializacja MetricsQL/PromQL, bez skracania
func (s *Selector) WithMetricName(name string) *Selector // vmctl: dokłada __name__="name" do każdej grupy
func (s *Selector) MetricName() string                 // przeniesione z promrelabel getCommonMetricName
func (s *Selector) ExactLabels() ([]Label, error)      // vmalert-tool: 1 grupa, tylko OpEqual, inaczej ErrNotExactLabels

// Matching: skompilowana postać do dopasowań w pamięci (relabel, vmalert match[]).
func (s *Selector) Compile() (*Matching, error)        // regexpy raz, przez regexutil.NewPromRegex (jak if_expression.go:333)
func (m *Matching) Match(get func(label string) string) bool
```

Port parsowania jest zdefiniowany po stronie domeny i jest wąski. Ma jedną metodę:

```go
package seriesselector
type Parser interface {
    ParseSelector(s string) (*Selector, error) // błąd, jeśli s nie jest „gołym” selektorem serii
}
```

Mapowanie do persystencji, czyli do `storage.TagFilter`, siedzi po stronie magazynu. Magazyn zna swój typ, a VO pozostaje czysty:

```go
package storage
// zastępuje searchutil.ToTagFilterss (searchutil.go:317-337)
func TagFilterssFromSelector(sel *seriesselector.Selector) [][]TagFilter {
    for each group g, matcher m:
        TagFilter{Key: m.StorageKey(), Value: []byte(m.Value()),
                  IsNegative: m.Op()==OpNotEqual||m.Op()==OpNotRegexp,
                  IsRegexp:   m.Op()==OpRegexp  ||m.Op()==OpNotRegexp}
}
```

### 4.3 Port ACL `lib/querylang` i adapter `metricsql`

```go
package querylang // eksportowane sygnatury: wyłącznie typy domenowe + stdlib

// Dialect: wąski port na język zapytań, używany POZA silnikiem.
type Dialect interface {
    seriesselector.Parser
    ValidateQuery(q string) error               // vmalert config/types.go:72
    Prettify(q string) (string, error)          // prometheus.go:113
    ExpandWithExprs(q string) (string, error)   // parse + optimize + string; dla .qtpl
}

var active Dialect = metricsqlDialect{}          // domyślny adapter
func Default() Dialect { return active }

// Skróty dla ścieżek bez DI (UnmarshalYAML, flag.Value.Set):
func ParseSeriesSelector(s string) (*seriesselector.Selector, error) { return active.ParseSelector(s) }
```

```go
// lib/querylang/metricsql_adapter.go: JEDYNY plik (poza mostem 4.6 i duration/) z importem metricsql
type metricsqlDialect struct{}

func (metricsqlDialect) ParseSelector(s string) (*seriesselector.Selector, error) {
    expr, err := metricsql.Parse(s)
    if err != nil { return nil, err }
    me, ok := expr.(*metricsql.MetricExpr)
    if !ok { return nil, fmt.Errorf("expecting series selector; got %q", expr.AppendString(nil)) }
    return fromLabelFilterss(me.LabelFilterss)   // jedyne mapowanie metricsql.LabelFilter → Matcher
}

func fromLabelFilterss(lfss [][]metricsql.LabelFilter) (*seriesselector.Selector, error) {
    groups := ...
    for lf: op := OpEqual; switch {lf.IsNegative&&lf.IsRegexp: OpNotRegexp; lf.IsNegative: OpNotEqual; lf.IsRegexp: OpRegexp}
            groups[i][j] = seriesselector.NewMatcher(lf.Label, op, lf.Value)
    return seriesselector.New(groups)            // niezmiennik ErrEmptySelector w VO, nie w 5 wywołaniach
}

func (metricsqlDialect) ValidateQuery(q string) error { _, err := metricsql.Parse(q); return err }
func (metricsqlDialect) Prettify(q string) (string, error) { return metricsql.Prettify(q) }
func (metricsqlDialect) ExpandWithExprs(q string) (string, error) {
    expr, err := metricsql.Parse(q); if err != nil { return "", err }
    return string(metricsql.Optimize(expr).AppendString(nil)), nil
}
```

### 4.4 Port czasu trwania `lib/querylang/duration`

```go
package duration // osobny pakiet: konsumenci nie linkują parsera selektorów

type Policy struct {
    AllowNegative bool // dziś: true w timeutil/promutil, false w flagutil (PositiveDurationValue)
}

var ErrStepRelative = errors.New("step-relative durations (`Ni`, `$__interval`) are allowed only inside queries")

// Parse zwraca milisekundy. Kontrakt (4.5) jest zakodowany TU, a nie w wołających.
func Parse(s string, p Policy) (int64, error)
```

```go
// lib/querylang/duration/metricsql_adapter.go (faza 2–4); w fazie 5 zastąpiony przez native.go
func Parse(s string, p Policy) (int64, error) {
    if hasStepRelativeUnit(s) { return 0, ErrStepRelative }   // decyzja 4.5-a
    ms, err := metricsql.DurationValue(s, 0)
    if err != nil { return 0, err }
    if ms < 0 && !p.AllowNegative { return 0, fmt.Errorf("duration cannot be negative; got %q", s) }
    return ms, nil
}
```

Wołający po refaktorze:
- `timeutil.ParseDuration(s)` = `duration.Parse(s, Policy{AllowNegative: true})` + dotychczasowy zakres;
- `promutil.Duration.UnmarshalYAML` = to samo;
- `flagutil` (`:119`, `:212`) = `duration.Parse(value, Policy{})`. Logika miesięcy `M` i błąd dla małego `m` zostają w `flagutil`, bo to polityka retencji, a nie kontrakt biblioteki.

### 4.5 Otwarte pytania zależne od kontraktu `metricsql`: rozstrzygnięcia i miejsce decyzji

| # | pytanie | kontrakt biblioteki (źródło) | rozstrzygnięcie | gdzie zakodowane |
|---|---|---|---|---|
| a | Czy `5i` / `$__interval` są poprawnym czasem trwania w konfiguracji, fladze, etykiecie `__scrape_interval__` i pliku `min_dedup_interval`? | `i` = wielokrotność kroku zapytania (`vm/MetricsQL.md:100-101`, `mql/lexer.go:646-647`); `$__interval` = `step` (`mql/lexer.go:618-620`); poza zapytaniem nie ma kroku, a wrappery podają `step=0` | **Nie.** Błąd `ErrStepRelative`. Zmiana zachowania: dziś cicho wychodzi 0 ms, co dla `__scrape_interval__` kończy się panic vmagent (§7.5). W repo nikt nie używa `Ni`/`$__interval` poza zapytaniami (§7.7) | `lib/querylang/duration` (`Parse`), **nie** w `promscrape`/`httputil`/`flagutil`. Niezależnie od tego `lib/promscrape` potrzebuje własnego strażnika `> 0` (faza F-SEC) |
| b | Liczba bez jednostki (`300`)? | sekundy (`mql/lexer.go:575-582`; `vm/MetricsQL.md:105`) | **Tak**, zachować (zgodność wstecz) | test kontraktowy w `lib/querylang/duration` |
| c | Wartości ujemne / złożone `2h-5m`? | dozwolone (`mql/lexer.go:568-571`) | według `Policy.AllowNegative`; domyślne polityki = dzisiejsze zachowanie każdego wrappera | `Policy` w ACL |
| d | Czy pusty selektor `{}` jest poprawny? | `MetricExpr.LabelFilterss` może być puste (`searchutil.go:309` to sprawdza) | **Nie** w żadnym kontekście; `ErrEmptySelector`. Dziś `if: '{}'` parsuje się bez błędu, ale **nie dopasowuje niczego**, nawet pustego zbioru etykiet [§7.3]. Reguła z takim `if` jest więc martwa po cichu, a odrzucenie zamienia cichy brak działania w błąd konfiguracji → Q-A2 | `seriesselector.New` |
| e | Czy `exp_samples.labels` / `input_series.series` mogą używać `!=`, `=~`? | biblioteka parsuje wszystkie operatory (`mql/parser.go:2339-2351`) | **Nie**; dokumentacja zna tylko `=` (`vm/vmalert-tool.md:127,201`) → `ErrNotExactLabels` | `Selector.ExactLabels()` |
| f | Kotwiczenie regexpa w `match[]` vmalert | `CompileRegexpAnchored` = `^(?:re)$` (`mql/regexp_cache.go:12-15`) | **Rozstrzygnięte fuzzingiem [§7.4]**: 1,36 mln wejść bez różnic w dopasowaniu, poza dwiema klasami: (1) `.` łapie `\n` w `PromRegex` i w `lib/storage`, ale nie w `metricsql`; (2) `metricsql` przyjmuje niezbalansowane nawiasy (`a)(b` → `^(?:a)(b)$`), a `PromRegex` je odrzuca. Decyzja: `Selector.Compile()` używa `PromRegex`, czyli semantyki storage i relabelingu. vmalert `match[]` zmienia zachowanie tylko dla etykiet alertów z `\n` i dla regexpów z niezbalansowanymi nawiasami (te dostaną 400) | `Selector.Compile()` |
| g | Nazwy metryk cache regexpów | `vm_cache_*{type="promql/regexp"}` rejestrowane w init biblioteki (`mql/regexp_cache.go:40-53`) | silnik nadal ich używa (`promql/transform.go:2087,2116,2220,2248`). `lib/regexutil.CompileCached` dostaje własne `type="regexp"` → Q-A3 | `lib/regexutil` |

### 4.6 Silnik zapytań: relacja *conformist* i jeden most

`app/vmselect/promql` jest interpreterem MetricsQL. Jego wejściem jest AST biblioteki. Owinięcie go w ACL oznaczałoby przepisanie silnika, a język i tak jest tego samego dostawcy. Granica:
- silnik **może** importować `metricsql` (10 plików z 1.1-A, objęte allowlistą w teście architektury);
- silnik **nie może** przekazywać typów `metricsql` poza swój pakiet. Dziś przekazuje je do `searchutil.ToTagFilterss` (`eval.go:1823`, `transform.go:249`). Po refaktorze używa mostu ACL:

```go
// lib/querylang/engine_bridge.go: eksport dla silnika; test arch. zezwala na wołanie tylko z app/vmselect/promql
func SelectorFromMetricExpr(me *metricsql.MetricExpr) (*seriesselector.Selector, error) {
    return fromLabelFilterss(me.LabelFilterss)  // TO SAMO mapowanie co ParseSelector
}
```

`eval.go:1823`: `tfss := storage.TagFilterssFromSelector(querylang.MustSelectorFromMetricExpr(me))`. To jedna dodatkowa alokacja `Selector` na selektor. Bramka: `app/vmselect/promql/*_timing_test.go` bez regresji (faza 3).

### 4.7 Strażnik architektury

`lib/querylang/arch_test.go` parsuje (`go/parser`, `ImportsOnly`) wszystkie nie-testowe pliki `app/**` i `lib/**`. Test kończy się błędem, gdy `"github.com/VictoriaMetrics/metricsql"` (lub `/binaryop`) jest importowany poza:
- `lib/querylang/metricsql_adapter.go`, `lib/querylang/engine_bridge.go`, `lib/querylang/duration/metricsql_adapter.go` (usunięty w fazie 5);
- `app/vmselect/promql/*.go` (conformist).

Drugi warunek: `querylang.SelectorFromMetricExpr` jest wołany tylko z `app/vmselect/promql`. Ręczna kontrola: `ast-grep --lang go -p '$X, $E := querylang.SelectorFromMetricExpr($$$)'`. Wzorzec musi być instrukcją, bo samo wywołanie w Go niczego nie dopasuje.

---

## Krok 5 — Dowód izolacji i before/after

### 5.1 Co dotyka wymiana biblioteki po refaktorze

Scenariusz: `metricsql` zastępujemy innym parserem (np. `prometheus/promql/parser`) albo robimy bump z łamiącą zmianą API w 0.x.

| obszar | dotknięty? | dlaczego |
|---|---|---|
| `lib/querylang/metricsql_adapter.go` | **tak** | jedyna implementacja `Dialect` |
| `lib/querylang/engine_bridge.go` | **tak** | mapowanie AST → VO |
| `lib/querylang/duration/*` | po fazie 5 **nie** | natywny lekser, brak importu |
| `lib/seriesselector` (VO, `Matching`) | nie | zero zależności zewnętrznych |
| `lib/storage` (IndexDB, `TagFilterssFromSelector`, `part_header.go`) | nie | zna VO i `regexutil`, nie zna parsera |
| tabele i format na dysku (`min_dedup_interval`, metadane partów) | nie | parsowane przez `duration` (natywny) |
| API HTTP (`/api/v1/series` `match[]`, `extra_filters`, `/prettify-query`, `/expand-with-exprs`, vmalert `/api/v1/alerts`) | nie | handlery wołają port, kontrakt odpowiedzi bez zmian |
| UI (`expand-with-exprs.qtpl`) | nie | dostaje `string` |
| konfiguracje YAML (`if:`, `match:`, `scrape_interval`) i flagi CLI | nie | składnia zamrożona testami kontraktowymi ACL (faza 1) |
| `lib/promrelabel`, `lib/streamaggr`, `app/vmalert`, `app/vmalert-tool`, `app/vmctl` | nie | znają `seriesselector.Selector` |
| silnik `app/vmselect/promql` | **tak** (świadomie) | conformist; poza celem tego ACL |
| binarki `vmbackup`, `vmrestore`, `vmauth` | nie | po fazie 5 nie linkują `metricsql` |

### 5.2 Before/after dla miejsc zduplikowanych

| miejsce | before | after |
|---|---|---|
| `searchutil.go:300-337` | `Parse` + asercja + `ToTagFilterss([][]metricsql.LabelFilter)` | `ParseMetricSelector(s)` = `storage.TagFilterssFromSelector(querylang.ParseSeriesSelector(s))`; `ToTagFilterss` usunięte |
| `if_expression.go:199-216` | `Parse` + asercja + `metricExprToLabelFilterss` + `getFilterOp` + `toCanonicalLabelName` | `sel := querylang.ParseSeriesSelector(s)`; `ie.m = sel.Compile()`; `ie.metricName = sel.MetricName()`; usunięte `:282-296`, `:326-340`, `:406-424` |
| `if_expression.go:68-77` | eksportowane `ParseFromMetricExpr(*metricsql.MetricExpr)` | usunięte (brak wywołań); w razie potrzeby `ParseFromSelector(*seriesselector.Selector)` |
| `app/vmalert/web.go:338-363,388-391` | `match [][]metricsql.LabelFilter` | `match []*seriesselector.Matching` |
| `app/vmalert/web.go:484-512` | `isLabelFilterMatch` sięga do globalnego cache regexpów przy każdym porównaniu; martwa gałąź błędu → `false` | `m.Match(func(l string) string { return labels[l] })`; regexp skompilowany raz w `getMatchFilters` (`PromRegex`, semantyka storage) |
| `vmalert-tool/unittest/recording.go:54-72` | operatory ignorowane | `sel.ExactLabels()` → `ErrNotExactLabels` dla `!=`/`=~`/`!~` (Q-A1) |
| `vmalert-tool/unittest/input.go:62-88` | j.w. | j.w. |
| `app/vmctl/vm_native.go:543-578` | parse → `TagFilter` → ręczny `switch` + `%q` | `sel.WithMetricName(mName).String()` |
| `app/vmalert/config/types.go:72` | `metricsql.Parse(expr)` | `querylang.Default().ValidateQuery(expr)` |
| `lib/storage/index_db.go:1378`, `netstorage.go:1276`, `graphite/metrics_api.go:360` | `metricsql.CompileRegexp` | `regexutil.CompileCached` |
| `lib/timeutil/duration.go:17`, `lib/promutil/duration.go:32`, `lib/flagutil/duration.go:119,212` | `metricsql.(Positive)DurationValue(s, 0)` | `duration.Parse(s, policy)` |

### 5.3 UI dostaje gotowe dane domenowe

Before (`expand-with-exprs.qtpl:43-55`):
```
{% func expandWithExprs(q string) %}
  {% code expr, err := metricsql.Parse(q) %}
  ... {% code expr = metricsql.Optimize(expr) %}
  {%z expr.AppendString(nil) %}
```

After:
```go
// prometheus.go, handler ExpandWithExprs
expanded, err := querylang.Default().ExpandWithExprs(query)
WriteExpandWithExprsResponse(bw, query, expanded, err)   // lub ...JSONResponse
```
```
{% func expandWithExprs(q, expanded string, err error) %}   ← tylko string i error; zero importów biblioteki
```

To samo w `prometheus.go:113`: `querylang.Default().Prettify(query)`.

---

## Krok 6 — Weryfikacja i plan

### 6.1 Kryterium sukcesu

```bash
grep -rln --include='*.go' --include='*.qtpl' '"github.com/VictoriaMetrics/metricsql' app lib | grep -v '_test.go$' | sort
```

Wynik po refaktorze to **wyłącznie**:
```
lib/querylang/engine_bridge.go
lib/querylang/metricsql_adapter.go
app/vmselect/promql/{aggr,aggr_incremental,binary_op,eval,exec,parse_cache,parser,rollup,rollup_result_cache,transform}.go   # conformist, allowlista 4.7
```
(`lib/querylang/duration/metricsql_adapter.go` występuje tylko w fazach 2–4).

Do tego `python3 -I context/domain/evidence/03-metricsql-deps.py . app/vmbackup app/vmrestore app/vmauth` (graf z 3.4) po fazie 5 daje `no` dla wszystkich trzech. **Zweryfikowane prototypem [§7.6]**: po przepięciu 6 plików (`timeutil`, `promutil`, `flagutil`, `index_db.go`, `netstorage.go`, `metrics_api.go`) `go list -deps` nie znajduje już `metricsql` w `vmauth`, `vmbackup` ani `vmrestore`, a `/metrics` zbudowanego `vmauth` ma 0 linii `promql/regexp`. `vmagent`, `vmctl`, `vmalert` i `vmalert-tool` dalej linkują parser przez `lib/querylang`, i to jest zamierzone: parsują selektory serii (`if:`, `match:`, `--vm-native-filter-match`, `match[]`). Wiedzą jednak o nim tylko przez port.

| plik | zna `metricsql` dziś | po refaktorze |
|---|---|---|
| `lib/storage/index_db.go` | tak (`:18`) | **nie** |
| `lib/timeutil/duration.go` | tak (`:7`) | **nie** |
| `lib/flagutil/duration.go` | tak (`:11`) | **nie** |
| `lib/promutil/duration.go` | tak (`:6`) | **nie** |
| `lib/promrelabel/if_expression.go` | tak (`:10`) | **nie** |
| `app/vmselect/searchutil/searchutil.go` | tak (`:12`) | **nie** |
| `app/vmselect/netstorage/netstorage.go` | tak (`:16`) | **nie** |
| `app/vmselect/graphite/metrics_api.go` | tak (`:21`) | **nie** |
| `app/vmselect/prometheus/prometheus.go` | tak (`:19`) | **nie** |
| `app/vmselect/prometheus/expand-with-exprs.qtpl` (+ `.qtpl.go`) | tak (`:3` / `:10`) | **nie** |
| `app/vmalert/config/types.go` | tak (`:9`) | **nie** |
| `app/vmalert/web.go` | tak (`:14`) | **nie** |
| `app/vmalert-tool/unittest/recording.go` | tak (`:14`) | **nie** |
| `app/vmalert-tool/unittest/input.go` | tak (`:18`) | **nie** |
| `app/vmalert/web_test.go`, `replay_test.go` | tak (test) | **nie** (używają `querylang`) |
| `lib/querylang/metricsql_adapter.go`, `engine_bridge.go` | — (nowe) | **tak** (ACL) |
| `app/vmselect/promql/*.go` (10) | tak | tak (conformist) |

### 6.2 Fazy

Konwencja projektu (jak w `02-invariant-aggregate-refactor.md` §5.2 i `context/changes/refactor-opportunities/plan-brief.md`): najpierw testy charakteryzujące, potem refaktor bez zmiany zachowania, potem zmiany zachowania pojedynczo, każda jako osobny, odwracalny commit z wpisem w CHANGELOG. Runner: `make test`, `make apptest`. Przed wykonaniem w trybie unattended plan trzeba przenieść do `context/changes/<id>/plan.md` (`/10x-new-plan`) i zatwierdzić; wymagają tego reguły z `CLAUDE.md`.

Istniejące punkty zaczepienia: `TestParseMetricSelectorSuccess/Error` (`app/vmselect/searchutil/searchutil_test.go:204,228`), `lib/promrelabel/if_expression_test.go`, `if_expression_timing_test.go`, `TestDurationSet*`/`TestExtendedDuration*` (`lib/flagutil/duration_test.go:9-183`), `app/vmalert-tool/unittest/input_test.go`, `app/vmalert/web_test.go:395`. Pokrycie liniami jest wysokie (`ParseMetricSelector`/`ToTagFilterss` 100%, `ifExpression.Parse` 92,3%, `getMatchFilters` 85,7%, `parseInputSeries` 95,5%, `timeutil.ParseDuration` 100%), ale **żaden** z przypadków brzegowych z §7.3–7.5 nie jest przypięty testem. F0 musi je dopisać celowo, a samo pokrycie tego nie zapewnia.

**Stan wyjściowy:** `make test` na `HEAD 43c036de0` jest czerwony w jednym miejscu: `TestStorage_futureTimestamps/future-10y` (`lib/storage/storage_test.go:4384-4390`). Test zależy od zegara (`time.Now().Year()+11`), pada deterministycznie i nie ma związku z `metricsql`. F0 musi go wyłączyć z bramki albo naprawić osobno; nie może go maskować.

| faza | zakres | test-first? | zmiana zachowania | commit |
|---|---|---|---|---|
| **F-SEC** (niezależna, najpierw) | `lib/promscrape`: odrzucić `__scrape_interval__`/`__scrape_timeout__` ≤ 0 po relabelingu (`config.go:1281-1294`) z błędem celu zamiast panic. Najpierw czerwony test (`5i` i `0s` → błąd, a nie panic). Zgłoszenie zgodnie z polityką bezpieczeństwa projektu (`SECURITY.md` → strona security w dokumentacji), **nie** jako publiczne issue z reprodukcją. | **tak** | tak (zamiast crasha błąd celu) | `fix(promscrape): reject non-positive per-target scrape interval` + CHANGELOG `BUGFIX` |
| **F0** | Testy kontraktowe ACL, które przypinają **dzisiejsze** zachowanie (gotowe sondy do przeniesienia: `context/domain/evidence/03-go-probes/*.go.txt`): (1) tabela wejść → wynik dla `timeutil.ParseDuration`, `promutil.Duration`, `flagutil.*Duration`, w tym `5i`→0, `$__interval`→0, `300`→300 s, `2h-5m`, `-5m` (charakteryzacja, oznaczona `// pinned: changes in F4`); (2) tabela selektorów → `TagFilter`, `if:`-match i `match[]` vmalert dla wszystkich 4 operatorów, `__name__`, `or`, `{}`; (3) vmalert-tool: `{job!="x"}` dziś daje `job="x"` (przypięty bug). | **tak** | nie | `test: pin metricsql-backed selector and duration behavior` |
| **F1** | `lib/seriesselector` (VO, `Matching`, `Parser`) + `lib/querylang` (port, adapter, most) + `lib/querylang/duration` (adapter metricsql z polityką = dzisiejsze zachowanie, **bez** `ErrStepRelative`). Testy jednostkowe VO przed implementacją. Test równoważności `Matching` ↔ `regexutil.PromRegex` ↔ `CompileRegexpAnchored` (4.5-f). Test architektury 4.7 w trybie „zapadki” z listą 14 znanych przecieków. | **tak** | nie (kod nieużywany) | `feat(lib): add seriesselector value object and querylang ACL` |
| **F2** | Przepięcie bez zmiany zachowania: durations (L2–L4) → `duration.Parse`; regexpy (L1, L7, L8) → `regexutil.CompileCached`; `searchutil` (L6) i silnik (`eval.go:1823`, `transform.go:249`) → most + `storage.TagFilterssFromSelector`; `promrelabel` (L5) → VO, usunięcie `ParseFromMetricExpr`; `prometheus.go` + `.qtpl` (L9, L10) → port; vmalert (L11, L12) → port/VO; `vm_native.go` → `WithMetricName().String()`. Po każdym pakiecie lista „zapadki” w teście arch. się skraca. Bramka: F0 zielone, `benchstat` wobec `context/domain/evidence/03-go-probes/bench-baseline-HEAD-43c036de0.txt` bez regresji. Istniejące benchmarki obejmują tylko `BenchmarkIfExpression*`, więc F0 dodaje 4 nowe: `ParseMetricSelector` (≈11,2 µs, 78 alokacji), `ToTagFilterss` (≈0,5 µs, 10 alokacji; gorąca ścieżka silnika), vmalert `areLabelsMatch` (≈0,33 µs) i `timeutil.ParseDuration` (≈0,11 µs, 0 alokacji). | test arch. tak; reszta to refaktor pod zielonym F0 | nie* | jeden commit per pakiet, np. `refactor(promrelabel): parse if-selectors via querylang ACL` |
| **F3** | vmalert `match[]` → `Selector.Compile()` (`PromRegex`). Zmiana semantyki według 4.5-f: `.` łapie `\n`, a niezbalansowane nawiasy dają 400. Najpierw czerwone testy dla obu klas z §7.4. (Pierwotna wersja tej fazy, „zły regexp → 400”, była błędna: parser już to robi, §7.3.) | **tak** | tak (rzadkie wejścia) | `fix(vmalert): align match[] regexp semantics with storage` + CHANGELOG |
| **F4** | Decyzje 4.5-a, 4.5-d, 4.5-e, pojedynczo, po odpowiedziach Q-A1/Q-A2: `ErrStepRelative` w `duration.Parse`; `ErrNotExactLabels` w vmalert-tool; `ErrEmptySelector` w `if:`. Każda zaczyna się od odwrócenia odpowiedniego przypiętego testu z F0. | **tak** | tak | osobne `fix(...)` + CHANGELOG `BUGFIX`; dla 4.5-a Update Note (konfiguracje z `Ni` przestaną się ładować) |
| **F5** | Natywny lekser w `lib/querylang/duration/native.go` (gramatyka z 4.5-b/c, **bez** `i`/`$__interval`); usunięcie `duration/metricsql_adapter.go`. Test różnicowy w `_test.go`: dla korpusu wejść wynik natywny == `metricsql.DurationValue(s,0)` poza zbiorem `ErrStepRelative`. To jest dowód izolacji: wymiana biblioteki w tym porcie dotyka **tylko** katalogu adaptera. | **tak** (test różnicowy pierwszy) | nie | `refactor(querylang): native duration parser, drop metricsql from config paths` |
| **F6** | Test architektury bez listy „zapadki” (pusta lista, usunięta z kodu); `03-metricsql-deps.py` (lub `go list -deps` w CI) potwierdza 6.1 dla `vmbackup`/`vmrestore`/`vmauth`; wpis w `context/domain/glossary.md` (T-28: implementacja = `seriesselector.Selector`). Poprawka porządkowa snappy (krok 2, #2) poza zakresem, osobna zmiana. | — | nie | `docs(context): register seriesselector and querylang ACL` |

\* F2 zmienia jeden obserwowalny szczegół: metryki cache regexpów dla Graphite i IndexDB przechodzą z `type="promql/regexp"` na nowe `type="regexp"` (Q-A3).

Kryterium „gotowe”: F-SEC wdrożone; grep z 6.1 zwraca wyłącznie allowlistę, test architektury z 4.7 przechodzi bez wyjątków, a F0 jest zielone. Przypięte testy z F0 zmieniły się tylko w commitach F4, z CHANGELOG.

Poza zakresem:
- owijanie silnika `app/vmselect/promql` (conformist; to osobna decyzja produktowa);
- `prometheus/prometheus` w vmctl i omijanie `lib/encoding/snappy` (rankingi #3 i #2);
- gałąź `cluster` (np. `app/vmselect/netstorage/tenant_filters.go` z commita `0dd2b2cee`, w tym repo nieobecny). Powinna przejść na `Selector.String()` w ślad za tym planem.

---

## 7. Weryfikacja w runtime (Go 1.27.4)

Środowisko: `~/sdk/go1.27.4` (było zainstalowane, tylko nie w `PATH`), `GOFLAGS=-mod=vendor GOTOOLCHAIN=local GOPROXY=off`. Wszystko uruchamiane w dwóch czystych kopiach `git archive HEAD` w scratchpadzie: `vm/` (sondy) i `proto/` (prototyp). Drzewo robocze repo i metadane gita są nietknięte. Źródła sond, benchmarki i diff prototypu: `context/domain/evidence/03-go-probes/`.

### 7.1 Graf linkowania (`go list -deps`)

`metricsql` linkują **wszystkie 8** binarek VictoriaMetrics: `victoria-metrics`, `vmagent`, `vmalert`, `vmalert-tool`, `vmauth`, `vmbackup`, `vmrestore` i `vmctl`. Binarki VictoriaLogs są czyste. Statyczny skrypt z pierwszej wersji podawał „10 z 11”, bo liczył `vmbackupmanager`/`vmgateway` (w tym repo jest tylko README) i pakiety `vminsert`/`vmselect`/`vmstorage` jako binarki. Tabela w 3.4 jest poprawiona.

### 7.2 Koszt w binarkach bez zapytań

| binarka | symbole `metricsql` | bajty | udział |
|---|---|---|---|
| `vmauth` | 16 | 1,6 KiB | <0,01% |
| `vmbackup` | 16 | 1,6 KiB | <0,01% |
| `vmrestore` | 20 | 3,9 KiB | 0,01% |
| `vmagent` | 135 | 89,0 KiB | 0,22% |

Linker usuwa prawie wszystko, więc rozmiar **nie jest** argumentem. Zostaje inicjalizacja pakietu: uruchomiony `vmauth` (`HEAD`) wystawia na `/metrics` 5 metryk `vm_cache_*{type="promql/regexp"}`.

### 7.3 Sondy zachowania

| przypadek | wynik na `HEAD` | wpływ na plan |
|---|---|---|
| `5i`, `$__interval` w `timeutil.ParseDuration`, `promutil.Duration` (YAML), `flagutil.RetentionDuration`, `flagutil.ExtendedDuration` | **0s bez błędu** we wszystkich 4 | potwierdza 3.5 i decyzję 4.5-a |
| `-5m`, `2h-5m` | `timeutil`/`promutil`: −5m i 1h55m; `flagutil`: błąd lub 1h55m | domyślne `Policy` muszą to odtworzyć (F0) |
| `300` (bez jednostki) | 5m w `timeutil`/`promutil`; **300 miesięcy** w `RetentionDuration`; błąd w `ExtendedDuration` | 3 różne znaczenia; potwierdza, że polityka należy do wołającego, a nie do biblioteki |
| `1M` | błąd / błąd / 744h / **1m** | nowy rozjazd, opisany w 3.5 |
| `if: '{}'` | parsuje się; `Match` = false zawsze (także dla pustego zbioru etykiet) | Q-A2: reguła jest dziś martwa po cichu |
| `if: '{x=""}'` | dopasowuje wszystko | właściwy sposób na „wszystko”; do dokumentacji przy Q-A2 |
| vmalert `match[]={a=~"("}` | 400 z parsera | korekta: gałąź `false` w `web.go:507-509` jest martwa (poprawione 3.2, 5.2, F3) |
| vmalert-tool `input_series: m{job!="x"}` / `m{job=~"a.*"}` | seria `job="x"` / `job="a.*"` | potwierdza 3.2 |
| vmalert-tool `exp_samples: '{__name__="m", job!="x"}'` wobec `m{job="x"}` | test reguły **przechodzi** | potwierdza 3.2; Q-A1 |

### 7.4 Równoważność regexpów (fuzzing)

`FuzzPromRegexVsMetricsqlAnchored` porównuje `regexutil.NewPromRegex` z `metricsql.CompileRegexpAnchored`. 180 s, 1 361 284 wykonania, 838 interesujących wejść; brak różnic w dopasowaniu poza dwiema klasami:
1. **Nowa linia:** `PromRegex` i `lib/storage` (`tagFilter.matchSuffix`) traktują `.` jak w trybie dotall (`a.*c` łapie `"a\nc"`), a `metricsql` nie. vmalert `match[]` jest jedynym konsumentem selektora z inną semantyką.
2. **Niezbalansowane nawiasy:** `a)(b` jest odrzucane przez `PromRegex`, a przyjmowane przez `metricsql` jako `^(?:a)(b)$`.

### 7.5 vmagent: panic przy zerowym interwale z relabelingu

`vmagent` z `HEAD`, job ze `static_configs` i regułą `target_label: __scrape_interval__`:

| `replacement` | wynik |
|---|---|
| `5i` | **panic: integer divide by zero**, proces kończy się (exit 2) |
| `0s` | **panic: integer divide by zero** |
| `$__interval` | działa (relabeling rozwija `$__interval` jako grupę regexpa → pusty string → interwał domyślny) |
| `15s` | działa |

Konfiguracja: `context/domain/evidence/03-go-probes/vmagent_scrape_interval_probe.yml.txt`. Przyczyna i plan są w 3.5 i w fazie F-SEC.

### 7.6 Prototyp ACL: cykle, wywołania, izolacja

- **Cykle importów:** szkielet `lib/seriesselector`, `lib/querylang`, `lib/querylang/duration`, `regexutil.CompileCached` i `storage.TagFilterssFromSelector`, z prawdziwymi krawędziami ze wszystkich 13 pakietów-konsumentów. `go build ./...` i `go vet -tags synctest` (dotknięte pakiety z testami) przechodzą: **brak cykli**.
- **Dokładne wywołania (kompilator zamiast grepa):** po usunięciu `IfExpression.ParseFromMetricExpr` całe repo (`go vet ./...`, z testami i `apptest`) się kompiluje, więc metoda ma **0 wywołań**. Po ukryciu `searchutil.ToTagFilterss` psują się **dokładnie** `app/vmselect/promql/eval.go:1823` i `transform.go:249`.
- **Dowód izolacji (F5 w miniaturze):** przepięcie 6 plików (diff: `prototype-rewire.diff.txt`) usuwa `metricsql` z grafu `vmauth`, `vmbackup` i `vmrestore`. Zbudowany `vmauth` ma 0 linii `promql/regexp` na `/metrics`. Pozostałe binarki ciągną bibliotekę już tylko przez `lib/querylang`, `lib/promrelabel` (w trakcie przepinania) i silnik.

### 7.7 Wpływ Q-A4 na znane konfiguracje

`grep` po YAML w `app/`, `lib/`, `docs/`, `deployment/` i `dashboards/`, po flagach w `docs/victoriametrics/*.md` i po wartościach `__scrape_interval__`/`__scrape_timeout__` nie znajduje żadnego użycia `Ni` ani `$__interval` poza wyrażeniami zapytań. Odrzucenie nie łamie niczego w repo; ryzyko dotyczy wyłącznie nieznanych konfiguracji użytkowników.

### 7.8 Stan wyjściowy testów

`go test -tags synctest ./lib/... ./app/...` (= `make test`): 132 pakiety `ok`, 1 `FAIL`: `lib/storage`, `TestStorage_futureTimestamps/future-10y`. Test zależy od zegara (`time.Now().Year()+11`, `storage_test.go:4384-4390`) i pada deterministycznie (2/2 ponowienia). Nie ma związku z `metricsql`. `make apptest` nie był uruchamiany.

---

## Decyzje dla właściciela

- **Q-A1.** vmalert-tool: czy `!=`/`=~`/`!~` w `series` i `exp_samples.labels` ma być błędem (rekomendacja, zgodnie z `vm/vmalert-tool.md:127,201`), czy obsługiwanym dopasowaniem w `exp_samples`?
- **Q-A2.** Czy `if: '{}'` w relabelingu i stream aggregation ma być odrzucane (`ErrEmptySelector`)? Dziś parsuje się i **nigdy niczego nie dopasowuje** (§7.3), więc odrzucenie nie zmienia wyniku żadnej działającej reguły. Zamienia tylko cichy brak działania w błąd konfiguracji. Rekomendacja: odrzucać i wskazywać w komunikacie `{x=""}` lub brak `if`.
- **Q-A3.** Czy zmiana etykiety metryk cache `promql/regexp` → `regexp` dla ścieżek Graphite i IndexDB jest akceptowalna (dashboardy w `dashboards/` jej nie używają, sprawdzone grepem)?
- **Q-A4.** Czy `Ni` / `$__interval` poza zapytaniem (4.5-a) odrzucać od razu, czy przez jedno wydanie tylko logować ostrzeżenie (Update Note)? W repo nie ma żadnego użycia (§7.7). Dla `__scrape_interval__` dzisiejsze zachowanie to panic, więc tam „ostrzeżenie” nie ma sensu.
- **Q-A5.** Panic vmagent (§7.5): czy zgłosić go opiekunom przez kanał bezpieczeństwa (strona security z `SECURITY.md`) i wdrożyć F-SEC przed resztą planu? Rekomendacja: tak. To niezależny, mały fix, a scenariusz z metadanymi SD może pozwolić położyć proces osobom spoza zespołu operatorów.

---

## Podsumowanie

Przeciekającą zależnością #1 jest `github.com/VictoriaMetrics/metricsql`. Poza silnikiem zapytań zna ją 14 plików .go i jeden szablon w 7 warstwach, od `lib/storage` (`index_db.go:1378`, a przez `timeutil` także plik na dysku w `part_header.go:61`) po widok HTML (`expand-with-exprs.qtpl:48-53`). `go list -deps` potwierdza, że linkują ją wszystkie 8 binarek, w tym `vmauth`, `vmbackup` i `vmrestore`, które dostają ją wyłącznie przez parsowanie czasów trwania i wystawiają przez to na `/metrics` metryki `promql/regexp`. Rozmiar binarek nie jest problemem (1,6–3,9 KiB). Problemem jest powiązanie semantyki. Weryfikacja w runtime potwierdziła: `5i` i `$__interval` parsują się do 0 we wszystkich wrapperach; vmalert-tool gubi `!=`/`=~` i przepuszcza błędne oczekiwania; `if: '{}'` nigdy niczego nie dopasowuje; vmalert `match[]` ma inną semantykę regexpa niż storage i relabeling. Znalazła też poważniejszy, niezależny od ACL błąd: relabeling `__scrape_interval__` na `5i` albo `0s` kończy proces vmagent panic przez dzielenie przez zero. Projekt ACL (`seriesselector.Selector` + porty `querylang`/`duration`, silnik jako *conformist*) przeszedł próbę prototypu: brak cykli importów, kompilator potwierdził listę wywołań, a przepięcie 6 plików usuwa bibliotekę z trzech binarek bez zapytań. Jedna teza z pierwszej wersji okazała się błędna („zły regexp w `match[]` daje `false`”, a w rzeczywistości parser zwraca 400) i została poprawiona. Plan zaczyna się teraz od niezależnej fazy F-SEC, potem F0 z gotowymi sondami i pomiarem bazowym benchmarków, a zmiany zachowania czekają na decyzje Q-A1–Q-A5.
