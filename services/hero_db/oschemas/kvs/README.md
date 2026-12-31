# `oschema/kvs` — the KVS domain

This directory is the contract of hero_db's `kvs` domain. It is the key/value face of hero_db: database lifecycle (create, list, inspect, delete), the `command_exec` escape hatch (and the deprecated `redis_exec`), and the string, hash, list, set, sorted-set and stream commands. The method names keep the Redis command they map to (`redis_get`, `redis_hset`, …) so a Redis user recognises them.

## Where it is served

The domain is served on hero_db's one OpenRPC socket at `/api/kvs/rpc`. Callers reach it
through hero_router at `/local/hero_db/api/kvs/rpc` (or `/<node>/hero_db/api/kvs/rpc` for
another node). The typed Rust client is `hero_db_sdk::HeroDBServerClient` (`.kvs()`).

## Rules every method follows

- Every method that touches data takes an explicit `db` (the database index). It is
  required: a call without `db` is refused with `-32602` (invalid params). Database 0 is
  the admin database.
- A request that cannot be decoded (a missing or malformed field, an unknown enum
  value, a wrong type) is answered with `-32602`, and a caller that may not do this with
  `-32001`. Everything the engine refuses after that comes back as `-32000` with the
  engine's message, and a failure of the server itself as `-32603`; see the error page
  of the spec book.

## Files

- `10_database.oschema` — database listing and status types.
- `20_redis_string.oschema`, `21_redis_hash.oschema` — key, string and hash result types.
- `30_stream.oschema` — stream entry types.
- `80_inputs.oschema` — the request structs.
- `90_rpc.oschema` — the service block: every method, its argument and its result.

The files are the reference: each type, field and method carries its own comment. The
manual prints them in its API chapter, and the OpenRPC document generated from them is
generated into `$OUT_DIR`; read the `.oschema` files or call `rpc.discover`.
