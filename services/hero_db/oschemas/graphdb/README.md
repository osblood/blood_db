# `oschema/graphdb` — the GRAPHDB domain

This directory is the contract of hero_db's `graphdb` domain. It is the property-graph face of hero_db: typed nodes and edges with string properties, lookups by type and property predicate, neighbours, multi-hop traversal, shortest path, bulk paging (scan) and purge. Nodes and edges are addressed by integer ids that the engine assigns. When a strict ontology is active in the database (see `ontologydb`), writes that break it are refused. The storage layout and the `GRAPH.*` commands are described in `../../src/graph/README.md`.

## Where it is served

The domain is served on hero_db's one OpenRPC socket at `/api/graphdb/rpc`. Callers reach it
through hero_router at `/local/hero_db/api/graphdb/rpc` (or `/<node>/hero_db/api/graphdb/rpc` for
another node). The typed Rust client is `hero_db_sdk::HeroDBServerClient` (`.graphdb()`).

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

- `40_graph.oschema` — node, edge, scan and traversal result types.
- `80_inputs.oschema` — the request structs.
- `90_rpc.oschema` — the service block.

The files are the reference: each type, field and method carries its own comment. The
manual prints them in its API chapter, and the OpenRPC document generated from them is
generated into `$OUT_DIR`; read the `.oschema` files or call `rpc.discover`.
