# `oschema/ontologydb` — the ONTOLOGY domain

This directory is the contract of hero_db's `ontologydb` domain. It is the schema-governance face of hero_db. An ontology declares the concept (node) types, edge types and allowed (source, edge, target) relationships of a graph. It is carried as a typed `OntologyDoc`, not as text. One ontology per database can be selected, and in strict mode the graph refuses writes the ontology does not allow.

## Where it is served

The domain is served on hero_db's one OpenRPC socket at `/api/ontologydb/rpc`. Callers reach it
through hero_router at `/local/hero_db/api/ontologydb/rpc` (or `/<node>/hero_db/api/ontologydb/rpc` for
another node). The typed Rust client is `hero_db_sdk::HeroDBServerClient` (`.ontologydb()`).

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

- `00_types.oschema` — the `OntologyDoc` and its parts.
- `45_ontology.oschema` — the load, list and create result types.
- `80_inputs.oschema` — the request structs.
- `90_rpc.oschema` — the service block.

The files are the reference: each type, field and method carries its own comment. The
manual prints them in its API chapter, and the OpenRPC document generated from them is
generated into `$OUT_DIR`; read the `.oschema` files or call `rpc.discover`.
