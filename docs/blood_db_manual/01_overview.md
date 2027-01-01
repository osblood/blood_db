# Overview and Capabilities

**`hdb` is the database of your Hero: one place where apps remember values, lists, who belongs to whom, and what looks alike.** It is one app of 3.6 MB, and all that it keeps is on your own disk.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hdb` is one of them.

## Why we made it

Every app has to remember things. Who is logged in. What still has to be done. Which customer belongs to which company. Which photo looks like this one.

Usually that takes three or four databases, each with its own server and its own trouble. `hdb` does it with one. It has the same calls as `hero_db`, our database in Rust, so our apps do not have to change.

## What it does

It has four kinds of memory:

| Kind | In plain words | Good for |
|---|---|---|
| [**Values**](03_feature_guides/01_kvs.md) | a name, and what belongs to it: a text, a number, a list, a set, or events in order | settings, counters, work to do, a code that expires |
| [**Graph**](03_feature_guides/02_graph_and_ontology.md) | things, and lines between them: Ann works at a bakery, and the bakery is in Ghent | who belongs to whom, and the shortest way between two |
| [**Ontology**](03_feature_guides/02_graph_and_ontology.md) | the rules of that graph: which kinds of things and lines there are | keeping order when many apps write in one graph |
| [**Vectors**](03_feature_guides/03_vector_search.md) | rows of numbers. An AI model makes such a row from a text or a photo, and things that look alike get numbers that are close | finding what means the same, or looks the same |

There is room for 1,000 databases beside each other, so apps do not get in each other's way. The window **DB** shows and changes all of it:

<!-- mdbooklet:image width="100%" align="center" caption="The Blood DB desktop app (happs2/db) showing the logical database inventory (0..999), active db 0 context, live key counts, and memory usage." -->
![Blood DB Databases Overview](./img/01_db_databases.png)

### An app that builds on it

**Hero Memory** keeps collections of documents, and answers questions about them. It is the window of another service, `hero_memory`, which keeps its data in the database of your Hero. It is not inside `hdb`. See [AI Memory Workspace](03_feature_guides/04_ai_memory.md).

<!-- mdbooklet:image width="100%" align="center" caption="The Hero Memory desktop app providing a workspace-scoped dashboard for document collections, grounded Q&A, topics, and indexing jobs." -->
![Hero Memory Overview Dashboard](./img/07_memory_overview.png)

## How it fits together

<!-- mdbooklet:image width="100%" align="center" caption="Three ways in, four kinds of memory, and files on your own disk" -->
![Services, agents and apps that know Redis ask hdb, which keeps values, a graph, an ontology and vectors on disk](svg/parts.svg)

1. Our services and the command `hdb` ask it straight, over a socket: a door for apps on the same machine.
2. Agents, flows and windows come through the router, which knows who asks.
3. Redis is a well-known database for values. Apps that speak its language come in through `hdb --redis`, which you start when you need it.
4. `hdb` finds the right database, and does what is asked. Each database has a folder of its own on your disk.

More in [Architecture and Performance](04_architecture.md).

## What makes it different

- **Four kinds of memory in one app.** You install, start and watch one thing.
- **The graph can have rules.** Ten ontologies are in it, and you can bring your own. Make one strict, and `hdb` refuses what is not in there, and says what is allowed. An agent can then do it better.
- **It has the calls of our Rust database.** With `make take-over` it takes the place of `hero_db` and copies all rows. `make give-back` returns to the old one.
- **Much quicker to start than the Rust one.** With the same data in it, the first answer came after 75 ms, and after 1,526 ms in Rust. We measured that on 30 December 2026 in containers on the same four processors, while other work ran on that machine.

**Redis itself can do more with values.** `hdb` does not have publish and subscribe, transactions with `MULTI`, or scripts. To search for the words in a text, take [hindex](https://bloodos.twin.tf/apps/hindex/). And `hdb` does not make vectors: [hembed](https://bloodos.twin.tf/apps/hembed/) does that.

## How far it is

- **It works:** all 129 methods of the contract are written. We compared 41,167 answers with those of the Rust one. None differed, but for a short list that we made different on purpose.
- **When the machine itself goes down, the last writes can be lost.** They go to the disk in groups of 100, or after a tenth of a second. You can [change that](05_operations.md).
- **The Redis door has no password.** It listens on your own machine only, unless you say otherwise.
- **The files are not encrypted.**
- **Slow:** taking places from the middle of a very long sorted set. It is slow in Rust too.

## Where to go

| You want to | Read |
|---|---|
| start it, and try each kind of memory | [Getting Started](02_getting_started.md) |
| keep values and lists | [Key-Value Store](03_feature_guides/01_kvs.md) |
| make a graph, with or without rules | [Property Graphs and Ontologies](03_feature_guides/02_graph_and_ontology.md) |
| find what looks alike | [HNSW Vector Search](03_feature_guides/03_vector_search.md) |
| know how it works, and all numbers | [Architecture and Performance](04_architecture.md) |
| use it from Redis, change settings, repair it | [CLI, Redis Door, and Service Operations](05_operations.md) |

<!-- mdbooklet:page-break -->
