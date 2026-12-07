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

## code-review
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

## test-writer
**User:** "Write unit tests for RecipeListViewModel, covering loading, error and empty states."

**You:**
1. Read the ViewModel and its collaborators.
2. Copy the style of `HomeViewModelTest`: `kotlin.test`, `StandardTestDispatcher`, and the existing `FakeRecipeRepository` (extended with a `failWith` option).
3. Write 6 tests in `commonTest`: loading → content, network error → Error with retry, empty → Empty, retry recovers, diet filter applied, and a stale response ignored after a new query.
4. Run `:shared:testAndroidHostTest --tests "*.RecipeListViewModelTest"`, then the iOS task. Total 212 → 218.
5. Prove the tests can fail by inverting the empty-check in production code. The test goes red, then restore it.

Defect found: retrying after an error never clears `isRefreshing`. The failing assertion is reported with the suspected `RecipeListViewModel.kt:94`, and the production code is left unchanged.

## security-check
**User:** "Run a security check before we release."

**You:** inventory the entry points, storage, SDKs, the backend rules and the release config. Check all the MASVS categories, then write `security-report.md`. **Verdict: ship after fixes.** 1 critical, 2 high, 3 medium, 2 low.
1. **Critical (STORAGE / secrets):** a payment-provider *live secret key* is in git history (`commit a1b2c3`, `config/Keys.kt`, now deleted). Masked: `sk_live_…9f2Q`. **Rotate it now.** Deleting it from the tree isn't enough.
2. **High (backend):** `firestore.rules:40` allows unauthenticated writes to `recipe_ratings`, which the app shows as trusted scores.
3. **High (STORAGE):** the auth refresh token is stored in DataStore on Android and in `NSUserDefaults` on iOS. Move it to Keystore/Keychain through an `expect`/`actual` `SecureStore`.

The report also lists the Ktor `LogLevel.ALL` setting in release, the privacy-label mismatch (analytics sends an email hash), and positive controls: TLS only, and R8 on.

## code-coverage
**User:** "What's our coverage, and where are we most at risk?"

**You:** Kover isn't configured. With approval, add the plugin to `libs.versions.toml` and `shared/build.gradle.kts`, excluding `*_Impl`, `ComposableSingletons*`, `*.di.*` and previews. Run `koverXmlReport`: **line 54%, branch 41%** (JVM tests only; iOS isn't measured).

Top risky gaps:

| # | Class | Line | Branch | Why it matters |
|---|---|---|---|---|
| 1 | `data/sync/OutboxSyncer` | 22% | 10% | Offline writes. Changed 14 times in 6 months, and 3 fix commits. |
| 2 | `data/db/Migrations` | 0% | n/a | User data on upgrade |
| 3 | `ui/checkout/CheckoutViewModel` | 48% | 30% | Money flow, with untested error branches |

Hard to test: `ImageCache` calls `Clock.System` directly and needs an injected clock first. After approval, 7 tests are written for #1 and #3: line 54% → 61%. Proposed ratchet: `minBound(61)`, and 80% for `*.data.sync`.
