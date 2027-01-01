# Getting Started: 5-Minute Walkthrough

This walkthrough takes you from zero to browsing keys, building a schema-checked knowledge graph, and running nearest-neighbour vector search using the `hdb` command line and the native Hero Navigator apps.

## Step 1: Start Blood DB and Verify Health

Build, install `~/hero/bin/hdb`, and start the background service under `hero_proc`:

```bash
cd ~/hero/code/blood_db
make run
hdb --status        # exit code 0 = running, 3 = stopped
hdb PING            # returns PONG from database 0
```

If you want Blood DB to serve as your machine's primary `hero_db` service (migrating and verifying every existing row while keeping the Rust binary intact for rollback), run `make take-over`. See [CLI, Redis Door, and Service Operations](./05_operations.md) for details.

## Step 2: Open the DB and Memory Apps in Hero Navigator

Launch either app directly from your terminal using `hnav`:

```bash
# Open the Blood DB workbench (keys, graphs, ontologies, vectors, health)
hnav --app ~/hero/code/blood_db/services/hero_db/happs2/db

# Open the Hero Memory workbench, from the repository hero_db (workspaces, collections, grounded Q&A)
hnav --app ~/hero/code/hero_db/services/hero_db/happs2/memory
```

Pass `--light` if you prefer light mode regardless of your OS appearance. Inside either window, press **Cmd+K** (or **Ctrl+K**) at any time to open the **Command Palette** and jump straight to any screen, key, ontology, or vector index.

## Step 3: Manage Logical Databases (`0..999`)

Blood DB keeps **database 0** locked as the protected administrative store so accidental bulk flushes or deletions cannot wipe core Hero metadata. For experiments, staging, or per-project isolation, always allocate a dedicated database index between `1` and `999`:

1. Open **Databases** in the left sidebar of the DB app.
2. Click **+ Create Database** (or press **Cmd+Shift+D** to open the quick database switcher from any screen).
3. Choose an index (for example `db 2`) or toggle **Auto-assign lowest free database index**, then click **Create**.
4. Click **Select** on the new row. The persistent top bar updates to **Isolated db 2**, and every screen in the sidebar now operates strictly inside `db 2`.

## Step 4: Write Keys and Inspect Them Visually

Run a few Redis-style commands against `db 2` from your terminal using `hdb -n 2`:

```bash
hdb -n 2 SET project:name "Blood DB"
hdb -n 2 HSET user:ann role architect team platform
hdb -n 2 ZADD scores 98.5 blood_db 82.0 baseline
hdb -n 2 XADD events * action deploy target local
```

Now click **Keys Browser** in the sidebar of the DB app:

- The **Namespaces** pane automatically groups keys by their colon prefix (`project:*`, `user:*`).
- Use the **Glob pattern (MATCH)** box (for example `user:*`) and **Data Type Filter** to narrow large keyspaces safely via cursor pagination (`SCAN`).
- Click **Inspect** on any row to view or edit its value and TTL in place.

## Step 5: Build a Schema-Checked Graph and Vector Index

Still targeting `db 2`, load the built-in `technology` ontology, enforce it strictly, add two connected nodes, and index sample embeddings:

```bash
# 1. Load and activate the built-in technology ontology
hdb -n 2 GRAPH.ONTOLOGY.LOADDEFAULT technology
hdb -n 2 GRAPH.ONTOLOGY.USE technology
hdb -n 2 GRAPH.ONTOLOGY.STRICT ON

# 2. Add typed nodes and a directed edge
hdb -n 2 GRAPH.NODE.ADD system name "Hero Router"
hdb -n 2 GRAPH.NODE.ADD database name "Blood DB"
hdb -n 2 GRAPH.EDGE.ADD uses 1 2

# 3. Create an HNSW cosine vector index, add vectors, and build the graph
hdb -n 2 VCREATE docs_embeddings 4 METRIC cosine EF_CONSTRUCTION 200 EF_SEARCH 64
hdb -n 2 VADD docs_embeddings 101 "[0.12, 0.24, 0.36, 0.48]"
hdb -n 2 VADD docs_embeddings 102 "[0.10, 0.21, 0.31, 0.42]"
hdb -n 2 VBUILD docs_embeddings
hdb -n 2 VSEARCH docs_embeddings "[0.10, 0.20, 0.30, 0.40]" 2
```

Switch through **Graph Explorer**, **Ontology Registry**, and **Similarity Search** in the DB app sidebar to see your nodes rendered on the interactive canvas, your active ontology policy, and your ranked nearest-neighbour hits.

## Step 6: Clean Up Your Practice Database

When you finish experimenting with `db 2`, return to **Databases** in the DB app and click **Delete** on the `db 2` row. The confirmation dialog asks you to type `db 2` before permanently removing all keys, graph data, ontologies, and vector indexes inside that slot — leaving `db 0` and all other databases untouched.
