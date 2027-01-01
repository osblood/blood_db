# Overview and Capabilities

Blood DB (`hdb`) is the multi-model database engine of a Hero: it stores Redis-compatible key-value data, typed property graphs, domain ontologies, and HNSW vector indexes on disk in a single 3.6 MB native binary written in Blood.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hdb` is one of them.

It implements all 129 RPC methods and every `command_exec` command of the `hero_db` contract, so existing Hero services, desktop apps (`happs2`), and Redis clients work without modification. You can run Blood DB beside the Rust `hero_db` as `blood_db`, or swap it seamlessly in place with `make take-over` (and roll back anytime with `make give-back`).

## What You Can Store in Blood DB

Each Blood DB instance hosts up to **1,000 isolated logical databases** (`db 0` through `db 999`). Every logical database keeps its own keyspace, property graph, ontologies, and vector collections completely separate.

<!-- mdbooklet:avoid-break-start -->
| Model | Domain | What It Stores | Typical End-User Tasks |
|---|---|---|---|
| **Key-Value Store** | `kvs` | Strings, counters, hashes, lists, sets, sorted sets, and append-only streams with TTL expiry | App state, sessions, queues, leaderboards, event logs |
| **Property Graph** | `graphdb` | Typed nodes and directed edges with arbitrary key-value properties | Knowledge graphs, service maps, dependency walks, shortest paths |
| **Ontology Registry** | `ontologydb` | 10 built-in domain schemas plus custom JSON/OWL ontologies with optional strict enforcement | Guarantee every node and edge matches an approved domain vocabulary |
| **Vector Search** | `vectordb` | Dense float embeddings indexed with parallel HNSW (`cosine`, `euclidean`, `manhattan`) | Semantic search, nearest-neighbour retrieval, recommendation |
| **Operations** | `system` | Health telemetry, memory stats, runtime config, compaction, and built-in benchmarks | Live liveness probes, storage hygiene, performance verification |
<!-- mdbooklet:avoid-break-end -->

## Two Native Desktop Apps

Blood DB has two native desktop applications. DB comes inside the program; Memory comes with the Rust repository `hero_db`, and works on Blood DB as well. Both open directly in **Hero Navigator** (`hnav`), giving you full visual control without memorizing raw commands:

1. **DB (`happs2/db`)** — Direct database workbench for managing logical databases (`0..999`), scanning keys, editing KVS types, visualizing property graphs, enforcing ontologies, running k-NN vector searches, and checking server health.
2. **Memory (`happs2/memory` of `hero_db`)** — Higher-level AI knowledge workspace built on top of the Hero database and memory stack, letting you organize document collections, ask grounded questions with citations, run hybrid search, and browse topic graphs.

<!-- mdbooklet:image width="100%" align="center" caption="The Blood DB desktop app (happs2/db) showing the logical database inventory (0..999), active db 0 context, live key counts, and memory usage." -->
![Blood DB Databases Overview](./img/01_db_databases.png)

<!-- mdbooklet:image width="100%" align="center" caption="The Hero Memory desktop app (happs2/memory of hero_db) providing a workspace-scoped dashboard for document collections, grounded Q&A, topics, and indexing jobs." -->
![Hero Memory Overview Dashboard](./img/07_memory_overview.png)

## How Applications Reach Blood DB

Every client uses the exact same underlying storage engine regardless of transport:

- **Hero Navigator (`hnav`)** — Native GPU desktop UI communicating through `hero_router`.
- **Binary RPC (`rpc_bin.sock`)** — Low-latency native socket used by Hero services and the `hdb` CLI.
- **JSON-RPC via `hero_router`** — Available at `/local/blood_db/api/<domain>/rpc` (or `/local/hero_db/api/<domain>/rpc` after take-over) across all five domains (`kvs`, `graphdb`, `ontologydb`, `vectordb`, `system`).
- **Redis Protocol (`hdb --redis`)** — Optional RESP2/RESP3 gateway listening on a Unix socket and `127.0.0.1:6378` for standard Redis clients (`redis-cli`, Python `redis-py`, Node `ioredis`).

<!-- mdbooklet:page-break -->
