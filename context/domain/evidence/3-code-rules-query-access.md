# Evidence: rules guarded in the code (group: query, alerting, access)

**Scope searched:** `app/vmselect` (all), `lib/vmselectapi` (server side of the select RPC), `lib/querytracer`, `app/vmalert` (all), `app/vmalert-tool`, `app/vmauth`, `lib/auth`, `lib/jwt`, `lib/promauth`, `lib/httpserver` (auth, CSRF, tenant path parsing), `app/vmctl`, `app/vmui/packages/vmui/src` (client-side guards only). Outside the scope, I read these files only to settle a rule cited here: `lib/httputil/duration.go`, `lib/httputil/time.go`, `app/vmstorage/vmstorage.go`, `app/vmstorage/main.go`, `app/victoria-metrics/main.go`, `lib/promutil/duration.go`.

**Layers searched:** HTTP entry points (`requestHandler` switches), request-parameter validation, limit flags, config validation (vmalert rules, vmauth `auth.config`, notifier, promauth), domain state machines (alert states), JWT/OIDC verification, cluster RPC server, UI guards.

**Patterns used:** `grep` for `flag.(Int|Duration|Bool)` and `flagutil.New*` with max/limit/auth/deny/concurrency names; `CheckAuthFlag`, `CheckBasicAuth`, `CheckCSRF`, `RegisterAuthKeyProtectedPathsFunc`; `Errorf(` in validators; `StatePending|StateFiring|StateInactive`; `GetExtraTagFilters`; `IsExpired|MatchClaims|Verify|CanRead|CanWrite`; `tenant|accountID|projectID`; vmui `confirm|disabled|MAX_|limit`; `func Test` in the matching `_test.go` and `apptest/tests`.

**Not covered:**
- The cluster `vmselect`/`vminsert` HTTP layer with `/select/{tenant}/...` routing. In this tree, `app/vmselect` is the single-node query layer and contains no accountID/projectID handling.
- Storage-side enforcement of `MaxMetrics` and of deletion. These belong to the storage group.
- vmalert template functions in depth.
- vmctl per-protocol importers in depth.
- No database exists (custom storage engine), so the "hard (data)" category does not apply anywhere in this group.

Labels: **E** = evidence (read in this session at the cited line), **I** = inference, **U** = unknown.

---

## Guarded rules

### A. Query resource limits (vmselect)

| rule (plain words, I) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| A query may not exceed a time budget. A client `timeout` can only shorten it, never extend it beyond the flag. | app: `app/vmselect/searchutil/searchutil.go:31-41` (`GetMaxQueryDuration`), `:78-89` (`getDeadlineWithMaxDuration`: `if d <= 0 \|\| d > dMax { d = dMax }`). Flags at `:21-25`: `-search.maxQueryDuration` "The maximum duration for query execution. It can be overridden to a smaller value on a per-query basis via 'timeout' query arg". There are separate budgets for export, delete, status and labels. | every handler that builds a context through `GetContextFor*` (query, query_range, export, delete, labels, status, graphite) | hard (app) | silently corrects (an over-long `timeout` is clamped), then a named error on deadline (`AnnotateContextError` `:111-125`, "request timeout reached") |
| Only N queries run concurrently. Others wait up to a queue limit, then get 429. | app: `app/vmselect/main.go:125-159`. The wait is `min(searchutil.GetMaxQueryDuration(r), maxQueueDuration)` and the error text is "couldn't start executing the request ... since -search.maxConcurrentRequests=%d concurrent requests are executed". Flag at `app/victoria-metrics/main.go:40,44`. | every dynamic vmselect request (after `handleStaticAndSimpleRequests`, `main.go:114`) | hard (app) | named error, HTTP 429 with `Retry-After: 10` (`main.go:148-158`) |
| Same rule on the storage RPC side | app: `lib/vmselectapi/server.go:535-558` (`beginConcurrentRequest`) | every RPC handler except `tenants_v1`, which I did not verify | hard (app) | named error to the RPC client |
| Query text length is capped | app: `app/vmselect/prometheus/prometheus.go:839-842`, `:882-885` (rollup child query), `:989-992`, `:79-82`, `:101-104`. Error text: "too long query; got %d bytes; mustn't exceed `-search.maxQueryLen=%d` bytes". Flag at `searchutil.go:27`. | query, query_range, expand/prettify handlers | hard (app) on those handlers | named error (InvalidParamError, 400) |
| A range query may not produce more than N points per series | app: `app/vmselect/promql/eval.go:63-73` (`ValidateMaxPointsPerSeries`: "step can't be equal to zero", "too many points ... the maximum number of points is %d"), called at `prometheus.go:1029-1031`. Subqueries use a separate cap `-search.maxPointsSubqueryPerTimeseries` (`eval.go:39`, `:1054-1060`). | query_range, and instant queries routed into `queryRangeHandler` | hard (app) | named error |
| Raw samples scanned are capped per series and per query | app: `app/vmselect/netstorage/netstorage.go:31-33` (flags), `:485-488`, `:554-557` ("cannot process more than %d samples per series"), `:1149-1153` ("cannot select more than -search.maxSamplesPerQuery=%d samples") | all netstorage reads | hard (app) | named error |
| The memory one query may claim is capped. Concurrent queries share a global budget. | app: `app/vmselect/promql/eval.go:1877-1884` (`-search.maxMemoryPerQuery`, default 0 = off, `eval.go:41`) and `:1886-1895` (`rollupMemoryLimiter`: "total available memory for concurrent requests") | rollup evaluation | hard (app) (the global limiter); the per-query cap is off by default | named error |
| Response series count is capped (off by default) | app: `app/vmselect/promql/exec.go:22-23`, `:81-84` ("the response contains more than -search.maxResponseSeries=%d time series") | /api/v1/query, query_range | hard (app) when configured | named error |
| An aggregate function may not generate more than N series | app: `app/vmselect/promql/aggr.go:18`, `:603-604`, `:639-640` (`count_values`) | `count_values()` only | soft (I): only `count_values` is guarded | named error |
| Each API has its own cap on matched series (`MaxMetrics` in the search query) | app: `prometheus.go:53-60` (flags `-search.maxFederateSeries`, `maxExportSeries`, `maxTSDBStatusSeries`, `maxSeries`, `maxDeleteSeries`, `maxLabelsAPISeries`), applied at `:148`, `:210`, `:297`, `:446`, `:555`, `:586`, `:660`, `:695`, `:791`. Clamped by storage: `app/vmstorage/vmstorage.go:196-205` "searchQueryLimit cannot exceed `-search.maxUniqueTimeseries`". | per API | hard (app). Enforcement happens in storage (U for the exact error path; storage group) | U (storage group) |
| `/api/v1/status/tsdb` `topN` is forced into [1, max] | app: `prometheus.go:649-656` (`if n <= 0 { n = 1 }`, `if n > *maxTSDBStatusTopNSeries { n = ... }`) | tsdb status | hard (app) | silently corrects |
| Graphite render points and series are capped | app: `app/vmselect/graphite/render_api.go:21`, `:76-78`; `graphite/eval.go:18`, `:176`; path-expression length `eval.go:21`, `:68`; tag key/value caps `tags_api.go:24-26` | graphite render/tags | hard (app) | named error |
| Query tracing can be disabled globally | app: `lib/querytracer/tracer.go:16`, `:52-55` (`if *denyQueryTracing \|\| !enabled { return nil }`) | all traced handlers | hard (app) | silently corrects (the trace is not returned) |

