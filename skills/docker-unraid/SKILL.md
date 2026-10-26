---
name: Docker on Unraid
description: Safe Docker Compose work on an Unraid server — Compose Manager layout, backups before edits, in-place edits of bind-mounted files, restart vs recreate, healthchecks, logs and rollback.
license: MIT
version: 1
mode: on_request
---
# Docker on Unraid

Use this when you change, start, stop or debug containers on an Unraid server managed with the Compose Manager plugin. Goal: every change is backed up, reversible and verified.

## Never do

- `docker system prune`, `docker volume prune`, `docker image prune -a`: they delete volumes of stopped containers and the old images you need for a rollback.
- `mount`, `umount`, `losetup`, `swapoff`, or starting/stopping the array or a pool. Those belong to the owner, through the Unraid UI.
- `sed -i`, `mv` over the file, or any editor that saves by writing a new file and renaming it, on a file that is bind-mounted **as a single file** into a container (see "In-place edits").
- Editing files inside a container's overlay (`docker exec … vi`): the change is lost at the next recreate. Edit the host file that is mounted.
- Committing secrets: `.env`, tokens, passwords, private keys.
- `:latest` tags for anything you care about.

## Where things live

- Compose Manager projects: `/boot/config/plugins/compose.manager/projects/<project>/`
  - `docker-compose.yml` — the stack;
  - `.env` — optional variables (secrets: never commit, never print);
  - `name` — the project name the plugin uses with `docker compose -p`;
  - `autostart` — `true`/`false`: whether the plugin starts the stack at boot.
- `/boot` is the USB flash drive, formatted FAT: no execute bit (run scripts as `bash script.sh`), no symlinks, no Unix permissions, slow writes. Keep only small config there, never data or logs.
- Container data: usually `/mnt/user/appdata/<service>/` (or the cache path of the same share).

### /mnt/cache vs /mnt/user

- `/mnt/user/...` is the user-share view: a FUSE union (shfs) over the array and the pools. Every I/O goes through one user-space process: slower, and heavy parallel I/O (builds, `git` on many files, databases, several agents at once) can stall it and freeze the server.
- `/mnt/cache/...` (or `/mnt/<pool>/...`) is the pool itself: direct, fast.
- Rule: if a share lives only on a pool, use the pool path for builds, git worktrees, package installs, databases and any heavy I/O. Use `/mnt/user` only for shares that span the array, or when the share settings say so. Do not mix both paths for the same files in one job.

## Before any edit

1. Find the project and the real file: `ls /boot/config/plugins/compose.manager/projects/` and `cat …/<project>/name`.
2. Back up with the date (and a reason) **every time**, keeping mode and timestamps:
   ```sh
   cp -p docker-compose.yml docker-compose.yml.bak-$(date +%Y%m%d)-<reason>
   ```
   Same for any config file you are about to change.
3. Note the current image and state, so you can go back:
   ```sh
   docker ps -a --filter name=<service> --format '{{.Names}} {{.Image}} {{.Status}}'
   docker inspect --format '{{.Config.Image}} {{.Image}}' <service>
   ```

## Edit the compose file

- Keep the existing style, network and naming. Change the minimum.
- Pin image tags (`image: vendor/app:1.2.3` or a digest). To update: change the tag, `pull`, then recreate.
- Check before applying:
  ```sh
  docker compose -f <path>/docker-compose.yml -p <project> config --quiet
  ```
- Always pass the **same** `-p <project>` the plugin uses (the `name` file). A different project name creates a second copy of the stack, port conflicts and orphan containers.
- Resource limits where a service can grow: `mem_limit`, `cpus`; log rotation:
  ```yaml
  logging:
    driver: json-file
    options: { max-size: "10m", max-file: "3" }
  ```
- GPUs: pin devices explicitly (`deploy.resources.reservations.devices` with `device_ids` set to GPU UUIDs from `nvidia-smi -L`), not by index, which can change.
- Networks: services on the same user-defined bridge reach each other by container name. When you rename a service, keep the old name as a network `aliases` entry until every client is updated.

## In-place edits of single-file bind mounts

When a container mounts one file (`./config.yaml:/app/config.yaml`), Docker binds the **inode**, not the path. Tools that write a new file and rename it (`sed -i`, `mv`, many editors, `git checkout` of that file) give the path a new inode: the container keeps reading the old content until it is recreated — or reads nothing useful.

Edit so the inode stays the same:

