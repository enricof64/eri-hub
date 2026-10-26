---
name: Android emulator, headless
description: Build and test an Android app on a Linux server with no screen — Gradle tests, lint and builds in an SDK container, a headless emulator, adb install, instrumentation tests, screenshots of screens and home-screen widgets, logcat and R8 crashes.
license: MIT
version: 1
mode: on_request
---
# Android emulator, headless

Use this to build, test and look at an Android app on a Linux server without a display, using a Docker image that contains a JDK, the Android SDK and the emulator (`<android-sdk-image>` below). Placeholders: `<app-id>` (application id), `<avd>` (emulator name), `<api>` (API level), `<module>` (usually `app`).

## Requirements

- KVM on the host: `ls -l /dev/kvm` must exist; the container user needs access (kvm group or matching gid). Without KVM an x86_64 emulator is unusably slow — say so instead of waiting for hours.
- No GPU is needed: the emulator renders in software with `-gpu swiftshader_indirect`.
- Disk: a system image plus an AVD is several GB; check free space first (`df -h`).
- Put the project and caches on a fast local disk, not on a network or FUSE path.

## Start the container

```sh
docker run -d --name android-build \
  --device /dev/kvm \
  -v <project-dir>:/workspace \
  -v android-gradle-cache:/root/.gradle \
  -v android-avd:/root/.android \
  -w /workspace <android-sdk-image> sleep infinity
```

- Gradle cache and AVDs in named volumes: the next run is much faster.
- Do not publish the adb/emulator ports (5554/5555) to the network; use them only inside the container.
- Run everything below with `docker exec android-build …` (or a shell inside it). Adjust the home directory to the image's user.

## Gradle: unit tests, lint, build

```sh
./gradlew --no-daemon --stacktrace :<module>:testDebugUnitTest :<module>:lintDebug :<module>:assembleDebug
```

- Reports: `<module>/build/reports/tests/`, `<module>/build/reports/lint-results-debug.html`, test XML in `<module>/build/test-results/`. Read them; do not guess from the last log line.
- APKs: `<module>/build/outputs/apk/debug/`. Test APK: `:<module>:assembleDebugAndroidTest`.
- Memory: if the build is killed or GC-bound, set `org.gradle.jvmargs=-Xmx4g` (or what the host allows) in `gradle.properties`; do not raise it blindly on a shared server.
- Never run two Gradle builds on the same project directory at the same time: they fight over `build/` and the lock files.
- First build downloads dependencies: let it finish; a network failure is not a code failure.
- Also build the release variant if the app ships minified (`:<module>:assembleRelease`, with whatever signing the project uses for tests): R8 problems only appear there.

## Create the emulator (once)

```sh
sdkmanager "platform-tools" "emulator" "system-images;android-<api>;google_apis;x86_64"
echo no | avdmanager create avd -n <avd> -k "system-images;android-<api>;google_apis;x86_64" -d pixel_6
```

Use an x86_64 image (ARM images are far too slow on x86 hosts). Accept licences with `sdkmanager --licenses` if asked.

## Boot it headless

```sh
emulator -avd <avd> -no-window -no-audio -no-boot-anim \
  -gpu swiftshader_indirect -no-snapshot -memory 4096 -cores 4 > /tmp/emulator.log 2>&1 &
adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ]; do sleep 5; done
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
```

A first boot can take several minutes. If it never completes, read `/tmp/emulator.log` before retrying.

## Install and launch

```sh
adb install -r -t <module>/build/outputs/apk/debug/<module>-debug.apk
adb shell am start -n <app-id>/.MainActivity          # or the real launcher activity
adb shell monkey -p <app-id> -c android.intent.category.LAUNCHER 1   # when you do not know it
```

