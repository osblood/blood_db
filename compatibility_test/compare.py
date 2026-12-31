#!/usr/bin/env python3
"""The same calls to hero_db (Rust) and blood_db, each in a container with a small Hero of its own: the five domains as JSON
through hero_router, and commands in the protocol of Redis. Prints where the answers differ, and which differences we chose.
    compare.py [--random COMMANDS] [--all]      --all also shows the differences that we chose"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor

import calls, random_commands, resp
from box import Box, REPO

HERE = REPO / "compatibility_test"
WORK = REPO / "target/compatibility"
# In these the order means nothing.
SORTED = {"KEYS", "SCAN", "SMEMBERS", "SINTER", "SUNION", "SDIFF", "HKEYS", "HVALS", "SSCAN", "HSCAN", "SPOP", "SRANDMEMBER", "HRANDFIELD", "VLIST", "VECTOR.LIST", "GRAPH.ONTOLOGY.LIST",
          "redis_keys", "redis_scan", "redis_smembers", "redis_sunion", "redis_sinter", "redis_sdiff", "redis_hkeys", "redis_hvals", "ontology_list", "vector_list"}
# Different on purpose, or by chance: a word of the call, and why. See the README.
CHOSEN = json.load(open(HERE / "chosen.json"))


def order(x):
    return sorted((order(i) for i in x), key=json.dumps) if isinstance(x, list) else {k: order(v) for k, v in x.items()} if isinstance(x, dict) else x


def no_clock(x):
    return {k: "a time" if k == "_created" else no_clock(v) for k, v in x.items()} if isinstance(x, dict) else [no_clock(i) for i in x] if isinstance(x, list) else x


def pairs(x):
    return [list(p) for p in zip(x[::2], x[1::2])] if isinstance(x, list) else x


def loose(name, x):
    """Without what is chance: the order in a map of Rust, and the clock."""
    if name in ("GRAPH.NODE.GET", "GRAPH.EDGE.GET") and isinstance(x, list):
        x = dict(pairs(x))
    if name in ("GRAPH.NODE.SCAN", "GRAPH.EDGE.SCAN") and isinstance(x, list):
        x = [x[0], [[row[0], dict(pairs(row[1:]))] for row in x[1]]]
    if name == "stream_info" and "info" in x:
        return order(json.loads(x["info"]))
    if name in ("EXPIRETIME", "PEXPIRETIME") and isinstance(x, int) and x < 9e10 or name == "PEXPIRETIME" and isinstance(x, int) and x < 9e13:
        x = "a time"
    if name in SORTED or name == "HGETALL":
        x = order(pairs(x) if name == "HGETALL" else x)
    return no_clock(x)


def difference(a, b, at=""):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return [] if a == b or abs(a - b) <= 1e-5 * max(1, abs(a)) and isinstance(a, float) else [f"{at}: rust {a} | blood {b}"]
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        return [d for k in a for d in difference(a[k], b[k], f"{at}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i in range(len(a)) for d in difference(a[i], b[i], f"{at}[{i}]")]
    if isinstance(a, str) and isinstance(b, str) and a != b and a[:1] in "[{":  # JSON in a text
        try:
            return difference(json.loads(a), json.loads(b), at + "(text)")
        except ValueError:
            pass
    return [] if a == b else [f"{at}: rust {json.dumps(a)[:240]} | blood {json.dumps(b)[:240]}"]


def groups():
    out, name = {}, ""
    for line in open(HERE / "commands.txt"):
        line = line.rstrip("\n")
        if line.startswith("== "):
            name = line[3:]
            out[name] = ["SELECT 1", "FLUSHDB", "GRAPH.CLEAR"]
        elif line and not line.startswith("#"):
            out[name].append(line)
    return out


def main():
    count = int(sys.argv[sys.argv.index("--random") + 1]) if "--random" in sys.argv else 20000
    WORK.mkdir(parents=True, exist_ok=True)
    rpc, wire = list(calls.all_calls()), groups()
    for part in range(count // 5000):  # Rust answers a connection only when it has done all that is waiting there
        wire[f"random {part}"] = [["SELECT", "1"], ["FLUSHDB"]] + list(random_commands.commands(part, 5000))
    broken = ["*x\r\n", "*1\r\n$4\r\nPING\r\n*1\r\n$-5\r\n", "PING\r\nPING a\r\n", "*-1\r\nPING\r\n", "+OK\r\nPING\r\n", "*1\r\n:5\r\nPING\r\n", "*1\r\n$4\r\nPINGxx", "*0\r\n\r\nPING\r\n", "SET a \"b c\"\r\nGET a\r\n", "HELLO 3\r\nGET none\r\nHGETALL none\r\nZSCORE none a\r\n"]

    def one(who):
        b = Box(who, "compatibility", [HERE / "driver.py"])
        try:
            (b.folder / "calls.json").write_text(json.dumps(rpc))
            (b.folder / "wire.json").write_text(json.dumps([b"".join(map(resp.command, g)).decode("latin1") for g in wire.values()] + broken))
            b.start()
            lines = b.sh(f"python3 /opt/box/driver.py {b.service} {b.redis_socket} /opt/box 2>&1", timeout=400).splitlines()
            (WORK / f"{who}.jsonl").write_text("\n".join(lines))
            (WORK / f"{who}.log").write_text(b.sh("cat db.log redis.log"))
            return [json.loads(x) for x in lines]
        finally:
            b.end()

    with ThreadPoolExecutor(2) as pool:
        rust, blood = pool.map(one, ("rust", "blood"))
    seen, wrong, chosen = 0, 0, {}

    def look(where, name, call, a, b):
        nonlocal seen, wrong
        seen += 1
        diff = difference(loose(name, a), loose(name, b))
        if name in ("TTL", "PTTL", "redis_ttl") and isinstance(a, int) and isinstance(b, int) and a > 0 and abs(a - b) <= (3000 if name == "PTTL" else 3):
            diff = []
        if not diff:
            return
        text = f"{where} {call}"
        for word, why in CHOSEN:
            if re.search(word, text):
                chosen[why] = chosen.get(why, 0) + 1
                if "--all" in sys.argv:
                    print("chosen", text[:160], *diff[:2], sep="\n   ")
                return
        wrong += 1
        if wrong <= 150:
            print(text[:200], *diff[:4], sep="\n   ")

    for (domain, method, params), a, b in zip(rpc, rust, blood):
        look(domain, method, f"{method} {json.dumps(params)}", a, b)
    for (name, lines), a, b in zip(wire.items(), rust[len(rpc):], blood[len(rpc):]):
        a, b = resp.answers(a.encode("latin1")), resp.answers(b.encode("latin1"))
        if len(a) != len(lines) or len(b) != len(lines):
            wrong += 1
            print(f"{name}: {len(lines)} commands, rust answered {len(a)}, blood {len(b)}", a[-1:], b[-1:])
        for line, x, y in zip(lines, a, b):
            words = line.split() if isinstance(line, str) else line
            look(name, words[0].upper(), line if isinstance(line, str) else " ".join(line), x, y)
    for text, a, b in zip(broken, rust[len(rpc) + len(wire):], blood[len(rpc) + len(wire):]):
        look("bytes", "", repr(text), a, b)
    print(f"{seen} answers compared: {wrong} differ, and {sum(chosen.values())} by choice")
    for why, n in chosen.items():
        print(f"  {n:4} {why}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