**Tests that pin A:** `app/vmselect/searchutil/searchutil_test.go:380` (`TestGetContextDeadline`); `apptest/tests/query_resource_limit_test.go:13,123` (`TestClusterMaxUniqueTimeseries`, `TestClusterMaxSeries`); `app/vmselect/prometheus/prometheus_test.go:200,222` (`GetMaxLookback`).

### B. Time range / step validation (vmselect)

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Durations in arguments (`step`, `timeout`, `max_lookback`, ...) must lie in [1 ms, 100 years] | `lib/httputil/duration.go:31-33` ("%s=%dms is out of allowed range") | hard (app) | named error |
| Timestamps are clamped: below min becomes 0, above max becomes max | `lib/httputil/time.go:35-40` | hard (app) | silently corrects |
| `end < start` on series/labels/export APIs is fixed up to `end = start`. `end` is capped. | `prometheus.go:1305-1311` | hard (app) | silently corrects |
| `start > end` on query_range is fixed up to `end = start + defaultStep` | `prometheus.go:1026-1028` | hard (app) | **silently corrects** (finding: no error to the caller) |
| An instant query with `step <= 0` falls back to the default step | `prometheus.go:835-837` | hard (app) | silently corrects |
| Internal invariant: start ≤ end and step > 0 | `app/vmselect/promql/eval.go:190-197` (`logger.Panicf("BUG: ...")`) | hard (app) | panic (programming-error guard) |
| Lookback: `max_lookback` beats `lookback_delta`. `-search.setLookbackToStep` replaces both with step. | `prometheus.go:1157-1179` | hard (app) | n/a |

### C. Read visibility: `extra_label` / `extra_filters` (the tenant-like filter mechanism on single-node)

Source wording (`searchutil.go:157-170`): "All of them are merged with "and" logic, so every additional arg can only narrow down the set of time series, which can be selected." Also: "query request param must always take precedence over form values in order to simplify security enforcement policy for extra_label and extra_filters" (`:177-178`).

| rule (I) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| Extra filters only narrow a selection; an AND-merge never widens it | `searchutil.go:204-225` (`JoinTagFilterss`, `removeImpossibleTagFilterss`). When every set is impossible the first one is kept, "since an empty result means "match all the time series"" (`:232-246`). | query, query_range (`prometheus.go:843`, `:1005`), every handler using `getCommonParamsInternal` (`:1327`), graphite render (`render_api.go:91`), graphite tag autocomplete/findSeries (`tags_api.go:187`, `:275`, `:356`), graphite delSeries (`tags_api.go:39`) | **soft** (see bypass list below) | named error on a malformed filter; the cap of 1000 filter sets after merge returns "too many filter sets" (`:220-224`, `:230`) |
| URL query args beat POST-form args for `extra_label`/`extra_filters` | `searchutil.go:174-183` | same | hard (app) where the call is made | n/a |
| Empty `extra_label`/`extra_filters` values are ignored | `searchutil.go:185-187`, `:209-211` | same | hard (app) | **silently corrects** (an empty filter disappears instead of failing) |

