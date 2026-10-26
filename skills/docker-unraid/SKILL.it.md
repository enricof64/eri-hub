---
name: Docker su Unraid
description: Lavorare in sicurezza con Docker Compose su un server Unraid — struttura di Compose Manager, backup prima di modificare, modifiche sul posto dei file montati, restart o ricreazione, healthcheck, log e rollback.
license: MIT
version: 1
mode: on_request
---
# Docker su Unraid

Usala quando modifichi, avvii, fermi o diagnostichi container su un server Unraid gestito con il plugin Compose Manager. Obiettivo: ogni modifica ha un backup, si può annullare ed è verificata.

## Mai

- `docker system prune`, `docker volume prune`, `docker image prune -a`: cancellano i volumi dei container fermi e le vecchie immagini che servono per il rollback.
- `mount`, `umount`, `losetup`, `swapoff`, né avviare/fermare l'array o un pool. Sono operazioni del proprietario, dall'interfaccia di Unraid.
- `sed -i`, `mv` sopra il file, o un editor che salva scrivendo un file nuovo e rinominandolo, su un file montato **come singolo file** in un container (vedi «Modifiche sul posto»).
- Modificare file nell'overlay di un container (`docker exec … vi`): la modifica sparisce alla prossima ricreazione. Modifica il file dell'host che è montato.
- Fare commit di segreti: `.env`, token, password, chiavi private.
- Tag `:latest` per qualcosa che conta.

## Dove stanno le cose

- Progetti di Compose Manager: `/boot/config/plugins/compose.manager/projects/<progetto>/`
  - `docker-compose.yml` — lo stack;
  - `.env` — variabili facoltative (segreti: mai nel commit, mai stampati);
  - `name` — il nome di progetto che il plugin usa con `docker compose -p`;
  - `autostart` — `true`/`false`: se il plugin avvia lo stack all'avvio.
- `/boot` è la chiavetta USB, in FAT: niente bit di esecuzione (lancia gli script con `bash script.sh`), niente symlink, niente permessi Unix, scritture lente. Lì solo configurazioni piccole, mai dati o log.
- Dati dei container: di solito `/mnt/user/appdata/<servizio>/` (o il percorso sul pool della stessa share).

### /mnt/cache e /mnt/user

- `/mnt/user/...` è la vista delle share: un'unione FUSE (shfs) sopra array e pool. Ogni I/O passa da un unico processo in spazio utente: più lento, e un I/O parallelo pesante (build, `git` su molti file, database, più agenti insieme) può bloccarlo e congelare il server.
- `/mnt/cache/...` (o `/mnt/<pool>/...`) è il pool stesso: diretto, veloce.
- Regola: se una share sta solo su un pool, usa il percorso del pool per build, worktree git, installazioni di pacchetti, database e ogni I/O pesante. Usa `/mnt/user` solo per share distribuite sull'array, o quando lo dicono le impostazioni della share. Non mischiare i due percorsi per gli stessi file nello stesso lavoro.

## Prima di ogni modifica

1. Trova il progetto e il file vero: `ls /boot/config/plugins/compose.manager/projects/` e `cat …/<progetto>/name`.
2. Fai il backup con la data (e un motivo) **ogni volta**, conservando permessi e date:
   ```sh
   cp -p docker-compose.yml docker-compose.yml.bak-$(date +%Y%m%d)-<motivo>
   ```
   Lo stesso per ogni file di configurazione che stai per cambiare.
3. Annota immagine e stato attuali, per poter tornare indietro:
   ```sh
   docker ps -a --filter name=<servizio> --format '{{.Names}} {{.Image}} {{.Status}}'
   docker inspect --format '{{.Config.Image}} {{.Image}}' <servizio>
   ```

## Modificare il compose

- Mantieni stile, rete e nomi esistenti. Cambia il minimo.
- Fissa i tag delle immagini (`image: vendor/app:1.2.3` o un digest). Per aggiornare: cambia il tag, `pull`, poi ricrea.
- Controlla prima di applicare:
  ```sh
  docker compose -f <percorso>/docker-compose.yml -p <progetto> config --quiet
  ```
- Passa sempre **lo stesso** `-p <progetto>` che usa il plugin (il file `name`). Un nome diverso crea una seconda copia dello stack, porte in conflitto e container orfani.
- Limiti di risorse dove un servizio può crescere: `mem_limit`, `cpus`; rotazione dei log:
  ```yaml
  logging:
    driver: json-file
    options: { max-size: "10m", max-file: "3" }
  ```
- GPU: assegna i dispositivi in modo esplicito (`deploy.resources.reservations.devices` con `device_ids` uguali agli UUID delle GPU da `nvidia-smi -L`), non per indice, che può cambiare.
- Reti: i servizi sullo stesso bridge definito dall'utente si raggiungono per nome del container. Quando rinomini un servizio, tieni il vecchio nome come `aliases` di rete finché tutti i client non sono aggiornati.

## Modifiche sul posto dei file montati singolarmente

Quando un container monta un solo file (`./config.yaml:/app/config.yaml`), Docker lega l'**inode**, non il percorso. Gli strumenti che scrivono un file nuovo e lo rinominano (`sed -i`, `mv`, molti editor, `git checkout` di quel file) danno al percorso un inode nuovo: il container continua a leggere il contenuto vecchio finché non viene ricreato — o non legge niente di utile.

Modifica in modo che l'inode resti lo stesso:

```sh
stat -c %i config.yaml                    # annota l'inode
cp -p config.yaml config.yaml.bak-$(date +%Y%m%d)-<motivo>
cat nuova-config.yaml > config.yaml       # tronca e scrive sul posto
stat -c %i config.yaml                    # deve essere lo stesso numero
docker exec <servizio> cat /app/config.yaml | head   # il container vede la modifica
```

