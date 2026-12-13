// KeystoreCrypto.kt — replaces deprecated androidx.security:security-crypto (EncryptedSharedPreferences).
// Option A: raw AES-256-GCM with a non-exportable Android Keystore key.
// Option B (recommended for structured data): Tink AEAD keyset wrapped by a Keystore master key, stored in DataStore.
//
// Gradle (check for latest versions):
//   implementation("androidx.datastore:datastore-preferences:1.1.7")
//   implementation("com.google.crypto.tink:tink-android:1.18.0")

package com.example.app.security

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.security.keystore.StrongBoxUnavailableException
import android.util.Base64
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.google.crypto.tink.Aead
import com.google.crypto.tink.KeyTemplates
import com.google.crypto.tink.RegistryConfiguration
import com.google.crypto.tink.aead.AeadConfig
import com.google.crypto.tink.integration.android.AndroidKeysetManager
import kotlinx.coroutines.flow.first
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

// ---------- Option A: Keystore AES-GCM ----------
object KeystoreAesGcm {
    private const val ANDROID_KEYSTORE = "AndroidKeyStore"
    private const val TRANSFORMATION = "AES/GCM/NoPadding"
    private const val TAG_BITS = 128

    private fun getOrCreateKey(context: Context, alias: String): SecretKey {
        val ks = KeyStore.getInstance(ANDROID_KEYSTORE).apply { load(null) }
        (ks.getKey(alias, null) as? SecretKey)?.let { return it }

        fun spec(strongBox: Boolean) = KeyGenParameterSpec.Builder(
            alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(true) // Keystore picks a fresh IV each time
            .apply { if (strongBox && Build.VERSION.SDK_INT >= 28) setIsStrongBoxBacked(true) }
            .build()

        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE)
        val wantStrongBox = Build.VERSION.SDK_INT >= 28 &&
            context.packageManager.hasSystemFeature(PackageManager.FEATURE_STRONGBOX_KEYSTORE)
        return try {
            gen.init(spec(wantStrongBox)); gen.generateKey()
        } catch (e: StrongBoxUnavailableException) {
            gen.init(spec(false)); gen.generateKey()
        }
    }

    /** Returns base64(iv || ciphertext+tag). `aad` binds context, e.g. the user ID. */
    fun encrypt(context: Context, alias: String, plaintext: ByteArray, aad: ByteArray? = null): String {
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey(context, alias))
        aad?.let(cipher::updateAAD)
        val out = cipher.iv + cipher.doFinal(plaintext)
        return Base64.encodeToString(out, Base64.NO_WRAP)
    }

    fun decrypt(context: Context, alias: String, encoded: String, aad: ByteArray? = null): ByteArray {
        val data = Base64.decode(encoded, Base64.NO_WRAP)
        val iv = data.copyOfRange(0, 12)
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(context, alias), GCMParameterSpec(TAG_BITS, iv))
        aad?.let(cipher::updateAAD)
        return cipher.doFinal(data, 12, data.size - 12) // throws AEADBadTagException if tampered
    }
}

// ---------- Option B: Tink + DataStore token store ----------
private val Context.secureStore: DataStore<Preferences> by preferencesDataStore(name = "secure_store")

class SecureTokenStore(private val context: Context) {
    private val aead: Aead by lazy {
        AeadConfig.register()
        AndroidKeysetManager.Builder()
            .withSharedPref(context, "tink_keyset", "tink_keyset_prefs") // keyset itself is encrypted by the master key
            .withKeyTemplate(KeyTemplates.get("AES256_GCM"))
            .withMasterKeyUri("android-keystore://tink_master_key")
            .build()
            .keysetHandle
            .getPrimitive(RegistryConfiguration.get(), Aead::class.java)
    }
    private val tokenKey = stringPreferencesKey("refresh_token")

    suspend fun save(token: String, userId: String) {
        val ct = aead.encrypt(token.toByteArray(), userId.toByteArray()) // userId as associated data
        context.secureStore.edit { it[tokenKey] = Base64.encodeToString(ct, Base64.NO_WRAP) }
    }

    suspend fun read(userId: String): String? {
        val enc = context.secureStore.data.first()[tokenKey] ?: return null
        return runCatching { String(aead.decrypt(Base64.decode(enc, Base64.NO_WRAP), userId.toByteArray())) }
            .getOrNull() // fail closed: treat undecryptable data as absent and force re-login
    }

    suspend fun clear() { context.secureStore.edit { it.remove(tokenKey) } }
}
// Remember: exclude "secure_store" and "tink_keyset_prefs" from backups (data_extraction_rules.xml):
// a restored ciphertext cannot be decrypted on a new device because Keystore keys do not migrate.
