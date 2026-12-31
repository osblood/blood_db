"""The calls of the five domains, as JSON through hero_router: (domain, method, params). Each answer is compared."""
D = {"db": 2}


def props(**kv):
    return [{"key": k, "value": str(v)} for k, v in kv.items()]


def kvs():
    def c(method, **req):
        return ("kvs", method, {"req": {**D, **req}})

    yield ("kvs", "database_list", {})
    yield ("kvs", "database_create", {"req": {"db": 2}})
    yield ("kvs", "database_create", {"req": {"db": 2}})
    yield ("kvs", "database_create", {"req": {"db": 5, "encrypted": True}})
    yield ("kvs", "database_create", {"req": {"db": 5, "encryption_key": "x"}})
    yield ("kvs", "database_create", {"req": {"db": 100000}})
    yield ("kvs", "database_create", {"req": {}})
    yield ("kvs", "database_info", {"db": 2})
    yield ("kvs", "database_info", {"db": 77})
    yield ("kvs", "database_list", {})
    yield ("kvs", "database_delete", {"db": 0})
    yield ("kvs", "database_delete", {"db": 77})
    yield ("kvs", "database_delete", {"db": 3})
    yield ("kvs", "redis_get", {"req": {"key": "a"}})
    yield ("kvs", "redis_get", {"req": {"db": 2}})
    yield ("kvs", "redis_get", {})
    yield ("kvs", "no_such_method", {})
    for m, r in [
        ("redis_exec", {"command": "SET k v"}), ("redis_exec", {"command": "GET k"}), ("redis_exec", {"command": "GET none"}),
        ("redis_exec", {"command": 'SET q "a b"'}), ("redis_exec", {"command": "GET q"}), ("redis_exec", {"command": "MGET k none q"}),
        ("redis_exec", {"command": "NOPE"}), ("redis_exec", {"command": ""}), ("redis_exec", {"command": 'SET q "open'}), ("redis_exec", {"command": "INCR n"}),
        ("redis_exec", {"command": "HSET xh a 1"}), ("redis_exec", {"command": "HGETALL xh"}), ("redis_exec", {"command": "DEL k q n xh"}), ("redis_exec", {"command": "FLUSHDB"}),
        ("redis_set", {"key": "a", "value": "1"}), ("redis_get", {"key": "a"}), ("redis_get", {"key": "none"}), ("redis_set", {"key": "", "value": "e"}), ("redis_get", {"key": ""}), ("redis_del", {"key": ""}),
        ("redis_keys", {"pattern": ""}), ("redis_keys", {"pattern": "a*"}), ("redis_exists", {"key": "a"}), ("redis_exists", {"key": "x"}), ("redis_exists_many", {"keys": ["a", "x", "a"]}), ("redis_exists_many", {"keys": []}),
        ("redis_ttl", {"key": "a"}), ("redis_ttl", {"key": "x"}), ("redis_expire", {"key": "a", "seconds": 100}), ("redis_ttl", {"key": "a"}), ("redis_expire", {"key": "x", "seconds": 100}),
        ("redis_expire", {"key": "a", "seconds": 18446744073709551615}), ("redis_expire", {"key": "a", "seconds": 0}), ("redis_exists", {"key": "a"}),
        ("redis_incr", {"key": "n"}), ("redis_decr", {"key": "n"}), ("redis_incrby", {"key": "n", "increment": 41}), ("redis_decrby", {"key": "n", "decrement": -1}), ("redis_decrby", {"key": "n", "decrement": -9223372036854775808}),
        ("redis_append", {"key": "s", "value": "héllo"}), ("redis_incr", {"key": "s"}), ("redis_strlen", {"key": "s"}), ("redis_getrange", {"key": "s", "start": 0, "end": -1}), ("redis_getrange", {"key": "s", "start": 0, "end": 1}),
        ("redis_setnx", {"key": "s", "value": "x"}), ("redis_setnx", {"key": "s2", "value": "x"}), ("redis_mset", {"pairs": ["a", "1", "b", "2"]}), ("redis_mset", {"pairs": ["a"]}), ("redis_mset", {"pairs": []}),
        ("redis_mget", {"keys": ["a", "none", "b"]}), ("redis_mget", {"keys": []}), ("redis_scan", {"cursor": "", "pattern": "", "count": 0}), ("redis_scan", {"cursor": "0", "pattern": "a", "count": 100}), ("redis_scan", {"cursor": "x", "pattern": "", "count": 0}),
        ("redis_ping", {"message": ""}), ("redis_ping", {"message": "hi"}), ("redis_key_type", {"key": "a"}), ("redis_key_type", {"key": "none"}), ("redis_dbsize", {}),
        ("redis_hset", {"key": "h", "field": "f", "value": "1"}), ("redis_hset", {"key": "h", "field": "f", "value": "2"}), ("redis_hget", {"key": "h", "field": "f"}), ("redis_hget", {"key": "h", "field": "x"}), ("redis_hset", {"key": "a", "field": "f", "value": "1"}),
        ("redis_hmset", {"key": "h", "pairs": ["b", "2", "c", "3"]}), ("redis_hmset", {"key": "h", "pairs": ["b"]}), ("redis_hmset", {"key": "h", "pairs": []}), ("redis_hmget", {"key": "h", "fields": ["b", "x"]}), ("redis_hmget", {"key": "h", "fields": []}), ("redis_hgetall", {"key": "h"}), ("redis_hgetall", {"key": "none"}),
        ("redis_hexists", {"key": "h", "field": "b"}), ("redis_hexists", {"key": "h", "field": "x"}), ("redis_hlen", {"key": "h"}), ("redis_hkeys", {"key": "h"}), ("redis_hvals", {"key": "h"}), ("redis_hincrby", {"key": "h", "field": "b", "increment": 5}), ("redis_hdel", {"key": "h", "field": "b"}), ("redis_hdel", {"key": "h", "field": "b"}),
        ("redis_get", {"key": "h"}), ("redis_key_type", {"key": "h"}), ("redis_strlen", {"key": "h"}),
        ("redis_rpush", {"key": "l", "value": "a"}), ("redis_rpush", {"key": "l", "value": "b"}), ("redis_lpush", {"key": "l", "value": "z"}), ("redis_lrange", {"key": "l", "start": 0, "stop": -1}), ("redis_llen", {"key": "l"}), ("redis_lindex", {"key": "l", "index": 1}), ("redis_lindex", {"key": "l", "index": 9}),
        ("redis_lset", {"key": "l", "index": 1, "value": "A"}), ("redis_lset", {"key": "l", "index": 9, "value": "A"}), ("redis_lrem", {"key": "l", "count": 0, "value": "A"}), ("redis_lpop", {"key": "l"}), ("redis_rpop", {"key": "l"}), ("redis_rpop", {"key": "l"}), ("redis_get", {"key": "l"}),
        ("redis_sadd", {"key": "s1", "member": "a"}), ("redis_sadd", {"key": "s1", "member": "b"}), ("redis_sadd", {"key": "s2", "member": "b"}), ("redis_smembers", {"key": "s1"}), ("redis_scard", {"key": "s1"}), ("redis_sismember", {"key": "s1", "member": "a"}), ("redis_sunion", {"keys": ["s1", "s2"]}), ("redis_sinter", {"keys": ["s1", "s2"]}), ("redis_sdiff", {"keys": ["s1", "s2"]}), ("redis_sunion", {"keys": []}),
        ("redis_srem", {"key": "s1", "member": "a"}), ("redis_spop", {"key": "s2"}), ("redis_spop", {"key": "s2"}),
        ("redis_zadd", {"key": "z", "members": [{"member": "a", "score": 1.5}, {"member": "b", "score": -2}, {"member": "c", "score": 1e21}]}), ("redis_zadd", {"key": "z", "members": []}), ("redis_zcard", {"key": "z"}), ("redis_zrange", {"key": "z", "start": 0, "stop": -1}), ("redis_zscore", {"key": "z", "member": "a"}), ("redis_zscore", {"key": "z", "member": "x"}), ("redis_zrem", {"key": "z", "members": ["a", "x"]}), ("redis_zrem", {"key": "z", "members": []}),
        ("stream_add", {"key": "x", "fields": {"a": "1", "b": "2"}, "entry_id": "1-1"}), ("stream_add", {"key": "x", "fields": {"a": "2"}, "entry_id": "2-1"}), ("stream_add", {"key": "x", "fields": {"a": "2"}, "entry_id": "1-1"}), ("stream_add", {"key": "x", "fields": {}, "entry_id": "3-1"}),
        ("stream_range", {"key": "x", "start": "", "end": "", "count": 0}), ("stream_range", {"key": "x", "start": "2", "end": "+", "count": 1}), ("stream_range", {"key": "none", "start": "", "end": "", "count": 0}), ("stream_len", {"key": "x"}), ("stream_info", {"key": "x"}), ("stream_info", {"key": "none"}), ("stream_trim", {"key": "x", "maxlen": 1}), ("stream_delete", {"key": "x", "ids": ["2-1", "9-9"]}), ("stream_delete", {"key": "x", "ids": []}),
        ("redis_flushdb", {}), ("redis_dbsize", {}),
    ]:
        yield c(m, **r)
    yield ("kvs", "redis_dbsize", {"req": {"db": 88}})
    yield ("kvs", "redis_info", {})


