# blood_db: the contract is that of hero_db, the service has a name of its own
# The program is hdb (server/): the server and the command line. The service keeps the name blood_db.
NAME     = hdb
CONTRACT = hero_db
COMPAT_CMD = python3 compatibility_test/compare.py

##@ blood_db
.PHONY: contract clients defaults performance screens test-screens
contract: ## Copy the contract again from ../hero_db, not the screens: those are ours. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 ../hero_db/services/hero_db/ services/hero_db/
	@git status --short services

clients: ## The calls that we make to hero_router, from its schema (only when it changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood db.router_secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_query

defaults: ## The ten ontologies that come with the program, from ../hero_db (only when they changed)
	@python3 scripts/default_ontologies.py

performance: release ## Rust beside ours: writes target/performance.json
	@python3 performance_test/measure.py

screens: ## happs (for the Rust Navigator) is a copy of happs2: change it there, then this
	@rsync -a --delete services/hero_db/happs2/ services/hero_db/happs/

test-screens: ## Open every page of the screens, and use them, on the service that runs here. In database 991, which it deletes
	@diff -r services/hero_db/happs2 services/hero_db/happs
	@python3 integration_test/screens.py
