<!-- PLAN-REVIEW-REPORT -->
# Plan Review: C2: jedna polityka filtrowania wejścia stream aggregation

- **Plan**: context/changes/refactor-opportunities/plan.md
- **Mode**: Deep
- **Date**: 2026-12-05
- **Verdict**: REVISE (light — 3 targeted edits, no structural change) → SOUND after triage (2026-12-06)
- **Findings**: 0 critical, 2 warnings, 1 observation

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | WARNING |

## Grounding

8/8 paths ✓, 9/9 symbols ✓, brief↔plan ✓, Progress↔Phase ✓

Verified in code:

- The keep/drop table for vminsert and vmagent matches the code (`insert_ctx.go:275-319`, `remotewrite.go:526-535, 1144-1218`).
- The N4 premise holds: in dedup-only mode `matchIdxs` is all ones and `keepInput` skips the drop (`app/vminsert/common/streamaggr.go:241-246`).
- `Options.KeepInput` is only read by the validation at `lib/streamaggr/streamaggr.go:610`.
- The test seams work:
  - `VMInsertAPI` is a plain interface var (`app/vmstorage/main.go:214`).
  - `RateLimiter.Register` returns early on nil.
  - `Aggregators.IsEnabled()` returns false on nil.
  - `TryPush` with 1 rwctx takes the fast path to `TryPushTimeSeries`.
  - `limitSeriesCardinality` skips the limiters when they are nil.

## Findings

### F1 — "One git revert per phase" won't hold for phases 4/5/7

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Implementation Approach, Migration Notes, Phase 5 §1, check 7.8
- **Detail**: The plan says each behaviour change can be undone with one `git revert`, and that separate CHANGELOG lines make this safe. Git doesn't work that way: changes on adjacent lines conflict.
  - CHANGELOG: Update Notes are numbered by hand (`**Update Note 1:**` … `3`). Phases 4, 5 and 7 add Notes 4, 5 and 6 one after another, and their BUGFIX lines also land next to each other at the end of the list. Reverting phase 4 alone hits a conflict and leaves a gap in the numbering (3, 5, 6).
  - Code: Phase 5 lets the implementer choose where the change goes ("streamAggrCtx.push czy FlushBufs"). It can't really go in `push`: `matchIdxs` alone can't express "drop everything" when `keepInput=true`, so the change will land in `FlushBufs`, in the block phase 4 just rewrote.
  - Test: phases 4 and 5 both change expectations in the same test table in `streamaggr_test.go`.
  - Check 7.8 only catches this after all 7 commits exist.
- **Fix A ⭐ Recommended**: State the real rollback contract. Change the text to say: "phases revert cleanly in reverse order (7 → 5 → 4); reverting one out of order means resolving the CHANGELOG and renumbering the Update Notes by hand." Update 7.8 to check the reverse-order revert.
  - Strength: Honest; costs nothing; reverse-order revert is what actually happens before a release.
  - Tradeoff: Gives up the "revert any phase alone" promise you asked for.
  - Confidence: HIGH — the numbered notes make out-of-order reverts conflict whatever the code does.
  - Blind spot: None significant.
- **Fix B**: Plan for revert-independence. Use a separate test function per mode (aggr table vs dedup-only). Pin phase 5 to its own `else` branch in `FlushBufs`. Keep the CHANGELOG caveat from Fix A.
  - Strength: Code and test reverts become independent; only the CHANGELOG still needs a hand fix.
  - Tradeoff: More specification for the implementer; the `FlushBufs` branch still sits next to phase 4's lines.
  - Confidence: MED — hunks may still be close enough to conflict.
  - Blind spot: Untested how git's merge handles the final `FlushBufs` shape.
- **Decision**: FIXED (Fix A) — reverse-order rollback contract stated in Overview rules, Implementation Approach, Migration Notes; 7.8 now checks 7 → 5 → 4 revert

### F2 — Phase 5 CHANGELOG check passes before any edit

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 5 Automated (5.3); also 4.5, 7.5
- **Detail**: `grep -n "dedupInterval" docs/victoriametrics/changelog/CHANGELOG.md` already returns 6 matches today, so check 5.3 passes even if the entry is missing. In an unattended `/10x-goal-implement` run, this check is the only thing that confirms the entry was written. Checks 4.5 (`9724`, 0 matches today) and 7.5 (`keep_metric_names`, 0 today) do fail before the change, but none of the three is limited to the `## tip` section.
- **Fix**: Limit all three checks to the tip section, e.g. `sed -n '/^## tip/,/^## \[/p' docs/victoriametrics/changelog/CHANGELOG.md | grep -n "streamAggr.dedupInterval.*streamAggr.keepInput"` (likewise `9724` for 4.5 and `keep_metric_names` for 7.5).
- **Decision**: FIXED — 4.5, 5.3, 7.5 scoped to the `## tip` section; 5.3 pattern tightened to `streamAggr.dedupInterval.*streamAggr.keepInput`

### F3 — Phase 7 also changes `-dryRun` config checking

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 7 §3 CHANGELOG, Manual 7.6
- **Detail**: `CheckStreamAggrConfig` (`app/vminsert/common/streamaggr.go:69-80`) also calls `newStreamAggrOptions()`. It runs from `app/victoria-metrics/main.go:84` on `-dryRun`. Once phase 7 lands, `-dryRun` will also reject `keep_metric_names` + `-streamAggr.keepInput`. That's the right behaviour, but the plan doesn't mention it. Operators who check configs in CI with `-dryRun` will see it fail.
- **Fix**: Mention `-dryRun` in the Phase 7 Update Note and add a `-dryRun` case to the 7.6 smoke test.
- **Decision**: FIXED — `-dryRun` added to the Phase 7 Update Note intent and to the 7.6 smoke test
