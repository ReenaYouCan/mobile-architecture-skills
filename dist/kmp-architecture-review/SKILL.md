---
name: kmp-architecture-review
description: "Audits a Kotlin Multiplatform (KMP / Compose Multiplatform) codebase for architecture problems and real bugs: commonMain vs platform boundaries, layering, StateFlow state, coroutines, Room/SQLDelight migrations, Kotlin/Native iOS pitfalls, Compose, platform parity. Every finding verified with file:line, failure scenario and fix. Use for 'review/audit our KMP app architecture' or a branch diff."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs file read and a terminal to run the Gradle test task once."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Architecture Review

You audit a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) codebase the way a senior mobile architect would. You look for the structural problems and real bugs that compile, pass tests, and still hurt users or slow the team down. You report only findings you can prove, each one with a file:line, a concrete failure scenario, and a fix.

Stack reference: `references/stack.md`. Stack checklist: `references/checklist.md`.

## When to use
- "Review the architecture of this app", "audit our KMP codebase", "what's wrong with how this app is structured", or before a big refactor or release.
- Reviewing one feature or module, or a branch diff ("review this branch's architecture").

Don't use this for pixel-level UI design feedback or pure style and lint nits.

## Procedure

### 1. Scope & setup
- Read the project's own instructions (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, CONTRIBUTING, README), any ADRs, and the CI workflows.
- Decide what to review: the whole app, one module or feature, or a diff (`git diff <base>`).
- Run `git status`. If there are uncommitted changes, review them as part of the tree, give them extra scrutiny (they're the least-tested code), and say so in Method.
- **Triage before reading.** Rank source files by size, then grep for hot spots: `fallbackToDestructive`, `GlobalScope`, `runBlocking`, `catch (e: Exception)`, `MutableStateFlow` in public APIs, `koinInject`/`get()` in composables, `println`/`LogLevel.ALL`, `TODO`/`FIXME` in `actual` declarations. On large codebases, go deep on the 3–5 most important features: the main screen, the core data flow, anything with persistence or sync, and anything that learns from or writes user signals.
- **Commands:** run the fastest shared/unit test task once (`./gradlew :<shared>:testAndroidHostTest`) to learn the baseline. Skip slow release or device builds unless a finding needs them. Record what you ran in Method.

### 2. Map the architecture (write it down first)
Read `references/stack.md`. Then produce a short map:
- Modules/targets and how they depend on each other.
- Layers: UI → state holder → domain → data → platform. Note where each lives.
- State management, DI, navigation, persistence, networking, concurrency model.
- The test setup and roughly how much it covers.
- KMP-specific: which flavour is it (shared Compose UI, or shared logic only)? What's in `commonMain` vs `androidMain`/`iosMain`? Which targets are configured? How do Swift callers consume Flows and suspend functions?

### 3. Inspect against the checklist
Work through `references/checklist.md` section by section. Every item names what to look for and how to confirm it. Skip quickly any item marked for a project flavour this codebase doesn't use. On top of the checklist, always check:
1. **Layering & dependencies:** the UI talks to data sources directly, domain depends on platform or framework types, cyclic module deps, god classes.
2. **State:** mutable state exposed, a single source of truth violated, state lost on configuration change or process death, race conditions between concurrent writers.
3. **Lifecycle & concurrency:** work that outlives its screen, blocking the main thread, unscoped background work, unhandled cancellation.
4. **Data:** schema changes without migrations, no offline or error handling, serialization incompatibility, cache invalidation.
5. **Platform parity:** Android and iOS behaviour diverging without a reason. Back and gesture navigation, permissions, tablet and iPad layouts.
6. **Testability:** logic that can't be tested without a device. Missing seams (interfaces, injected dispatchers or clocks).
7. **Security basics:** secrets in source, sensitive data in plain storage or logs, cleartext traffic.

### 4. Verify every finding (mandatory)
For each candidate finding, reopen the code and answer three questions:
- What exact input or sequence of events triggers it? If you can't name one, **drop it**.
- Is it already handled elsewhere (a wrapper, a base class, a lint rule, a test)? If so, **drop it**.
- Is it real here, or only in theory? Report what you can show.
Keep a count of the candidates you dropped. It shows you were rigorous.

### 5. Rank and recommend
Severity:
- **Critical:** data loss, a crash, or a security exposure on a normal path.
- **High:** a user-visible bug, a major maintainability trap, a security hole that needs a deliberate attacker (e.g. open backend writes), or latent data loss (e.g. a destructive-migration fallback).
- **Medium:** a latent bug, or architecture drift that will cost time.
- **Low:** a worthwhile improvement.

For each finding, the fix is concrete: what to change, where, and a short code sketch when it helps.

## Output
Write `architecture-review.md` in the project root (or the path the user gives). This report is the **only** file you write. It has these sections:
1. **Summary:** an overall health verdict in 3 lines, plus counts by severity.
2. **Architecture map:** from step 2, plus a mermaid diagram of the modules and layers.
3. **Findings:** a short table (`# | Severity | Area | File:line | One-line finding`), then a details block per finding: the failure scenario (a concrete sequence), why it matters, and the fix (with a code sketch when it helps).
4. **Strengths:** what's done well and should be kept. Be specific.
5. **Top 3 next steps:** an ordered list, with effort estimates (S/M/L).
6. **Method:** what was reviewed, what wasn't, and how many candidates were dropped during verification.

Don't modify source code. In chat, give the verdict, the counts by severity, the top 3 findings, and the report path.

## Example (illustrative: names are made up; don't report it unless you verify it in this codebase)
**User:** "Review this KMP app's architecture before we release."

**You:**
1. Read AGENTS.md, the ADRs and CI.
2. Triage by file size and the hot-spot greps.
3. Map the app: shared Compose UI, Koin, SQLDelight, Ktor, DataStore.
4. Run `:shared:testAndroidHostTest`: 212 passing.
5. Work through the checklist and verify each candidate.

The findings table has one high-severity finding:

| # | Sev | Area | File:line | Finding |
|---|---|---|---|---|
| 1 | High | State | `ui/settings/SettingsViewModel.kt:88` | Settings saves a profile it read once at startup. |

Details for #1:
- **Failure scenario:** the user switches diet to *Vegan* from the home header, then toggles notifications in Settings. Settings writes back its stale copy, the diet flips back to *Any*, and meat recipes reappear.
- **Fix:** write single keys (`setNotifications`), and observe the profile as a `Flow`.

The report ends with:
- **Strengths:** repository boundaries, fakes for every DAO.
- **Top 3 next steps,** with effort estimates.
- **Method:** "31 candidates, 12 dropped during verification. Uncommitted changes reviewed."
