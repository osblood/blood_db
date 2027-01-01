# AI Memory Workspace

Alongside the low-level database workbench (`happs2/db`), there is the **Hero Memory** desktop application (`happs2/memory` of the repository `hero_db`), which works on Blood DB. Hero Memory gives end users a document-centric workspace for organizing collections, exploring extracted topic graphs, running hybrid semantic search, and asking grounded questions with inline source citations.

## How Hero Memory Pairs with Blood DB

The Memory app connects through `hero_router` to the `hero_memory` knowledge service, which uses Blood DB (`hero_db` / `blood_db`) underneath to persist document chunks, property-graph topics, ontologies, and HNSW vector embeddings.

Launch the Memory app at any time from your terminal:

```bash
hnav --app ~/hero/code/hero_db/services/hero_db/happs2/memory
```

If `hero_memory` is not currently running on your Hero node, the Memory app still opens cleanly and displays an inline status banner explaining how to start the companion service (`lab service core start` or `hero_memory --start`).

## Asking Grounded Questions with Citations

Open **Ask** in the left sidebar of the Memory app to query your indexed workspaces with retrieval-augmented generation and optional reranking:

<!-- mdbooklet:image width="100%" align="center" caption="The Ask & Retrieval Workbench in the Memory app showing retrieval mode selectors (Best match, Similar meaning, Passages only), collection and dimension scopes, reranking toggle, Top-K control, and suggested grounded prompts." -->
![Hero Memory Ask and Retrieval Workbench](../img/08_memory_ask.png)

<!-- mdbooklet:page-break -->

Key controls inside the **Ask & Retrieval Workbench**:

- **Retrieval Mode:** Choose **Best match** (hybrid lexical + vector search), **Similar meaning** (pure dense vector similarity), or **Passages only** (return matching source excerpts directly without LLM synthesis).
- **Scope Filters:** Restrict retrieval to specific indexed collections or ontology dimensions within the active workspace.
- **Rerank & Top-K:** Toggle cross-encoder reranking and tune how many candidate passages (for example `Top 10`) are passed into answer synthesis.
- **Compare Modes:** Run the same prompt side-by-side across retrieval strategies to verify grounding quality.

## Memory Workspace Screens at a Glance

The sidebar organizes the full knowledge lifecycle from ingestion to verification:

<!-- mdbooklet:avoid-break-start -->
| Screen | Purpose |
|---|---|
| **Overview** | Workspace-scoped dashboard summarizing indexed collections, searchable documents, answered Q&A sets, extracted topics, AI model readiness, and background indexing jobs. |
| **Ask** | Grounded question-answering workbench with citations, retrieval mode selection, reranking, and saved Q&A history. |
| **Search** | Fast hybrid search across all indexed passages and metadata without invoking answer generation. |
| **Collections** | Add, configure, re-index, and inspect document sources and document trees (`doctree`) inside the active workspace. |
| **Topic graph** | Interactive ontology-backed topic graph built from your indexed documents. |
| **Workspaces** | Create and switch between isolated knowledge workspaces (for example `default`, per-project, or per-client spaces). |
| **Indexing** | Monitor live embedding and extraction jobs, inspect job logs, and toggle automatic change detection. |
| **More options** | Configure AI model providers, embedding dimensions, ontologies, and `hero_memory` service health. |
<!-- mdbooklet:avoid-break-end -->
