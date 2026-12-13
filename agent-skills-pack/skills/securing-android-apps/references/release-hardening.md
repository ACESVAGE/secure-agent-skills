# Android release hardening and Play policy

## Contents
- Play requirements (current as of Dec 2026)
- Signing
- Build configuration
- Secrets and API keys
- Scanning and testing
- SBOM and dependencies
- Release checklist

## Play requirements (current as of Dec 2026)

Verify dates in Play Console before each release; Google updates these yearly.
- Target API: since Aug 31 2026, new apps and updates must target API 36 (Android 16); existing apps must target ≥35 to remain available to new users on newer devices. Extensions to Nov 1 2026 were available. (https://developer.android.com/google/play/requirements/target-sdk)
- 16 KB memory page size: apps targeting Android 15+ that ship native code (`.so`, including from SDKs, Flutter, React Native, game engines) must support 16 KB pages; use AGP 8.5.1+ and NDK r28+, which align by default; check with APK Analyzer or `zipalign -c -P 16 -v 4`. (https://developer.android.com/guide/practices/page-sizes)
- Android App Bundle (AAB) required for new apps; Play App Signing required.
- Data safety section accurate, including third-party SDK collection.
- Account deletion: in-app path and a web link.
- Developer verification: Google is rolling out developer identity verification for apps installed on certified devices, including sideloaded apps; check current status in Play Console and the Android Developer Console.
- Sensitive permissions (SMS, Call Log, All Files Access, Accessibility, `QUERY_ALL_PACKAGES`, exact alarms, foreground service types) require declarations and core-use justification.

## Signing

- Use Play App Signing; keep the upload key in a password manager/HSM, never in the repo; enable upload key reset path.
- Sign with APK Signature Scheme v2+ (v3.1 for key rotation).
- CI signs with secrets from the CI secret store, injected at build time; never commit `keystore.properties` or `.jks`.

## Build configuration

```kotlin
// app/build.gradle.kts
android {
    compileSdk = 36
    defaultConfig { minSdk = 26; targetSdk = 36 }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            isDebuggable = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("release") // from env/CI secrets
        }
    }
    buildFeatures { buildConfig = true }
    packaging { jniLibs { useLegacyPackaging = false } } // uncompressed, 16 KB-aligned native libs
    lint { abortOnError = true; checkReleaseBuilds = true; warningsAsErrors = false }
}
```
- R8 full mode is default in AGP 8+. Keep rules minimal and specific; avoid `-keep class ** { *; }`.
- Strip logs in release (see `assets/proguard-rules.pro`) or use Timber with a no-op release tree.
- Remove debug-only features, test endpoints, and verbose network logging (`HttpLoggingInterceptor.Level.NONE` in release).
- Separate build flavors for dev/staging/prod with different backend hosts and signing.

## Secrets and API keys

- Anything in the APK can be extracted (jadx, apktool, `strings`). This includes `BuildConfig` fields, `local.properties`-injected values, native libraries, and resources.
- Pattern: app → your backend (authenticated user + Play Integrity token) → third-party API with the real key.
- Keys that must ship (Maps, Firebase config) are restricted in their consoles: Android package name + SHA-256 signing cert, API allowlist, quotas.
- Firebase: Security Rules + App Check (Play Integrity provider) enforced.
- Secrets Gradle Plugin only keeps keys out of version control; it does not hide them in the APK.

## Scanning and testing

- Android Lint with security checks (`./gradlew lintRelease`).
- MobSF static + dynamic analysis on the release APK/AAB.
- Semgrep rules for Kotlin/Java; gitleaks for secrets; OSV-Scanner for Gradle dependencies (`gradle.lockfile` via dependency locking).
- Manual MASTG tests for L2 apps: storage inspection, traffic interception, IPC fuzzing (drozer or `adb am`), WebView, deep links, biometric bypass with Frida.
- Penetration test before first public release for finance/health apps; repeat yearly or after major changes.
- Play Console pre-launch report: review security and accessibility warnings.

## SBOM and dependencies

- Version catalog (`gradle/libs.versions.toml`); dependency locking; Gradle dependency verification (`./gradlew --write-verification-metadata sha256 help`).
- Generate CycloneDX SBOM (`org.cyclonedx.bom` plugin) per release; store with the artifact.
- Check Google Play SDK Index for outdated or policy-violating SDKs.
- Review every SDK's data collection for the Data safety form.

## Release checklist

```
Android release gate
- [ ] targetSdk meets current Play requirement; 16 KB alignment verified if native code
- [ ] isMinifyEnabled/isShrinkResources true; isDebuggable false; logs stripped
- [ ] No secrets in APK (jadx + gitleaks on decompiled output)
- [ ] All components have explicit exported; exported ones protected/validated
- [ ] Network security config: no cleartext; no debug CAs in release
- [ ] Backup rules exclude secrets
- [ ] Tokens encrypted with Keystore/Tink; security-crypto removed
- [ ] WebViews hardened; deep links validated; App Links verified
- [ ] Play Integrity verdicts enforced server-side (if R profile)
- [ ] Lint, MobSF, OSV-Scanner clean or triaged
- [ ] Data safety form and privacy policy updated; account deletion works
- [ ] SBOM generated; release notes include security fixes
- [ ] Staged rollout (e.g., 5% → 20% → 100%) with crash/ANR monitoring
```
