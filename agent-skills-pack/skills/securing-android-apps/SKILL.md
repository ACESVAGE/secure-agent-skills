---
name: securing-android-apps
description: Writes, reviews, and hardens Android apps (Kotlin, Java, Jetpack Compose) against OWASP MASVS v2.1 and MASWE — secure storage with Android Keystore and Tink, network security config and TLS, Credential Manager and passkeys, biometrics, exported components, intents, PendingIntents, WebView, deep links and App Links, permissions, Play Integrity, R8, release signing, and Google Play policy (target API, 16 KB pages, Data safety). Use when building or reviewing Android, Kotlin Multiplatform, Flutter, or React Native Android code, the AndroidManifest, Gradle build files, or preparing a Play Store release.
license: MIT
metadata:
  author: brooklyn-bruce
  version: "1.0.0"
  standards: "OWASP MASVS v2.1.0, OWASP MASTG, MASWE, Android security best practices, Google Play policy"
---

# Securing Android apps

The device is not yours. Assume the APK will be decompiled, the device may be rooted, and other apps will send hostile intents. Keep secrets and authority on the server; the app holds only what it needs, protected by hardware-backed keys.

## Workflow

```
Android security progress
- [ ] 1. Inventory: manifest components, permissions, data stored, network endpoints, SDKs
- [ ] 2. Threat model: lost device, malicious app on device, network attacker, reverse engineer
- [ ] 3. Rules below applied to the change
- [ ] 4. Checked against references/masvs-controls.md (per MASVS group)
- [ ] 5. Release checks in references/release-hardening.md passed
- [ ] 6. Findings reported (same format as web: severity, location, MASVS control, impact, fix, test)
```

Done when every MASVS group is marked addressed or N/A with a reason and the release checklist passes.

## Rules for every change

**Platform and components (MASVS-PLATFORM)**
- Every `<activity>`, `<service>`, `<receiver>`, `<provider>` declares `android:exported` explicitly. Default to `false`; when `true`, protect with a `signature` permission or validate every input.
- Validate all incoming intent extras, URIs, and deep-link parameters as untrusted input. Never forward a received intent to `startActivity` (intent redirection); never return internal URIs to callers.
- PendingIntents: `FLAG_IMMUTABLE` unless mutability is required; always explicit (set component or package).
- Content providers: `exported="false"`; share files through `FileProvider` with `grantUriPermissions` and minimal paths.
- WebView: JavaScript off unless needed; never `addJavascriptInterface` on pages showing untrusted content; `setAllowFileAccess(false)`, `setAllowContentAccess(false)`; load only allowlisted HTTPS origins; use `WebViewAssetLoader` for local content; open external links in Custom Tabs.
- App Links with `android:autoVerify="true"` and a published `assetlinks.json`; treat custom schemes as untrusted and spoofable.
- Sensitive screens: `FLAG_SECURE`; tapjacking protection (`setFilterTouchesWhenObscured(true)` or Android 12+ defaults; `HIDE_OVERLAY_WINDOWS` permission for critical flows).

**Storage (MASVS-STORAGE)**
- Store the minimum. Tokens and secrets: encrypt with a key from Android Keystore (`assets/KeystoreCrypto.kt`) or Tink with a Keystore-wrapped keyset, stored in DataStore. `androidx.security:security-crypto` (EncryptedSharedPreferences) is deprecated; migrate off it.
- Nothing sensitive in logs (`Log.*` stripped in release via R8 rules), external storage, clipboard (mark `ClipDescription.EXTRA_IS_SENSITIVE`), screenshots, notifications on lock screen, or crash reports.
- Backups: `android:allowBackup="false"` or `dataExtractionRules` / `fullBackupContent` excluding tokens, databases with secrets, and key material.
- Keyboard: `inputType="textPassword"` / `textNoSuggestions` on sensitive fields; Compose `KeyboardOptions(autoCorrectEnabled = false)` with `PasswordVisualTransformation`.

**Crypto (MASVS-CRYPTO)**
- No hardcoded keys; no custom crypto. AES-256-GCM via Keystore or Tink AEAD; `SecureRandom` for tokens; StrongBox when available for high-value keys.
- No API secrets in the APK, `BuildConfig`, `strings.xml`, or native libs: they are extractable. Proxy third-party APIs through your backend; use Play Integrity + short-lived tokens for app-to-backend trust.

**Auth (MASVS-AUTH)**
- Credential Manager for passkeys, passwords, and Sign in with Google (`assets/CredentialManagerAuth.kt`). Legacy Smart Lock / GoogleSignInClient are deprecated.
- Biometrics via `BiometricPrompt` bound to a Keystore `CryptoObject` (`setUserAuthenticationParameters`, `BIOMETRIC_STRONG`) for high-value actions; a boolean "success" callback alone is bypassable on rooted devices.
- Authorization decisions happen on the server; the app shows or hides UI only.
- Session tokens short-lived, refresh tokens rotated, revoked on logout and on server-side risk signals.

**Network (MASVS-NETWORK)**
- HTTPS only: `network_security_config.xml` with `cleartextTrafficPermitted="false"` (`assets/network_security_config.xml`); no custom `TrustManager`/`HostnameVerifier` that accepts all.
- Certificate pinning only with a backup pin and an expiry plan (pin the intermediate or SPKI; rotate via app update); consider Certificate Transparency checks instead.
- User-added CAs trusted only in `debug-overrides`.

**Code and supply chain (MASVS-CODE)**
- `minSdk` as high as your users allow; `targetSdk` at the current Play requirement (36 for new apps and updates since Aug 31 2026).
- Dependencies pinned via version catalog; Gradle dependency verification (`verification-metadata.xml`); Dependabot/Renovate; scan with OSV-Scanner.
- Input from files, QR codes, NFC, clipboard, and the server is untrusted; parameterize Room/SQLite queries; never `Runtime.exec` with user input; avoid Java serialization.
- Enforce updates for critical fixes with Play In-App Updates (`IMMEDIATE`) and a server-side minimum-version check.

**Resilience (MASVS-RESILIENCE)** — defense in depth, never the primary control
- R8 full mode with obfuscation; Play Integrity API verdicts checked on the server (not in the app); root/emulator/hook detection only for high-risk apps (banking, M-Pesa-like payments) with server-driven responses.

**Privacy (MASVS-PRIVACY)**
- Request permissions in context, only when needed; prefer permissionless APIs: Photo Picker, `ACTION_CREATE_DOCUMENT`, approximate location, Companion Device Manager, Credential Manager.
- Data safety form matches actual collection including SDKs; privacy policy linked; account deletion available in-app and on the web (Play requirement).
- Kenya Data Protection Act 2019 and GDPR: lawful basis, consent for marketing, data subject rights, breach notification within 72 hours to the ODPC.

## References

- `references/masvs-controls.md` — read for every review: each MASVS v2.1 group mapped to concrete Kotlin/manifest checks, MASWE weakness IDs, and MASTG test ideas.
- `references/release-hardening.md` — read before any Play Store release: signing, R8, Play policy deadlines, SBOM, scanning with MobSF/Lint, and the release checklist.

## Assets

- `assets/AndroidManifest-hardened.xml` — manifest attributes and component patterns.
- `assets/network_security_config.xml` — HTTPS-only config with optional pinning.
- `assets/data_extraction_rules.xml` — backup exclusions.
- `assets/KeystoreCrypto.kt` — AES-GCM with an Android Keystore key; Tink + DataStore token store.
- `assets/CredentialManagerAuth.kt` — passkey create/sign-in and Sign in with Google.
- `assets/proguard-rules.pro` — strip logs, keep rules guidance.
