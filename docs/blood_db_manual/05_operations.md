# CLI, Redis Door, and Service Operations

The `hdb` binary acts as both the long-running background service (`hdb --server`), the service lifecycle controller (`--start`, `--stop`, `--status`, `--logs`), an interactive single-command CLI (`hdb [-n N] COMMAND ...`), and an optional Redis protocol gateway (`hdb --redis`).

## Live Health, Memory, and Compaction in the DB App

Open **Server Info, Health & Memory** under the System section of `happs2/db` to check daemon liveness, inspect RSS memory headroom, send an end-to-end `server_ping` probe through `hero_router`, and view full `server_info` sections (`Server`, `Memory`, `Stats`, `Keyspace`, `Persistence`):

<!-- mdbooklet:image width="100%" align="center" caption="Server Info, Health & Memory in happs2/db showing live daemon status, RSS memory footprint, open database count, uptime, an interactive server_ping probe, and server_info sections." -->
![Blood DB Server Health and Telemetry](img/06_db_sys_health.png)

Use the **Storage & Compaction →** button in the top-right corner to trigger manual compaction and inspect storage metrics, or open **System Config** to review active runtime parameters.

<!-- mdbooklet:page-break -->

## Complete `hdb` Command-Line Reference

All status and metadata inspection flags (`--status`, `--list`, `--health`, `--version`, `--info`) also accept `--json` for machine-readable output.

<!-- mdbooklet:avoid-break-start -->
| Command | Behavior |
|---|---|
| `hdb [-n N] COMMAND ...` | Execute one Redis/graph/ontology/vector command against database `N` (default `0`). |
| `hdb --start` | Register and start Blood DB under `hero_proc` (falls back to `screen` if `hero_proc` is unavailable). |
| `hdb --stop` / `--restart` | Gracefully flush pending writes and stop (or restart) the managed service. |
| `hdb --status` | Check whether the daemon is running (exit code `0` = running, `3` = stopped). |
| `hdb --health` | Query the live `system` health endpoint of the running daemon. |
| `hdb --logs [-n 200] [-f]` | Print the last `N` log lines or stream live logs with `-f`. |
| `hdb --list` | List all running instances of this binary. |
| `hdb --register` | Register the service definition with `hero_proc` without starting it. |
| `hdb --delete` | Stop the service and remove it from `hero_proc` while keeping data and binary on disk. |
| `hdb --server` | Run the RPC server directly in the foreground (used by `hero_proc` or debugging). |
| `hdb --screen` | Force `--start` to run inside a `screen` session even when `hero_proc` is reachable. |
| `hdb --version` / `--info` | Display version, commit stamp, and Hero service metadata. |
| `hdb --meta` | Emit embedded schemas, `happs2`, and flows metadata as JSON. |
<!-- mdbooklet:avoid-break-end -->

## Running the Redis Protocol Gateway (`hdb --redis`)

Apps that speak the protocol of Redis (RESP2 or RESP3) can talk to Blood DB through its gateway. **It has the commands of Blood DB, and not all of Redis:** there is no publish and subscribe, no `MULTI`, and no scripts. Start it like this:

```bash
# Listen on Unix socket + 127.0.0.1:6378 (default)
hdb --redis

# Custom port and connection limit
hdb --redis --bind=127.0.0.1 --port=6380 --max-connections=256

# Unix socket only (disable TCP listener)
hdb --redis --no-tcp
```

- **Default Unix socket:** `~/hero/var/sockets/local/blood_db_redis/resp.sock` (or `hero_db_redis/resp.sock` when running in take-over mode).
- **Default TCP address:** `127.0.0.1:6378` (maximum `1024` concurrent connections by default).
- **Security notice:** The Redis gateway has **no password authentication**. Keep `--bind` restricted to loopback (`127.0.0.1`) or use `--no-tcp` so only local processes can connect.

## Runtime Configuration and Secrets

At startup, `hdb --server` fetches its settings from `hero_router` secrets (waiting up to `HERO_DB_ROUTER_WAIT_S` seconds, default `30`). If `hero_router` is unreachable, Blood DB falls back automatically to matching environment variables.

<!-- mdbooklet:avoid-break-start -->
| Setting Key | Default | Valid Values & Effect |
|---|---|---|
| `HERO_DB_DURABILITY_WINDOW_WRITES` | `100` | Number of writes buffered before forcing an fsync flush to disk. |
| `HERO_DB_DURABILITY_WINDOW_MS` | `100` | Maximum milliseconds before buffered writes are flushed to disk. |
| `HERO_DB_KV_SEPARATION` | `native` | `native` separates large values from index keys; `none` stores values inline. |
| `HERO_DB_STORAGE_ENGINE` | `fjall` | Informational only (single native engine); setting deprecated `redb` intentionally aborts startup so legacy configs are caught early. |
| `HERO_DB_ROUTER_WAIT_S` | `30` | Seconds to wait for `hero_router` at boot before falling back to environment variables. |
<!-- mdbooklet:avoid-break-end -->

## Running Beside or Taking Over `hero_db`

By default, `make run` installs `~/hero/bin/hdb` and starts it as `blood_db` with its own data directory (`~/hero/var/blood_db`) and socket (`~/hero/var/sockets/local/blood_db/rpc_bin.sock`), completely independent of an existing Rust `hero_db`.

When you are ready to promote Blood DB as your Hero's primary `hero_db` service:

```bash
cd ~/hero/code/blood_db

# Copy every row from Rust hero_db, verify row-for-row, back up Rust binary, and switch over
make take-over

# Roll back to the preserved Rust hero_db binary and pre-take-over snapshot anytime
make give-back
```

During `make take-over`, the original Rust binary is preserved in `~/hero/var/hero_db_rust/hero_db`, a marker file is placed at `~/hero/var/blood_db/in_place`, and both `~/hero/bin/hdb` and `~/hero/bin/hero_db` point to the Blood DB binary. Running `make give-back` stops Blood DB, restores the preserved Rust binary, and restarts `hero_db` (note that writes made after take-over remain in `~/hero/var/blood_db` and are not synced back into the older Rust files).

<!-- mdbooklet:page-break -->

## Troubleshooting and Verification

<!-- mdbooklet:avoid-break-start -->
| Symptom | Likely Cause & Resolution |
|---|---|
| `hdb --status` returns exit code `3` | The daemon is stopped. Start it with `hdb --start` and inspect recent output with `hdb --logs -n 100`. |
| Startup fails mentioning `redb` | `HERO_DB_STORAGE_ENGINE` is set to `redb` in `hero_router` secrets or env. Remove that secret and run `hdb --start` again. |
| Daemon exits with status `75` | Blood DB detected a corrupted database file and requested an automatic restart from `hero_proc` to repair it. Check `hdb --logs` to confirm recovery succeeded. |
| The app Hero Memory shows `hero_memory does not answer` | That app is not a part of Blood DB. It needs the service `hero_memory`. Start it with `lab service core start` or `hero_memory --start`. |
| Need to verify unit, integration, or compatibility tests | Run `make check` (unit tests + lint), `make test-integration` (uses isolated `db 990` and cleans up), or `make test-compat` (side-by-side comparison against Rust `hero_db`). |
<!-- mdbooklet:avoid-break-end -->

<!-- mdbooklet:page-break -->
