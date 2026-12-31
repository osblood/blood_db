Blood DB implements the complete 129-method `hero_db` OSchema contract across five domains: `kvs`, `graphdb`, `vectordb`, `ontologydb`, and `system`. Callers reach every method below natively over `rpc_bin.sock` or as JSON-RPC through `hero_router` at `/local/blood_db/api/<domain>/rpc` (or `/local/hero_db/api/<domain>/rpc` in take-over mode).

The following diagrams are generated directly from `services/hero_db/oschemas/` at build time.

!!oschemas path:../../services/hero_db/oschemas order:kvs,graphdb,vectordb,ontologydb,system name:'Service Schemas'
