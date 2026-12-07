# KMP architecture checklist

Each item says **what to look for** and **how to confirm** it. Only report an item when you can point to the code and give a triggering scenario.

## 1. Source-set boundaries
- [ ] **JVM-only APIs in `commonMain`** (`java.*`, `String.format`, `System.currentTimeMillis`, `synchronized`, `@Volatile` from kotlin.jvm, `Dispatchers.IO` on coroutines below 1.7). *Confirm:* grep `commonMain` for `java\.|String\.format|System\.|synchronized\(`. The iOS build or tests fail, or the call works only on Android.
- [ ] **Logic duplicated in `androidMain`/`iosMain`** that could be shared. *Confirm:* similar functions in both platform source sets.
- [ ] **`expect class` with behaviour** where an interface plus DI would allow faking. *Confirm:* tests can't replace it.
- [ ] **Platform types leaking into domain** (`Context`, `NSUserDefaults`, `android.net.Uri` in domain or ViewModel signatures).

## 2. Layering & dependencies
- [ ] The UI or ViewModel calls Ktor `HttpClient`, a DAO, or DataStore directly instead of going through a repository.
- [ ] Domain depends on data-layer DTOs or DB entities. *Confirm:* imports in `domain/`.
- [ ] God ViewModel (>600 lines or >10 responsibilities) mixing networking, persistence and formatting.
- [ ] Koin `get()`/`inject()` used inside composables or domain classes (service locator) instead of constructor injection.
- [ ] Module or package cycles (`data` imports `ui`).

## 3. State management
- [ ] `MutableStateFlow`/`mutableStateOf` exposed publicly instead of a read-only `StateFlow`.
- [ ] **Two writers of the same persisted value** (e.g. one screen writes a whole settings object and another writes one key of it), so a lost update is possible. *Confirm:* find every writer of the key or object. Can a stale in-memory copy overwrite a newer value?
- [ ] State read **once** at init where a live `Flow` is needed, so it goes stale after a change on another screen.
- [ ] Fields that `init {}` work reads, but which are declared **below** `init`. With an eager or unconfined dispatcher this reads uninitialised fields, and Kotlin/Native can crash outright. *Confirm:* the declaration order in the ViewModel.
- [ ] UI state as several separate flows that can be observed inconsistently, where one immutable `UiState` is needed.

## 4. Coroutines & lifecycle
- [ ] `GlobalScope`, or a hand-rolled `CoroutineScope(...)` that's never cancelled.
- [ ] Work launched in `viewModelScope` that must survive the screen (an upload or sync), so it's cancelled on back press. That work belongs in an app-scoped or WorkManager/BGTask layer.
- [ ] Blocking calls (`runBlocking`, synchronous I/O) on the main thread. `runBlocking` in iOS code paths.
- [ ] Missing cancellation handling: `catch (e: Exception)` swallowing `CancellationException`.
- [ ] Debounced or remote jobs not cancelled when the query changes (stale results overwrite fresh ones).

## 5. Data & persistence
- [ ] Room/SQLDelight schema changed without a version bump and migration. *Confirm:* the entity diff against the `version =` value and the migrations list.
- [ ] No offline path: the network failure shows an error even though cached data exists.
- [ ] DTOs used as domain models, so an API change ripples into the UI.
- [ ] `kotlinx.serialization` classes without defaults for new fields (old payloads crash), or `ignoreUnknownKeys` missing.
- [ ] Unbounded caches or in-memory lists of entire tables.

## 6. iOS-specific (Kotlin/Native)
- [ ] Shared code tested only on JVM/Android. No `iosSimulatorArm64Test` (or equivalent) in CI.
- [ ] Kotlin exceptions crossing into Swift without `@Throws`, which crashes the iOS app instead of being catchable.
- [ ] Flows or suspend functions exposed to Swift without a wrapper (SKIE, KMP-NativeCoroutines, or a callback adapter). The Swift side leaks or can't cancel.
- [ ] Test names with characters Kotlin/Native rejects (commas or some punctuation in backticked names).
- [ ] Safe-area and keyboard insets in `ComposeUIViewController` hosts.

*Swift-interop items above apply to the **shared-logic-only** flavour (SwiftUI consuming the framework). Skip them for a thin shared-UI host.*

## 7. Compose (shared UI)
- [ ] Unstable parameters (`List`, lambdas recreated every recomposition) on hot composables, causing recomposition storms.
- [ ] `remember` without keys that should change. State not hoisted, so it can't be tested or previewed.
- [ ] Side effects in composition (network calls, analytics) outside `LaunchedEffect`/`DisposableEffect`.
- [ ] Clickable rows with a nested `Switch`/`Checkbox` that also handles clicks, causing double toggles and duplicate accessibility nodes.
- [ ] Layout logic duplicated per screen instead of one window-size helper (an architecture issue, not visual design).

## 8. Navigation & first run
- [ ] Replaying a flow (onboarding, login) stacks duplicate destinations instead of popping. *Confirm:* the navigate calls and `popUpTo`/back-stack handling.
- [ ] Offline **first** launch: a network failure with an empty cache shows an "empty" or misleading state instead of an error with retry.
- [ ] Deep links and notifications opened during cold start, before DI or onboarding is ready.

## 9. Platform parity
- [ ] A feature is implemented in `androidMain` only, with a no-op or TODO `actual` on iOS.
- [ ] Back handling: Android predictive back and iOS swipe-back both behave the same way.
- [ ] Permissions requested on one platform only, or missing iOS `NS*UsageDescription` strings.

## 10. Testability
- [ ] Classes that create their own dependencies (`HttpClient()`, `Clock.System`, `Random`), so they can't be faked.
- [ ] No fakes for the core repositories, so ViewModels go untested.
- [ ] Tests asserting on fakes only (they can't fail).

## 11. Build & dependencies
- [ ] A library that doesn't support one of the configured targets (it compiles on Android and fails for iOS).
- [ ] Versions hard-coded in `build.gradle.kts` instead of `libs.versions.toml`.
- [ ] A huge iOS framework from exporting everything. `isStatic` unset when the project expects a static framework.

## 12. Security basics
- [ ] API keys hard-coded in `commonMain` or committed config. *Note:* Firebase client config keys are public by design, so don't flag them. Do flag server secrets.
- [ ] Tokens in DataStore/NSUserDefaults instead of Keystore/Keychain-backed storage.
- [ ] Logging of PII or tokens via the Ktor `Logging` plugin at `LogLevel.ALL` in release builds.

## 13. Backend & release
- [ ] **Backend security rules** (Firestore, Supabase RLS, Firebase Storage) that allow unauthenticated writes to data the app trusts, or block operations the app relies on (e.g. deletes), where the client swallows the failure. *Confirm:* read the rules file next to the app code.
- [ ] **Shared API quotas or keys** baked into every install (one key for all users). At store scale the quota runs out, and check how the app degrades when it does.
- [ ] Release CI that silently builds with blank secrets or config (e.g. an `?: ""` fallback), shipping a broken app.
- [ ] A destructive-migration fallback (`fallbackToDestructiveMigration`) left on in release, so one missed migration wipes user data.
- [ ] Client-trusted aggregates (scores, counters) computed or written by clients.
