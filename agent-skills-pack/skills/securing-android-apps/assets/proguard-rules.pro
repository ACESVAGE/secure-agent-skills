# Release R8 rules. Keep rules narrow; prefer library-provided consumer rules.

# Strip verbose/debug/info logs in release (requires proguard-android-optimize.txt)
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}

# kotlinx.serialization: keep generated serializers for your model package only
-keepclassmembers @kotlinx.serialization.Serializable class com.example.app.data.model.** {
    *** Companion;
    kotlinx.serialization.KSerializer serializer(...);
}

# Remove source file names from stack traces; upload mapping.txt to Play Console / Crashlytics
-renamesourcefileattribute SourceFile
-keepattributes SourceFile,LineNumberTable

# Do not use broad keeps like: -keep class ** { *; }
