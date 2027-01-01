# Architecture and Performance

Blood DB is compiled into a single **3.6 MB** native binary (`hdb`) written in Blood. Every data model — Redis-compatible KVS, property graphs, ontology validation, and parallel HNSW vector search — builds cleanly on top of a shared ordered key-value storage layer (`kv`) with zero external database daemons.

## Layered Internal Architecture

Each subsystem lives in a focused package under `lib/` and is wired into the `server/` RPC dispatcher and CLI:

```mindmap
# Blood DB (hdb)
- Storage Foundation
  - kv (Blood ordered store)
  - lib/space (db 0..999, durability window)
- Data Models
  - lib/datatypes (strings, hashes, lists, sets, zsets, streams)
  - lib/graph_store (nodes, edges, 10 built-in ontologies)
  - lib/vectors (parallel HNSW cosine, L2, L1)
- Command & Protocol Layer
  - lib/numbers & lib/reply (Redis wire formatting)
  - lib/commands (command parser & executor)
  - lib/database (open, idle close, sweep, delete)
  - lib/resp (RESP2/RESP3 framing)
- Service & Interfaces (server/)
  - 129 RPC methods (rpc_bin.sock & hero_router JSON)
  - Embedded happ (db, 24 screens)
  - Redis Door (--redis on socket & 127.0.0.1:6378)
  - CLI & hero_proc lifecycle (--start, --status, --logs)
```

<!-- mdbooklet:page-break -->

### Internal Package Map

<!-- mdbooklet:avoid-break-start -->
| Package | Responsibility | Built On |
|---|---|---|
| `lib/space` | One on-disk logical database: ordered rows, atomic transactions, batched sync window | Blood `kv` |
| `lib/numbers`, `lib/reply` | Redis-compatible numeric parsing and RESP/display reply formatting | — |
| `lib/datatypes` | Encodes strings, hashes, lists, sets, sorted sets, and streams with TTL as ordered rows | `lib/space` |
| `lib/graph_store` | Property graph storage, neighborhood traversals, shortest path, and 10 default ontologies | `lib/datatypes` |
| `lib/vectors` | Multi-core HNSW vector index builder and nearest-neighbour search engine | `lib/space` |
| `lib/commands` | Translates CLI / RESP / `command_exec` words into storage operations and replies | All data models |
| `lib/database` | Lifecycle manager across `db 0..999`: lazy open, idle close (5 min), hourly expiry sweep, delete | `lib/commands` |
| `lib/resp` | Pure RESP2/RESP3 protocol encoder and decoder without socket coupling | `lib/reply` |
| `server/` | Binary RPC server (129 methods), Hero Router secrets loader, Redis gateway, CLI entry point | `lib/database`, `lib/resp` |
<!-- mdbooklet:avoid-break-end -->

## What Each Domain Stores

Each of the up to 1,000 databases (`db 0` through `db 999`) keeps its own keys, graph, ontologies and vectors apart from the others.

<!-- mdbooklet:avoid-break-start -->
| Model | Domain | What It Stores | Typical End-User Tasks |
|---|---|---|---|
| **Key-Value Store** | `kvs` | Strings, counters, hashes, lists, sets, sorted sets, and append-only streams with TTL expiry | App state, sessions, queues, leaderboards, event logs |
| **Property Graph** | `graphdb` | Typed nodes and directed edges with arbitrary key-value properties | Knowledge graphs, service maps, dependency walks, shortest paths |
| **Ontology Registry** | `ontologydb` | 10 built-in domain schemas plus custom JSON/OWL ontologies with optional strict enforcement | Guarantee every node and edge matches an approved domain vocabulary |
| **Vector Search** | `vectordb` | Dense float embeddings indexed with parallel HNSW (`cosine`, `euclidean`, `manhattan`) | Semantic search, nearest-neighbour retrieval, recommendation |
| **Operations** | `system` | Health telemetry, memory stats, runtime config, compaction, and built-in benchmarks | Live liveness probes, storage hygiene, performance verification |
<!-- mdbooklet:avoid-break-end -->

## How Applications Reach Blood DB

Every client uses the exact same underlying storage engine regardless of transport:

- **Hero Navigator (`hnav`)** — Native GPU desktop UI communicating through `hero_router`.
- **Binary RPC (`rpc_bin.sock`)** — Low-latency native socket used by Hero services and the `hdb` CLI.
- **JSON-RPC via `hero_router`** — Available at `/local/blood_db/api/<domain>/rpc` (or `/local/hero_db/api/<domain>/rpc` after take-over) across all five domains (`kvs`, `graphdb`, `ontologydb`, `vectordb`, `system`).
- **Redis Protocol (`hdb --redis`)** — Optional RESP2/RESP3 gateway listening on a Unix socket and `127.0.0.1:6378` for Redis clients, for the commands that Blood DB has (`redis-cli`, Python `redis-py`, Node `ioredis`).

