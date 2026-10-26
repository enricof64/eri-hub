---
name: Emulatore Android senza schermo
description: Costruire e provare un'app Android su un server Linux senza schermo — test, lint e build Gradle in un container con l'SDK, emulatore senza finestra, installazione con adb, test di strumentazione, screenshot di schermate e widget, logcat e crash da R8.
license: MIT
version: 1
mode: on_request
---
# Emulatore Android senza schermo

Usala per costruire, provare e guardare un'app Android su un server Linux senza display, con un'immagine Docker che contiene un JDK, l'SDK Android e l'emulatore (`<android-sdk-image>` qui sotto). Segnaposto: `<app-id>` (application id), `<avd>` (nome dell'emulatore), `<api>` (livello API), `<module>` (di solito `app`).

## Requisiti

- KVM sull'host: `ls -l /dev/kvm` deve esistere; l'utente del container deve poterci accedere (gruppo kvm o gid corrispondente). Senza KVM un emulatore x86_64 è inutilizzabile tanto è lento — dillo invece di aspettare ore.
- Non serve una GPU: l'emulatore disegna via software con `-gpu swiftshader_indirect`.
- Disco: un'immagine di sistema più un AVD occupano diversi GB; controlla prima lo spazio libero (`df -h`).
- Metti progetto e cache su un disco locale veloce, non su un percorso di rete o FUSE.

## Avviare il container

```sh
docker run -d --name android-build \
  --device /dev/kvm \
  -v <project-dir>:/workspace \
  -v android-gradle-cache:/root/.gradle \
  -v android-avd:/root/.android \
  -w /workspace <android-sdk-image> sleep infinity
```

- Cache di Gradle e AVD in volumi con nome: la volta dopo è molto più veloce.
- Non pubblicare in rete le porte di adb/emulatore (5554/5555); usale solo dentro il container.
- Esegui tutto quanto segue con `docker exec android-build …` (o una shell dentro). Adatta la cartella home all'utente dell'immagine.

## Gradle: test unitari, lint, build

```sh
./gradlew --no-daemon --stacktrace :<module>:testDebugUnitTest :<module>:lintDebug :<module>:assembleDebug
```

- Report: `<module>/build/reports/tests/`, `<module>/build/reports/lint-results-debug.html`, XML dei test in `<module>/build/test-results/`. Leggili; non dedurre dall'ultima riga del log.
- APK: `<module>/build/outputs/apk/debug/`. APK dei test: `:<module>:assembleDebugAndroidTest`.
- Memoria: se la build viene uccisa o passa il tempo nel GC, imposta `org.gradle.jvmargs=-Xmx4g` (o quanto consente l'host) in `gradle.properties`; non alzarla alla cieca su un server condiviso.
- Mai due build Gradle sulla stessa cartella di progetto nello stesso momento: si contendono `build/` e i file di lock.
- La prima build scarica le dipendenze: lasciala finire; un errore di rete non è un errore del codice.
- Costruisci anche la variante release se l'app esce minificata (`:<module>:assembleRelease`, con la firma che il progetto usa per i test): i problemi di R8 compaiono solo lì.

## Creare l'emulatore (una volta)

```sh
sdkmanager "platform-tools" "emulator" "system-images;android-<api>;google_apis;x86_64"
echo no | avdmanager create avd -n <avd> -k "system-images;android-<api>;google_apis;x86_64" -d pixel_6
```

Usa un'immagine x86_64 (le immagini ARM sono troppo lente su host x86). Accetta le licenze con `sdkmanager --licenses` se richiesto.

## Avviarlo senza finestra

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

Il primo avvio può durare diversi minuti. Se non finisce mai, leggi `/tmp/emulator.log` prima di riprovare.

## Installare e aprire

```sh
adb install -r -t <module>/build/outputs/apk/debug/<module>-debug.apk
adb shell am start -n <app-id>/.MainActivity          # o la vera activity di avvio
adb shell monkey -p <app-id> -c android.intent.category.LAUNCHER 1   # quando non la conosci
```

`-r` sostituisce la versione installata, `-t` permette gli APK solo-test. Una firma diversa (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`) richiede prima `adb uninstall <app-id>` — che cancella i dati dell'app.

## Test di strumentazione

```sh
./gradlew --no-daemon :<module>:connectedDebugAndroidTest
```

oppure, con entrambi gli APK installati:

```sh
adb shell am instrument -w <app-id>.test/androidx.test.runner.AndroidJUnitRunner
```

Report: `<module>/build/reports/androidTests/connected/`. Riporta i numeri (eseguiti / falliti / saltati) e il primo fallimento con il suo stack trace.

## Screenshot e registrazioni

```sh
adb exec-out screencap -p > shot-<schermata>.png
adb shell screenrecord --time-limit 15 /sdcard/rec.mp4 && adb pull /sdcard/rec.mp4
```

Usa `exec-out`, non `shell`: `adb shell screencap` può rovinare il PNG convertendo i fine riga. Aspetta un secondo dopo la navigazione prima di catturare. Guarda ogni screenshot prima di dichiararlo corretto.

Varianti che meritano uno screenshot ciascuna quando l'interfaccia è cambiata:

```sh
adb shell cmd uimode night yes          # tema scuro (no per tornare)
adb shell settings put system font_scale 1.3
adb shell cmd locale set-app-locales <app-id> --locales it-IT   # API 33+
```

## Widget della schermata Home

1. Vai alla Home: `adb shell input keyevent KEYCODE_HOME`.
2. Aggiungi il widget, in uno di questi modi:
   - l'azione «aggiungi widget» dell'app, se c'è (API 26+ `requestPinAppWidget`), poi conferma la finestra di sistema;
   - l'interfaccia del launcher: pressione lunga su uno spazio vuoto, elenco dei widget, trascinamento. Trova le coordinate invece di tirare a indovinare:
     ```sh
     adb shell uiautomator dump /sdcard/ui.xml && adb exec-out cat /sdcard/ui.xml
     ```
     leggi i `bounds="[x1,y1][x2,y2]"` dell'elemento e tocca il centro con `adb shell input tap X Y`; pressione lunga con `adb shell input swipe X Y X Y 1000`; trascinamento con `input draganddrop` (immagini recenti) o uno `swipe` lento;
   - nei test di strumentazione, un'activity di prova con un `AppWidgetHost`: è il modo affidabile per automatizzare.
3. I widget si aggiornano in modo asincrono: aspetta, poi fai lo screenshot. Per forzare l'aggiornamento, usa il refresh dell'app stessa (con Glance: il percorso di codice che chiama `update`/`updateAll`), oppure invia `android.appwidget.action.APPWIDGET_UPDATE` al receiver dell'app con `am broadcast -n <app-id>/<receiver-class>`.
4. Screenshot in tema chiaro e scuro e in almeno due dimensioni se il widget è ridimensionabile.

## Logcat e crash

```sh
adb logcat -c                                     # prima di riprodurre
# … riproduci …
adb logcat -d -v time '*:E'
adb logcat -d -v time --pid=$(adb shell pidof -s <app-id> | tr -d '\r')
adb logcat -d | grep -A 30 'FATAL EXCEPTION'
```

- Un crash è un `FATAL EXCEPTION` di `AndroidRuntime`; cita l'eccezione e i primi frame del tuo codice.
- ANR: `adb shell dumpsys activity anr` o scarica le tracce (`/data/anr/`, serve un'immagine debuggable).
- Un processo che sparisce senza stack trace: cerca righe `Low memory killer` o `Force stopping`.

## Crash da R8 / release minificata

Segni tipici, solo in release: `ClassNotFoundException`, `NoSuchMethodException`, `NoSuchFieldException`, un serializzatore che non trova campi, riflessione o JNI che restituiscono null, nomi offuscati (`a.b.c`) nello stack.

1. Riproduci con l'APK release (minificato), non con il debug.
2. Togli l'offuscamento con il file di mapping della build:
   ```sh
   retrace <module>/build/outputs/mapping/release/mapping.txt stacktrace.txt
   ```
   (`retrace` è negli strumenti a riga di comando dell'SDK / in R8.)
3. Correggi con la regola più stretta: `-keep` della classe o dei membri precisi raggiunti per riflessione o serializzazione, oppure le regole consumer / annotazioni della libreria. Mai un `-keep class com.example.** { *; }` su tutto il package o `-dontobfuscate` come correzione.
4. Ricostruisci la release, reinstalla, ripeti gli stessi passi, conferma che il crash non c'è più.

## Pulizia

```sh
adb emu kill
docker rm -f android-build
```

- Tieni i volumi della cache Gradle e degli AVD per la prossima volta, salvo richiesta di toglierli.
- Cancella screenshot e registrazioni che mostrano dati personali, una volta riportati.
- Non lasciare un emulatore acceso: usa diversi core e GB di RAM.

## Problemi frequenti

| Sintomo | Rimedio |
|---|---|
| `/dev/kvm` assente o permesso negato | Abilita la virtualizzazione / passa dispositivo e gruppo; altrimenti fermati e riferisci |
| L'emulatore esce subito per GPU/GL | Usa `-gpu swiftshader_indirect` |
| `adb devices` mostra `offline` o niente | `adb kill-server && adb start-server`; riaspetta l'avvio |
| L'avvio non finisce mai | Leggi il log dell'emulatore; cancella i dati dell'AVD (`-wipe-data`); controlla lo spazio su disco |
| `INSTALL_FAILED_INSUFFICIENT_STORAGE` | Partizione dati più grande (`-partition-size`) o disinstalla le build vecchie |
| Gradle ucciso, uscita 137 | Meno parallelismo o più memoria al container; niente build in parallelo |

## Cosa riferire

- Comandi eseguiti e loro esito (superato / fallito, con i numeri).
- Risultati di test unitari, lint e strumentazione: numeri e primo fallimento vero.
- Screenshot fatti (quale schermata, quale modalità) e cosa hai controllato in ciascuno.
- Crash trovati: eccezione, frame senza offuscamento, causa sospetta, correzione applicata o proposta.
- Cosa non hai provato (per esempio niente KVM, release non costruita) — dillo chiaramente.
