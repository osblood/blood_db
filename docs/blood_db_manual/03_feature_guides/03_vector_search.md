# HNSW Vector Search

Blood DB's `vectordb` domain stores dense floating-point embeddings on disk and indexes them with a parallel **Hierarchical Navigable Small World (HNSW)** graph. You can run approximate nearest-neighbour (`k-NN`) similarity search in milliseconds across cosine, Euclidean, or Manhattan distance metrics without running a separate vector database.

## Running Similarity Search in the DB App

Open **Similarity Search** under **Vector Search** in `happs2/db` to test queries interactively against any vector collection in the active database:

<!-- mdbooklet:image width="100%" align="center" caption="Vector Similarity Search (k-NN) in happs2/db querying the 4-dimensional Euclidean collection chunk_index with configurable Top-K, ef_search beam width, and ranked similarity results." -->
![Blood DB Vector Similarity Search](../img/05_db_vector_search.png)

The **Vector Search** section of the sidebar provides three views:

- **Vector Indexes** — Create new vector collections, choose dimensionality and distance metric, monitor index build status, and drop collections.
- **Collection Data** — Browse stored vector IDs, insert or update embeddings, and remove stale vectors.
- **Similarity Search** — Query by raw float array (`Query by Float Vector`) or pivot directly from an existing record (`Query by Stored Vector ID` or the **Find Similar →** button on any result row), tuning **Top-K (`k`)** and **`ef_search`** live.

## Creating, Populating, and Querying an Index

Every vector collection lives inside a logical database (`db 0..999`) and supports up to **1,000,000 dimensions** per vector.

```bash
# 1. Create a 4-dimensional cosine index with HNSW tuning parameters
hdb -n 2 VCREATE docs_embeddings 4 METRIC cosine EF_CONSTRUCTION 200 EF_SEARCH 64

# 2. Insert vectors by integer ID
hdb -n 2 VADD docs_embeddings 101 "[0.12, 0.24, 0.36, 0.48]"
hdb -n 2 VADD docs_embeddings 102 "[0.10, 0.21, 0.31, 0.42]"
hdb -n 2 VADD docs_embeddings 103 "[0.90, 0.10, 0.05, 0.02]"

# 3. Build the parallel HNSW index across available CPU cores
hdb -n 2 VBUILD docs_embeddings

# 4. Query top-3 nearest neighbors
hdb -n 2 VSEARCH docs_embeddings "[0.10, 0.20, 0.30, 0.40]" 3

# 5. Check existence or remove a vector cleanly
hdb -n 2 VEXISTS docs_embeddings 103
hdb -n 2 VDEL docs_embeddings 103
```

## Choosing a Distance Metric and HNSW Parameters

Selecting the right metric and beam widths balances recall accuracy against build time and query latency:

<!-- mdbooklet:avoid-break-start -->
| Parameter | Options / Typical Values | Guidance |
|---|---|---|
| `METRIC` | `cosine`, `euclidean`, `manhattan` | Use `cosine` for normalized text/document embeddings; `euclidean` (L2) for spatial or unnormalized feature vectors; `manhattan` (L1) for sparse or grid-like features. |
| `EF_CONSTRUCTION` | `100`–`400` (default `200`) | Higher values build a denser HNSW graph with higher recall at the cost of slightly longer `VBUILD` time. |
| `EF_SEARCH` | `32`–`256` (default `64`) | Controls the search beam width at query time. Raising `ef_search` improves top-K recall with minimal latency overhead. |
<!-- mdbooklet:avoid-break-end -->

> **Build speed and deletion hygiene:** In container benchmarks of 10,000 64-dimensional vectors, Blood DB builds the full HNSW index in **0.1 seconds** while maintaining **99.9% top-10 recall**. Unlike older implementations, `VEXISTS` reflects removals immediately without waiting for the next `VBUILD`.