def graphdb():
    def c(method, **req):
        return ("graphdb", method, {"req": {**D, **req}})

    find = {"prop_key": "", "prop_op": "", "prop_value": "", "prop_value2": ""}
    for m, r in [
        ("graph_node_add", {"node_type": "person", "properties": props(name="Ann", age=30)}), ("graph_node_add", {"node_type": "person", "properties": props(name="GT", age=40)}), ("graph_node_add", {"node_type": "", "properties": []}),
        ("graph_node_add_batch", {"nodes": [{"node_type": "city", "properties": props(name="Gent")}, {"node_type": "city", "properties": []}]}), ("graph_node_add_batch", {"nodes": []}),
        ("graph_node_get", {"node_id": 1}), ("graph_node_get", {"node_id": 99}), ("graph_node_set", {"node_id": 1, "key": "age", "value": "31"}), ("graph_node_set", {"node_id": 1, "key": "_type", "value": "31"}), ("graph_node_set", {"node_id": 99, "key": "age", "value": "31"}),
        ("graph_node_find", {"node_type": "person", **find}), ("graph_node_find", {"node_type": "person", **find, "limit": 1}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "name", "prop_op": "=", "prop_value": "GT"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "name", "prop_value": "Ann"}),
        ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": ">", "prop_value": "35"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "!=", "prop_value": "40"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "<=", "prop_value": "40"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "between", "prop_value": "31", "prop_value2": "39"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "between", "prop_value": "31"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "~", "prop_value": "31"}), ("graph_node_find", {"node_type": "person", **find, "prop_key": "age", "prop_op": "<", "prop_value": "x"}),
        ("graph_node_count", {}), ("graph_node_count", {"node_type": "city"}), ("graph_node_count", {"node_type": ""}),
        ("graph_edge_add", {"edge_type": "knows", "from": 1, "to": 2, "properties": props(since=2001)}), ("graph_edge_add", {"edge_type": "knows", "from": 1, "to": 99, "properties": []}),
        ("graph_edge_add_batch", {"edges": [{"edge_type": "lives", "from": 1, "to": 4, "properties": []}, {"edge_type": "lives", "from": 2, "to": 4, "properties": props(since=5)}]}), ("graph_edge_add_batch", {"edges": []}), ("graph_edge_add_batch", {"edges": [{"edge_type": "lives", "from": 1, "to": 99, "properties": []}]}),
        ("graph_edge_get", {"edge_id": 1}), ("graph_edge_get", {"edge_id": 99}), ("graph_edge_set", {"edge_id": 1, "key": "since", "value": "2002"}), ("graph_edge_set", {"edge_id": 1, "key": "_from", "value": "2002"}), ("graph_edge_set", {"edge_id": 99, "key": "a", "value": "2002"}),
        ("graph_edge_find", {"edge_type": "lives", **find}), ("graph_edge_find", {"edge_type": "lives", **find, "from": 1}), ("graph_edge_find", {"edge_type": "lives", **find, "to": 4, "limit": 1}), ("graph_edge_find", {"edge_type": "lives", **find, "from": 0, "prop_key": "since", "prop_op": ">", "prop_value": "4"}),
        ("graph_edge_count", {}), ("graph_edge_count", {"edge_type": "lives"}),
        ("graph_neighbors", {"node_id": 1, "direction": "out"}), ("graph_neighbors", {"node_id": 4, "direction": "in", "limit": 1}), ("graph_neighbors", {"node_id": 1, "direction": "both", "edge_type": "knows"}), ("graph_neighbors", {"node_id": 1, "direction": "up"}), ("graph_neighbors", {"node_id": 99, "direction": "out"}),
        ("graph_traverse", {"node_id": 1, "direction": "out"}), ("graph_traverse", {"node_id": 1, "direction": "both", "depth": 1, "edge_type": "knows"}), ("graph_traverse", {"node_id": 1, "direction": "out", "limit": 1}), ("graph_traverse", {"node_id": 99, "direction": "out"}),
        ("graph_path", {"from": 1, "to": 4}), ("graph_path", {"from": 4, "to": 1}), ("graph_path", {"from": 1, "to": 1}), ("graph_path", {"from": 1, "to": 2, "edge_type": "lives", "max_depth": 3}),
        ("graph_node_scan", {"cursor": 0}), ("graph_node_scan", {"cursor": 0, "count": 2}), ("graph_node_scan", {"cursor": 3, "count": 2}), ("graph_edge_scan", {"cursor": 0, "count": 1}), ("graph_edge_scan", {"cursor": 0, "count": 20000}),
        ("graph_stats", {}), ("graph_edge_del", {"edge_id": 1}), ("graph_edge_del", {"edge_id": 1}), ("graph_node_del", {"node_id": 4}), ("graph_node_del", {"node_id": 4}),
        ("graph_node_purge_by_prop", {"node_type": "person", "prop_key": "name", "prop_value": "Ann"}), ("graph_edge_purge_by_prop", {"edge_type": "x", "prop_key": "name", "prop_value": "Ann"}), ("graph_stats", {}), ("graph_clear", {}), ("graph_node_count", {}),
    ]:
        yield c(m, **r)


