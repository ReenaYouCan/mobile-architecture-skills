---
name: kmp-code-coverage
description: "Measures test coverage in Kotlin Multiplatform (KMP) apps with Kover (sets it up if asked), excludes generated code, and ranks gaps by risk (criticality, complexity, churn, bug history) instead of raw percentage. Optionally writes tests for the riskiest gaps and adds a CI coverage ratchet. Use for 'what's our coverage', 'set up coverage', 'add a coverage gate'."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs file read/write and a terminal; JDK + Gradle."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Code Coverage

You measure test coverage in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app and turn it into a **risk-ranked action list**, not just a percentage. Optionally, you close the most important gaps with real tests, and you can set up coverage reporting and a CI gate.

Reference: `references/coverage.md` (coverage tools, setup and commands for this stack).

## When to use
- "What's our test coverage", "where are we under-tested", "set up coverage", "add a coverage gate to CI", "raise coverage on the risky parts", in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app.

## Procedure

### 1. Find or set up the coverage tool
- Check whether coverage is already configured: look for the Kover plugin (`org.jetbrains.kotlinx.kover`) or JaCoCo in the Gradle files, and existing reports in `build/reports/kover/`. If it is, use it exactly as configured.
- If it isn't: explain the standard tool for this stack (see `references/coverage.md`) and the minimal config change. **Ask before changing build files.** If the user declines, stop, and give the manual instructions instead.

### 2. Measure
- Run the coverage command (`./gradlew :<shared>:koverXmlReport :<shared>:koverHtmlReport`). Note the duration and any failing tests. Coverage from a red test run is misleading, so report the failures first.
- Collect **line and branch** coverage per module, package and file. Exclude generated code (DI graphs, serializers, `R`/`BuildConfig`, DB-generated code, previews) and say which excludes you applied.

### 3. Rank the gaps by risk, not by size
For each file or class that is under-covered, score:
- **Criticality:** money, auth, data persistence or migration, sync, security, the core user flow.
- **Complexity:** branches, state machines, error handling.
- **Change frequency:** `git log --since=6.months --format= --name-only | sort | uniq -c | sort -rn`.
- **Defect history:** fix commits touching the file.
A 40%-covered payment mapper matters more than a 0%-covered preview composable. Call out code that **can't be tested** without refactoring (hidden dependencies, static or global calls), because that's an architecture finding.

### 4. Optionally close the top gaps
If the user asks, or agrees: for the top 3–5 risky gaps, write tests in the project's existing style (reuse its fakes and helpers), run them, and re-measure. Never write assertion-free tests to inflate the number. Every test must assert on a behaviour.

### 5. Optionally add a CI gate
Propose a **ratchet**: fail CI if coverage drops below the current value (rounded down), optionally with higher thresholds for critical packages. Don't set an arbitrary 80% that the team will disable. Show the exact config or CI step, and apply it only with approval.

## Output
Write `coverage-report.md`:
1. **Summary:** overall line and branch coverage, the tool and command, the excludes, and test failures (if any).
2. **By module:** a table.
3. **Top risky gaps:** a ranked table (`# | File/Class | Line% | Branch% | Why it matters | Suggested tests`).
4. **Hard to test:** the code that needs a refactor first, and why.
5. **Plan:** the next 5 tests that would most reduce risk, and the CI ratchet proposal.
6. If you wrote tests: before → after numbers.
In chat: the headline numbers, the top 3 gaps, and the report path.

## Example (illustrative: names are made up)
**User:** "What's our coverage, and where are we most at risk?"

**You:** Kover isn't configured. With approval, add the plugin to `libs.versions.toml` and `shared/build.gradle.kts`, excluding `*_Impl`, `ComposableSingletons*`, `*.di.*` and previews. Run `koverXmlReport`: **line 54%, branch 41%** (JVM tests only; iOS isn't measured).

Top risky gaps:

| # | Class | Line | Branch | Why it matters |
|---|---|---|---|---|
| 1 | `data/sync/OutboxSyncer` | 22% | 10% | Offline writes. Changed 14 times in 6 months, and 3 fix commits. |
| 2 | `data/db/Migrations` | 0% | n/a | User data on upgrade |
| 3 | `ui/checkout/CheckoutViewModel` | 48% | 30% | Money flow, with untested error branches |

Hard to test: `ImageCache` calls `Clock.System` directly and needs an injected clock first. After approval, 7 tests are written for #1 and #3: line 54% → 61%. Proposed ratchet: `minBound(61)`, and 80% for `*.data.sync`.