(In uno script, apri il file in lettura/scrittura e troncalo — per esempio Python `open(p, "r+")`, scrivi, `truncate()` — invece di scrivere un file temporaneo e rinominarlo.) Se l'inode è cambiato lo stesso, ricrea il container perché monti il file nuovo.

I mount di cartelle non hanno questo problema: un file sostituito dentro una cartella montata si vede subito.

## Permessi

- Il processo nel container spesso gira con un uid non root. Controlla: `docker exec <servizio> id` e `ls -ln` sul file dell'host.
- Una configurazione che l'utente del container non può leggere (per esempio `640 root:root` per un'app con uid 1000) non sempre dà errore: molte app ripiegano sui valori predefiniti e sembrano sane. Dopo una modifica, verifica nei log che l'app abbia caricato **la tua** configurazione.
- Sistema proprietario/permessi del file che hai creato; niente `chmod -R` su intere cartelle di appdata.

## Applicare la modifica: restart o ricreazione

| Cosa è cambiato | Comando |
|---|---|
| Niente nel compose; l'app va solo riavviata | `docker restart <servizio>` |
| compose: immagine, env, porte, volumi, label, limiti | `docker compose -f <percorso> -p <progetto> up -d <servizio>` (ricrea solo ciò che è cambiato) |
| Valori nel `.env` | `up -d <servizio>` (restart **non** rilegge il `.env`) |
| Configurazione montata come singolo file con inode cambiato, o l'app tiene uno stato da buttare | `up -d --force-recreate <servizio>` |
| Un solo servizio, senza toccare le dipendenze | aggiungi `--no-deps` |
| Tag d'immagine nuovo | `pull <servizio>` poi `up -d <servizio>` |

`docker restart` mantiene la configurazione vecchia del container: le modifiche a compose ed env **non** si applicano con un restart.

Meglio agire su un servizio per nome che sull'intero stack.

## Politica di riavvio e autostart

- `restart: unless-stopped` fa ripartire un container dopo un crash o un riavvio di Docker, **ma non** se è stato fermato esplicitamente — e fermare l'array ferma i container. Dopo una manutenzione, controlla che tutto ciò che deve girare sia di nuovo su:
  ```sh
  docker ps -a --filter status=exited --format '{{.Names}} {{.Status}}'
  ```
- `restart: "no"` più `autostart` a `false` è il modo per parcheggiare apposta un servizio (tenuto per il rollback). Non «riparare» un servizio parcheggiato avviandolo: prima leggi le note.
- Il file `autostart` del plugin decide se lo stack parte all'avvio; è separato dalla politica di riavvio. Tienili coerenti.

## Healthcheck

- Usa un comando che esiste **in quell'immagine**: molte immagini non hanno né `curl` né `wget`. Controlla prima (`docker exec <servizio> sh -c 'command -v curl wget python3'`) e usa ciò che c'è, o la CLI dell'app.
- Dai tempo a chi parte lento: `start_period`, `interval`/`timeout`/`retries` ragionevoli.
- Leggi il risultato, non solo «Up»:
  ```sh
  docker inspect --format '{{json .State.Health}}' <servizio>
  ```
- «healthy» prova solo che l'healthcheck passa. Dopo una modifica prova anche una volta la funzione vera (una richiesta, una query).

## Log

```sh
docker logs --tail 200 --since 30m <servizio>
docker compose -f <percorso> -p <progetto> logs --tail 100 <servizio>
docker inspect --format '{{.State.ExitCode}} {{.State.OOMKilled}} {{.State.Error}}' <servizio>
```

- Codice d'uscita 137 con `OOMKilled=true`: limite di memoria; 137 senza: ucciso dall'esterno.
- Ciclo di riavvii: `docker ps` mostra `Restarting`; leggi il primo errore nei log, non l'ultimo.

## GitOps

Se la cartella dei compose/configurazioni è un repository git (o un repo di configurazione la rispecchia):

1. Dopo una modifica verificata, `git add` solo dei file che hai cambiato (mai `.env`, mai `*.bak-*`).
2. Commit con un messaggio che dice cosa e perché (`app: fissa 1.2.3, mem_limit a 2g`).
3. Mai riscrivere la storia, mai force-push, mai saltare gli hook.

## Rollback

```sh
cp -p docker-compose.yml.bak-<data>-<motivo> docker-compose.yml   # o il file di configurazione, sul posto
docker compose -f <percorso> -p <progetto> up -d <servizio>
```

- Regressione dell'immagine: rimetti il tag precedente (annotato prima della modifica) e `up -d`.
- Configurazioni montate singolarmente: ripristina con `cat backup > file`, come per la modifica.
- Conferma: stato, salute, log e funzione vera.

## Lista di controllo

Prima:
- [ ] Progetto giusto, nome `-p` giusto, file giusto (percorso del pool per l'I/O pesante).
- [ ] `.bak-<data>-<motivo>` di ogni file che toccherai.
- [ ] Immagine, stato e salute attuali annotati.

Dopo:
- [ ] `config --quiet` superato; ricreato solo il servizio voluto.
- [ ] Inode invariato per i mount di singoli file, oppure container ricreato.
- [ ] Healthy, log puliti, funzione vera provata, configurazione davvero caricata.
- [ ] Niente di fermo che dovrebbe girare; i servizi parcheggiati restano parcheggiati.
- [ ] Modifica nel commit (niente segreti, niente backup); di' al proprietario cosa è cambiato e come tornare indietro.
