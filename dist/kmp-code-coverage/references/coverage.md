# Code coverage in Kotlin Multiplatform

## Tool: Kover (JetBrains)
Kover is the standard for Kotlin and KMP. It measures **JVM/Android-host** test runs. There's no Kotlin/Native (iOS) coverage, so shared code is measured through its JVM/Android unit tests. Say this in the report.

### Detect
- `id("org.jetbrains.kotlinx.kover")` / `alias(libs.plugins.kover)` in any `build.gradle.kts`, or a `kover { }` block.
- JaCoCo (`jacoco` plugin, `testDebugUnitTestCoverage`) in Android-only modules.
- Existing reports: `build/reports/kover/`.

### Minimal setup (ask before applying)
`gradle/libs.versions.toml`:
```toml
[versions]
kover = "0.9.1"   # use the latest stable release
[plugins]
kover = { id = "org.jetbrains.kotlinx.kover", version.ref = "kover" }
```
Root `build.gradle.kts`: `alias(libs.plugins.kover) apply false`. Shared module `build.gradle.kts`:
```kotlin
plugins { alias(libs.plugins.kover) }
kover {
    reports {
        filters {
            excludes {
                classes("*.BuildConfig", "*.ComposableSingletons*", "*_Factory", "*_Impl", "*Preview*", "*.di.*")
                annotatedBy("androidx.compose.ui.tooling.preview.Preview", "*Generated*")
            }
        }
    }
}
```

### Commands
- `./gradlew :<shared>:koverXmlReport :<shared>:koverHtmlReport`. The XML report is at `build/reports/kover/report.xml`, and the HTML at `build/reports/kover/html/index.html`.
- Variant-specific (Android): `koverXmlReportDebug`.
- Multi-module totals: apply Kover in the root project and add `dependencies { kover(project(":shared")) }`.
- Print a summary: `./gradlew :<shared>:koverLog`.

### Reading the XML
Each `<class>` or `<package>` has `<counter type="LINE" missed=".." covered=".."/>` and `type="BRANCH"`. Coverage = covered / (missed + covered). Parse it with a short script rather than eyeballing it.

## Excludes that are fair (and should be stated)
Generated code: Room `*_Impl`, the SQLDelight `*Queries` implementations, Koin modules, serializers (`*$$serializer`), Compose previews and `ComposableSingletons`, `BuildConfig`/generated secrets, and `expect`/`actual` wrappers that only delegate to the platform. **Don't** exclude ViewModels, repositories, mappers or reducers to make the number look better.

## CI gate (ratchet)
```kotlin
kover {
    reports {
        verify {
            rule { minBound(62) }                    // current line coverage, rounded down
            rule("critical") {
                filters { includes { packages("*.data.sync", "*.domain.billing") } }
                minBound(80)
            }
        }
    }
}
```
CI step: `./gradlew :<shared>:koverVerify`. Raise the bound when coverage goes up. Never lower it silently.

## High-value test targets in KMP apps
- Repositories with cache + network merging, sync and outbox logic, and DB migrations (Room `MigrationTestHelper` on Android).
- ViewModel or reducer state machines: error, empty, offline, retry.
- Mappers between DTOs and the domain (null and unknown-field handling).
- Anything with money, auth tokens, or the user's persisted choices.
