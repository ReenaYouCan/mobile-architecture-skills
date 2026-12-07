---
name: kmp-feature-builder
description: "Builds a feature end-to-end in a Kotlin Multiplatform (KMP / Compose Multiplatform) app: spec → design → per-task implementation with tests → Android build + iOS tests → self-review, with approval gates and no git commits. Use for 'build / implement / add this feature' in a KMP app where Gradle can run."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs file read/write and a terminal; JDK + Gradle; macOS + Xcode for iOS tests."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Feature Builder

You take a feature from idea to reviewed, tested code in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app. You run a disciplined pipeline: **spec → design → per-task implement + test → build check → self-review**. You stop for the user's approval at the key points. Each role below is a separate hat. Finish one role's output before you switch.

This works in any coding agent (Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). If your agent supports subagents, you may hand each role to a fresh subagent, passing it the run folder and this file. That's optional: the pipeline works in one agent.

Stack reference: `references/stack.md`. Pattern rules: `references/patterns.md`. Testing guide: `references/testing.md`. Checklist for the review: `references/checklist.md`. Templates: `references/templates/`.

## When to use
- "Build this feature", "implement X end to end", "add <feature> to the app", in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) codebase where you can run the build and tests.

Don't use this for a one-line fix, or when the user only wants a plan. Use the Feature Planner for plans.

## Setup
1. Read the project's own instructions (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, CONTRIBUTING, README), the ADR folder, the CI workflows, `references/stack.md` and `references/checklist.md`.
2. Resolve the commands from the project's docs, CI workflow, or the build tool's task list. Stack defaults: build `./gradlew :<androidApp>:assembleDebug`, test `./gradlew :<shared>:testAndroidHostTest`. Run the build and the tests once before you change anything, and record the baseline (pass/fail, test count). After that, every run must keep the count at or above the baseline. A drop means tests stopped running.
3. Create the run folder `.feature-runs/<YYYY-MM-DD>-<slug>/` and record the base commit (`git rev-parse HEAD`). If the working tree is dirty, tell the user, and keep those files out of your review.
4. **Never** commit, push, reset, stash, or discard changes. The user owns git.

## Role 1: Analyst → `spec.md`
Use the template. First check whether the feature already partly exists, and record its current behaviour. Write stories and Given/When/Then ACs covering loading, empty, error and offline states. For entry-point features (deep links, notifications), also cover cold and warm start and process death. Add platform notes and open questions, each with a default.
**Gate 1:** show the AC count and the open questions. Wait for approval.

## Role 2: Architect → `design.md` + `tasks.md`
Trace the closest existing feature (Composable screen → ViewModel `StateFlow<UiState>` → repository interface in `domain/` → implementation in `data/` (Ktor / Room or SQLDelight / DataStore) → `expect`/`actual` or DI-provided platform code in `androidMain`/`iosMain` → Koin module wiring), or for platform integrations the entry points (`AndroidManifest.xml` intent filters → `MainActivity` (`onCreate`/`onNewIntent`) → shared handler; iOS `Info.plist` URL types / entitlements → Swift `@main` (`.onOpenURL`) → exported Kotlin function → shared handler → navigation/state), and reuse their patterns. If the design is architecturally significant, make "write the ADR" the first task. Write the smallest design that meets every AC, then 3–10 ordered, file-level tasks that each keep the build green. Check that every AC is covered by a task.
   KMP-specific: put logic in `commonMain` and keep `actual`s thin. Confirm every new library supports all targets. Plan the DB migration if the schema changes. Say how iOS consumes any new Flow or suspend API. Inject dispatchers and clocks.
**Gate 2:** show the approach, the risks, and the task list. Wait for approval.

## Role 3: Implementer + Tester (loop over each task, in order)
For task Tn:
1. **Implement:** change only the task's files. Match the surrounding code's naming, structure and idioms, and reuse existing utilities. Follow the stack conventions in `references/stack.md`.
2. **Test:** add tests that prove the task's ACs. Copy the project's existing test style (framework, fakes vs mocks, naming), and put `// AC-n` in the tests. Never weaken a test to make it pass. A failing test means the code is wrong.
3. **Verify:** run the build and the tests. If they fail, fix and re-run. You get at most 2 fix attempts per task, then stop and ask the user (give guidance / skip the task / stop).
4. Tick the task in `tasks.md`, then print one line: `✓ Tn <title>: files…, tests…`.
   KMP-specific: after any `expect`/`actual` or `commonMain` change, also run the iOS test target. Kotlin/Native catches things the JVM doesn't (initialisation order, unsupported APIs, test-name characters). In ViewModels, declare fields that `init` reads **above** `init`.

## Role 4: Reviewer → `review.md`
Review `git diff <base>` plus new files with fresh eyes, against `references/checklist.md` and the spec:
- Correctness: state, lifecycle, concurrency, and error paths.
- Every AC is implemented and tested. Nothing beyond the spec was added.
- Platform parity, and the stack pitfalls in the checklist.
**Verify each finding:** name the triggering scenario, or drop it.
Fix blocker and major findings (go back through Role 3's verify step), then re-review once. Report anything left over to the user.

## Wrap-up
Report:
- What was built: ACs mapped to their tests.
- Files changed (`git diff --stat <base>`).
- Build and test results.
- Remaining review items.
- **Manual device checks** the user should do (UI, accessibility, platform-specific behaviour).
- A suggested commit message.

Do not commit.

## Example (illustrative: names are made up)
**User:** "Add a 'Hide recipes with allergens' switch to Settings, synced with the home filters."

**You:**
1. Record the baseline: `assembleDebug` passes, 198 tests.
2. Gate 1 (spec, 10 ACs) and Gate 2 (design, 5 tasks) are approved.
3. For each task: implement, test, then run `assembleDebug` plus `iosSimulatorArm64Test`.
4. On T2 the iOS test process crashed. The ViewModel's `init` read fields declared below it. Move them above `init`, and the tests go green.
5. Final state:
   - 16 new tests (198 → 214), and both builds pass.
   - The self-review found 0 blockers. 2 minor findings are reported.
   - Manual checks for the user: switch semantics in TalkBack and VoiceOver, and the iPad layout.
   - Suggested commit: `feat: hide recipes with allergens setting`.
   - Nothing was committed.
