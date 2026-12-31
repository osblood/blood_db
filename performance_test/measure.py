#!/usr/bin/env python3
"""hero_db (Rust) beside blood_db: each in a container with hero_router, pinned to the same processors, the same data and the
same calls, measured one after the other in the order Rust, Blood, Blood, Rust. Writes target/performance.json."""
import json, os, statistics, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "compatibility_test"))
from box import Box, REPO, RUST

DATABASE, FRONT, LOAD = "2,3,10,11", "5,7,13,15", "6,14"
SECONDS = 1
KVS, GRAPH, VECTOR = "kvs", "graphdb", "vectordb"
QUERY = []
# name, domain, method, request, connections
HTTP = [
    ("JSON get", KVS, "redis_get", {"key": "key:@@@@@"}, 1),
    ("JSON get", KVS, "redis_get", {"key": "key:@@@@@"}, 32),
    ("JSON set", KVS, "redis_set", {"key": "new:@@@@@", "value": "x" * 60}, 32),
    ("JSON hash field", KVS, "redis_hget", {"key": "hash", "field": "f@@@@"}, 32),
    ("JSON neighbours in the graph", GRAPH, "graph_neighbors", {"node_id": "1@@@", "direction": "both"}, 32),
    ("JSON walk of 3 steps in the graph", GRAPH, "graph_traverse", {"node_id": "1@@@", "direction": "out", "depth": 3}, 8),
    ("JSON nearest 10 vectors", VECTOR, "vector_search", {"name": "v", "vector": QUERY, "k": 10, "ef_search": 0}, 8),
]
# name, command, connections, pipeline
RESP = [
    ("Redis GET", "GET key:@@@@@", 1, 1),
    ("Redis GET", "GET key:@@@@@", 32, 1),
    ("Redis SET", "SET new:@@@@@ xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", 32, 1),
    ("Redis GET, 16 in one go", "GET key:@@@@@", 8, 16),
    ("Redis INCR", "INCR n:@@@", 32, 1),
    ("Redis ZADD", "ZADD zset @@@@ m@@@@", 32, 1),
    ("Redis ZRANGE of 20", "ZRANGE zset 5000 5019", 32, 1),
    ("Redis LPUSH", "LPUSH queue:@@ xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", 32, 1),
    ("Redis XADD", "XADD stream:@@ * field value@@@@", 32, 1),
]
# On the server itself, by perf_batch_db: no socket and no JSON for each command.
ENGINE = [
    ("engine GET", [f"GET key:{i * 7919 % 100000:05}" for i in range(20000)]),
    ("engine SET", [f"SET e:{i * 7919 % 100000:05} {'x' * 60}" for i in range(3000)]),
    ("engine HGET", [f"HGET hash f{i * 7919 % 10000:04}" for i in range(20000)]),
    ("engine ZADD", [f"ZADD zset {i * 31 % 10000} m{i * 7919 % 10000:04}" for i in range(3000)]),
]