**Read paths found that do not apply extra filters** (E, each read at the cited line; I: they bypass any isolation that relies on `extra_label` injected by vmauth):
- `/api/v1/series/count` calls `netstorage.SeriesCount(ctx, nil)` with no filters: `prometheus.go:747-753`.
- `/api/v1/metadata`: `netstorage.GetMetricsMetadata(ctx, qt, limit, metricName)`, no `GetExtraTagFilters`: `prometheus.go:714-728`.
- Graphite `/tags/<tag>` (`tags_api.go:424-436`) and `/tags` (`tags_api.go:457-466`): no `GetExtraTagFilters` call.
- Graphite `/metrics/index.json`: `storage.NewSearchQuery(0, math.MaxInt64, nil, 0)`, `metrics_api.go:205-211`. `/metrics/find` and `/metrics/expand` go through `TagValueSuffixes` with no filters (`metrics_api.go:228-253`).
- `/api/v1/status/metric_names_stats`: `stats.go:16-48` has no extra-filter call.
- `/api/v1/labels` and `/api/v1/label/.../values` drop extra filters when `-search.ignoreExtraFiltersAtLabelsAPI` is set and `match[]` is empty: `prometheus.go:66-69` ("superfluous labels or series could be returned, which do not match the extra filters"), `:1322`.
- The graphite tag autocomplete fast path is taken only when `len(etfs) == 0` (`tags_api.go:194`), so that path is guarded correctly (E).

**Tests:** `searchutil_test.go:16` (`TestGetExtraTagFilters`, including "empty URL query args take precedence over post form args" at `:159`) and `:171` (`TestRemoveImpossibleTagFilterss`, "the first set is kept if all the sets are impossible" at `:200`).

### D. Destructive and admin endpoints (who may call them)

| rule (I) | guarded at | paths covered | strictness | failure handling |
| --- | --- | --- | --- | --- |
| Series deletion requires `-deleteAuthKey`, or Basic Auth when that key is unset. It must be POST and not cross-origin. | `app/vmselect/main.go:36` (flag), `:404-418` (`/api/v1/admin/tsdb/delete_series`: `CheckAuthFlag` + `CheckCSRF`), `:382-395` (`/tags/delSeries`). Helpers: `lib/httpserver/httpserver.go:537-553` (`CheckAuthFlag`: "Falls back to checkBasicAuth if authKey is not set"), `:584-598` (`CheckCSRF`: "It rejects requests with safe methods (GET, HEAD and OPTIONS) and cross-origin browser requests"). | both HTTP delete paths on single-node | hard (app) at HTTP | named error 401 / 405 / 403 |
| The delete API removes whole series only and refuses a time range | `prometheus.go:552-554` ("delete API does not support specific time ranges using start and end args, the series can only be deleted completely") | `/api/v1/admin/tsdb/delete_series` | hard (app) | named error |
| Delete needs a `match[]` | `prometheus.go:545` → `:1314-1316` ("missing `match[]` arg") | Prometheus delete | hard (app) | named error |
| A delete is capped at `-search.maxDeleteSeries` series | `prometheus.go:57`, `:555` | Prometheus delete only | **soft**: graphite `/tags/delSeries` uses `NewSearchQuery(0, ct, tfss, 0)` (`tags_api.go:64`), so a zero limit falls to the storage default (`vmstorage.go:197-198`) | U |
| The rollup cache is reset after a delete | `prometheus.go:560-562` | Prometheus delete | **soft**: the graphite delSeries handler (`tags_api.go:33-75`) does not call `ResetRollupResultCache`. I: cached results may still show deleted series. | n/a |
| Cache reset and metric-name-stats reset need their own keys plus CSRF | `main.go:37-39`, `:176-184`, `:428-442` | the listed paths | hard (app) | named error |
| `/metrics`, `/flags` and `/debug/pprof/*` need their own keys (or Basic Auth) | `httpserver.go:55-57`, `:461-499` | built-in routes | hard (app) | 401 |
| Every other path needs Basic Auth when `-httpAuth.username` is set, except paths that check their own `*AuthKey` | `httpserver.go:501-507`, `:513-532`. Registered per binary: `app/victoria-metrics/main.go:140-164`, `app/vmalert/web.go:85-89`, `app/vmauth/main.go:163-165`. | all routes | hard (app) | 401 with `WWW-Authenticate` (`:568-571`) |
| A config reload needs `-reloadAuthKey` (vmalert, vmauth) | `app/vmalert/web.go:232-239`, `app/vmauth/main.go:167-176` | `/-/reload` | **soft (I)**: neither reload handler calls `CheckCSRF`, so a GET triggers a SIGHUP. vmselect's state-changing handlers do call it. | named error 401 |
| Cluster RPC `deleteSeries_v5` runs with no auth key; only the handshake protects it | `lib/vmselectapi/server.go:580-581`, `:643-672` | storage-side delete RPC | I: network-level only | n/a |

**Comparison note (E):** `CheckAuthFlag` compares with `!=` (`httpserver.go:547`), and Basic Auth compares with `==` (`:563`). Neither is a constant-time comparison. Contrast the SSO CSRF cookie, which uses `hmac.Equal` (`app/vmauth/sso.go:302`).

**Tests:** `lib/httpserver/httpserver_test.go:42,86,259` (`TestBasicAuthMetrics`, `TestAuthKeyMetrics`, `TestIsProtectedByAuthFlag`); `apptest/tests/vmauth_routing_test.go:186` (`TestSingleVMAuthHTTPServerAuthKeys`); `apptest/tests/vmsingle_vmselect_rpc_test.go:115` (`TestMixedDeleteSeries`).

