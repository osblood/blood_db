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

RUST_KEPT = $(HOME)/hero/var/hero_db_rust
IN_PLACE = $(HOME)/hero/var/blood_db/in_place
.PHONY: take-over give-back
take-over: release ## Put it in the place of hero_db. The Rust program and its files are kept. Again later: installs a new version
	@mkdir -p -m 700 $(RUST_KEPT) $(HOME)/hero/var/blood_db
	@if ! $(BIN)/hero_db --info 2>&1 | grep -q blood_db; then set -e; \
	    cp target/$(NAME) $(BIN)/$(NAME).new && mv -f $(BIN)/$(NAME).new $(BIN)/$(NAME); $(BIN)/$(NAME) --start; \
	    python3 scripts/move_rows.py hero_db blood_db --over; python3 scripts/move_rows.py hero_db blood_db --over; \
	    if [ -x $(BIN)/$(NAME) ]; then $(BIN)/$(NAME) --stop; $(BIN)/$(NAME) --delete; fi; \
	    cp -p $(BIN)/hero_db $(RUST_KEPT)/hero_db; \
	fi
	@$(BIN)/hero_db --stop
	@touch $(IN_PLACE)
	@# Its own name stays as a command. It is this same build: an older one does not know that it may not start a server.
	@cp target/$(NAME) $(BIN)/$(NAME).new && mv -f $(BIN)/$(NAME).new $(BIN)/$(NAME)
	@cp target/$(NAME) $(BIN)/hero_db.new && mv -f $(BIN)/hero_db.new $(BIN)/hero_db
	@rm -f $(HOME)/hero/var/sockets/local/hero_db/rpc.sock
	@$(BIN)/hero_db --start

give-back: ## Put the kept Rust program back. It has the rows of before the take-over
	@test -x $(RUST_KEPT)/hero_db
	@$(BIN)/hero_db --stop
	@rm -f $(IN_PLACE)
	@cp -p $(RUST_KEPT)/hero_db $(BIN)/hero_db.new && mv -f $(BIN)/hero_db.new $(BIN)/hero_db
	@$(BIN)/hero_db --start

##@ Docs
.PHONY: docs-check docs-build
docs-check: ## Check the Blood DB manual page order and macros
	@$(BIN)/hdocs check docs/blood_db_manual

docs-build: ## Build the Blood DB manual (PDF + ebook) with strict validation
	@$(BIN)/hdocs build docs/blood_db_manual --strict
