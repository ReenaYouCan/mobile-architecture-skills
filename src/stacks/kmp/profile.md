# Stack reference: Kotlin Multiplatform + Compose Multiplatform

## Recognise it
`settings.gradle.kts` plus a module applying `kotlin("multiplatform")` / `alias(libs.plugins.kotlinMultiplatform)` with a `commonMain` source set. Usually there's an `iosApp/` Xcode project hosting the shared UI (`ComposeUIViewController`) or a SwiftUI app consuming the shared framework. Sometimes there's a Ktor `server/` module too.

Two flavours. Detect which one you have:
- **Shared UI:** Compose Multiplatform renders the screens on both platforms. `iosApp` is a thin host.
- **Shared logic only:** Android uses Jetpack Compose and iOS uses SwiftUI. Only domain and data are shared, and ViewModels or presenters may or may not be shared.

## Commands
Read the module names from `settings.gradle.kts` first.
| Purpose | Command |
|---|---|
| Android build (fast compile check) | `./gradlew :<androidApp>:assembleDebug` |
| Shared tests (fast) | One of `./gradlew :<shared>:testAndroidHostTest` (new AGP KMP plugin), `:<shared>:testDebugUnitTest` (classic android target), or `:<shared>:jvmTest`. Confirm with `./gradlew :<shared>:tasks --group verification` |
| Shared tests on iOS | `./gradlew :<shared>:iosSimulatorArm64Test` (macOS only; catches iOS-only compile and runtime issues) |
| All shared tests | `./gradlew :<shared>:allTests` |
| Lint | `./gradlew ktlintCheck` / `detekt`, only if the plugin is applied |
| Release | Android `./gradlew :<androidApp>:bundleRelease`. iOS: archive `iosApp` in Xcode, or `xcodebuild … archive` |

## Typical layout
```
<shared>/src/commonMain/kotlin/<pkg>/
  ui/<feature>/        Screen composables + ViewModel (shared UI flavour)
  domain/model/        immutable domain models
  domain/repository/   repository interfaces
  domain/usecase/      optional use cases
  data/repository/     repository implementations
  data/remote/ (api/)  Ktor client + DTOs (kotlinx.serialization)
  data/local/ (db/)    Room KMP or SQLDelight, DAOs, migrations
  data/prefs/          DataStore preferences
  di/                  Koin modules (or kotlin-inject / manual DI)
  platform/            expect declarations
<shared>/src/androidMain/  actual implementations, Android-only APIs
<shared>/src/iosMain/      actual implementations, iOS APIs (platform.* / Foundation)
<shared>/src/commonTest/   tests + fakes
<androidApp>/              Application, MainActivity, manifest, Android-only integrations (widgets, services)
iosApp/                    Swift entry point, Info.plist, iOS-only integrations
gradle/libs.versions.toml  the version catalog: every dependency version lives here
```

## Architecture conventions (good KMP looks like this)
- **Share by default.** Domain, data, state holders and (in the shared-UI flavour) UI go in `commonMain`. Platform code is thin and sits behind an `expect`/`actual` or an interface injected through DI. Prefer interfaces plus DI over `expect class` for anything with behaviour, because interfaces are easier to fake in tests.
- **UDF state:** the ViewModel (androidx lifecycle KMP) exposes `StateFlow<UiState>` (an immutable data class or sealed interface). The UI sends events through methods. Collect with `collectAsStateWithLifecycle()`.
- **Single source of truth:** a repository owns each piece of data. The UI never calls Ktor, DB or DataStore directly.
- **Dispatchers are injected** (or use `Dispatchers.Default`). `Dispatchers.IO` is only available in common code from kotlinx-coroutines 1.7+, so check the version.
- **Time and randomness** go through `kotlinx-datetime` `Clock` and an injected `Random` (or similar), so they're testable and work on iOS.
- **Persistence:** Room KMP or SQLDelight. Every schema change bumps the version and adds a migration. DataStore for small preferences, with each key owned by one repository.
- **Networking:** Ktor client with a platform engine (OkHttp / Darwin). DTOs are kept separate from domain models and mapped at the boundary. Errors become typed results, not crashes.
- **DI:** Koin modules per layer or feature. There's a platform module for the `actual` dependencies. Don't call `KoinComponent`/`get()` inside composables or domain code.
- **Dependencies:** every library must support **all** configured targets (android, iosArm64, iosSimulatorArm64, iosX64 if present). Versions go through `libs.versions.toml` only.
- **Resources:** Compose Multiplatform resources (`composeResources/`) for strings and images in shared UI.
- **Adaptive UI:** window size classes or a project helper drive phone, tablet and iPad layouts from one place.

## Testing conventions
- `kotlin.test` in `commonTest`. `kotlinx-coroutines-test`: `runTest`, with `StandardTestDispatcher`/`UnconfinedTestDispatcher` plus `Dispatchers.setMain` for ViewModels.
- Prefer **fakes** (in-memory repositories, fake DAOs, fake APIs) over mocking. MockK doesn't run on Kotlin/Native.
- Ktor: `MockEngine`. DataStore: an in-memory or temp-file store. Turbine for Flow assertions, if the project already uses it.
- Run the iOS test target before you claim shared code works. Kotlin/Native has its own failure modes (see the checklist).

## Release notes for architecture
- The Android version lives in `gradle.properties` or the app module. The iOS version is `MARKETING_VERSION`/`CURRENT_PROJECT_VERSION` in the xcconfig or project. Keep them in step.
- R8 keep rules for serialized and reflective classes. iOS framework export settings (`export(...)`, `isStatic`) affect binary size and what Swift can see.
