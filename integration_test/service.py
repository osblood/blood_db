"""The service as it runs on this Hero: its command line, its data over a stop, a restart and a kill, many callers at the
same time, and the server for Redis programs. Everything goes in database 990, which is deleted at the end."""
import http.client, json, os, pathlib, signal, socket, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERO = pathlib.Path.home() / "hero"
BIN = str(pathlib.Path(os.environ.get("PATH_BIN", HERO / "bin")) / "hdb")
SOCKETS = HERO / "var/sockets/local"
# After `make take-over` it runs under the name of the Rust one.
SERVICE = "hero_db" if (HERO / "var/blood_db/in_place").exists() else "blood_db"
SOCKET = SOCKETS / SERVICE / "rpc_bin.sock"
DB = 990


def run(*words, code=0):
    r = subprocess.run([BIN, *words], capture_output=True, text=True, timeout=60)
    assert r.returncode == code, f"hdb {' '.join(words)}: code {r.returncode}, not {code}: {r.stdout}{r.stderr}"
    return r.stdout.strip()


def one(*words, code=0):
    return run("-n", str(DB), *words, code=code)


class Router(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("x")

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(30)
        self.sock.connect(str(SOCKETS / "hero_router/rpc.sock"))

    def call(self, domain, method, params):
        self.request("POST", f"/local/{SERVICE}/api/{domain}/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), {"content-type": "application/json"})
        a = json.loads(self.getresponse().read())
        assert "result" in a, f"{method}: {a}"
        return a["result"]


def server_pid():
    out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", r"(^|/)hdb --server"], capture_output=True, text=True).stdout.split()
    out = [p for p in out if os.readlink(f"/proc/{p}/ns/pid") == os.readlink("/proc/self/ns/pid")]  # not those in containers
    assert len(out) == 1, f"one server, not {out}"
    return int(out[0])


def until(what, test, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if test():
                return
        except (AssertionError, OSError, http.client.HTTPException, ValueError):
            pass
        time.sleep(0.05)
    raise AssertionError(f"not in {seconds} s: {what}")


def command_line():
    run("--status")
    run("--nonsense", code=2)
    assert one("SET", "test_a", "1") == "OK" and one("GET", "test_a") == '"1"'
    one("INCRBY", "test_a", "x", code=1)
    assert "hdb" in run("--help")


def fill():
    r = Router()
    db = {"db": DB}
    for i in range(300):
        r.call("kvs", "redis_set", {"req": {**db, "key": f"test_{i}", "value": f"v{i}"}})
    a = r.call("graphdb", "graph_node_add", {"req": {**db, "node_type": "t", "properties": [{"key": "n", "value": "1"}]}})["node_id"]
    b = r.call("graphdb", "graph_node_add", {"req": {**db, "node_type": "t", "properties": []}})["node_id"]
    r.call("graphdb", "graph_edge_add", {"req": {**db, "edge_type": "e", "from": a, "to": b, "properties": []}})
    r.call("vectordb", "vector_create", {"req": {**db, "name": "test_v", "dimensions": 4, "metric": "euclidean", "ef_construction": 0, "ef_search": 0}})
    r.call("vectordb", "vector_add_multi", {"req": {**db, "name": "test_v", "items": [{"id": i, "vector": [i, 0, 0, 1]} for i in range(200)]}})
    r.call("vectordb", "vector_build", {"req": {**db, "name": "test_v"}})
    r.call("ontologydb", "ontology_load_default", {"req": {**db, "name": "people"}})


def whole():
    """Is all of [[fill]] there?"""
    r = Router()
    db = {"db": DB}
    assert r.call("kvs", "redis_get", {"req": {**db, "key": "test_299"}})["value"] == "v299"
    assert r.call("kvs", "redis_dbsize", {"req": db}) >= 300
    assert r.call("graphdb", "graph_neighbors", {"req": {**db, "node_id": 1, "direction": "out"}})["node_ids"] == [2]
    hits = r.call("vectordb", "vector_search", {"req": {**db, "name": "test_v", "vector": [50.2, 0, 0, 1], "k": 3, "ef_search": 0}})["results"]
    assert [h["id"] for h in hits] == [50, 51, 49], hits
    assert "people" in r.call("ontologydb", "ontology_list", {"req": db})["ontologies"]


def stop_and_start():
    run("--restart")
    until("it answers after a restart", lambda: whole() is None)
    run("--stop")
    assert not SOCKET.exists(), "a stopped server left its socket"
    run("--status", code=3)
    run("--start")
    until("it answers after a start", lambda: whole() is None)


def killed():
    """What was answered more than the window of 100 ms ago is there after a kill -9; hero_proc starts it again."""
    one("SET", "test_before", "kept")
    time.sleep(0.4)
    old = server_pid()
    os.kill(old, signal.SIGKILL)
    until("hero_proc starts it again", lambda: server_pid() != old and whole() is None)
    assert one("GET", "test_before") == '"kept"'


def shut_down():
    old = server_pid()
    Router().call("system", "server_shutdown", {})
    until("it is back after server_shutdown", lambda: server_pid() != old and whole() is None)


def many():
    """32 callers add to the same number, list and hash: nothing is lost."""
    one("DEL", "test_n", "test_l", "test_h")

    def work(who):
        r = Router()
        for i in range(100):
            r.call("kvs", "redis_incr", {"req": {"db": DB, "key": "test_n"}})
            r.call("kvs", "redis_rpush", {"req": {"db": DB, "key": "test_l", "value": f"{who}-{i}"}})
            r.call("kvs", "redis_hset", {"req": {"db": DB, "key": "test_h", "field": f"{who}-{i}", "value": "x"}})

    with ThreadPoolExecutor(32) as pool:
        list(pool.map(work, range(32)))
    assert one("GET", "test_n") == '"3200"'
    r = Router()
    items = r.call("kvs", "redis_lrange", {"req": {"db": DB, "key": "test_l", "start": 0, "stop": -1}})["values"]
    assert len(items) == len(set(items)) == 3200
    for who in range(32):  # of one caller, in its order
        assert [x for x in items if x.startswith(f"{who}-")] == [f"{who}-{i}" for i in range(100)]
    assert r.call("kvs", "redis_hlen", {"req": {"db": DB, "key": "test_h"}}) == 3200


def redis():
    sock = SOCKETS / "blood_db_redis/resp.sock"
    p = subprocess.Popen([BIN, "--redis", "--no-tcp", "--max-connections=40"], stderr=subprocess.PIPE)
    try:
        until("the Redis server listens", sock.exists)

        def ask(text, s=None):
            s = s or dial()
            s.sendall(text)
            return s.recv(65536)

        def dial():
            s = socket.socket(socket.AF_UNIX)
            s.settimeout(20)
            s.connect(str(sock))
            return s

        s = dial()
        assert ask(b"SELECT %d\r\n" % DB, s) == b"+OK\r\n"
        assert ask(b"GET test_a\r\n", s) == b"$1\r\n1\r\n"
        # A request in pieces.
        s.sendall(b"*2\r\n$3\r\nGE")
        time.sleep(0.05)
        assert ask(b"T\r\n$6\r\ntest_a\r\n", s) == b"$1\r\n1\r\n"
        big = b"x" * 1_500_000
        s.sendall(b"*3\r\n$3\r\nSET\r\n$8\r\ntest_big\r\n$%d\r\n%s\r\n*2\r\n$3\r\nGET\r\n$8\r\ntest_big\r\n" % (len(big), big))
        got = b""
        while len(got) < 5 + 10 + len(big) + 2:
            got += s.recv(1 << 20)
        assert got == b"+OK\r\n$1500000\r\n" + big + b"\r\n"
        s.sendall(b"*3\r\n$3\r\nSET\r\n$8\r\ntest_big\r\n$3000000\r\n" + b"x" * 3_000_000 + b"\r\n")
        assert s.recv(200).startswith(b"-ERR command is too large")

        def busy(who):
            s = dial()
            ask(b"SELECT %d\r\n" % DB, s)
            for _ in range(200):
                assert ask(b"INCR test_r\r\n", s).startswith(b":")

        with ThreadPoolExecutor(32) as pool:
            list(pool.map(busy, range(32)))
        assert one("GET", "test_r") == '"6400"'
        # More than the 40 that may be: they wait, and come in when others go.
        open_ones = [dial() for _ in range(39)]
        for x in open_ones:
            assert ask(b"PING\r\n", x) == b"+PONG\r\n"
        late = dial()
        late.sendall(b"PING\r\n")
        late.settimeout(0.5)
        try:
            late.recv(10)
            raise AssertionError("a connection above the limit was answered")
        except TimeoutError:
            pass
        open_ones.pop().close()
        late.settimeout(10)
        assert late.recv(10) == b"+PONG\r\n"
        # The service goes away and comes back: the same connection goes on.
        run("--restart")
        until("the Redis server finds the service again", lambda: ask(b"GET test_a\r\n", s) == b"$1\r\n1\r\n")
    finally:
        p.send_signal(signal.SIGTERM)
        p.wait(10)
    assert not sock.exists(), "a stopped Redis server left its socket"


def main():
    assert not (SOCKETS / "blood_db_redis/resp.sock").exists(), "a Redis server runs already: stop it first"
    if DB in [d["number"] for d in Router().call("kvs", "database_list", {})["databases"]]:
        sys.exit(f"database {DB} is there already: of a run that broke off? Look at it, and delete it")
    try:
        for step in (command_line, fill, whole, stop_and_start, killed, shut_down, many, redis):
            t = time.time()
            step()
            print(f"  good: {step.__name__} ({time.time() - t:.1f} s)", flush=True)
    finally:
        until("the test database is deleted", lambda: Router().call("kvs", "database_delete", {"db": DB}))
    print("all good")


if __name__ == "__main__":
    main()