## Runtime Concurrency and Durability Model

When `hdb --server` runs, three coordinated tasks manage requests, disk syncs, and background housekeeping:

1. **RPC Listener (`listen`)** — Serves binary RPC calls on `rpc_bin.sock` across all five domains (`kvs`, `graphdb`, `ontologydb`, `vectordb`, `system`), opening databases `0` and `1` at startup and loading higher database indices on demand.
2. **Batched Disk Flusher (`keep_on_disk`)** — Flushes dirty writes on the configured durability window (default: every **100 writes** or **100 ms**). If a database file reports corruption, the daemon exits with code `75` so `hero_proc` restarts and recovers it cleanly.
3. **Housekeeper (`tidy`)** — Runs every minute to close databases that have been idle for more than **5 minutes** (`300,000 ms`), freeing memory, and sweeps expired TTL keys every hour.

> **Crash durability note:** Like the Rust `hero_db` implementation, writes buffered inside the active durability window (default `100` writes / `100 ms`) can be lost if the host machine loses power abruptly. Set `HERO_DB_DURABILITY_WINDOW_WRITES=1` if strict per-write durability is required over peak throughput.

## Measured Performance vs. Rust `hero_db`

In side-by-side container benchmarks (4 CPU cores, 100,000 strings, 10,000-entry hash and sorted set, 20,000 graph nodes with 40,000 edges, and 10,000 64-dimensional vectors), Blood DB matched all 41,167 compatibility checks while delivering **1.9× to 4.7× higher JSON-RPC throughput** and **20× faster cold startup**.

```chart
type    = "bar"
title   = "JSON-RPC Throughput: Blood DB vs. Rust hero_db (ops/sec)"
x       = ["GET x32", "SET x32", "HGET x32", "Graph Nb x32", "Walk 3-hop x8", "Vector k10 x8"]

[[series]]
name = "Rust hero_db"
data = [25961, 16158, 16714, 2792, 1952, 8380]

[[series]]
name = "Blood DB (hdb)"
data = [49419, 48463, 50899, 12992, 8602, 35253]
```

```chart
type    = "bar"
title   = "JSON-RPC Tail Latency p99 (ms, lower is better)"
x       = ["GET x32", "SET x32", "HGET x32", "Graph Nb x32", "Walk 3-hop x8", "Vector k10 x8"]

[[series]]
name = "Rust hero_db"
data = [4.4, 5.6, 5.6, 20.8, 8.5, 2.8]

[[series]]
name = "Blood DB (hdb)"
data = [3.2, 3.0, 2.9, 7.0, 3.2, 1.3]
```

<!-- mdbooklet:page-break -->

### Footprint and Bulk-Operation Highlights

<!-- mdbooklet:avoid-break-start -->
| Metric | Rust `hero_db` | Blood DB (`hdb`) | Improvement |
|---|--:|--:|--:|
| Binary size | 23.4 MB | 3.6 MB | **6.5× smaller** |
| Cold start to first answer (populated DB) | 1,526 ms | 75 ms | **20.3× faster** |
| Write 20,000 graph nodes + 40,000 edges | 10.2 s | 0.5 s | **20.4× faster** |
| Build HNSW index (10,000 × 64d vectors) | 2.0 s | 0.1 s | **20.0× faster** |
| Top-10 vector recall accuracy | 99.9% | 99.9% | Identical |
| On-disk footprint (benchmark dataset) | 44 MB | 31 MB | **30% smaller** |
| Memory after load (empty / filled / loaded) | 3 / 121 / 353 MB | 2 / 170 / 209 MB | **41% less under load** |
<!-- mdbooklet:avoid-break-end -->

## Intentional Differences from Rust `hero_db`

Blood DB implements the full `hero_db` contract with a small set of deliberate improvements and boundary guards:

- **Stream ID overflow protection:** Once the maximum possible stream ID is reached, `XADD *` returns an error instead of wrapping to a lower ID.
- **Immediate `VEXISTS` accuracy:** `VEXISTS` reports removed vectors immediately without requiring a subsequent `VBUILD`.
- **Deterministic collection ordering:** `HGETALL`, `SMEMBERS`, and related commands return entries in deterministic byte order.
- **Atomic multi-field writes:** Multi-field and multi-member writes commit atomically as a single transaction.
- **Strict RESP framing:** Malformed Redis protocol frames whose length does not terminate cleanly close the connection immediately.
- **Explicit bounds:** Vectors support up to 1,000,000 dimensions, and combined key + member lengths are capped at 65,535 bytes.
- **Scope exclusions:** Legacy Dioxus `hero_db_ui` screens are replaced by the embedded app `db`. The app `memory` of `hero_db` is not in Blood DB, for it is the window of the service `hero_memory`; on-disk file encryption remains disabled (matching Rust `hero_db`).
