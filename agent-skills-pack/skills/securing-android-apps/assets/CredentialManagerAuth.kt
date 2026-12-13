// CredentialManagerAuth.kt — passkeys, saved passwords, and Sign in with Google via Credential Manager.
// Gradle (check for latest versions):
//   implementation("androidx.credentials:credentials:1.5.0")
//   implementation("androidx.credentials:credentials-play-services-auth:1.5.0")
//   implementation("com.google.android.libraries.identity.googleid:googleid:1.1.1")
// Requires https://<your-domain>/.well-known/assetlinks.json with delegate_permission/common.get_login_creds
// The server generates the WebAuthn JSON (challenge, rpId, user) and verifies the response. Never trust the client result alone.

package com.example.app.auth

import android.content.Context
import androidx.credentials.CreateCredentialResponse
import androidx.credentials.CreatePublicKeyCredentialRequest
import androidx.credentials.CredentialManager
import androidx.credentials.CustomCredential
import androidx.credentials.GetCredentialRequest
import androidx.credentials.GetPasswordOption
import androidx.credentials.GetPublicKeyCredentialOption
import androidx.credentials.PasswordCredential
import androidx.credentials.PublicKeyCredential
import androidx.credentials.exceptions.GetCredentialException
import com.google.android.libraries.identity.googleid.GetGoogleIdOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential

class CredentialManagerAuth(private val context: Context, private val api: AuthApi) {
    private val cm = CredentialManager.create(context)

    /** Register a passkey. `activityContext` must be an Activity. */
    suspend fun createPasskey(activityContext: Context) {
        val requestJson = api.passkeyRegistrationOptions() // server: fresh challenge, rpId, user.id (random, not email)
        val response: CreateCredentialResponse =
            cm.createCredential(activityContext, CreatePublicKeyCredentialRequest(requestJson))
        val json = response.data.getString("androidx.credentials.BUNDLE_KEY_REGISTRATION_RESPONSE_JSON")
            ?: error("No registration response")
        api.verifyPasskeyRegistration(json) // server verifies attestation, origin, rpId, challenge
    }

    /** One sheet offering passkeys, saved passwords, and Google accounts. */
    suspend fun signIn(activityContext: Context): Session {
        val request = GetCredentialRequest(
            listOf(
                GetPublicKeyCredentialOption(api.passkeyAuthenticationOptions()),
                GetPasswordOption(),
                GetGoogleIdOption.Builder()
                    .setServerClientId(BuildConfig.GOOGLE_SERVER_CLIENT_ID) // public client ID, not a secret
                    .setFilterByAuthorizedAccounts(false)
                    .setNonce(api.newNonce()) // server-issued, single use
                    .build(),
            )
        )
        return try {
            when (val cred = cm.getCredential(activityContext, request).credential) {
                is PublicKeyCredential -> api.verifyPasskeyAssertion(cred.authenticationResponseJson)
                is PasswordCredential -> api.passwordLogin(cred.id, cred.password)
                is CustomCredential ->
                    if (cred.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
                        val google = GoogleIdTokenCredential.createFrom(cred.data)
                        api.googleLogin(google.idToken) // server verifies signature, aud, iss, exp, nonce
                    } else error("Unsupported credential")
                else -> error("Unsupported credential")
            }
        } catch (e: GetCredentialException) {
            throw AuthException("Sign-in cancelled or unavailable", e) // show generic UI message
        }
    }

    suspend fun signOut() = cm.clearCredentialState(androidx.credentials.ClearCredentialStateRequest())
}

interface AuthApi {
    suspend fun passkeyRegistrationOptions(): String
    suspend fun verifyPasskeyRegistration(json: String)
    suspend fun passkeyAuthenticationOptions(): String
    suspend fun verifyPasskeyAssertion(json: String): Session
    suspend fun passwordLogin(id: String, password: String): Session
    suspend fun googleLogin(idToken: String): Session
    suspend fun newNonce(): String
}
data class Session(val accessToken: String, val refreshToken: String)
class AuthException(msg: String, cause: Throwable) : Exception(msg, cause)
