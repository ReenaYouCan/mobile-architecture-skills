# Security in Kotlin Multiplatform: where to look

## Secrets & config
- `local.properties`, `gradle.properties`, `*.properties` read by `build.gradle.kts` to generate `BuildConfig`/`Secrets` Kotlin objects. Check whether the generator falls back to hard-coded defaults (`?: "AIza…"`). **Everything generated into `commonMain` ships in the binary and is public.** Check what those keys unlock (paid or rate-limited APIs), and recommend a backend proxy.
- `commonMain` constants, `iosApp/**/Info.plist`, `*.xcconfig`, `google-services.json`, `GoogleService-Info.plist`.
- Keystores (`*.jks`, `*.keystore`) and `keystore.properties` must be in `.gitignore`. Check `git log --all -- '*.jks'` to see whether one was ever committed.
- History scan: **use the bundled `scripts/secret_scan.py`**, which masks every value. Don't run `git log -p` on secrets yourself, because that would put the values into your context.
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
- Release `isDebuggable`, or `isMinifyEnabled = false` (unobfuscated code makes keys and logic easy to extract).
- Dependencies: check `libs.versions.toml` versions of OkHttp, Ktor, kotlinx.serialization and Firebase against known CVEs you are aware of. Name the advisory only if you're confident; otherwise recommend running a dependency scanner.
- Raw SQL with string concatenation (`@RawQuery`, SQLDelight dynamic queries).

## In-repo Ktor server
- Routes that accept a user or document ID from the request and build backend URLs or queries without validation or encoding (`"$base/ratings/$userId"`).
- No auth on write endpoints. CORS `anyHost()`. `CallLogging` at a level that logs bodies or tokens. `StatusPages` returning exception messages.

## CI/CD
- `.github/workflows/*`: secrets with `|| ''` fallbacks that build a broken or unsigned release silently. Third-party actions pinned to tags instead of SHAs in jobs that receive `PLAY_STORE_JSON_KEY` or signing secrets. Release artifacts produced on `pull_request` from forks.

## Privacy
- Analytics events carrying PII (emails, free text, precise location). Ad/attribution SDKs.
- Play Data safety and the App Store privacy label vs. what the code sends. Firebase Analytics adds the `AD_ID` permission. Check the merged manifest (`build/intermediates/merged_manifests/`, if it was built) or the dependency list. Check whether account or data deletion is offered when user data is stored server-side. iOS `PrivacyInfo.xcprivacy` (required-reason APIs: `UserDefaults`, file timestamps, system boot time, disk space).
- Permission usage strings (`NS*UsageDescription`) that match the actual use.
