# Blood DB

**The database of a Hero: keys and values as in Redis, a graph, an ontology, and search in vectors.** It is `hero_db`, written again in the language Blood. The program is `hdb`, the service is `blood_db`.

> **Beside the Rust `hero_db`, or in its place.** `make run` starts it as `blood_db`, with a socket and data of its own in `~/hero/var/blood_db`. `make take-over` copies all rows from the Rust one, compares each, and starts it as `hero_db`. The Rust program and its files stay, and `make give-back` returns to them; what was written since is not in them.

## Quick start

Linux or macOS, with [blood_lib](https://forge.ourworld.tf/blood_code/blood_lib) next to this checkout.

```bash
make run                         # builds, installs ~/hero/bin/hdb, and starts it under hero_proc
hdb SET greeting hello           # one command on database 0
hdb -n 3 GRAPH.NODE.ADD person name Ann
hdb --status                     # exit code 0: it runs, 3: it does not
hdb --redis                      # a server for programs that speak the protocol of Redis, until stopped
```

Programs call it through `hero_router` as JSON, `/local/blood_db/api/<domain>/rpc`, or on `rpc_bin.sock` with a client made from `services/hero_db/oschemas`: the contract is that of `hero_db`.

## What it has

| Domain | |
|---|---|
| `kvs` | strings, hashes, lists, sets, sorted sets, streams with groups, expiry, databases 0 to 999 |
| `graphdb` | nodes and edges with properties, find, neighbours, walks, shortest path |
| `ontologydb` | ten ontologies in the program, ones of your own, and strict checking of what goes in the graph |
| `vectordb` | nearest vectors by cosine, euclidean or manhattan distance (HNSW) |
| `system` | health, memory, configuration, compaction, measuring |

All 129 methods of the contract are written, and all commands of `command_exec`.

`hdb --redis` listens on `~/hero/var/sockets/local/blood_db_redis/resp.sock` and on 127.0.0.1:6378. Options: `--bind=ADDRESS --port=N --no-tcp --max-connections=N`. There is no password: whoever reaches it can read and change everything.

## Screens

The program carries the happ `db`, 24 screens: databases, keys, each type, graph, ontologies, vectors, a command line, measuring, and the system. Open it from *Marketplace* in the Navigator, or with

```bash
hnav --app blood_db/db                                  # from the running program
hnav --app services/hero_db/happs2/db                   # from this folder, while you change it
```

The screens came from `hero_db` and are ours now: change them in `happs2/db`, then `make screens` copies them to `happs`, for the Rust Navigator. `make contract` leaves them alone. They call `blood_db`; `make take-over` builds the program with screens that call `hero_db`. The happ `memory` of `hero_db` is not here: it is the face of `hero_memory`.

## Settings

Secrets of the Hero, read at the start from `hero_router`: `HERO_DB_STORAGE_ENGINE`, `HERO_DB_KV_SEPARATION`, `HERO_DB_DURABILITY_WINDOW_WRITES` (100) and `HERO_DB_DURABILITY_WINDOW_MS` (100). **When the machine itself goes down, the writes of the last window can be lost**, as with the Rust one.

## How it is made

| Library | What | Stands on |
|---|---|---|
| `lib/space` | one database on disk: ordered rows, transactions, the window | `kv` of Blood |
| `lib/numbers`, `lib/reply` | numbers and answers as Redis writes them | |
| `lib/datatypes` | strings to streams, as rows | `space` |
| `lib/graph_store` | graph and ontology | `datatypes` |
| `lib/vectors` | the HNSW index, made on several processors | `space` |
| `lib/commands` | from words to one of these, and back to an answer | all of the above |
| `lib/database` | one database, and all of them: open, idle, delete | `commands` |
| `lib/resp` | the protocol of Redis, without sockets | `reply` |
| `server/` | the 129 methods, the settings, the Redis server, the command line | `database` |

`kv` came with Blood. The data types, the graph and the vector index did not exist and are ours.

## Tests

| | |
|---|---|
| `make check` | the unit tests and lint |
| `make test-screens` | every page opened on data of all kinds, and six of them used by click and key. In database 991, which it deletes |
| `make test-integration` | the installed service: stop, restart, kill -9, 32 callers at once, the Redis server. In database 990, which it deletes |
| `make test-compat` | the same calls to the Rust one and ours, each in a container; `compare.py --random 40000` for more random commands. It needs the Rust programs: `lab_rust build . --release --package hero_db_server,hero_db_redis` in `../hero_db` |
| `make performance` | both in turn, in containers |

In the comparison of 30 December 2026 no answer differed among 41,167, except those of the next list.

## What differs from Rust

On purpose:

- After the highest possible stream id, `XADD *` is refused. Rust gives a lower id.
- `VEXISTS` answers after a removal. Rust fails until the next build.
- A Redis request whose word does not end where it says closes the connection. Rust goes on.
- `HGETALL`, `SMEMBERS` and the like answer in the order of the bytes, not in a random one.
- A write of several fields or members happens as a whole or not at all.
- The words for what is wrong in a JSON text are others.
- At most 1,000,000 dimensions for a vector, and at most 65,535 bytes for a key and a member together.

Not there:

- reading the files of the Rust one, or moving its data over (not needed);
- encryption of the files. The Rust one has it switched off too, and also refuses to make an encrypted database.

## How fast it is

Measured on 30 December 2026 in containers, on the same four processors, in the order Rust, Blood, Blood, Rust: 100,000 strings, a hash and a sorted set of 10,000, 20,000 nodes with 40,000 edges, and 10,000 vectors of 64 numbers. No answer was wrong. Other work ran on the machine, so small differences say little.

`×32` is the number of connections. "Engine" is a list of commands that the server runs in one call.

| Case | A second: Rust | Blood | | CPU µs each: Rust | Blood | p99 ms: Rust | Blood |
|---|--:|--:|--:|--:|--:|--:|--:|
| JSON get ×1 | 4,182 | 9,530 | 2.3× | 151 | 29 | 2.4 | 1.8 |
| JSON get ×32 | 25,961 | 49,419 | 1.9× | 108 | 27 | 4.4 | 3.2 |
| JSON set ×32 | 16,158 | 48,463 | 3.0× | 128 | 32 | 5.6 | 3.0 |
| JSON hash field ×32 | 16,714 | 50,899 | 3.0× | 183 | 25 | 5.6 | 2.9 |
| JSON neighbours in the graph ×32 | 2,792 | 12,992 | 4.7× | 1,128 | 99 | 20.8 | 7.0 |
| JSON walk of 3 steps in the graph ×8 | 1,952 | 8,602 | 4.4× | 1,487 | 139 | 8.5 | 3.2 |
| JSON nearest 10 vectors ×8 | 8,380 | 35,253 | 4.2× | 388 | 32 | 2.8 | 1.3 |
| Redis GET ×1 | 9,110 | 13,190 | 1.4× | 93 | 49 | 0.2 | 0.3 |
| Redis GET ×32 | 36,952 | 47,764 | 1.3× | 95 | 38 | 1.7 | 3.4 |
| Redis SET ×32 | 18,156 | 51,882 | 2.9× | 148 | 45 | 5.2 | 2.6 |
| Redis GET, 16 in one go ×8 | 34,008 | 60,328 | 1.8× | 101 | 36 | 6.4 | 5.3 |
| Redis INCR ×32 | 41,762 | 46,057 | 1.1× | 85 | 46 | 2.4 | 3.8 |
| Redis ZADD ×32 | 27,168 | 49,832 | 1.8× | 118 | 47 | 3.6 | 3.0 |
| Redis ZRANGE of 20 ×32 | 126 | 175 | 1.4× | 33,801 | 7,445 |  |  |
| Redis LPUSH ×32 | 18,633 | 52,406 | 2.8× | 148 | 46 | 6.2 | 2.7 |
| Redis XADD ×32 | 16,354 | 41,408 | 2.5× | 161 | 50 | 7.1 | 2.9 |
| engine GET | 22,155 | 447,269 | 20.2× | 61 | 3 |  |  |
| engine SET | 14,519 | 139,610 | 9.6× | 77 | 7 |  |  |
| engine HGET | 10,834 | 769,231 | 71.0× | 119 | 2 |  |  |
| engine ZADD | 24,271 | 162,281 | 6.7× | 47 | 7 |  |  |

| | Rust | Blood |
|---|--:|--:|
| 20,000 nodes and 40,000 edges written | 10.2 s | 0.5 s |
| Index of 10,000 vectors built | 2.0 s | 0.1 s |
| Of the 10 nearest vectors, found | 99.9 % | 99.9 % |
| Start with this data, until the first answer | 1,526 ms | 75 ms |
| Memory of its own: empty, filled, after the load | 3, 121, 353 MB | 2, 170, 209 MB |
| On disk | 44 MB | 31 MB |
| The program | 23.4 MB | 3.6 MB |

- With a Redis client much of the time goes to the Redis server in between and to the load itself; it says less about the database.
- Both sync equally often (34 and 30 times for 3,000 writes), but a sync costs next to nothing in these containers. On a disk where it is slow, writes of both are slower and closer together.
- **Slow in both:** `ZRANGE` by place in the middle of a large sorted set. It counts from the start, and while it does, the other calls to that database wait: 7 ms with 5,000 members before it.
- After filling, before the load, ours uses more memory than Rust.

## Licence

Apache License 2.0, copyright 2026 Incubaid NV, Belgium: [LICENSE](LICENSE), [NOTICE](NOTICE).