```sh
stat -c %i config.yaml                    # note the inode
cp -p config.yaml config.yaml.bak-$(date +%Y%m%d)-<reason>
cat new-config.yaml > config.yaml         # truncate and write in place
stat -c %i config.yaml                    # must be the same number
docker exec <service> cat /app/config.yaml | head   # container sees the change
```

(In a script, open the file for read/write and truncate it — e.g. Python `open(p, "r+")`, write, `truncate()` — instead of writing a temp file and renaming.) If the inode changed anyway, recreate the container so it mounts the new file.

Directory mounts do not have this problem: replacing a file inside a mounted directory is seen at once.

## Permissions

- The process in the container often runs as a non-root uid. Check: `docker exec <service> id` and `ls -ln` on the host file.
- A config the container user cannot read (e.g. `640 root:root` for an app running as uid 1000) does not always fail loudly: many apps fall back to their defaults and look healthy. After a change, confirm in the logs that the app loaded **your** config.
- Fix ownership/mode of the file you created; do not `chmod -R` whole appdata trees.

## Apply the change: restart vs recreate

| What changed | Command |
|---|---|
| Nothing in compose; app needs a kick | `docker restart <service>` |
| compose: image, env, ports, volumes, labels, limits | `docker compose -f <path> -p <project> up -d <service>` (recreates only what changed) |
| `.env` values | `up -d <service>` (restart does **not** re-read `.env`) |
| A single-file mounted config whose inode changed, or the app caches state you must drop | `up -d --force-recreate <service>` |
| One service, leave its dependencies alone | add `--no-deps` |
| New image tag | `pull <service>` then `up -d <service>` |

`docker restart` keeps the old container configuration: compose and env edits are **not** applied by a restart.

Prefer acting on one service by name rather than the whole stack.

## Restart policy and autostart

- `restart: unless-stopped` brings a container back after a crash or a Docker restart, **but not** if it was stopped explicitly — and stopping the array stops containers. After maintenance, check that everything expected is running again:
  ```sh
  docker ps -a --filter status=exited --format '{{.Names}} {{.Status}}'
  ```
- `restart: "no"` plus `autostart` `false` is how a service is parked on purpose (kept for rollback). Do not "fix" a parked service by starting it: check notes first.
- The plugin's `autostart` file decides whether the stack starts at boot; it is separate from the restart policy. Keep them consistent.

## Healthchecks

- Use a command that exists **in that image**: many images have no `curl` or `wget`. Check first (`docker exec <service> sh -c 'command -v curl wget python3'`) and use what is there, or the app's own CLI.
- Give slow starters time: `start_period`, sensible `interval`/`timeout`/`retries`.
- Read the result, not just "Up":
  ```sh
  docker inspect --format '{{json .State.Health}}' <service>
  ```
- "healthy" only proves the healthcheck passes. Also test the real function once (a request, a query) after a change.

## Logs

```sh
docker logs --tail 200 --since 30m <service>
docker compose -f <path> -p <project> logs --tail 100 <service>
docker inspect --format '{{.State.ExitCode}} {{.State.OOMKilled}} {{.State.Error}}' <service>
```

- Exit code 137 with `OOMKilled=true`: memory limit; 137 without it: killed from outside.
- Restart loop: `docker ps` shows `Restarting`; read the first error in the logs, not the last.

## GitOps

If the compose/config folder is a git repository (or a config repo mirrors it):

1. After a verified change, `git add` only the files you changed (never `.env`, never `*.bak-*`).
2. Commit with a message that says what and why (`app: pin 1.2.3, raise mem_limit to 2g`).
3. Never rewrite history, never force-push, never skip hooks.

## Rollback

```sh
cp -p docker-compose.yml.bak-<date>-<reason> docker-compose.yml   # or the config file, in place
docker compose -f <path> -p <project> up -d <service>
```

- Image regression: set the previous tag (noted before the change) and `up -d`.
- In-place configs: restore with `cat backup > file`, same as the edit.
- Confirm: state, health, logs, and the real function.

## Checklist

Before:
- [ ] Right project, right `-p` name, right file (pool path for heavy I/O).
- [ ] `.bak-<date>-<reason>` of every file you will touch.
- [ ] Current image, state and health noted.

After:
- [ ] `config --quiet` passed; only the intended service recreated.
- [ ] Inode unchanged for single-file mounts, or container recreated.
- [ ] Healthy, logs clean, real function tested, config actually loaded.
- [ ] Nothing left stopped that should run; parked services left parked.
- [ ] Change committed (no secrets, no backups); tell the owner what changed and how to roll back.
