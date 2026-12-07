## adr-writer
**User:** "Write an ADR for syncing saved recipes to the cloud so they survive a reinstall."

**You:**
1. Trace `SavedRecipesScreen` → `SavedRecipesViewModel` → `RecipeRepository` → `SavedRecipeDao` (SQLDelight).
2. Read the backend rules file and the build script that injects the API base URL.
3. Find `docs/adr/ADR-002-offline-first-storage.md`. It covers local storage, so this new ADR **extends** it. Match its style.
4. Write `docs/adr/ADR-003-saved-recipes-cloud-sync.md`:
   - **Options:**
     1. Supabase REST from `commonMain` via Ktor.
     2. Native Firebase SDKs behind `expect`/`actual`.
     3. Your own backend.
     4. Status quo.
   - **Decision:** option 1. The local DB stays the source of truth, and an outbox table queues offline writes.
   - **Mermaid:** `UI → ViewModel → RecipeRepository → SQLDelight (truth) → SyncWorker → Supabase`.
   - **Consequences:**
     - The schema bump needs a migration.
     - Row-level-security rules are required before launch.
     - The code differs from ADR-002, which said "no network writes". Record that.

**Reply:**
- `ADR-003` (Proposed, extends ADR-002): local DB as the source of truth, with outbox sync to Supabase over Ktor.
- Watch: the outbox migration, the RLS rules, and conflict handling for edits made on two devices.

## architecture-review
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

## feature-planner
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

## feature-builder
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