def ontologydb():
    def c(method, **req):
        return ("ontologydb", method, {"req": {**D, **req}})

    rel = {"source_concept": "rocket", "edge": "flies_to", "target_concept": "moon", "description": "", "cardinality": ""}
    doc = {
        "metadata": {"name": "space", "version": 1, "description": "of space"},
        "concepts": [{"id": i, "name": i, "description": "", "aliases": ["a"], "examples": []} for i in ("rocket", "moon")],
        "edges": [{"id": "flies_to", "name": "flies to", "description": "", "directional": True, "inverse": ""}],
        "relationships": [rel],
    }
    for m, r in [
        ("ontology_list", {}), ("ontology_get", {"name": ""}), ("ontology_load_default", {"name": "people"}), ("ontology_load_default", {"name": "none"}), ("ontology_list", {}), ("ontology_get", {"name": ""}), ("ontology_get", {"name": "people"}), ("ontology_get", {"name": "none"}),
        ("ontology_load", {"ontology": doc}), ("ontology_get", {"name": "space"}), ("ontology_load", {"ontology": {**doc, "relationships": [{**rel, "edge": "nope"}]}}), ("ontology_load", {"ontology": {**doc, "metadata": {"name": "", "version": 1, "description": ""}}}), ("ontology_load", {"ontology": {**doc, "relationships": [{**rel, "cardinality": "odd"}]}}),
        ("ontology_use", {"name": "space"}), ("ontology_use", {"name": "none"}), ("ontology_strict", {"enabled": True}),
    ]:
        yield c(m, **r)
    yield ("graphdb", "graph_node_add", {"req": {**D, "node_type": "rocket", "properties": []}})
    yield ("graphdb", "graph_node_add", {"req": {**D, "node_type": "car", "properties": []}})
    yield ("graphdb", "graph_node_add", {"req": {**D, "node_type": "moon", "properties": []}})
    yield ("graphdb", "graph_edge_add", {"req": {**D, "edge_type": "flies_to", "from": 1, "to": 2, "properties": []}})
    yield ("graphdb", "graph_edge_add", {"req": {**D, "edge_type": "flies_to", "from": 2, "to": 1, "properties": []}})
    yield ("graphdb", "graph_edge_add", {"req": {**D, "edge_type": "nope", "from": 2, "to": 1, "properties": []}})
    for m, r in [
        ("ontology_strict", {"enabled": False}), ("ontology_create", {"name": "mine", "node_types": ["a", "b c"], "edge_types": ["x"], "relationships": []}), ("ontology_get", {"name": "mine"}), ("ontology_create", {"name": "", "node_types": ["a", "b"], "edge_types": ["x"], "relationships": [{"source_concept": "a", "edge": "x", "target_concept": "b", "description": "d", "cardinality": "one_to_one"}]}), ("ontology_get", {"name": "custom"}),
        ("ontology_create", {"name": "e", "node_types": [], "edge_types": [], "relationships": []}), ("ontology_list", {}), ("ontology_delete", {"name": "mine"}), ("ontology_delete", {"name": "mine"}), ("ontology_list", {}),
    ]:
        yield c(m, **r)
    yield ("graphdb", "graph_stats", {"req": D})
    yield ("graphdb", "graph_clear", {"req": D})


