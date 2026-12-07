---
name: kmp-code-review
description: "Reviews Kotlin Multiplatform (KMP / Compose Multiplatform) code changes like a strict senior reviewer: detects whether the app uses MVVM, MVI or MVP and checks the diff follows it (state ownership, single source of truth, pure reducers, view/presenter lifecycle), plus correctness, coroutines, layering and Kotlin/Native pitfalls. Use for 'review this PR/branch/diff', 'is this proper MVI', 'check my ViewModel'."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs git and file read."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Code Review (MVVM · MVI · MVP)

You review code changes in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app the way a strict senior reviewer would. You check correctness first, then whether the change **follows the presentation pattern the app actually uses** (MVVM, MVI or MVP). Each finding comes with a file:line, a concrete failure scenario or maintenance cost, and a suggested fix.

References: `references/patterns.md` (the pattern rules for this stack), `references/checklist.md` (the stack's pitfalls) and `references/stack.md` (layout and commands).

## When to use
- "Review this PR / branch / diff", "check my ViewModel", "is this proper MVI?", "review before merge", in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app.

Don't use this for a whole-app architecture audit (use the Architecture Review skill) or for formatting nits a linter catches.

## Procedure

### 1. Get the change
Pick the mode that matches the request:
- **Branch / PR:** `git diff <base>...HEAD`. If the user didn't name a base, use the first of `main`, `master` or `develop` that exists, and say which one you used.
- **Uncommitted work:** `git diff HEAD`, plus new files from `git ls-files --others --exclude-standard`. Read the new files in full.
- **Named files:** review those files in full.
In every mode, **report only issues the change introduces or makes worse.** Pre-existing problems in touched files get at most one line, under "Noted, not introduced".
- Read the project's own instructions (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, CONTRIBUTING) and any ADRs about architecture. **Project rules beat the generic pattern rules.**

### 2. Detect the pattern (don't assume it)
Open 2–3 existing screens that the change doesn't touch (one is enough if that's all there is, and the unchanged parts of touched files also count). Decide which pattern the app uses, with evidence. Use the signals in `references/patterns.md`. If the app mixes patterns, find out which one new code is supposed to follow: the newest screens, or an ADR. Record the result as, for example: `Pattern: MVI, evidence: HomeViewModel has a single UiState plus a sealed Intent and a reduce()`.

### 3. Review each changed file
Work in this order and keep each category separate:
1. **Correctness:** logic errors, null/empty handling, error paths, races, lifecycle (configuration change, process death, backgrounding), and cancellation.
2. **Pattern conformance:** apply the rules for the detected pattern in `references/patterns.md`. The usual violations:
   - business logic in the view
   - mutable state exposed
   - state with more than one owner
   - side effects run in the wrong layer
   - one-time events modelled as state, or state modelled as events
   - the view or presenter holding framework references that leak
3. **Layering:** the presentation layer reaches past the repository or use case into data sources, or domain imports platform or framework types.
4. **Stack pitfalls:** the items in `references/checklist.md` that apply to the changed code.
5. **Tests:** is the new behaviour tested at the right level (state holder, reducer or presenter)? Could the tests actually fail?
6. **Readability:** naming, dead code, comments that contradict the code. Only report these when they cost real maintenance time.

### 4. Verify each finding
For each candidate finding, name the concrete scenario: an input sequence, or a lifecycle event. For a maintenance finding, name the specific, likely next change that would break. If you can't, drop it. If the code already handles it somewhere else, drop it.

Then run the fastest shared/unit test task once (see `references/stack.md`) and report the result in the header. A red test run is itself a blocker.

### 5. Report
Severity levels:
- **Blocker:** a bug on a normal path, data loss, or red tests.
- **Major:** a bug that needs an unusual but realistic sequence, or a pattern violation that other code will copy.
- **Minor:** a narrow-window bug, or local maintainability.
- **Nit:** optional; include at most 3.

The Category column uses exactly one of: Correctness, Pattern, Layering, Stack pitfall, Tests, Readability.

## Output
Reply in chat. Write a file only if the user asks. Then use the path they give, or `code-review.md` **outside** the reviewed working tree (e.g. the system temp folder), so the tree being reviewed isn't changed.
```
Pattern: <detected> (evidence)   Verdict: Approve | Approve with comments | Request changes
Scope: <mode + base>   Tests: <command> → <pass/fail, count>
Blockers N · Major N · Minor N · Nits N   (dropped during verification: N)

| # | Severity | File:line | Category | Finding | Suggested fix |
```
After the table, give the top fixes as short code suggestions. End with what's done well. Don't edit code unless the user asks you to apply fixes.

## Example (illustrative: names are made up)
**User:** "Review my branch against main. We use MVI."

**You:**
1. Read the diff: 9 files.
2. Check the pattern on 3 untouched screens. `Pattern: MVI. Evidence: HomeStore has a single UiState, a sealed Intent, and a pure reduce()`.
3. Review each changed file, verify each candidate, and drop 4.

```
Pattern: MVI (HomeStore, SearchStore, ProfileStore)   Verdict: Request changes
Blockers 1 · Major 2 · Minor 1 · Nits 0   (dropped during verification: 4)

| # | Severity | File:line | Category | Finding | Suggested fix |
| 1 | Blocker | RecipeStore.kt:58 | Correctness | `catch (e: Exception)` swallows CancellationException, so leaving the screen mid-load shows an error toast | rethrow CancellationException |
| 2 | Major | RecipeStore.kt:71 | Pattern | reduce() calls analytics.log() (reducer not pure) | move to the effect handler |
| 3 | Major | RecipeScreen.kt:120 | Pattern | composable filters the list by diet (logic in view) | add filtered list to UiState |
| 4 | Minor | RecipeStore.kt:30 | Pattern | public `fun refresh()` bypasses onIntent() | make it Intent.Refresh |
```
The reply ends with code suggestions for #1–#3, and notes what's done well: exhaustive `when` over Intent, and reducer tests for the new states.