`-r` replaces an installed version, `-t` allows test-only APKs. A signature mismatch (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`) needs `adb uninstall <app-id>` first — that wipes the app's data.

## Instrumentation tests

```sh
./gradlew --no-daemon :<module>:connectedDebugAndroidTest
```

or, with both APKs installed:

```sh
adb shell am instrument -w <app-id>.test/androidx.test.runner.AndroidJUnitRunner
```

Reports: `<module>/build/reports/androidTests/connected/`. Report the counts (run / failed / skipped) and the first failure with its stack trace.

## Screenshots and recordings

```sh
adb exec-out screencap -p > shot-<screen>.png
adb shell screenrecord --time-limit 15 /sdcard/rec.mp4 && adb pull /sdcard/rec.mp4
```

Use `exec-out`, not `shell`: `adb shell screencap` can corrupt the PNG with line-ending conversion. Wait a second after navigation before capturing. Look at each screenshot before reporting it as correct.

Variants worth one screenshot each when UI changed:

```sh
adb shell cmd uimode night yes          # dark mode (no to go back)
adb shell settings put system font_scale 1.3
adb shell cmd locale set-app-locales <app-id> --locales it-IT   # API 33+
```

## Home-screen widgets

1. Go home: `adb shell input keyevent KEYCODE_HOME`.
2. Add the widget, one of:
   - the app's own "pin widget" action if it has one (API 26+ `requestPinAppWidget`), then confirm the system dialog;
   - the launcher UI: long-press on empty space, open the widget picker, drag. Find coordinates instead of guessing:
     ```sh
     adb shell uiautomator dump /sdcard/ui.xml && adb exec-out cat /sdcard/ui.xml
     ```
     read the `bounds="[x1,y1][x2,y2]"` of the element and tap its centre with `adb shell input tap X Y`; long-press with `adb shell input swipe X Y X Y 1000`; drag with `input draganddrop` (newer images) or a slow `swipe`;
   - in instrumentation tests, a test host activity with an `AppWidgetHost`, which is the reliable way to automate.
3. Widgets update asynchronously: wait, then screenshot. To force an update, trigger the app's own refresh (for Glance: the code path that calls `update`/`updateAll`), or broadcast `android.appwidget.action.APPWIDGET_UPDATE` to the app's receiver with `am broadcast -n <app-id>/<receiver-class>`.
4. Screenshot in light and dark mode and at least two sizes if the widget is resizable.

## Logcat and crashes

```sh
adb logcat -c                                     # before reproducing
# … reproduce …
adb logcat -d -v time '*:E'
adb logcat -d -v time --pid=$(adb shell pidof -s <app-id> | tr -d '\r')
adb logcat -d | grep -A 30 'FATAL EXCEPTION'
```

- A crash is `FATAL EXCEPTION` from `AndroidRuntime`; quote the exception and the first frames of your own code.
- ANR: `adb shell dumpsys activity anr` or pull the traces (`/data/anr/`, needs a debuggable image).
- A process that disappears without a stack trace: check for `Low memory killer` or `Force stopping` lines.

## R8 / minified release crashes

Typical signs, release only: `ClassNotFoundException`, `NoSuchMethodException`, `NoSuchFieldException`, a serializer that finds no fields, reflection or JNI that returns null, obfuscated names (`a.b.c`) in the stack.

1. Reproduce with the release (minified) APK, not debug.
2. De-obfuscate with the build's mapping file:
   ```sh
   retrace <module>/build/outputs/mapping/release/mapping.txt stacktrace.txt
   ```
   (`retrace` ships with the SDK command-line tools / R8.)
3. Fix with the narrowest rule: `-keep` the specific class or members that are reached by reflection or serialization, or use the library's own consumer rules / annotations. Never a package-wide `-keep class com.example.** { *; }` or `-dontobfuscate` as a fix.
4. Rebuild release, reinstall, repeat the same steps, confirm the crash is gone.

## Clean up

```sh
adb emu kill
docker rm -f android-build
```

- Keep the Gradle cache and AVD volumes for next time unless asked to remove them.
- Delete screenshots and recordings that show personal data once they are reported.
- Do not leave an emulator running: it uses several CPU cores and GBs of RAM.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `/dev/kvm` missing or permission denied | Enable virtualization / pass the device and group; otherwise stop and report |
| Emulator exits at once about GPU/GL | Use `-gpu swiftshader_indirect` |
| `adb devices` shows `offline` or nothing | `adb kill-server && adb start-server`; wait for boot again |
| Boot never completes | Read the emulator log; wipe the AVD data (`-wipe-data`); check disk space |
| `INSTALL_FAILED_INSUFFICIENT_STORAGE` | Larger data partition (`-partition-size`) or uninstall old builds |
| Gradle killed, exit 137 | Lower parallelism or raise the container's memory; do not run builds in parallel |

## Report back

- Commands run and their result (passed / failed, with counts).
- Unit, lint and instrumentation results: numbers and the first real failure.
- Screenshots taken (which screen, which mode) and what you checked on each.
- Crashes found: exception, de-obfuscated frames, suspected cause, fix applied or proposed.
- What you did not test (e.g. no KVM, release not built) — say it plainly.
