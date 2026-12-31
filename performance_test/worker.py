"""Runs in a container, next to the database. fill.py's half that needs many calls: worker.py SERVICE fill | recall"""
import http.client, json, os, random, socket, sys, time

service, what = sys.argv[1:3]
KEYS, NODES, VECTORS, DIMS = 100_000, 20_000, 10_000, 64


class Unix(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(300)
        self.sock.connect(os.path.expanduser("~/hero/var/sockets/local/hero_router/rpc.sock"))


line = Unix("x")


def call(domain, method, **req):
    line.request("POST", f"/local/{service}/api/{domain}/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {"req": {"db": 1, **req}}}), {"content-type": "application/json"})
    a = json.loads(line.getresponse().read())
    if "result" not in a:
        sys.exit(f"{method}: {a}")
    return a["result"]


def raw(*commands):
    r = call("system", "perf_batch_db", commands=list(commands))
    if r["errors"]:
        sys.exit(f"{r['errors']} errors in {commands[0][:80]}")


def timed(name, f):
    t = time.time()
    f()
    out[name] = round(time.time() - t, 2)


rnd = random.Random(5)
centers = [[rnd.gauss(0, 1) for _ in range(DIMS)] for _ in range(50)]
vector = lambda: [round(x + rnd.gauss(0, 0.6), 4) for x in rnd.choice(centers)]
vectors = [vector() for _ in range(VECTORS)]
queries = [vector() for _ in range(100)]
out = {}


def fill():
    def keys():
        for at in range(0, KEYS, 1000):
            call("kvs", "redis_mset", pairs=[x for i in range(at, at + 1000) for x in (f"key:{i:05}", f"value of {i:05} " + "x" * 50)])

    def collections():
        for at in range(0, 10000, 500):
            raw(*[f"HSET hash f{i:04} value{i}" for i in range(at, at + 500)], *[f"ZADD zset {i * 7919 % 10000} m{i:04}" for i in range(at, at + 500)], *[f"RPUSH list item{i}" for i in range(at, at + 500)])

    def graph():
        for at in range(0, NODES, 1000):
            call("graphdb", "graph_node_add_batch", nodes=[{"node_type": "person", "properties": [{"key": "name", "value": f"p{i}"}, {"key": "age", "value": str(i % 90)}]} for i in range(at, at + 1000)])
        for at in range(0, NODES * 2, 1000):
            call("graphdb", "graph_edge_add_batch", edges=[{"edge_type": "knows", "from": i % NODES + 1, "to": i * 7919 % NODES + 1, "properties": []} for i in range(at, at + 1000)])

    def add():
        call("vectordb", "vector_create", name="v", dimensions=DIMS, metric="cosine", ef_construction=0, ef_search=0)
        for at in range(0, VECTORS, 500):
            call("vectordb", "vector_add_multi", name="v", items=[{"id": i, "vector": vectors[i]} for i in range(at, at + 500)])

    timed(f"{KEYS:,} strings, 1,000 in a call", keys)
    timed("30,000 commands on a hash, a sorted set and a list", collections)
    timed(f"{NODES:,} nodes and {2 * NODES:,} edges", graph)
    timed(f"{VECTORS:,} vectors of {DIMS}", add)
    timed("build of the vector index", lambda: call("vectordb", "vector_build", name="v"))


def recall():
    unit = lambda v: [x / sum(y * y for y in v) ** 0.5 for x in v]
    all_of = [unit(v) for v in vectors]
    for ef in (0, 200):
        good = 0
        for q in queries:
            u = unit(q)
            near = sorted(range(VECTORS), key=lambda i: -sum(a * b for a, b in zip(u, all_of[i])))[:10] if ef == 0 else truth[len(q) and queries.index(q)]
            truth.append(near)
            good += len(set(near) & {h["id"] for h in call("vectordb", "vector_search", name="v", vector=q, k=10, ef_search=ef)["results"]})
        out[f"recall@10, ef {ef or 'default'}"] = round(good / 1000, 3)
    out["query"] = queries[0]


truth = []
fill() if what == "fill" else recall()
print(json.dumps(out))