### E. Tenant (accountID/projectID) extraction

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Tenant string is `accountID[:projectID]`, both uint32, with at most one `:` | `lib/auth/auth.go:46-66` | hard (app) | named error |
| A tenant in the path beats one in headers. With neither, the tenant is `0:0`. | `lib/httpserver/path.go:70-73` ("tenantID specified in path always takes priority over headers"), `:99-105`, `:140-162` | hard (app) | **silently corrects** (missing tenant becomes the default `0:0`) |
| Literal `multitenant` means "all tenants" | `lib/auth/auth.go:35-43`, `path.go:146-149` | hard (app) | n/a |

Callers found: `lib/httpserver.ParsePathAndHeaders` is called only at `app/vmagent/main.go:238`, and `lib/auth.NewTokenPossibleMultitenant` only from `app/vmagent/*` (both ingestion side). On the select side, `lib/vmselectapi/server.go:359-368` reads accountID/projectID from the RPC wire with no authorization check. U: the cluster vmselect HTTP tenant guard is not in this tree. `apptest/tests/multitenant_test.go:13` and `multitenancy_via_headers_test.go:14` exercise a cluster binary that is not built from this tree's `app/`.

### F. vmauth: user matching, routing and access denial

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| Each user has exactly one credential kind. Auth tokens are unique across users. | `app/vmauth/auth_config.go:1292-1317` ("bearer_token cannot be specified if auth_token is set", "username and password cannot be specified if bearer_token is set", "missing authorization options"), `:1109-1112` ("duplicate auth token=%q found") | hard (app) at config load | named error, and the config is rejected |
| A bearer token also matches as a Basic-Auth username with an empty password | `auth_config.go:1307-1310` ("Accept the bearerToken as Basic Auth username with empty password") | hard (app) | n/a: a widening rule |
| `unauthorized_user` may not carry credentials or a name | `auth_config.go:1031-1050` | hard (app) | named error |
| A url_map entry needs at least one `src_*` matcher plus `url_prefix`. `deny_paths` needs a `src_*`. The `*_match_all` flags need their lists. | `auth_config.go:1218-1233`; user-level `missing url_prefix or url_map` at `:1265-1267` | hard (app) | named error |
| Route regexes are fully anchored | `auth_config.go:827` (`"^(?:" + s + ")$"`); JWT claims likewise at `lib/jwt/jwt.go:808` | hard (app) | n/a |
| The first matching url_map entry wins. Its `deny_paths` returns 403. `deny_paths` applies only within url_map entries, never to the top-level `url_prefix`. | `app/vmauth/target_url.go:67-91`; `main.go:439-452` ("user %s is denied access to %q via `deny_paths`"), `:844-850` (403) | hard (app) for matched entries | named error 403 (or 401 for the unauthorized user when real users exist, `main.go:441-443`) |
| Path normalization blocks `..` traversal before matching | `target_url.go:178-199` ("Prevent from attacks with using `..` in r.URL.Path") | hard (app) | silently corrects |
| A client query arg that clashes with an arg configured in `url_prefix` is dropped (this enforces `extra_label`, tenant and similar args) unless listed in `merge_query_args` | `target_url.go:36-45` ("Skip clashed client query params for security reasons") | hard (app) | **silently corrects** (the client value is dropped) |
| No credentials, or invalid credentials: if `unauthorized_user` has routes the request goes there, otherwise 401 | `main.go:188-202`, `:868-888` | hard (app) | 401. I: an **invalid** token is routed to `unauthorized_user`, not rejected, when that section has URLs (`main.go:869-872`). |
| Invalid-token responses are delayed 2-3 s against brute force | `main.go:250-255`, `:990-1003` | **soft**: skipped when `authUsers` is empty (`:991-993`). I: with JWT-only configs the slowdown never applies, because JWT users live in `jwtAuthCache`, not `authUsers` (`auth_config.go:926-933`). | n/a |
| An unknown route returns 401 for the anonymous user and an error for named users. `default_url` receives a `request_path` query arg. | `main.go:454-473`, `:488-494` | hard (app) | named error |
| Global and per-user concurrency limits, with a queue wait of `-maxQueueDuration` | `main.go:325-328`, `:355-359`, `:363-386`; `auth_config.go:183-208` | hard (app) | named error 429 + `Retry-After` (`main.go:852-866`); a client cancel gets no response (`:853-858`) |
| A request body that cannot be read within `-maxQueueDuration` is rejected | `main.go:341-345`, `:388-428` (408 "reject request from the user %s because the request body couldn't be read") | hard (app) | named error |
| Reload failure keeps the last good config | `auth_config.go:890-896` ("using the last successfully loaded config") | hard (app) | logs and continues (metric `vmauth_config_last_reload_successful`=0) |

**Tests:** `app/vmauth/main_test.go:25` (`TestRequestHandler`, `deny_paths` case at `:309-326`), `:1573` (`TestSSOCookieIsNotMatchedAgainstStaticUsers`); `auth_config_test.go:21` (`TestParseAuthConfigFailure`); `target_url_test.go:86,653` (`TestUserInfoGetURLPrefixBySrcHeadersAndQueryArgs`, `TestMergeURLs`); `apptest/tests/vmauth_routing_test.go:16`.

