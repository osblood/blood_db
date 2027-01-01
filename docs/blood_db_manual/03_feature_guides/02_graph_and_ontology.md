# Property Graphs and Ontologies

Blood DB pairs a native typed property graph (`graphdb`) with an on-disk schema registry (`ontologydb`). You can store interconnected entities and directed relationships directly alongside your keys, traverse multi-hop neighborhoods, and optionally enforce a strict domain ontology on every write.

## Exploring and Editing Graphs Visually

Open **Graph Explorer** in `happs2/db` to inspect the topology of your active logical database on an interactive canvas:

<!-- mdbooklet:image width="100%" align="center" caption="Graph Explorer in happs2/db rendering typed nodes and directed edges in db 2 with Force-Directed, Ranked DAG, and Radial Rings layouts under the active technology ontology." -->
![Blood DB Graph Explorer](../img/03_db_graph_explorer.png)

The Graph section of the sidebar provides four focused views:

1. **Graph Explorer** — Visual topology canvas in **3D**, or flat with the **Force-Directed**, **Ranked DAG** and **Radial Rings** layouts, concept-type filtering, node caps, and click-to-inspect / double-click 1-hop expansion.
2. **Graph Nodes** — Searchable inventory of all nodes by concept type and property filter, with inline creation, editing, and deletion.
3. **Graph Edges** — Directed predicate browser showing source node, edge label, target node, and edge properties.
4. **Traversal & Queries** — Run multi-hop neighborhood walks, breadth-first traversals, and shortest-path lookups between any two node IDs.

### Working with the Graph from the CLI

Every graph operation is also available via `hdb` commands (targeting `db 2` in the examples below):

```bash
# Create typed nodes with key-value properties
hdb -n 2 GRAPH.NODE.ADD system name "Hero Router" role gateway
hdb -n 2 GRAPH.NODE.ADD database name "Blood DB" engine native

# Connect nodes with a directed edge
hdb -n 2 GRAPH.EDGE.ADD uses 1 2 protocol rpcbin

# Inspect nodes, neighbors, multi-hop walks, and shortest paths
hdb -n 2 GRAPH.NODE.GET 1
hdb -n 2 GRAPH.NEIGHBORS 1
hdb -n 2 GRAPH.TRAVERSE 1 3
hdb -n 2 GRAPH.SHORTESTPATH 1 2
```

## Managing Ontologies and Strict Schema Enforcement

An **ontology** defines the allowed node concepts, edge predicates, directional rules, aliases, and valid source-to-target relationships for a database. Open **Ontology Registry** in `happs2/db` to seed built-in schemas, activate an ontology, or toggle strict write validation.

<!-- mdbooklet:image width="100%" align="center" caption="Ontology Registry in happs2/db showing the built-in template loader, active schema enforcement toggle (Strict Mode), and loaded ontologies in db 2." -->
![Blood DB Ontology Registry](../img/04_db_ontology_registry.png)

Use the sibling **Types & Reasoner** view to inspect concept hierarchies, aliases, and allowed relationship pairs, and **Schema Editor** to author or edit custom JSON/OWL ontology definitions.

### Built-In Domain Ontologies

Blood DB bundles **10 ready-to-use domain ontologies** directly inside the `hdb` binary. Load any of them with one click in the UI or via `GRAPH.ONTOLOGY.LOADDEFAULT <name>`:

<!-- mdbooklet:avoid-break-start -->
| Built-In Name | Domain Scope | Example Concepts & Relationships |
|---|---|---|
| `business` | Strategy, operations, and partnerships | `company`, `market`, `strategy`, `partnership`, `partners_with`, `acquires` |
| `technology` | Software systems, APIs, and infrastructure | `system`, `database`, `api`, `language`, `component`, `uses`, `depends_on` |
| `commercial` | Sales, contracts, and customer pipelines | `customer`, `deal`, `contract`, `supplier`, `purchases`, `supplies` |
| `people` | Teams, roles, and organizational structure | `person`, `role`, `team`, `organization`, `reports_to`, `member_of` |
| `news` | Media, articles, sources, and events | `article`, `event`, `source`, `topic`, `reports_on`, `mentions` |
| `legal` | Regulations, agreements, and compliance | `agreement`, `clause`, `regulation`, `party`, `governs`, `binds` |
| `financial` | Accounts, assets, instruments, and flows | `account`, `asset`, `transaction`, `institution`, `holds`, `transfers` |
| `product` | Features, releases, and roadmaps | `product`, `feature`, `release`, `milestone`, `includes`, `targets` |
| `health` | Clinical entities, treatments, and records | `patient`, `condition`, `treatment`, `provider`, `diagnoses`, `treats` |
| `education` | Courses, instructors, and curricula | `institution`, `course`, `instructor`, `student`, `teaches`, `enrolls_in` |
<!-- mdbooklet:avoid-break-end -->

### Strict Mode vs. Flexible Mode

- **Flexible mode (default):** Ontologies act as living documentation and UI vocabulary hints; any node concept or edge predicate can still be written.
- **Strict mode (`GRAPH.ONTOLOGY.STRICT ON`):** Every `GRAPH.NODE.ADD` and `GRAPH.EDGE.ADD` call is validated against the active ontology. Unknown concept names or disallowed predicates are rejected immediately before touching disk, keeping automated ingestion pipelines clean.