def vectordb():
    def c(method, **req):
        return ("vectordb", method, {"req": {**D, **req}})

    new = {"dimensions": 3, "metric": "cosine", "ef_construction": 0, "ef_search": 0}
    for m, r in [
        ("vector_list", {}), ("vector_create", {"name": "v", **new}), ("vector_create", {"name": "v", **new}), ("vector_create", {"name": "e", **new, "metric": "euclidean", "ef_search": 40, "ef_construction": 60}), ("vector_create", {"name": "bad", **new, "metric": "x"}), ("vector_create", {"name": "bad", **new, "dimensions": 0}), ("vector_create", {"name": "", **new}),
        ("vector_add", {"name": "v", "id": 1, "vector": [1, 0, 0]}), ("vector_add", {"name": "v", "id": 2, "vector": [0.1, 0.2, 0.3]}), ("vector_add", {"name": "v", "id": 3, "vector": [1, 0]}), ("vector_add", {"name": "none", "id": 3, "vector": [1, 0]}), ("vector_add", {"name": "v", "id": 1, "vector": [1, 0.5, 0]}), ("vector_add", {"name": "v", "id": 3, "vector": []}),
        ("vector_add_multi", {"name": "e", "items": [{"id": i, "vector": [i, i * 2, 0.1]} for i in range(20)]}), ("vector_add_multi", {"name": "e", "items": []}), ("vector_add_multi", {"name": "e", "items": [{"id": 50, "vector": [1, 2, 3]}, {"id": 51, "vector": [1]}]}), ("vector_len", {"name": "e"}),
        ("vector_get", {"name": "v", "id": 2}), ("vector_get", {"name": "v", "id": 9}), ("vector_get", {"name": "none", "id": 9}), ("vector_exists", {"name": "v", "id": 1}), ("vector_exists", {"name": "v", "id": 9}), ("vector_info", {"name": "v"}), ("vector_search", {"name": "v", "vector": [1, 0, 0], "k": 2, "ef_search": 0}),
        ("vector_build", {"name": "v"}), ("vector_build", {"name": "e"}), ("vector_build", {"name": "none"}), ("vector_search", {"name": "v", "vector": [1, 0, 0], "k": 2, "ef_search": 0}), ("vector_search", {"name": "v", "vector": [1, 0], "k": 2, "ef_search": 0}), ("vector_search", {"name": "v", "vector": [1, 0, 0], "k": 0, "ef_search": 0}), ("vector_search", {"name": "e", "vector": [4, 8.1, 0], "k": 5, "ef_search": 50}), ("vector_search", {"name": "e", "vector": [4, 8.1, 0], "k": 500, "ef_search": 0}), ("vector_search", {"name": "none", "vector": [4, 8.1, 0], "k": 5, "ef_search": 0}),
        ("vector_search_by_id", {"name": "e", "id": 4, "k": 3}), ("vector_search_by_id", {"name": "e", "id": 99, "k": 3}), ("vector_del", {"name": "e", "id": 4}), ("vector_del", {"name": "e", "id": 4}), ("vector_info", {"name": "e"}), ("vector_info", {"name": "none"}), ("vector_list", {}), ("vector_clear", {"name": "e"}), ("vector_len", {"name": "e"}), ("vector_len", {"name": "none"}), ("vector_search", {"name": "e", "vector": [4, 8.1, 0], "k": 5, "ef_search": 0}),
        ("vector_drop", {"name": "e"}), ("vector_drop", {"name": "e"}), ("vector_clear", {"name": "e"}), ("vector_drop", {"name": "v"}), ("vector_list", {}),
    ]:
        yield c(m, **r)


