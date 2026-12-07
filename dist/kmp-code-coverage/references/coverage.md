# Code coverage in Kotlin Multiplatform

## Tool: Kover (JetBrains)
Kover is the standard for Kotlin and KMP. It measures **JVM/Android-host** test runs. There's no Kotlin/Native (iOS) coverage, so shared code is measured through its JVM/Android unit tests. Say this in the report.

### Detect
- `id("org.jetbrains.kotlinx.kover")` / `alias(libs.plugins.kover)` in any `build.gradle.kts`, or a `kover { }` block.
- JaCoCo (`jacoco` plugin, `testDebugUnitTestCoverage`) in Android-only modules.
- Existing reports: `build/reports/kover/`.

### Minimal setup (ask before applying)
**Pick the version first.** Read the latest release from `https://plugins.gradle.org/m2/org/jetbrains/kotlinx/kover/org.jetbrains.kotlinx.kover.gradle.plugin/maven-metadata.xml` (or the Kover releases page). Projects using AGP 9's `com.android.kotlin.multiplatform.library` plugin need **Kover 0.9.11 or later**. Older versions fail with "Kover requires extension with name 'android'".

`gradle/libs.versions.toml`:
```toml
[versions]
kover = "0.9.11"   # minimum for the AGP 9 KMP library plugin; prefer the latest
[plugins]
kover = { id = "org.jetbrains.kotlinx.kover", version.ref = "kover" }
```
Root `build.gradle.kts`: `alias(libs.plugins.kover) apply false` when you measure one module. (For multi-module totals, see Commands.) Shared module `build.gradle.kts`:
```kotlin
plugins { alias(libs.plugins.kover) }
kover {
    reports {
        filters {
            excludes {
                classes(
                    "*.BuildConfig", "*.ComposableSingletons*", "*_Factory",
                    "*_Impl", "*_Impl\$*",            // Room DAOs and their inner classes
                    "*DatabaseConstructor*",          // Room KMP RoomDatabaseConstructor actuals
                    "*\$\$serializer",                // kotlinx.serialization
                    "*.generated.resources.*",        // Compose Multiplatform Res / collectors
                    // + the project's generated secrets/config object, if any
                )
                packages("<root.package>.di")         // Koin modules: wiring only
                annotatedBy(
                    "androidx.compose.ui.tooling.preview.Preview",
                    "org.jetbrains.compose.ui.tooling.preview.Preview",
                    "*Generated*",
                )
            }
        }
    }
}
```
**Never use name wildcards like `*Preview*`.** They catch real code (`InAppPreviewModal`, `PreviewPlaybackMode`). Exclude previews by annotation.

### Validate the excludes (after the first report)
- Run `scripts/coverage_summary.py`. Its last section lists classes that still look generated (`_Impl`, `generated`, `serializer`, `ComposableSingletons`, `Constructor`). Add excludes for them.
- List what the excludes removed, and check that each one is generated. Excludes added at this stage are build-file changes too, so they need the same approval.
- kotlinx.serialization's synthetic constructors add many branches that no filter removes. Report DTO packages by **line** coverage only.

### Commands
- `./gradlew :<shared>:koverXmlReport :<shared>:koverHtmlReport`. The XML report is at `build/reports/kover/report.xml`, and the HTML at `build/reports/kover/html/index.html`.
- `koverXmlReport` runs the host tests itself (`testAndroidHostTest` with the AGP 9 KMP plugin). Check the test count from `build/test-results/` (see `references/testing.md`): a lower count than usual means a class crashed or wasn't found.
- Kover can't measure iOS, but run `:<shared>:iosSimulatorArm64Test` once anyway, so you aren't reporting coverage for code that fails on iOS.
- Variant-specific (Android): `koverXmlReportDebug`.
- Multi-module totals: apply Kover in the root project (not `apply false`) and add `dependencies { kover(project(":shared")); kover(project(":server")) }`. Otherwise **list the modules you didn't measure** (`:server`, `:androidApp`) in the report.
- Print a summary: `./gradlew :<shared>:koverLog`.

### Reading the XML
Use the bundled script: `python3 scripts/coverage_summary.py <shared>/build/reports/kover/report.xml`. It prints the totals, a **UI vs logic split**, per-package figures, the worst files with their uncovered line ranges, and generated code that leaked through. In Compose-heavy apps the total is dominated by composables, so always report both numbers. Adjust `--ui-regex` and `--logic-regex` if the package layout differs.

## Excludes that are fair (and should be stated)
Generated code: Room `*_Impl`, the SQLDelight `*Queries` implementations, Koin modules, serializers (`*$$serializer`), Compose previews and `ComposableSingletons`, `BuildConfig`/generated secrets, and `expect`/`actual` wrappers that only delegate to the platform. **Don't** exclude ViewModels, repositories, mappers or reducers to make the number look better.

## CI gate (ratchet)
```kotlin
kover {
    reports {
        verify {
            rule { minBound(62) }                                    // current line %, rounded down
            rule { minBound(41, kotlinx.kover.gradle.plugin.dsl.CoverageUnit.BRANCH) }
        }
        // Higher bar for critical packages: a separate report variant with its own filter + verify.
        // (A `rule { filters { } }` block does NOT compile in Kover 0.9.)
        variant("android") {   // use the variant name your module reports (see `./gradlew :<shared>:tasks`)
            filters { includes { packages("*.data.sync", "*.domain.billing") } }
            verify { rule("critical") { minBound(80) } }
        }
    }
}
```
CI step: `./gradlew :<shared>:koverVerify` (plus `koverVerifyAndroid` for the variant). Before proposing a gate, prove it enforces: raise a bound temporarily above the current value, check that the task fails, then revert. Raise the bound when coverage goes up. Never lower it silently.

## High-value test targets in KMP apps
- Repositories with cache + network merging, sync and outbox logic, and DB migrations (Room `MigrationTestHelper` on Android).
- ViewModel or reducer state machines: error, empty, offline, retry.
- Mappers between DTOs and the domain (null and unknown-field handling).
- Anything with money, auth tokens, or the user's persisted choices.
