# Presentation patterns in Kotlin Multiplatform

## Detecting the pattern
| Signal in existing screens | Pattern |
|---|---|
| `ViewModel` exposes one or more `StateFlow`s, and the UI calls named methods (`onRefresh()`, `setGenre()`) | **MVVM** |
| **Required:** one entry point (`onIntent()`/`dispatch()`/`process()`) **and** a reducer (`reduce(state, result)`) or a store library. Usually also a single `StateFlow<UiState>` and a sealed `Intent`/`Action`. A sealed `UiEvent` for one-off events alone is **not** MVI. | **MVI** (also: Orbit MVI `container`, MVIKotlin `Store`, Decompose + MVIKotlin) |
| A `Presenter` (often shared) holding a `View` interface reference and calling `view.showX()`, with the View implemented by the screen | **MVP** |
| A `Component` (Decompose) with child stacks plus a `Value`/`StateFlow` model | Component-based. Review it with the MVVM rules plus the Decompose lifecycle |
| Molecule / `@Composable` presenters returning a `Model` | Compose-presenter (Cash App style). Review it with the MVI rules |

Mixed codebases are common. Follow the pattern of the **newest screens** or the one an ADR names, and flag new code that introduces a third style.

## MVVM rules
1. **State ownership:** the ViewModel owns screen state. Expose `StateFlow<…>`, never `MutableStateFlow`/`MutableState` (keep a private `_state` with a public read-only `state`).
2. **Prefer one immutable `UiState`** (a data class) over many independent flows, because separate flows can be observed in inconsistent combinations. Several flows are fine if they're truly independent. **Flag this only when you can name a concrete inconsistent combination that can be rendered.**
3. **No platform or UI types** in the ViewModel: no `Context`, `UIViewController`, `Painter`, `NavController`, `Color`, or string resources resolved to text. Expose semantic values, and let the UI map them.
4. **The UI is dumb.** Composables render state and call ViewModel methods. No business rules, filtering, sorting or formatting logic in composables beyond trivial presentation.
5. **Side effects** (network, DB, analytics) run in the ViewModel or below it, in `viewModelScope`, through repositories or use cases. Never in composition. In UI, only `LaunchedEffect` for UI-only effects.
6. **One-time events** (navigate, show a snackbar): prefer state (`pendingNavigation`, consumed through a callback) or a `Channel` collected once. A `SharedFlow(replay=0)` loses events while the UI isn't collecting. Flag any event-as-state bug, where a re-collected `StateFlow` re-shows a snackbar.
7. **Persisted settings:** the ViewModel observes the repository's `Flow`. It doesn't read once and cache. It writes **single fields**, never a whole stale object (that causes lost updates).
8. **Initialisation order:** properties used by `init {}` (or by `stateIn` with `SharingStarted.Eagerly`) are declared **above** `init`.
9. **Testability:** dispatchers, clocks and repositories are injected, so the ViewModel can be tested with `runTest` and fakes.

## MVI rules
1. **Single state:** exactly one `StateFlow<UiState>`. The UI renders only from it.
2. **Single entry point:** every user action is an `Intent` passed to one function. No public mutating methods that bypass it.
3. **Pure reducer:** `reduce(state, result): UiState` has no side effects, no I/O and no `launch`. It copies immutable state. Flag reducers that call repositories or log analytics.
4. **Effects are separate:** async work happens in an effect handler or middleware, which emits **results** that go through the reducer. State is never mutated from inside a coroutine directly (`_state.value = …` scattered across coroutines breaks MVI and creates races. Use `update { }` in one place).
5. **Side-effect channel:** one-time effects (navigation, toasts) go through a dedicated `Channel`/`SharedFlow` of `Effect`. They are not stored in `UiState` unless they're deliberately consumable.
6. **Exhaustive intents and results:** use a `when` over sealed types with no `else ->` branch that swallows new cases.
7. **Ordering:** intents are processed in order, or the concurrency policy is explicit (`flatMapLatest` for search, `conflate` for refresh). Flag implicit races between parallel intent handlers.
8. **Tests:** reducer tests are pure (state in → state out). Store or ViewModel tests send intents and assert on the sequence of states and effects.

## MVP rules
1. **The View is an interface**, implemented by the screen. The Presenter depends only on that interface, never on concrete UI classes.
2. **Lifecycle:** `attach(view)`/`detach()` (or `bind`/`unbind`). The Presenter must not call the view after `detach`. Check for a null-guarded or weak reference, and that coroutines are cancelled on detach.
3. **No platform types** in the Presenter (it lives in `commonMain`). Formatting and resources are behind interfaces.
4. **The View is passive:** it forwards events to the Presenter and renders what it's told. No decisions in the View.
5. **State restoration:** MVP doesn't survive configuration changes by itself. Check that the Presenter is retained (a holder or ViewModel wrapper), or that its state is saved and restored. Flag Presenters recreated on rotation that refetch or lose input.
6. **Tests:** Presenter tests use a fake View that records calls, and assert on the calls. They need no UI framework.

## Cross-pattern rules (all three)
- The presentation layer talks to **repositories or use cases**, never to `HttpClient`, DAOs or DataStore directly.
- Domain models are not DTOs or DB entities.
- No `GlobalScope`. `catch (e: Exception)` must rethrow `CancellationException`.
- **Conditional or business-driven** navigation (after a save, after a login check) is decided in presentation logic and executed by the UI layer. Plain click → navigate lambdas in a NavHost are fine. Don't flag them.
- Compose specifics: hoist state, keep parameters stable, use keys in lazy lists, and use `collectAsStateWithLifecycle()`.
