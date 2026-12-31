"""The screens (happs2/db) on the service that runs here: every page opened on data of all kinds, and the main ones used, with
what they did looked up in the service. Everything goes in database 991, which is deleted at the end. Needs hnav and blood_navigator.

    screens.py [FOLDER]     FOLDER: where pictures go
"""
import os, sys, time
from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{HERE}/../blood_navigator/examples/test")
from screen import happ
from tour_test import Ui, views, visit
from service import Router

HNAV = os.path.expanduser("~/hero/bin/hnav")
HAPP = f"{HERE}/services/hero_db/happs2/db"
DB = 991
PICTURES = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ""


def call(domain, method, **req): return Router().call(domain, method, {"req": {"db": DB, **req}})


def fill():
    call("kvs", "redis_set", key="test:text", value="hello")
    call("kvs", "redis_hset", key="test:hash", field="name", value="Ann")
    for x in "abc":
        call("kvs", "redis_rpush", key="test:list", value=x)
        call("kvs", "redis_sadd", key="test:set", member=x)
    call("kvs", "redis_zadd", key="test:zset", members=[{"member": "low", "score": 1.0}, {"member": "high", "score": 9.5}])
    call("kvs", "stream_add", key="test:stream", fields={"event": "made"})
    call("ontologydb", "ontology_load_default", name="technology")
    ids = [call("graphdb", "graph_node_add", node_type="Person", properties=[{"key": "name", "value": n}])["node_id"] for n in ("Ann", "Bob", "Cy")]
    for a, b, source in ((0, 1, "keep"), (1, 2, "drop"), (0, 2, "drop")):
        call("graphdb", "graph_edge_add", **{"edge_type": "knows", "from": ids[a], "to": ids[b], "properties": [{"key": "source", "value": source}]})
    call("vectordb", "vector_create", name="test_index", dimensions=4, metric="cosine", ef_construction=0, ef_search=0)
    for i, v in enumerate(([0.1, 0.2, 0.3, 0.4], [0.9, 0.1, 0.0, 0.0], [0.0, 0.0, 1.0, 0.2])): call("vectordb", "vector_add", name="test_index", id=i + 1, vector=v)
    call("vectordb", "vector_build", name="test_index")
    return ids


def eventually(what, test, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if test(): return
        time.sleep(0.1)
    raise AssertionError(f"not in {seconds} s: {what}")


def button(words): return rf'^(\w+)\s+button "{words}'


def enter(s, field, text):
    s.click(rf'^(\w+)\s+text field "{field}')
    s.ui("ui_key", keys=["ctrl+a"])
    s.ui("ui_type", text=text)


def make_key(s):
    s.click(button('Create Key"'))
    enter(s, "e.g. my_profile:1", "test:made")
    enter(s, "Enter initial payload", "by the screen")
    s.click(button("Create string Key"))
    eventually("the key is there", lambda: call("kvs", "redis_get", key="test:made")["value"] == "by the screen")
    s.wait("by the screen", find="by the screen")


def score(s):
    s.wait("high", find="high")
    enter(s, "Member identifier", "middle")
    s.click(button("Upsert"))
    eventually("the member is there", lambda: call("kvs", "redis_zscore", key="test:zset", member="middle")["score"] == 1.0)
    s.wait("middle", find="middle")


def command(s):
    enter(s, "e.g. PING", "LRANGE test:list 0 -1")
    s.click(button("Execute"))
    s.wait(r"LRANGE test:list", find="LRANGE")
    s.wait(r'\bc\b.*', find="c")


def purge(s):
    """New in ours: edges by a property. The one that does not match stays."""
    s.click(button("Purge by Property"))
    enter(s, "e.g. likes", "knows")
    enter(s, "e.g. source", "source")
    enter(s, "e.g. import", "drop")
    s.click(button("Purge Matching Edges"))
    s.click(button('Purge Edges"'))
    eventually("one edge is left", lambda: call("graphdb", "graph_edge_count") == 1)
    assert call("graphdb", "graph_node_count") == 3


def near(s):
    s.click(button("Run k-NN Search"))
    s.wait(r"Find Similar", find="Find Similar")


def path(s):
    s.click(button("Compute Shortest Path"))
    s.wait(r"(?i)\bhop", find="op")


USES = [("keys", make_key), ("sets?key=test:zset&tab=zset", score), ("cli", command), ("graph_edges", purge), ("vector_search?name=test_index", near), ("graph_traversal", path)]


def use(one):
    page, how = one
    name = "test_db_" + how.__name__
    try:
        with Ui() as ui: happ(ui, HNAV, HAPP, name, page + ("&" if "?" in page else "?") + f"db={DB}", lambda s: (how(s), s.picture("used")), PICTURES)
    except Exception as e: return [f"{how.__name__}: {str(e)[:1500]}"]
    return []


KEYS = {"strings": "test:text", "hashes": "test:hash", "lists": "test:list", "sets": "test:set", "streams": "test:stream"}


def main():
    if PICTURES: os.makedirs(PICTURES, exist_ok=True)
    Router().call("kvs", "database_create", {"req": {"db": DB, "encrypted": False}})
    try:
        fill()
        a = Namespace(hnav=HNAV, pictures=PICTURES)
        look = lambda page: visit(HAPP, page, f"db={DB}" + (f"&key={KEYS[page]}" if page in KEYS else ""), a)
        with ThreadPoolExecutor(4) as pool:
            seen = list(pool.map(look, views(HAPP)))  # first only looking: then nothing changes under a page
            faults = [f"{page}: {f}" for _, page, fs in seen for f in fs] + sum(pool.map(use, USES), [])
    finally: Router().call("kvs", "database_delete", {"db": DB})
    for f in faults: print(f)
    print(f"{'FAILED' if faults else 'ok'}: {len(seen)} pages opened, {len(USES)} used, {len(faults)} faults")
    return 1 if faults else 0


if __name__ == "__main__": sys.exit(main())