### G. JWT / OIDC claim validation

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| A JWT user needs a public key, a key file, OIDC, or explicit `skip_verify`. OIDC excludes keys and `skip_verify`. The issuer must be an http(s) URL. | `app/vmauth/jwt.go:93-98`, `:148-162` | hard (app) at config | named error |
| JWT users cannot also have static credentials. Match-claim sets are unique. | `jwt.go:93-95`, `:113-116` ("duplicate match claims=%q") | hard (app) | named error |
| Expired tokens are rejected. A token without `exp` counts as expired (`Exp` stays 0 and `IsExpired` is `now > Exp`). | `lib/jwt/jwt.go:141-146`, `:622-624`; `app/vmauth/jwt.go:248-255`, `:270-278` | hard (app) | swallowed: the token is skipped (log only with `-logInvalidAuthTokens`), and the request falls through to the invalid-token path. I: the missing-`exp` behaviour is not pinned by a test I found. |
| Signature algorithm must match a configured key's alg; an empty alg is rejected. With `kid` matching, only that key is tried. | `lib/jwt/verifier_pool.go:95-120` | hard (app) | named error (`ErrSignatureVerificationFailed`) |
| The first JWT user whose `match_claims` match is selected. If that user's verification fails, no other user is tried. | `app/vmauth/jwt.go:288-334` | hard (app) | swallowed (returns nil, log optional) |
| `skip_verify: true` accepts a token on claims and `exp` alone, with no signature check | `jwt.go:294-296` | by config | n/a |
| OIDC users: `iss` must be present and equal to the configured issuer | `jwt.go:298-315` | hard (app) | swallowed |
| OIDC login callback: signature, `exp`, `iss`, `aud` = client_id ("The aud claim MUST contain the client_id per OIDC Core"), `nonce` | `app/vmauth/oidc.go:315-348` | hard (app), at login only | named error |
| A request is proxied only if the token has `vm_access` or the user has `default_vm_access_claim`. Otherwise it falls to the invalid-token path. | `app/vmauth/main.go:235-247` | hard (app) | swallowed (log optional), then 401 or `unauthorized_user` |
| A missing tenant in `vm_access` defaults to account 0 / project 0 | `lib/jwt/jwt.go:723-737` (`if jvInner == nil { return 0, nil }`), `:489-496`; templated into URL/headers by `app/vmauth/jwt.go:404-411` | hard (app) | **silently corrects** (I: tenant 0:0) |
| JWT placeholders are allowed only in configured URL values and headers ("for security reasons allow templating only for configured url values and headers") | `main.go:486-487`; config check `jwt.go:422-470` ("is only allowed at JWT token context") | hard (app) | named error at config |
| SSO post-login redirect must be a safe relative path | `app/vmauth/sso.go:207-221` ("prevent open redirect attacks") | hard (app) | silently corrects (falls back to `/` or `default_redirect_url`) |
| SSO CSRF cookie must carry a valid HMAC; `cookie_secret` must be at least 16 chars | `sso.go:289-315`, `:55-56` | hard (app) | named error |

**Not enforced in this tree (E, scope `app/` and `lib/`, non-test):** `Token.CanRead()` and `Token.CanWrite()` (`lib/jwt/jwt.go:632-655`, the `vm_access.mode` read/write bits) have no caller. `nbf` is never parsed; `iat` is parsed (`jwt.go:147-152`) and never used. `aud` is checked only in the OIDC login callback, not on bearer JWTs.

**Tests:** `lib/jwt/jwt_test.go:131,881` (`TestParseJWTBody_Failure`, `TestTokenMatchClaims`); `lib/jwt/verifier_pool_test.go:7`; `app/vmauth/jwt_test.go:13`; `main_test.go:618,1489`; `main_timing_test.go:116-119` (an expired token gets 401); `oidc_test.go:47-55`.

### H. vmalert: rule and group validation

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| A group needs a name; `interval` ≥ 0; \|`eval_offset`\| ≤ interval; `eval_offset` excludes `eval_delay`; `limit` ≥ 0; `concurrency` ≥ 0 | `app/vmalert/config/config.go:77-96` | hard (app) | named error; the whole config is rejected (`:267-294`, `errors.Join`) |
| No duplicate rule in a group. Identity is a hash of expr + type + name + labels; annotations are excluded. | `config.go:100-107`, `:196-215` (`HashRule`) | hard (app) | named error |
| A rule is exactly one of `record`/`alert`, has a non-empty `expr`, and has no `__name__` label | `config.go:218-228` ("either `record` or `alert` must be set", "expression can't be empty", "invalid rule label __name__") | hard (app) | named error |
| Unknown YAML fields are rejected | `config.go:127`, `:228`, `:331` | hard (app) | named error |
| Group names are unique **within a file** only | `config.go:281-284` | hard (app) per file. I: the same name in two files is allowed, because the group ID hashes the file (`rule/group.go:211-216`). | named error |
| Expression and template validation can be switched off | `app/vmalert/main.go:69-70` (`-rule.validateTemplates`, `-rule.validateExpressions`, both default true); `-dryRun` always validates (`:113-114`); `vmalert-tool` parses with `validateTplFn=nil` (`app/vmalert-tool/unittest/unittest.go:217`) | soft (by flag) | n/a |
| Recording rules require `-remoteWrite.url`. Alerting rules require a notifier (`-notifier.url`, `-notifier.config` or `-notifier.blackhole`). | `app/vmalert/manager.go:144-149` | hard (app) at start and reload | named error |
| `-notifier.blackhole`, `-notifier.url` and `-notifier.config` are mutually exclusive | `app/vmalert/notifier/init.go:148-164` | hard (app) | named error |
| Replay: `maxDatapointsPerQuery` ≥ 1 and `timeTo` > `timeFrom`; `limit` has no effect during replay | `app/vmalert/replay.go:39-56`; `rule/group.go:554-556` (prints a warning) | hard (app) | named error; the limit is ignored with a printed warning |
| vmalert-tool: a test case needs `alertname`, `eval_time`, `expr`; `groupname` must be consistent with `disableAlertgroupLabel`; `group_eval_order` must not repeat | `app/vmalert-tool/unittest/unittest.go:208-269` | hard (app) | named error |

