---
name: r8-keep-rules
description: Review an Android app's R8/ProGuard setup and keep rules — missing optimizations, global disable flags, package-wide or redundant library rules, reflection that really needs a rule — and diagnose release-only crashes caused by shrinking. Use when optimizing app size, cleaning proguard-rules.pro, or when a minified release build crashes and the debug build does not.
license: Apache-2.0
version: 1
mode: on_request
---

# R8 keep rules: review and fix

Research and suggest; do not edit files unless the user asks. The goal is the narrowest set of keep rules that keeps the app working, so R8 can shrink, optimize and obfuscate everything else.

## Step 1. Configuration check

Read `build.gradle(.kts)` of the app module, `gradle.properties` and `libs.versions.toml` (AGP, Kotlin and library versions).

App module (`com.android.application`): the release build type (or the custom build type used for release and performance testing) must enable minification and resource shrinking and use the **optimized** default file.

Kotlin DSL:

    buildTypes {
       getByName("release") {
           isMinifyEnabled = true
           isShrinkResources = true
           proguardFiles(
               getDefaultProguardFile("proguard-android-optimize.txt"),
               "proguard-rules.pro"
           )
       }
    }

Groovy DSL:

    buildTypes {
       release {
           minifyEnabled = true
           shrinkResources = true
           proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
       }
    }

`gradle.properties`:
- **Full mode**: enabled by default since AGP 8.0. `android.enableR8.fullMode=false` must **not** be present. Before AGP 8.0 enable it with `android.enableR8.fullMode=true`.
- **Optimized resource shrinking**: with AGP above 8.6 and below 9.0 set `android.r8.optimizedResourceShrinking=true`.
- AGP below 9.0: suggest upgrading to 9.0 (faster builds, better R8).

## Step 2. Global disable rules

`-dontshrink`, `-dontobfuscate`, `-dontoptimize` anywhere in the app's rule files switch off R8's core work for the whole codebase. **Action: remove.**

## Step 3. Rank custom keep rules by how much they retain

From most harmful to most precise:

1. **Package-wide wildcards** — `-keep class com.example.pkg.** { *; }` (package and sub-packages), `com.example.pkg.* { *; }` (one package), `**.pkg.** { *; }` (every package with that name). The higher the package level, the more classes are frozen. **Refine** to the specific classes.
2. **Inversion operator** — `-keep class !com.example.MyClass { *; }` keeps the *entire app* except that class. **Remove** and replace with a narrow rule.
3. **Class and all members** — `-keep class com.example.MyClass { *; }`: no optimization of the class at all.
4. **All members** — `-keepclassmembers class com.example.MyClass { *; }`.
5. **Modifiers with all members** — `-keep,allowobfuscation class com.example.MyClass { *; }`, `-keep,allowshrinking …`: retains a lot, allows some flexibility.
6. **Specific member** — `-keep class com.example.MyClass { void myMethod(); }`.
7. **Class name only** — `-keep class com.example.MyClass`: unused methods and fields can still be removed.
8. **Modifiers without members** — `-keep,allowobfuscation class …`, `-keep,allowshrinking class …`, `-keep,allowaccessmodification class …`.
9. **Conditional rules** — `-keepclassmembers class com.example.MyClass { <fields>; }`, `-keepclasseswithmembers class * { native <methods>; }`: the narrowest and most optimization-friendly.

Suggest moving each rule as far down this list as the code allows.

## Step 4. Redundant rules (delete them)

Modern libraries ship consumer keep rules inside their AAR/JAR; manual copies are broader than needed and block optimization.

