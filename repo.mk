# blood_db: the contract is that of hero_db, the service has a name of its own
# The program is hdb (server/): the server and the command line. The service keeps the name blood_db.
NAME     = hdb
CONTRACT = hero_db
COMPAT_CMD = python3 compatibility_test/compare.py

##@ blood_db
.PHONY: contract clients defaults performance
contract: ## Copy the contract again from ../hero_db. Commit it by itself
	@rsync -a --delete --exclude=/oschema ../hero_db/services/hero_db/ services/hero_db/
	@git status --short services

clients: ## The calls that we make to hero_router, from its schema (only when it changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood db.router_secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_query

defaults: ## The ten ontologies that come with the program, from ../hero_db (only when they changed)
	@python3 scripts/default_ontologies.py

performance: release ## Rust beside ours: writes target/performance.json
	@python3 performance_test/measure.py
