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

Find the existing setup first: `grep -rl --exclude-dir=build --exclude-dir=.gradle "runComposeUiTest\|createComposeRule\|XCUIApplication" --include=*.kt --include=*.swift .`

## Commands
- Focused: `./gradlew :<shared>:testAndroidHostTest --tests "*.HomeViewModelTest"` (the classic Android target uses `testDebugUnitTest`, a JVM target `jvmTest`). Check with `./gradlew :<shared>:tasks --group verification`.
- iOS: `./gradlew :<shared>:iosSimulatorArm64Test`. It supports no `--tests` filter on older Kotlin, so run the whole task. Count tests from the XML results. Gradle prints no total:
  ```bash
  for t in testAndroidHostTest iosSimulatorArm64Test; do
    cat <shared>/build/test-results/$t/*.xml 2>/dev/null | grep -o '<testsuite [^>]*' \
      | sed -E 's/.*tests="([0-9]+)".*skipped="([0-9]+)".*failures="([0-9]+)".*errors="([0-9]+)".*/\1 \2 \3 \4/' \
      | awk -v t=$t '{n+=$1;s+=$2;f+=$3;e+=$4} END {print t": tests="n" skipped="s" failures="f" errors="e}'
  done
  ```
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
        val repo = FakeRecipeRepository(failWith = IllegalStateException("offline")) // java.io isn't available in commonTest
        val vm = HomeViewModel(repo)
        advanceUntilIdle()
        assertIs<HomeUiState.Error>(vm.state.value)
    }
}
```
- MVI: test the reducer as a pure function, plus intent → state sequences.
- MVP: a fake View that records calls, then assert on the calls.

## Naming
Follow the project's style (backticked sentences or camelCase). Kotlin/Native rejects some characters in backticked names: avoid `,` `.` `;` `:` `/` `\` `<` `>` `[` `]` and quotes. Plain words and spaces are safe.

## Repository tests with Ktor `MockEngine`
```kotlin
val requests = mutableListOf<HttpRequestData>()
val engine = MockEngine { req ->
    requests += req
    when {
        req.url.encodedPath.endsWith("/scores/movie_1") -> respond("""{"score":8.1}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        else -> respondError(HttpStatusCode.NotFound)
    }
}
val repo = RatingRepositoryImpl(HttpClient(engine) { install(ContentNegotiation) { json() } }, FakeRatingDao(), FakeClock())
```
- One engine per test, so cases don't leak into each other. Record `requests` to assert on URLs and methods.
- Request body: `(req.body as OutgoingContent.ByteArrayContent).bytes().decodeToString()`.
- **Simulate a network failure by throwing in the handler** (`throw IllegalStateException("offline")`). An HTTP 404 or 500 is a different path, so test both.
- **Cancellation test:** start the call in `launch`, cancel the job, and assert that the job ends cancelled and that no result or cache write happened. It catches `catch (e: Exception)` blocks that swallow `CancellationException`.

## Kotlin/Native gotchas
- Some characters in backticked test names don't compile for iOS (see Naming).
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
