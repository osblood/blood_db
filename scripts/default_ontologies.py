#!/usr/bin/env python3
"""Writes lib/graph_store/defaults.blood from the ontologies that hero_db carries, as the JSON that hero_db makes of them."""
import json
import pathlib
import tomllib

here = pathlib.Path(__file__).resolve().parent.parent
source = here.parent / "hero_db/crates/hero_db_server/src/ontology/defaults"
order = ["business", "technology", "commercial", "people", "news", "legal", "financial", "product", "health", "education"]


def shape(t):
    m = t["metadata"]
    return {
        "metadata": {"name": m["name"], "version": m.get("version", 1), "description": m.get("description", "")},
        "concepts": [{"id": c["id"], "name": c["name"], "description": c["description"], "aliases": c.get("aliases", []), "examples": c.get("examples", [])} for c in t.get("concepts", [])],
        "edges": [{"id": e["id"], "name": e["name"], "description": e["description"], "directional": e.get("directional", True), "inverse": e.get("inverse")} for e in t.get("edges", [])],
        "relationships": [{"source_concept": r["source_concept"], "edge": r["edge"], "target_concept": r["target_concept"], "description": r.get("description", ""), "cardinality": r.get("cardinality", "many_to_many")} for r in t.get("relationships", [])],
    }


out = ["/// Made by scripts/default_ontologies.py from hero_db. Do not edit.", "namespace graph_store", "", "/// The names of the ontologies that come with the program.", "pub const DEFAULTS: str = \"" + ", ".join(order) + "\"", "", "/// One of them as JSON. None: there is none with this name.", "pub fn default_ontology(name: str) -> Option<str> {", "    match name {"]
for name in order:
    text = json.dumps(shape(tomllib.loads((source / f"{name}.toml").read_text())), ensure_ascii=False, separators=(",", ":"))
    text = text.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$")
    out.append(f'        "{name}" => .Some("{text}"),')
out += ["        _ => .None,", "    }", "}", ""]
(here / "lib/graph_store/defaults.blood").write_text("\n".join(out))