class Run(Box):
    def __init__(self, who):
        (REPO / "target/performance").mkdir(parents=True, exist_ok=True)
        super().__init__(who, "performance", [REPO / "target/performance/load", HERE / "worker.py"])
        self.redis = f"taskset -c {FRONT} " + self.redis
        self.out = {}

    def ticks(self):
        f = self.sh(f"cat /proc/{self.pid}/stat").rsplit(")", 1)[1].split()
        return (int(f[11]) + int(f[12])) * 10

    def memory(self):
        s = self.sh(f"cat /proc/{self.pid}/smaps_rollup")
        kb = lambda k: int(s.split(k + ":", 1)[1].split()[0])
        return {"own_mb": round(kb("Private_Dirty") / 1024, 1), "resident_mb": round(kb("Rss") / 1024, 1)}

    def ready(self):
        self.start(on=DATABASE, router_on=FRONT)
        self.out["memory, empty"] = self.memory()
        self.out["fill"] = json.loads(self.sh(f"taskset -c {LOAD} python3 /opt/box/worker.py {self.service} fill", timeout=500))
        time.sleep(1)
        self.out["memory, filled"] = self.memory()
        self.out["disk_mb"] = round(int(self.sh(f"du -sk --apparent-size ~/hero/var/{self.service} | cut -f1")) / 1024, 1)
        self.out["disk_used_mb"] = round(int(self.sh(f"du -sk ~/hero/var/{self.service} | cut -f1")) / 1024, 1)

    def cases(self):
        out = {}
        for name, domain, method, req, conns in HTTP:
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {"req": {"db": 1, **req}}}).replace('"1@@@"', "1@@@")
            out[f"{name} ×{conns}"] = self.load(f"{self.sockets}/hero_router/rpc.sock http /local/{self.service}/api/{domain}/rpc '{body}' {conns} {SECONDS}")
        for name, command, conns, line in RESP:
            out[f"{name} ×{conns}"] = self.load(f"{self.redis_socket} resp 1 '{command}' {conns} {SECONDS} {line}")
        for name, commands in ENGINE:
            (self.folder / "batch.json").write_text(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "perf_batch_db", "params": {"req": {"db": 1, "commands": commands}}}))
            before = self.ticks()
            r = json.loads(self.sh(f"curl -s --unix-socket {self.sockets}/hero_router/rpc.sock http://x/local/{self.service}/api/system/rpc -H 'content-type: application/json' --data-binary @/opt/box/batch.json"))["result"]
            out[name] = {"per_second": r["count"] * 1000 / max(r["total_ms"], 1), "p50_us": None, "p99_us": None, "wrong": r["errors"], "broken": 0, "cpu_us": (self.ticks() - before) * 1000 / r["count"]}
        return out

    def load(self, args):
        ticks = f"sed 's/.*) //' /proc/{self.pid}/stat | cut -d' ' -f12,13"
        a, line, b = self.sh(f"{ticks}; taskset -c {LOAD} load {args} 2> load.err; {ticks}").strip().split("\n")
        r = json.loads(line)
        r["cpu_us"] = (sum(map(int, b.split())) - sum(map(int, a.split()))) * 10 * 1000 / max(1, (r["good"] + r["wrong"]) * (SECONDS + 0.2) / SECONDS)
        if r["wrong"] or r["broken"]:
            r["sample"] = self.sh("cat load.err")[:300]
        return r

    def again(self):
        """How long a start takes with this data, until the first answer."""
        self.sh(f"pkill -TERM -o -f '^{self.server}'; while kill -0 {self.pid} 2>/dev/null; do sleep 0.02; done")
        ask = f"curl -s --unix-socket {self.sockets}/hero_router/rpc.sock http://x/local/{self.service}/api/kvs/rpc -H 'content-type: application/json' -d '" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "redis_get", "params": {"req": {"db": 1, "key": "key:00001"}}}) + "'"
        self.out["start_ms"] = int(self.sh(f"T=$(date +%s%N); taskset -c {DATABASE} setsid {self.server} > db2.log 2>&1 < /dev/null & T=$(date +%s%N); until {ask} | grep -q 'value of'; do sleep 0.005; done; echo $(( ($(date +%s%N) - T) / 1000000 ))"))


def main():
    (REPO / "target/performance").mkdir(parents=True, exist_ok=True)
    subprocess.run(["cc", "-O2", "-pthread", str(HERE / "load.c"), "-o", str(REPO / "target/performance/load")], check=True)
    began = os.getloadavg()[0]
    boxes = {w: Run(w) for w in ("rust", "blood")}
    out = {"cases": {}, "other": {}, "program_mb": {"rust": round((RUST / "hero_db").stat().st_size / 1e6, 1), "blood": round((REPO / "target/hdb").stat().st_size / 1e6, 1)}}
    try:
        for b in boxes.values():  # not together: they have the same processors
            b.ready()
            print(b.who, json.dumps(b.out), flush=True)
        with ThreadPoolExecutor(2) as pool:
            for b, r in zip(boxes.values(), pool.map(lambda b: json.loads(b.sh(f"python3 /opt/box/worker.py {b.service} recall", timeout=300)), boxes.values())):
                QUERY[:] = r.pop("query")
                b.out["recall"] = r
        for who in ("rust", "blood", "blood", "rust"):
            t = time.time()
            for name, r in boxes[who].cases().items():
                out["cases"].setdefault(name, {}).setdefault(who, []).append(r)
            print(who, "measured", round(time.time() - t), "s", flush=True)
        for b in boxes.values():
            b.out["memory, after the load"] = b.memory()
            b.again()
            out["other"][b.who] = b.out
    finally:
        for b in boxes.values():
            b.end()
    out["load_of_the_machine"] = [round(began, 1), round(os.getloadavg()[0], 1)]
    (REPO / "target/performance.json").write_text(json.dumps(out, indent=1))
    middle = lambda rows, k: statistics.median(r[k] for r in rows)
    print("| Case | a second: Rust | Blood | | CPU µs: Rust | Blood | p50 ms: Rust | Blood | p99 ms: Rust | Blood |\n|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|")
    for name, by in out["cases"].items():
        n = {w: middle(by[w], "per_second") for w in boxes}
        cells = [f"{n[w]:,.0f}" for w in boxes] + [f"{n['blood'] / max(n['rust'], 1):.1f}×"] + [f"{middle(by[w], 'cpu_us'):.0f}" for w in boxes]
        cells += [f"{middle(by[w], k) / 1000:.2f}" if by[w][0][k] is not None else "" for k in ("p50_us", "p99_us") for w in boxes]
        print(f"| {name} | " + " | ".join(cells) + " |")
        for w in boxes:
            for r in by[w]:
                if r["wrong"] or r["broken"]:
                    print("    WRONG", w, r["wrong"], r["broken"], r.get("sample", ""))
    print(json.dumps(out["other"], indent=1), out["program_mb"], out["load_of_the_machine"])


if __name__ == "__main__":
    main()