U: whether a negative `for:` / `keep_firing_for:` is rejected. `Rule.Validate` (`config.go:218-228`) does not check either one. `promutil.Duration` parses through `metricsql.DurationValue` (`lib/promutil/duration.go:27-38`); I did not establish whether that rejects negatives.

**Tests:** `config_test.go:104,132,147` (`TestParse_Failure`, `TestRuleValidate`, `TestGroupValidate_Failure`).

### I. vmalert: alert state transitions, `for` / `keep_firing_for`, limits

From `app/vmalert/rule/alerting.go`:

| transition / rule (I) | guarded at | failure handling |
| --- | --- | --- |
| A new series produces an alert in **PENDING** | `:543-547` | n/a |
| PENDING → **FIRING** when `ts - ActiveAt >= For`; `For=0` fires in the same round | `:596-604` | n/a |
| PENDING alert absent from a round → **deleted** (no INACTIVE state), plus stale series | `:562-569` | n/a |
| FIRING alert absent → stays FIRING until `keep_firing_for` elapses (`KeepFiringSince`), then **INACTIVE** with `ResolvedAt`, plus stale series | `:573-593` | n/a |
| An INACTIVE alert that returns goes back to **PENDING** with a fresh `ActiveAt` ("INACTIVE => PENDING") | `:528-535` | n/a |
| An alert present again resets `KeepFiringSince` | `:539` | n/a |
| INACTIVE alerts are dropped after `resolvedRetention = 15 * time.Minute` | `:436`, `:508-513` | n/a |
| A duplicate labelset in one result (for example after `__name__` removal) fails the evaluation | `:518-524`; `rule/rule.go:43` (`errDuplicate`) | named error. **Partial write (I):** alerts processed earlier in the same loop are already mutated (`:528-539`) when the function returns. |
| More active+pending alerts than `limit` → **all alerts of the rule are wiped**: `ar.alerts = map[uint64]*notifier.Alert{}` | `:607-611`; the limit comes from group `limit` or `-rule.resultsLimit` (`rule/group.go:28-31`, `:140-144`) | named error in rule state, plus state reset. **Writer working against a guard (I):** previously FIRING alerts vanish without an INACTIVE transition, so no resolve notification goes out; resolution depends on Alertmanager's `endsAt`. |
| Templating errors do not stop alert processing ("only set error in current state, but do not break alert processing") | `:482-486`, `:496-499` | logs and continues |
| State restore (`ActiveAt` from `ALERTS_FOR_STATE`) only for `For > 0`, only for PENDING, only on the first evaluation | `:812-814`, `:861-863`; trigger `rule/group.go:437-438` | logs and continues on failure (`alerting.go:549-555`) |
| Partial datasource responses (`isPartial`) do not block state transitions; they are exposed to templates only | `:464`, `:495`, `:634`; `rule/utils.go:109-114` | I: alerts can fire or resolve on partial data |

**Notification send rule** (`alertsToSend`, `alerting.go:857-899`): PENDING is never sent. FIRING is sent when `End.Before(LastSent)`, INACTIVE when `ResolvedAt.After(LastSent)`, otherwise after `-rule.resendDelay`. `End = now + resolveDuration`, where `resolveDuration = 4 × max(interval, resendDelay)`, capped by `-rule.maxResolveDuration` (`rule/group.go:688-699`).

**Recording rules** (`rule/recording.go`): the result count is capped by `limit` (`:222-225`, named error). A duplicate labelset after renaming the series to the rule name is a named error (`:233-238`). Series that disappeared get a stale NaN (`:244-252`). `__name__` is overwritten with the rule name, an empty-valued extra label removes that label, and a conflicting existing label is renamed `exported_<name>` (`:299-330`).

**Tests:** `rule/alerting_test.go:210` (`TestAlertingRule_Exec`), `:824` (`TestGroup_Restore`), `:1089,1117` (limit), `:1291` (`TestAlertsToSend`), `:1445` (`TestAlertingRuleExec_Partial`); `rule/recording_test.go`.

### J. Notifier behaviour

| rule (I) | guarded at | failure handling |
| --- | --- | --- |
| Global alert relabeling can drop an alert (empty labels → skipped); per-notifier relabeling likewise | `notifier/init.go:292-304`; `notifier/alertmanager.go:104-126` | silently drops (by config) |
| A non-2xx Alertmanager response is an error | `alertmanager.go:169-175` | named error. No in-call retry (`:81-101`); I: the retry is the next evaluation's resend (`alertsToSend` updates `LastSent` before `Send`, `alerting.go:893`). |
| `context.Canceled` (shutdown or group update) is not reported | `alertmanager.go:89-94`; `rule/group.go:773-779` | swallowed silently (by design) |
| Failures in remote write of rule results: queue full or client closed → dropped. A send keeps retrying up to `-remoteWrite.retryMaxTime`, then drops. 4xx other than 429 is never retried. | `app/vmalert/remotewrite/client.go:146-167`, `:306-370`, `:442` | named error, then drop with metric `vmalert_remotewrite_dropped_rows_total` |

### K. vmctl

