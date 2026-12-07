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

References: `references/patterns.md` (the pattern rules for this stack) and `references/checklist.md` (the stack's pitfalls).

## When to use
- "Review this PR / branch / diff", "check my ViewModel", "is this proper MVI?", "review before merge", in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app.

Don't use this for a whole-app architecture audit (use the Architecture Review skill) or for formatting nits a linter catches.

## Procedure

### 1. Get the change
- Default scope: `git diff <base>...HEAD`, plus `git status` for uncommitted and new files. Ask for the base branch if it isn't obvious. Use `main`, `master` or `develop`, whichever exists.
- If the user names files, review those files in full.
- Read the project's own instructions (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, CONTRIBUTING) and any ADRs about architecture. **Project rules beat the generic pattern rules.**

### 2. Detect the pattern (don't assume it)
Open 2–3 existing screens that the change doesn't touch and decide which pattern the app uses, with evidence. Use the signals in `references/patterns.md`. If the app mixes patterns, find out which one new code is supposed to follow: the newest screens, or an ADR. Record the result as, for example: `Pattern: MVI, evidence: HomeViewModel has a single UiState plus a sealed Intent and a reduce()`.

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
For each candidate finding, name the concrete scenario: an input sequence, a lifecycle event, or the next change that will break. If you can't, drop it. If the code already handles it somewhere else, drop it.

### 5. Report
Severity levels: **Blocker** (bug or data loss), **Major** (likely bug, or a clear pattern violation that will spread), **Minor** (worth fixing), **Nit** (optional; include only a few).

## Output
Reply in chat. Write `code-review.md` in the project root as well if there are more than 10 findings or the user asks for a file.
```
Pattern: <detected> (evidence)   Verdict: Approve | Approve with comments | Request changes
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
