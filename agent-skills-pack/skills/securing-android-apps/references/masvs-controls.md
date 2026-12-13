# OWASP MASVS v2.1.0 mapped to Android code

Sources: OWASP MASVS (https://mas.owasp.org/MASVS/), MASTG tests and MASWE weaknesses (https://mas.owasp.org/MASWE/), Android security checklist (https://developer.android.com/privacy-and-security/security-tips).

Profiles: L1 (baseline, all apps), L2 (defense in depth: apps with sensitive data — health, finance, PII), R (resilience: apps needing protection against tampering and reverse engineering, e.g. payments, DRM, games with economies).

## Contents
- MASVS-STORAGE
- MASVS-CRYPTO
- MASVS-AUTH
- MASVS-NETWORK
- MASVS-PLATFORM
- MASVS-CODE
- MASVS-RESILIENCE
- MASVS-PRIVACY
- Quick static checks (grep list)

---

## MASVS-STORAGE

| Control | Check in code | Test idea |
|---|---|---|
| STORAGE-1 Sensitive data stored securely | Tokens encrypted with Keystore/Tink; no secrets in plain SharedPreferences, DataStore, Room, files, or `getExternalFilesDir`; databases with sensitive data encrypted (SQLCipher with Keystore-wrapped key) | `adb shell run-as <pkg> ls -R` on a debug build; inspect `shared_prefs/`, `files/`, `databases/` |
| STORAGE-2 Prevent leakage | No `Log.d/i/v` of PII/tokens in release; `allowBackup=false` or extraction rules exclude secrets; `FLAG_SECURE` on sensitive screens; clipboard marked sensitive; no PII in notifications on lockscreen; crash reporter scrubs PII | `adb logcat` during flows; `adb backup` / Auto Backup restore test; screenshot sensitive screen |

```kotlin
// Clipboard (Android 13+)
val clip = ClipData.newPlainText("otp", code).apply {
    description.extras = PersistableBundle().apply { putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true) }
}
// Screens
window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
```

## MASVS-CRYPTO

| Control | Check | Test |
|---|---|---|
| CRYPTO-1 Strong, current crypto | AES-GCM (no ECB, no static IV), SHA-256+, `SecureRandom` (never `java.util.Random` for security), no MD5/SHA-1/DES/RC4, no custom algorithms | grep for `AES/ECB`, `DES`, `MD5`, `Random(` |
| CRYPTO-2 Key management | Keys generated in AndroidKeyStore (non-exportable), StrongBox if `PackageManager.FEATURE_STRONGBOX_KEYSTORE`; key purposes restricted; auth-bound keys for high-value data; no keys in code/resources | Decompile with jadx and search for key material; check `KeyInfo.securityLevel` |

Key attestation: for high-assurance backends, verify Keystore key attestation certificates server-side to confirm hardware-backed keys.

## MASVS-AUTH

| Control | Check | Test |
|---|---|---|
| AUTH-1 Secure auth and authz protocols | Server enforces auth on every API; OAuth via AppAuth + PKCE with Custom Tabs (never embedded WebView login); Credential Manager for passkeys | Replay API calls with tokens of another user (BOLA) |
| AUTH-2 Local auth done right | `BiometricPrompt` with `CryptoObject` bound to a key created with `setUserAuthenticationRequired(true)` and `setInvalidatedByBiometricEnrollment(true)`; `BIOMETRIC_STRONG` | Frida hook `onAuthenticationSucceeded` must not unlock data without the crypto op |
| AUTH-3 Step-up for sensitive ops | Re-auth before payments, payout changes, credential changes | Attempt sensitive op with stale session |

```kotlin
val keySpec = KeyGenParameterSpec.Builder("bio_key", KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
    .setUserAuthenticationRequired(true)
    .setUserAuthenticationParameters(0, KeyProperties.AUTH_BIOMETRIC_STRONG) // every use
    .setInvalidatedByBiometricEnrollment(true)
    .build()
// Then: BiometricPrompt.authenticate(promptInfo, BiometricPrompt.CryptoObject(cipher)) and use result.cryptoObject.cipher
```

## MASVS-NETWORK

| Control | Check | Test |
|---|---|---|
| NETWORK-1 Secure traffic | `cleartextTrafficPermitted=false`; no `usesCleartextTraffic=true`; no trust-all `X509TrustManager`, `HostnameVerifier { _, _ -> true }`, `onReceivedSslError { handler.proceed() }`; TLS 1.2+ | Proxy through mitmproxy with a user CA on a release build: traffic must fail |
| NETWORK-2 Pinning for high-risk endpoints | `<pin-set expiration=...>` with ≥2 pins (incl. backup), or OkHttp `CertificatePinner`; rotation plan | Proxy with a system-installed CA on a rooted device: pinned hosts fail |

## MASVS-PLATFORM

| Control | Check | Test |
|---|---|---|
| PLATFORM-1 Secure IPC | Explicit `exported`; signature-level custom permissions; validate intent data; no intent redirection; `FLAG_IMMUTABLE` PendingIntents; `FileProvider` scoped paths; `registerReceiver(..., RECEIVER_NOT_EXPORTED)` for runtime receivers; no sticky broadcasts | `adb shell am start -n <pkg>/<activity> --es key value`; drozer `app.package.attacksurface` |
| PLATFORM-2 Secure WebViews | JS disabled unless needed; no JS bridge for untrusted content; `allowFileAccess=false`; `allowUniversalAccessFromFileURLs=false`; origin allowlist in `shouldOverrideUrlLoading`; Safe Browsing on; `WebViewAssetLoader` for local files | Load a hostile page via deep link; try `file://` and `javascript:` URLs |
| PLATFORM-3 Secure UI | `FLAG_SECURE`; overlay/tapjacking defenses; sensitive input fields with no suggestions; mask sensitive data in recents | Screenshot/recents check; overlay app test |

```kotlin
// Intent redirection: never do this
val forward = intent.getParcelableExtra<Intent>("next"); startActivity(forward)
// Instead: map to an allowlisted destination
when (intent.getStringExtra("next")) { "orders" -> startActivity(Intent(this, OrdersActivity::class.java)) }

// Runtime receiver (Android 13+ requires a flag)
ContextCompat.registerReceiver(this, receiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)

// WebView allowlist
override fun shouldOverrideUrlLoading(view: WebView, req: WebResourceRequest): Boolean {
    val host = req.url.host ?: return true
    return if (req.url.scheme == "https" && host in ALLOWED_HOSTS) false
           else { CustomTabsIntent.Builder().build().launchUrl(view.context, req.url); true }
}
```

## MASVS-CODE

| Control | Check | Test |
|---|---|---|
| CODE-1 Up-to-date platform | `targetSdk` meets Play requirement; `minSdk` reasonable (24+; higher drops old insecure devices) | Check Gradle |
| CODE-2 Update mechanism | In-App Updates for critical fixes; server-side minimum version | Run old version against API |
| CODE-3 No known-vulnerable components | Version catalog, Renovate, OSV-Scanner, Play SDK Index warnings checked | `osv-scanner scan -L gradle.lockfile` |
| CODE-4 Validate and sanitize untrusted input | Room `@Query` with bound args; no `rawQuery` concatenation; ZIP extraction checks canonical path (Zip Slip); safe deserialization (kotlinx.serialization/Moshi, not `ObjectInputStream`); native code bounds checks | Fuzz deep links, file imports, QR payloads |

```kotlin
// Zip Slip guard
val outFile = File(destDir, entry.name)
require(outFile.canonicalPath.startsWith(destDir.canonicalPath + File.separator)) { "Zip entry outside target" }
```

## MASVS-RESILIENCE (profile R only)

| Control | Practice |
|---|---|
| RESILIENCE-1 Platform integrity | Play Integrity API Standard requests; verdicts decoded and enforced on the server (device, app, account, and `appAccessRiskVerdict`) |
| RESILIENCE-2 Anti-tampering | Verify signing cert at runtime as one signal; Play Integrity `appRecognitionVerdict == PLAY_RECOGNIZED` |
| RESILIENCE-3 Anti-static analysis | R8 full mode, string encryption for sensitive constants only if threat model justifies it |
| RESILIENCE-4 Anti-dynamic analysis | Debugger, Frida, emulator, root detection reported to server; respond with risk-based friction, not silent crashes |

These raise attacker cost; they never replace server-side checks.

## MASVS-PRIVACY

| Control | Practice |
|---|---|
| PRIVACY-1 Minimize access | Photo Picker instead of `READ_MEDIA_*`; approximate location; no `QUERY_ALL_PACKAGES` unless policy-approved; one-time permissions; remove unused permissions merged from SDKs (`tools:node="remove"`) |
| PRIVACY-2 Prevent identification | No hardware IDs (IMEI, MAC, serial); use app-scoped IDs; respect advertising ID opt-out; Privacy Sandbox where applicable |
| PRIVACY-3 Transparency | Accurate Data safety form; in-context rationale; privacy policy; SDK data flows disclosed |
| PRIVACY-4 User control | In-app and web account deletion; data export; consent revocation; retention limits |

## Quick static checks (grep list)

Run against the source tree or a jadx-decompiled APK:
```
exported="true"            # verify each is intended and protected
usesCleartextTraffic       # must not be true
allowBackup="true"         # needs dataExtractionRules
debuggable="true"          # never in release
addJavascriptInterface     # untrusted content?
setJavaScriptEnabled(true) # needed?
setAllowFileAccess(true)
handler.proceed()          # SSL error bypass
TrustManager|HostnameVerifier
MODE_WORLD_READABLE|MODE_WORLD_WRITEABLE
getExternalStorage|getExternalFilesDir
Log\.(d|v|i)\(             # sensitive logging
AES/ECB|DES|MD5|SHA1PRNG|java.util.Random
rawQuery\(|execSQL\(       # concatenation?
FLAG_MUTABLE               # justified?
ObjectInputStream
api_key|apiKey|secret|AIza  # embedded secrets
```