| rule (I) | guarded at | strictness | failure handling |
| --- | --- | --- | --- |
| `vm-native` migration needs a non-empty `--vm-native-filter-match` | `app/vmctl/main.go:409-411` | hard (app) | named error |
| Time ranges: start before end | `app/vmctl/stepper/split.go:27` | hard (app) | named error |
| Backoff config: retries > 0, factor > 1, min duration > 0 | `app/vmctl/backoff/backoff.go:31-37` | hard (app) | named error |
| A resumed migration must have the same params (state-file header) | `app/vmctl/migrationstate/state.go:72-110` ("unexpected header in state file ... remove the file to start the migration over") | hard (app) | named error |
| A confirmation prompt comes before migration | `app/vmctl/utils.go:19-26`; callers `vm_native.go:104`, `:388`, `prometheus.go:55`, `influx.go:53` and others | **soft**: auto-confirms when `--s` (silent) is set **or when stdout is not a terminal** (`utils.go:23-26`); skipped for inter-cluster per-tenant (`vm_native.go:384-393`) | silently corrects (auto-yes) |

### L. vmui (client-side guards)

| rule (I) | guarded at | strictness |
| --- | --- | --- |
| Display series limits per tab (table 100, chart 20, code 1000; 0 disables) | `app/vmui/packages/vmui/src/constants/graph.ts:5-9`; applied in `hooks/useFetchQuery.ts:87-133`, `pages/RawQueryPage/hooks/useFetchExport.ts:107`; settings UI `components/Configurators/GlobalSettings/LimitsConfigurator/LimitsConfigurator.tsx:63` ("Set to 0 to disable the limit") | client-only, by design: the state lives in browser storage (`utils/storage.ts:7` `SERIES_LIMITS`); the server still returns everything |
| Maximum number of query fields | `utils/query-string.ts:16`, `pages/CustomPanel/QueryConfigurator/QueryConfigurator.tsx:277` | client-only |
| Partial-response warning shown | `components/Configurators/QueryEditor/QueryEditor.tsx:68-70` | client-only (display) |
| Tenant from URL `/select/<id>/` | `utils/tenants.ts:3-31` | client-only (routing helper, no access control) |

No vmui call site for delete_series, cache reset, metric-names reset, `authKey` or `/-/reload` turned up in `src/` (grep scope: `*.ts`, `*.tsx`).

---

## Soft and client-only rules

1. **Extra-filter visibility (C)** is soft. Bypass paths: `/api/v1/series/count` (`prometheus.go:752`), `/api/v1/metadata` (`:728`), graphite `/tags`, `/tags/<tag>`, `/metrics/find|expand|index.json`, `/api/v1/status/metric_names_stats`, and labels APIs under `-search.ignoreExtraFiltersAtLabelsAPI`. I: if vmauth isolates users by injecting `extra_label`, these paths return label names, values, metadata or counts outside the user's filter, unless vmauth url_maps also block those paths.
2. **Delete limit and cache reset (D)** are soft: graphite `/tags/delSeries` has no `maxDeleteSeries` cap (`tags_api.go:64`) and no rollup-cache reset.
3. **CSRF on reload (D)** is soft: vmalert and vmauth `/-/reload` skip `CheckCSRF`.
4. **Brute-force slowdown (F)** is soft: not applied when only JWT users are configured (`main.go:991-993`).
5. **`count_values` series cap (A)**: other aggregates are not bound by `-search.maxSeriesPerAggrFunc`.
6. **vmctl confirmation (K)** is soft: it auto-confirms on a non-TTY stdout.
7. **vmui series limits (L)** are client-only by design.

## Writers that work against a guard

- **vmalert `limit` exceeded** wipes all alerts of the rule (`alerting.go:607-611`), cutting the FIRING → INACTIVE path and its resolve notification (I).
- **vmauth invalid token → `unauthorized_user`** (`main.go:868-873`): a request with wrong credentials gets anonymous access when anonymous routes exist (I, by design).
- **vmauth bearer token accepted as Basic-Auth username** (`auth_config.go:1307-1310`) widens the accepted credential forms.
- **JWT `skip_verify`** (`jwt.go:294-296`) bypasses the signature check by config.
- **`-search.ignoreExtraFiltersAtLabelsAPI`** (`prometheus.go:66-69`, `:1322`) turns off the extra-filter guard on the labels APIs by config.
- **`-search.disableCache` / `-search.disableAutoCacheReset`** (`eval.go:37`, `rollup_result_cache.go:40-44`) turn off the cache freshness rule.

## Failure handling

Grouped by kind. All entries are citations above.

- **Silently corrects:**
  - over-long `timeout` → flag max (`searchutil.go:37`, `:83`);
  - `start > end` → `end = start + step` (`prometheus.go:1026-1028`);
  - `end < start` → `end = start` (`:1309-1311`);
  - `step <= 0` → default (`:835-837`);
  - `topN` clamped (`:649-656`);
  - out-of-range timestamps clamped (`lib/httputil/time.go:35-40`);
  - empty extra filters dropped (`searchutil.go:185`, `:209`);
  - clashing client query args dropped by vmauth (`target_url.go:36-45`);
  - missing tenant → `0:0` (`path.go:104`, `jwt.go:723-727`);
  - unsafe SSO redirect → `/` (`sso.go:212-221`);
  - vmctl prompt auto-yes on non-TTY (`utils.go:23-26`).
- **Logs and continues:**
  - vmalert templating errors (`alerting.go:482-486`, `:496-499`);
  - restore failure (`:549-555`);
  - vmauth / vmalert config reload failure keeps the old config (`auth_config.go:890-896`; `vmalert/main.go:344-361`);
  - rollup-cache reset warning (`rollup_result_cache.go:75-80`).
