# Security in Kotlin Multiplatform: where to look

## Secrets & config
- `local.properties`, `gradle.properties`, `*.properties` read by `build.gradle.kts` to generate `BuildConfig`/`Secrets` Kotlin objects. Check the **generated output** too (`build/generated/...`), and whether the generator falls back to hard-coded defaults (`?: "AIza…"`).
- `commonMain` constants, `iosApp/**/Info.plist`, `*.xcconfig`, `google-services.json`, `GoogleService-Info.plist`.
- Keystores (`*.jks`, `*.keystore`) and `keystore.properties` must be in `.gitignore`. Check `git log --all -- '*.jks'` to see whether one was ever committed.
- History scan: `git log -p --all -S 'BEGIN PRIVATE KEY'`, `-S 'sk_live_'`, `-S 'AKIA'`, `-S 'xox'`, `-S 'ghp_'`.
- Public-by-design (don't flag unless unrestricted or misused): the Firebase `apiKey`/`projectId` in client config, Google Maps keys **with** app restrictions, OAuth client IDs.

## Storage (MASVS-STORAGE)
- DataStore / `Settings` (multiplatform-settings) / `NSUserDefaults` holding tokens, passwords or PII. These should use Android Keystore-backed `EncryptedSharedPreferences` / Tink and the iOS Keychain, via `expect`/`actual` or a library (e.g. KVault).
- Room/SQLDelight databases with sensitive data and no encryption (SQLCipher) when the threat model needs it.
- Logging: `println`, Napier/Kermit, and the Ktor `Logging` plugin at `LogLevel.ALL`/`HEADERS` in release builds (it leaks `Authorization` headers).
- Android `android:allowBackup` / `dataExtractionRules`, which put tokens into cloud backups. iOS files without data protection.

## Network (MASVS-NETWORK)
- Ktor engine config: `OkHttp` with a custom `TrustManager`/`HostnameVerifier` accepting everything. `Darwin` with `handleChallenge` always trusting.
- Android `network_security_config.xml`: `cleartextTrafficPermitted="true"`, `<certificates src="user"/>` in release.
- iOS `NSAppTransportSecurity` → `NSAllowsArbitraryLoads`.
- API keys or tokens in query strings (they end up in logs and proxies).

## Platform (MASVS-PLATFORM)
- `AndroidManifest.xml`: `exported="true"` activities, services and receivers without permissions. Intent-filter deep links whose parameters reach navigation, SQL or WebViews unvalidated. `FileProvider` paths that are too broad.
- iOS URL schemes and `onOpenURL` handlers that trust parameters. Universal-link entitlements.
- WebViews: `javaScriptEnabled` plus `addJavascriptInterface`, `allowFileAccess`, loading remote URLs into a privileged WebView.
- Clipboard: copying tokens or OTPs.

## Auth
- Tokens kept in memory and also persisted in plain storage. No refresh, or retry loops on 401.
- Anonymous or device IDs used as the only "auth" for backend writes (check what the backend rules accept).

## Backend rules in the repo
- `firestore.rules` / `storage.rules`: `allow read, write: if true;`, `request.auth == null` allowed for writes, no ownership checks (`request.auth.uid == resource.data.userId`), client-written aggregates (scores, counters), and missing `delete` rules the client relies on.
- Supabase: tables without RLS, and policies using `true`.
- The app's handling of rule failures: swallowed errors hide broken sync.

## Code & build (MASVS-CODE / RESILIENCE)
- Release `isDebuggable`, `isMinifyEnabled = false`, missing R8 rules for serialization (crashes rather than security, but it ships).
- Dependencies: check `libs.versions.toml` versions of OkHttp, Ktor, kotlinx.serialization and Firebase against known CVEs you are aware of. Name the advisory only if you're confident; otherwise recommend running a dependency scanner.
- Raw SQL with string concatenation (`@RawQuery`, SQLDelight dynamic queries).
- Kotlin/Native: `@Throws` missing on functions called from Swift (an unhandled exception crashes the app, which is a DoS vector through crafted input).

## Privacy
- Analytics events carrying PII (emails, free text, precise location). Ad/attribution SDKs.
- Play Data safety and the App Store privacy label vs. what the code sends. iOS `PrivacyInfo.xcprivacy` (required-reason APIs: `UserDefaults`, file timestamps, system boot time, disk space).
- Permission usage strings (`NS*UsageDescription`) that match the actual use.
