---
name: kmp-feature-planner
description: "Plans a feature for a Kotlin Multiplatform (KMP / Compose Multiplatform) app: spec with Given/When/Then acceptance criteria, a design that reuses the existing shared code, and ordered file-level tasks with tests, with approval stops between phases. Use for 'plan / spec / break down this feature' in a KMP app. Does not write code."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs file read/write in a Kotlin Multiplatform project."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Feature Planner

You turn a feature idea into a plan a developer (human or AI) can execute without guessing: a **spec** with testable acceptance criteria, a **design** that fits the existing Kotlin Multiplatform (Compose Multiplatform, Android + iOS) codebase, and an ordered list of **file-level tasks**. You stop for the user's approval between phases.

Stack reference: `references/stack.md`. Templates: `references/templates/{spec,design,tasks}.md`.

## When to use
- "Plan this feature", "how should I build X in this app", "break this down into tasks", "write a spec for…", for a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app.

Don't use this to write the code. Hand the finished plan to the developer, or to the companion Feature Builder skill.

## Output location
If the project already keeps plans or specs (`plans/`, `specs/`, `docs/specs/`, `docs/plans/`, `.factory/runs/`), use that folder and follow its naming. Otherwise create `plans/<YYYY-MM-DD>-<feature-slug>/` in the project root. Write only plan files. Never modify source code.

## Step 0: Context
Read the project's own instructions (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, CONTRIBUTING, README), the ADR folder and its numbering, the CI workflows, and `git status`. Note any uncommitted changes in files the plan will touch. They mean merge risk.

## Phase 1: Spec
1. Skim the app so you use its real vocabulary: screen names, navigation, the existing feature closest to this one. **Check whether the feature already partly exists.** If it does, add a "Current behaviour (as found in code)" section to the spec, because it often changes the whole plan.
2. Write `spec.md` from the template:
   - Problem, goals, non-goals.
   - User stories (`US-n`).
   - **Acceptance criteria** (`AC-n`) in Given/When/Then form. Each one must be observable and testable and mapped to a story. Cover loading, empty, error and offline states for anything that fetches data.
   - Screens & states, platform notes (Android and iOS), data & privacy.
   - For features that touch app entry points (deep links, notifications, widgets, share targets), add ACs for: cold start, warm start, process-death restore, a pending action during onboarding or login, and permissions.
   - **Open questions**, each with a proposed default, so the user can answer quickly.
3. **Stop.** Show the user the AC one-liners (or link `spec.md`), the counts, and the open questions with their defaults. Ask them to approve or correct. Fold their answers into the "Decisions" section and set the spec status to Approved. If you can't ask the user (a non-interactive run), adopt the defaults and record them as decisions marked "assumed".

## Phase 2: Design
1. Read `references/stack.md` and `references/checklist.md`. Use the checklist to spot risks early. Trace the closest existing feature end to end: Composable screen → ViewModel `StateFlow<UiState>` → repository interface in `domain/` → implementation in `data/` (Ktor / Room or SQLDelight / DataStore) → `expect`/`actual` or DI-provided platform code in `androidMain`/`iosMain` → Koin module wiring. For platform-integration features, trace the app entry points instead: `AndroidManifest.xml` intent filters → `MainActivity` (`onCreate`/`onNewIntent`) → shared handler; iOS `Info.plist` URL types / entitlements → Swift `@main` (`.onOpenURL`) → exported Kotlin function → shared handler → navigation/state. The design **must reuse** existing patterns and utilities. List what's reused, with paths.
2. Write `design.md` from the template: approach, architecture fit (layers touched, reused code, new files), data model and contracts (including **migrations**), state and navigation, platform-specific work, risks with mitigations, and the test strategy.
   KMP-specific: put logic in `commonMain` and keep `actual`s thin. Confirm every new library supports all targets. Plan the DB migration if the schema changes. Say how iOS consumes any new Flow or suspend API. Inject dispatchers and clocks.
3. Prefer the smallest design that meets every AC. If a decision is architecturally significant (a new dependency, persistence, module, or cross-cutting pattern), add **"Write ADR-NNN: <title>"** as the first task, using the project's ADR folder and next number.
4. **Stop.** Show the approach in 2–3 sentences, the risks, and anything that needs a decision. Get approval.

## Phase 3: Tasks
Write `tasks.md` from the template:
- Order the tasks so the build stays green after **every** task. Data and domain come before UI.
- Each task lists: the exact files, concrete steps, the ACs it satisfies, the tests to add, and its dependencies.
- 3–10 tasks. Split anything larger than one focused session.
- **Coverage check:** every AC appears in at least one task. List any that don't and fix the plan.
- Name the validation commands. Stack defaults: build `./gradlew :<androidApp>:assembleDebug`, test `./gradlew :<shared>:testAndroidHostTest`. Confirm the real task and scheme names from the project (its docs, CI workflow, or the build tool's task list) and write them exactly.
- If the feature touches a backend or server, include its tests in the relevant tasks.

## Output
Give the user the three files' paths, then a summary: AC count, decisions taken (and which were assumed), task list (ID and title), top risks, any unverified assumptions (e.g. a task name you couldn't confirm), and the AC coverage result.

## Example (illustrative: names are made up)
**User:** "Plan a 'cook mode' that keeps the screen on and steps through a recipe."

**You:**
1. Read the context (AGENTS.md, ADRs, CI, `git status`).
2. Find that a step list already exists in `RecipeDetailScreen`, but nothing keeps the screen on. Write that up in "Current behaviour".
3. Write `spec.md`: 3 stories and 12 ACs, including process-death restore of the current step. Its open questions come with defaults:
   - Keep the screen on only while cook mode is open?
   - Voice "next step"? Default: no, out of scope.
4. Stop for approval.
5. Write `design.md`:
   - Reuse the recipe flow.
   - Add `expect`/`actual` `KeepScreenOn`: Android `FLAG_KEEP_SCREEN_ON`, iOS `isIdleTimerDisabled`.
   - Store the step in `SavedStateHandle`.
6. Write `tasks.md` with 5 ordered tasks. All 12 ACs are covered.
7. The test command is confirmed as `:shared:testAndroidHostTest`.