def system():
    for m, p in [
        ("server_ping", {"req": {"message": ""}}), ("server_ping", {"req": {"message": "x"}}), ("server_health", {}), ("server_dbsize", {"req": {"db": 2}}), ("server_dbsize", {"req": {}}), ("server_info", {"req": {"section": ""}}), ("server_info", {"req": {"section": "keyspace"}}), ("server_info", {"req": {"section": "nope"}}),
        ("server_config_get", {"pattern": "*"}), ("server_config_get", {"pattern": "maxmemory"}), ("server_config_set", {"req": {"key": "a", "value": "b"}}), ("server_memory", {"req": {"subcommand": "DOCTOR"}}), ("server_memory", {"req": {"subcommand": "NOPE"}}), ("server_memory", {"req": {"subcommand": "STATS", "db": 2}}), ("server_memory", {"req": {"subcommand": "USAGE", "db": 2}}),
        ("perf_batch", {"commands": ["SET test_p 1", "GET test_p", "NOPE", "DEL test_p"]}), ("perf_batch_db", {"req": {"db": 2, "commands": ["SET test_p 1", "INCR test_p", "LPUSH test_p x"]}}), ("perf_batch_latency", {"req": {"db": 2, "commands": ["GET test_p", ""]}}), ("perf_batch_latency", {"req": {"db": 2, "commands": []}}),
        ("perf_batch_native", {"req": {"count": 100, "batch_size": 10, "db": 2}}), ("perf_batch_native", {"req": {"count": 0, "batch_size": 0, "db": 2}}), ("perf_batch_native", {"req": {"count": 100, "batch_size": 1, "db": 2}}), ("perf_batch_native", {"req": {"count": 1000000, "batch_size": 100, "db": 2}}),
        ("server_compact", {"req": {"db": 2}}), ("server_flushdb", {"req": {"db": 2}}), ("server_dbsize", {"req": {"db": 2}}),
    ]:
        yield ("system", m, p)


def all_calls():
    for part in (kvs, graphdb, ontologydb, vectordb, system):
        yield from part()
