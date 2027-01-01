# Key-Value Store

Blood DB's `kvs` domain provides Redis-compatible strings, counters, hashes, lists, sets, sorted sets, and append-only streams inside up to 1,000 isolated logical databases (`db 0` through `db 999`). Every value is persisted directly on disk in ordered key-value rows with optional millisecond TTL expiration.

## Browsing and Editing Keys in the DB App

Open **Keys Browser** in `happs2/db` to inspect any logical database without blocking the server. The browser uses bounded cursor scans (`SCAN`) so even large keyspaces stay responsive.

<!-- mdbooklet:image width="100%" align="center" caption="The Keys Browser in happs2/db showing bounded cursor scanning, glob pattern and data type filters, colon-delimited namespace grouping, and per-key Inspect and Delete actions." -->
![Blood DB Keys Browser](../img/02_db_keys_browser.png)

Use the sidebar **KVS Types** section to switch directly into type-specific editors:

- **Strings & Counters** — Read/write raw string values, increment or decrement integer and floating-point counters, and set or clear TTL expiry.
- **Hashes** — View, add, edit, and delete field-value pairs inside structured objects (`HSET`, `HGETALL`, `HDEL`).
- **Lists** — Push and pop elements from head or tail (`LPUSH`, `RPUSH`, `LRANGE`) for work queues and recent-activity buffers.
- **Sets & Sorted Sets** — Manage unique member sets (`SADD`, `SMEMBERS`) and score-ranked leaderboards (`ZADD`, `ZRANGE`).
- **Streams** — Inspect append-only event logs (`XADD`, `XRANGE`) and manage consumer groups (`XGROUP`, `XREADGROUP`, `XACK`).

## Supported Data Types and Common Commands

Every `kvs` data type is accessible both through typed RPC methods (`/local/blood_db/api/kvs/rpc`) and through the `hdb` CLI or Redis gateway (`command_exec`).

<!-- mdbooklet:avoid-break-start -->
| Data Type | Core Commands | Common Use Cases |
|---|---|---|
| **Strings & Counters** | `SET`, `GET`, `MSET`, `MGET`, `INCR`, `INCRBY`, `DECR`, `EXPIRE`, `TTL` | Configuration flags, rate limiters, cached blobs, session tokens |
| **Hashes** | `HSET`, `HGET`, `HGETALL`, `HMGET`, `HDEL`, `HINCRBY`, `HLEN` | User profiles, metadata records, structured entity fields |
| **Lists** | `LPUSH`, `RPUSH`, `LPOP`, `RPOP`, `LRANGE`, `LLEN`, `LTRIM` | Background task queues, capped timelines, FIFO/LIFO buffers |
| **Sets** | `SADD`, `SREM`, `SMEMBERS`, `SISMEMBER`, `SUNION`, `SINTER`, `SCARD` | Tags, unique visitor tracking, permission memberships |
| **Sorted Sets** | `ZADD`, `ZREM`, `ZSCORE`, `ZRANK`, `ZRANGE`, `ZRANGEBYSCORE`, `ZCARD` | Leaderboards, priority queues, time-indexed schedules |
| **Streams** | `XADD`, `XRANGE`, `XREVRANGE`, `XLEN`, `XGROUP`, `XREADGROUP`, `XACK` | Durable event logs, multi-consumer pipelines, audit trails |
<!-- mdbooklet:avoid-break-end -->

## Logical Databases, Atomicity, and Practical Limits

Blood DB isolates every database index (`0..999`) in its own on-disk storage space so workloads never collide on key names:

- **Protected `db 0`:** Database `0` stores core Hero service metadata (such as `osis:*` records) and is locked in the DB app against accidental bulk flush or deletion. Use `db 1` through `db 999` for application data and testing.
- **Deterministic ordering:** Commands such as `HGETALL` and `SMEMBERS` always return fields and members in deterministic byte order rather than randomized hash-table order.
- **Atomic multi-field writes:** Writing multiple hash fields or set members in one command commits as a single all-or-nothing transaction.
- **Automatic TTL cleanup:** Expired keys are hidden immediately on read and purged from disk by a background hourly sweep (`tidy`).
- **Key and member size limit:** A key and member/field combined may be at most **65,535 bytes**.
- **Large sorted-set range note:** Calling `ZRANGE` by positional offset deep inside a very large sorted set scans from the start of the set while holding that database's lock; prefer score-range queries (`ZRANGEBYSCORE`) or smaller shards for high-concurrency workloads.