- **Android components** — `-keep public class * extends android.app.Activity` / `Service` / `android.view.View`, Fragment `onClick` members: AAPT2 and R8 already keep what the manifest and XML layouts reference.
- **AndroidX, Kotlin, kotlinx** — `-keep class androidx.** { *; }`, `kotlin.**`, `kotlinx.**`: bundled in the libraries.
- **Gson (2.11.0+)** — package-wide model keeps, `TypeAdapter`/`TypeAdapterFactory`/`JsonSerializer`/`JsonDeserializer` keeps, `TypeToken` keeps, `com.google.gson.internal.**`/`stream.**`. Fix: `@SerializedName` on every serialized field (the bundled rules keep annotated fields); on older Gson, upgrade first.
- **Retrofit (2.9.0+)** — `-keep class retrofit2.** { *; }`, keeps for API interfaces, `-keepclasseswithmembers class * { @retrofit2.http.* <methods>; }`, `retrofit2.Response` / adapter keeps: the bundled rules detect its HTTP annotations.
- **Kotlin coroutines (1.7.0+)** — `kotlinx.coroutines.** { *; }`, `SafeContinuation`/`Continuation` keeps, `MainDispatcherFactory`/`CoroutineExceptionHandler`/`AndroidDispatcherFactory` keepnames.
- **Parcelable** — use the `kotlin-parcelize` plugin and `@Parcelize`; `proguard-android-optimize.txt` already keeps `CREATOR`. Delete manual Parcelable rules.
- **Room** — `-keep class * extends androidx.room.RoomDatabase`, `-keep class *_*Impl { *; }`: Room generates its own rules.
- **Enums** — `-keepclassmembers enum * { *; }` is unnecessary: the optimized default file keeps `values()` and `valueOf(String)`.

If a library is older than the versions above, the fix is to upgrade it and then delete its rules. Also flag rules **subsumed** by a broader rule (the narrower one is redundant while the broad one exists; once the broad one is refined, re-check).

## Step 5. Reflection that really needs a rule

Look for the code pattern, then write the narrowest rule:

- **Class loaded by name** — `Class.forName("…")`, `getDeclaredConstructor().newInstance()`:
  `-keep class * implements com.example.library.StartupTask { <init>(); }`
- **Class passed as `::class.java` / `.class`** to a library that instantiates it:
  `-keep class com.example.app.MyService { <init>(); }`
- **Annotation-driven reflection** — custom annotation plus `getDeclaredMethods()` filtered by it:
  `-keep @interface com.example.library.ReflectiveExecutor` and
  `-keepclassmembers class * { @com.example.library.ReflectiveExecutor *; }`
- **Optional (soft) dependency** — `try { Class.forName(…) } catch (ClassNotFoundException)`:
  `-keep class com.example.analytics.video.VideoEventTracker { <init>(); }`
- **Private member by reflection** — `getDeclaredField("…")` + `isAccessible = true`:
  `-keepclassmembers class com.example.LibraryClass { private java.lang.String secretMessage; }`
- **Manual Parcelable** — prefer `@Parcelize`; otherwise
  `-keepclassmembers class * implements android.os.Parcelable { static android.os.Parcelable$Creator CREATOR; }`

## Step 6. Release-only crash after shrinking

Symptoms in logcat only on the minified build: `ClassNotFoundException`, `NoSuchMethodException`, `NoSuchFieldException`, a serializer that returns empty or default fields, a `null` from reflection, obfuscated names like `a.b.c` in the stack trace.

1. Get the full stack trace (`FATAL EXCEPTION` block) from the release build.
2. De-obfuscate it with the build's `app/build/outputs/mapping/release/mapping.txt` using R8's retrace tool (`retrace mapping.txt stacktrace.txt`), keeping the mapping of every shipped build.
3. Find the reflective access behind the missing class or member (Step 5 patterns, serialization libraries, JNI, WorkManager/Glance/AppWidget receivers declared only in code, classes named in strings or resources).
4. Add the **narrowest** rule for that access — never a package-wide keep to make the crash go away.
5. Rebuild the release variant and re-run the failing path; add a test or a macrobenchmark/UI Automator journey over that path so the regression is caught next time.

Optional data source on recent toolchains: AGP 9.3+ has `./gradlew :app:analyzeReleaseR8Config`, which reports how much each keep rule retains. Use its numbers in the report when available; otherwise rely on the heuristics above.

## Step 7. Report

Output only the report, as Markdown, omitting empty sections:

1. **Configuration** — e.g. AGP version → upgrade to 9.0; full mode disabled → remove `android.enableR8.fullMode=false`; minify/shrink not enabled.
2. **Global disable rules** — each `-dont*` rule. **Action: Remove.**
3. **Optimization summary** — when measured data exists: share of code available for optimization, shrinking and obfuscation.
4. **Keep rules evaluation** — per rule: what it keeps (classes, fields, methods, or share of the codebase when known), example kept classes, **Action**: **Remove** (library bundles the rules) or **Refine** (too broad; propose the narrow rule).
5. **Subsumed keep rules** — rule, subsumed by, **Action: Remove.**
6. **Historical comparison** — only if a previous report exists: old versus new scores.

No preamble, no explanation of what R8 is, no references to this skill.