- **Swallowed silently** (log only with `-logInvalidAuthTokens`): JWT parse, expiry, issuer and signature failures (`app/vmauth/jwt.go:243-334`); vmalert/notifier `context.Canceled` (`alertmanager.go:89-94`, `group.go:773-779`).
- **Named errors:** all limits in A, the config validators in F, G, H and J, delete-API constraints, and the 401/403/405/429 access errors.

## Atomicity

- **vmalert config reload** (`app/vmalert/main.go:344-378`) is not atomic across steps. `notifier.Reload()` runs first (`:344`), then `templates.Load` (`:349`), then rule parse (`:356`), then `m.update` (`:372`). A failure after `notifier.Reload` leaves the new notifier config live with the old rules (I: partial apply). Inside `manager.update` (`manager.go:157-197`), removed groups are closed and new ones started under the lock, and changed groups are updated concurrently after the lock is released, so a reload is applied group by group, not all at once.
- **vmauth config reload** is atomic from the reader's view: everything is parsed first, then swapped through `atomic.Pointer` (`auth_config.go:918-1000`). It does start OIDC discovery (`:984`) before user parsing succeeds (`:993-996`). I: a failed parse can leave a started discovery pool behind (U: whether it is stopped).
- **vmalert alert-state update** on a duplicate labelset returns partway through the loop (`alerting.go:518-524`), after earlier alerts were mutated: a partial in-memory update (I).
- **vmalert rule execution then remote write then notify** (`rule/group.go:769-817`): state is updated in memory, then pushed to remote write (best effort, `:783-797`), then notified. Failures in either sink do not roll back state; `LastSent` is advanced before the send (`alerting.go:893`).
- **Graphite `/tags/delSeries`** deletes path by path in a loop (`tags_api.go:46-69`). An error on path k leaves paths 1..k-1 deleted (partial write, I).
- **vmctl migration** is resumable: each unit is marked done in a state file after it completes (`migrationstate/state.go:156-170`), and an incomplete last line is truncated on load (`:105-110`).

## Scheduled and asynchronous work

| rule depending on later work | trigger | reaches handler? |
| --- | --- | --- |
| vmalert evaluates groups every `interval` (with offset/alignment) | ticker `rule/group.go:411` (`time.NewTicker(g.Interval)`), first eval `:438` | yes, E (`eval` → `execConcurrently` `:374-393`) |
| Alert state restore on the first evaluation only | `getRemoteReadQuerier` passed only to the first `eval` (`group.go:414-438`) | yes, E |
| INACTIVE alert cleanup after 15 min | runs inside each `exec` (`alerting.go:508-513`), so it depends on the evaluation ticker | yes, E (only while the rule keeps evaluating) |
| vmalert periodic config re-read | `-configCheckInterval` ticker `vmalert/main.go:306-311`, SIGHUP `:331`, `/-/reload` → `SelfSIGHUP` (`web.go:237`) | yes, E |
| vmauth periodic config re-read | `-configCheckInterval` ticker `auth_config.go:887-891`, SIGHUP `:913-915`, `/-/reload` (`main.go:174`) | yes, E |
| Rollup cache reset when old samples are ingested | callback `promql.ResetRollupResultCacheIfNeeded` wired at `app/victoria-metrics/main.go:99` and called on writes at `app/vmstorage/vmstorage.go:137`; background loop every 5 s `rollup_result_cache.go:72-84` | yes, E |
| Firing alerts auto-expire at Alertmanager when not re-sent | `End = now + resolveDuration` (`alerting.go:890`, `group.go:688-699`); the expiry itself happens in Alertmanager | trigger is outside this code (U) |
| Notifier failure retry | none in the notifier; relies on the next evaluation's resend (`alerting.go:871-885`) | I: implicit |
| vmalert remote-write retry | backoff loop `remotewrite/client.go:306-370` | yes, E |

No handler without a trigger, and no trigger without a handler, turned up in this scope.

## Unknowns

- **U1.** Cluster vmselect HTTP tenant extraction and isolation (`/select/{accountID}:{projectID}/...`): the code is not in this tree's `app/vmselect`. Select-side tenancy here is only the RPC wire field (`lib/vmselectapi/server.go:359-368`), which has no authorization.
- **U2.** Whether partial responses (`isPartial`, `-search.denyPartialResponse`) exist at all for this single-node vmselect. No such flag or field was found under `app/vmselect` (grep `isPartial|denyPartialResponse`). vmalert and vmui consume the field.
- **U3.** Whether negative `for` / `keep_firing_for` durations are rejected (see H).
- **U4.** How storage enforces `MaxMetrics` and whether it errors or truncates (storage group).
- **U5.** Whether the OIDC discovery pool started by a failed vmauth reload is stopped.
- **U6.** Who may reach the vmselect RPC port (`deleteSeries_v5`, `resetMetricNamesStats_v1`). Only the handshake was observed (`lib/vmselectapi/server.go:182-196`).

## Commands run

- `cat` of the brief and `0-sources.md`; `ls` of scope directories.
- `grep -rn` for limit/auth flags, `CheckAuthFlag|RegisterAuthKeyProtectedPathsFunc`, `GetExtraTagFilters`, `Errorf(` in validators, `State(Pending|Firing|Inactive)`, `IsExpired|MatchClaims|Verify|CanRead|CanWrite|nbf|aud|Iat`, `tenant|accountID|projectID`, `ResetRollupResultCache*`, vmui `confirm|MAX_|limit|isPartial|delete_series|authKey`, `func Test` in tests.
- `sed -n` over the cited line ranges in each file listed above.
