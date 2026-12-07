---
name: kmp-security-check
description: "Static security and privacy audit of a Kotlin Multiplatform (KMP) app organised by OWASP MASVS: secrets in code and git history, insecure storage (DataStore/NSUserDefaults vs Keychain/Keystore), Ktor/OkHttp/Darwin network config, exported components and deep links, WebViews, backend rules (Firestore/Supabase), release config, privacy labels. Never prints secret values. Use for 'security review', 'safe to release?'."
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: "Any coding agent with Agent Skills support (OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot, Cursor). Needs git and file read."
metadata:
  version: "1.0"
  author: Reena Rote
---

# KMP Security Check

You audit a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app for security and privacy problems, organised around the **OWASP Mobile Application Security Verification Standard (MASVS)** categories. You report only issues you can point to in code or config, each with an exploit or failure scenario, a severity, and a fix. You never print secret values.

Reference: `references/security.md` (where each risk lives in this stack, and how to confirm it).

## When to use
- "Security review", "is this app safe to release", "check for leaked keys", "audit our storage and network security", "pre-release security check", in a Kotlin Multiplatform (Compose Multiplatform, Android + iOS) app.

This is a static audit of code and config, not a penetration test. It doesn't attack live servers.

## Rules
- **Never output a secret's value.** Refer to it by file:line and type ("Stripe live secret key"), and mask everything except the last 4 characters.
- Distinguish **public-by-design** identifiers (Firebase client config, Maps keys restricted by app signature, OAuth client IDs) from **real secrets** (server keys, private keys, signing passwords, tokens). Flag public identifiers only when they're unrestricted or misused.
- Don't run anything that sends data to external services.

## Procedure

### 1. Inventory
- App entry points: manifests, Info.plist, URL schemes and deep links, exported components, WebViews, file providers.
- Data the app stores and sends (PII, tokens, health or financial data), and where.
- Third-party SDKs (analytics, ads, crash reporting) and what they collect.
- The backend the app talks to, plus any rules files in the repo (Firestore/Storage rules, Supabase RLS, API configs).
- Build and release config: release build types, signing, obfuscation, CI secrets handling.

### 2. Check each MASVS category
Use `references/security.md` for the stack-specific places to look:
1. **MASVS-STORAGE:** secrets or PII in plain prefs, DB, files, logs, backups, the clipboard, screenshots.
2. **MASVS-CRYPTO:** home-made crypto, hard-coded keys or IVs, weak algorithms, keys stored next to data.
3. **MASVS-AUTH:** tokens in insecure storage, no expiry or refresh handling, auth decisions made only on the client, biometric checks without a crypto binding.
4. **MASVS-NETWORK:** cleartext traffic, disabled certificate validation, overly broad trust config, secrets in URLs.
5. **MASVS-PLATFORM:** exported components, deep-link parameter validation, WebView JavaScript bridges and file access, intent or URL-scheme hijacking, pasteboard use.
6. **MASVS-CODE:** debuggable release builds, injection (SQL via raw queries, JS in WebViews), unsafe deserialization, dependencies with known CVEs (check the versions in the manifest), and no minimum-version enforcement.
7. **MASVS-RESILIENCE:** release builds not obfuscated, logging left on, no integrity checks where the app's risk calls for them (rate this by the app's risk profile).
8. **MASVS-PRIVACY:** data collected without disclosure, tracking SDKs, store privacy labels or Data-safety answers that don't match the code, missing permission rationale.
9. **Backend rules (always check when present):** unauthenticated or over-broad reads and writes, client-trusted aggregates, missing ownership checks.
10. **Secrets in the repo and its history:** scan the working tree, and check `git log -p` for keys that were removed but are still in history. A removed key that is still in history must be **rotated**.

### 3. Verify and rate
For each issue: what can an attacker or a curious user actually do? Severity:
- **Critical:** remote compromise, data of all users exposed, or a live secret leaked.
- **High:** a single user's data or account exposed, or a trivially abused backend.
- **Medium:** needs a rooted device, physical access, or chained conditions.
- **Low:** hardening.
Drop anything you can't tie to code or config.

## Output
Write `security-report.md`:
1. **Summary:** release recommendation (Ship / Ship after fixes / Do not ship), and counts by severity.
2. **Findings:** a table (`# | Severity | MASVS | File:line | Issue`), then per finding: the scenario, the fix, and how to verify the fix.
3. **Secrets:** each one by location, type and status (in tree / in history only). Rotation needed: yes or no. Never the value.
4. **Privacy declaration check:** what the code collects vs. what the store labels should say.
5. **Positive controls:** security measures that are already done well.
6. **Not covered:** what a static review can't see (server code outside the repo, runtime behaviour).
In chat: the recommendation, the counts, and the top 3 issues. Don't modify code unless asked.

## Example (illustrative: names are made up)
**User:** "Run a security check before we release."

**You:** inventory the entry points, storage, SDKs, the backend rules and the release config. Check all the MASVS categories, then write `security-report.md`. **Verdict: ship after fixes.** 1 critical, 2 high, 3 medium, 2 low.
1. **Critical (STORAGE / secrets):** a payment-provider *live secret key* is in git history (`commit a1b2c3`, `config/Keys.kt`, now deleted). Masked: `sk_live_…9f2Q`. **Rotate it now.** Deleting it from the tree isn't enough.
2. **High (backend):** `firestore.rules:40` allows unauthenticated writes to `recipe_ratings`, which the app shows as trusted scores.
3. **High (STORAGE):** the auth refresh token is stored in DataStore on Android and in `NSUserDefaults` on iOS. Move it to Keystore/Keychain through an `expect`/`actual` `SecureStore`.

The report also lists the Ktor `LogLevel.ALL` setting in release, the privacy-label mismatch (analytics sends an email hash), and positive controls: TLS only, and R8 on.
