# Testing in Kotlin Multiplatform

## Where tests live
| Kind | Location | Runs on |
|---|---|---|
| Shared unit / ViewModel / repository | `<shared>/src/commonTest/kotlin/...`, mirroring the main package | JVM/Android host **and** iOS (Kotlin/Native) |
| Android-only (Robolectric, Android APIs) | `<shared>/src/androidUnitTest/` or `androidHostTest/` (new AGP KMP plugin) | JVM |
| iOS-only | `<shared>/src/iosTest/` | iOS simulator |
| Compose UI, shared | `commonTest` with `runComposeUiTest { }` (`org.jetbrains.compose.ui:ui-test`, experimental) | JVM/desktop/iOS, depending on the targets |
| Compose UI, Android instrumented | `<androidApp>/src/androidTest/` with `createComposeRule()` | device/emulator |
| iOS UI (SwiftUI host) | `iosApp/iosAppUITests` with XCUITest | simulator |

Find the existing setup first: `grep -rl "runComposeUiTest\|createComposeRule\|XCUIApplication" --include=*.kt --include=*.swift .`

## Commands
- Focused: `./gradlew :<shared>:testAndroidHostTest --tests "*.HomeViewModelTest"` (the classic Android target uses `testDebugUnitTest`, a JVM target `jvmTest`). Check with `./gradlew :<shared>:tasks --group verification`.
- iOS: `./gradlew :<shared>:iosSimulatorArm64Test`. It supports no `--tests` filter on older Kotlin, so run the whole task. Count tests from `build/test-results/iosSimulatorArm64Test/*.xml`.
- Android UI: `./gradlew :<androidApp>:connectedDebugAndroidTest` (needs an emulator).

## Libraries (use what the project already has)
- `kotlin.test` (`assertEquals`, `assertTrue`, `assertFailsWith`)
- `kotlinx-coroutines-test`: `runTest`, `StandardTestDispatcher`, `UnconfinedTestDispatcher`, `advanceUntilIdle`, `Dispatchers.setMain`/`resetMain`
- Turbine (`flow.test { awaitItem() }`), only if it's already a dependency
- `ktor-client-mock` `MockEngine` for HTTP
- Koin: `koin-test` for module checks
- **No MockK in `commonTest`.** It doesn't run on Kotlin/Native. Use hand-written fakes (`FakeTitleRepository`, `FakeDao`) and extend the project's existing `fake/` package.

## ViewModel test template
```kotlin
class HomeViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    @BeforeTest fun setUp() = Dispatchers.setMain(dispatcher)
    @AfterTest fun tearDown() = Dispatchers.resetMain()

    @Test
    fun emitsErrorStateWhenNetworkFails() = runTest(dispatcher) {
        val repo = FakeRecipeRepository(failWith = IOException())
        val vm = HomeViewModel(repo)
        advanceUntilIdle()
        assertIs<HomeUiState.Error>(vm.state.value)
    }
}
```
- MVI: test the reducer as a pure function, plus intent → state sequences.
- MVP: a fake View that records calls, then assert on the calls.

## Kotlin/Native gotchas
- Backticked test names with **commas** (and some punctuation) don't compile for iOS. Use plain words.
- ViewModel fields that `init` reads must be declared above `init`, or iOS tests can segfault.
- `runBlocking` doesn't exist in common code. Use `runTest`.
- File, Locale and time APIs differ: use `kotlinx-datetime` and injected clocks.
- A test task that "passes" with a lower count than before means a class crashed or wasn't discovered. Always compare counts.

## Compose UI test idioms
```kotlin
@OptIn(ExperimentalTestApi::class)
@Test fun showsEmptyState() = runComposeUiTest {
    setContent { RecipeListScreen(state = RecipeListUiState.Empty, onRetry = {}) }
    onNodeWithText("No recipes yet").assertIsDisplayed()
}
```
Test **stateless** screen composables with fixed state, rather than wiring real ViewModels. Use `onNode(hasClickAction() and hasText(...))`, and check semantics (`assertIsToggleable`, the merged node for switch rows).
