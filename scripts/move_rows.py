#!/usr/bin/env python3
"""Copies all rows of one database service to another, through hero_router: move_rows.py FROM TO [--over] [NUMBER ..]
It only reads FROM. A database in TO that holds keys already is left alone; with --over it becomes as the one in FROM. Afterwards every key is read back and compared.
Exit code 0: everything is there and the same."""
import http.client, json, struct, sys

source, to, over, only = sys.argv[1], sys.argv[2], "--over" in sys.argv, [int(n) for n in sys.argv[3:] if n != "--over"]
line = http.client.HTTPConnection("127.0.0.1", 9988, timeout=60)


def call(service, method, params):
    line.request("POST", f"/local/{service}/api/kvs/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), {"Content-Type": "application/json"})
    answer = json.loads(line.getresponse().read())
    if "error" in answer:
        raise RuntimeError(f"{service} {method}: {answer['error']['message']}")
    return answer["result"]


def read(b, i):
    """One answer as lib/reply/reply.blood writes it, from place i: what it is, and the place after it."""
    kind, i = b[i], i + 1
    if kind in (5, 7, 9):
        return None, i
    if kind in (3, 10):
        return struct.unpack_from("<q" if kind == 3 else "<d", b, i)[0], i + 8
    n, i = struct.unpack_from("<I", b, i)[0], i + 4
    if kind in (1, 2):
        raise RuntimeError(b[i:i + n].decode())
    if kind in (0, 4):
        return b[i:i + n], i + n
    if kind not in (6, 8):
        raise RuntimeError(f"unknown answer {kind}")
    out = []
    for _ in range(n * (2 if kind == 8 else 1)):
        one, i = read(b, i)
        out.append(one)
    return out, i


def do(service, db, *words):
    raw = [list(w if isinstance(w, bytes) else str(w).encode()) for w in words]
    return read(bytes(call(service, "command_exec", {"req": {"db": db, "argv": raw}})["reply"]), 0)[0]


def value(service, db, key, kind):
    """All of one key, in an order that does not depend on the service."""
    if kind == b"string":
        return do(service, db, "GET", key)
    if kind == b"hash":
        flat = do(service, db, "HGETALL", key)
        return sorted(zip(flat[::2], flat[1::2]))
    if kind == b"set":
        return sorted(do(service, db, "SMEMBERS", key))
    if kind == b"list":
        return do(service, db, "LRANGE", key, 0, -1)
    if kind == b"zset":
        flat = do(service, db, "ZRANGE", key, 0, -1, "WITHSCORES")
        return sorted(zip(flat[::2], (float(x) for x in flat[1::2])))
    if kind == b"stream":
        return do(service, db, "XRANGE", key, "-", "+")
    raise RuntimeError(f"cannot copy a {kind.decode()}")


def parts(items, most=500):
    for i in range(0, len(items), most):
        yield items[i:i + most]


def write(db, key, kind, v):
    if kind == b"string":
        do(to, db, "SET", key, v)
    elif kind == b"stream":
        for at, fields in v:
            do(to, db, "XADD", key, at, *fields)
    else:
        word = {b"hash": "HSET", b"set": "SADD", b"list": "RPUSH", b"zset": "ZADD"}[kind]
        for some in parts(v):
            flat = some if kind in (b"set", b"list") else [x for a, b in some for x in ((a, b) if kind == b"hash" else (repr(b), a))]
            do(to, db, word, key, *flat)


bad = 0
there = {d["number"] for d in call(to, "database_list", {})["databases"]}
for d in call(source, "database_list", {})["databases"]:
    n = d["number"]
    if only and n not in only:
        continue
    keys = do(source, n, "KEYS", "*")
    if not keys and not d["name"]:
        continue
    had = set(do(to, n, "KEYS", "*")) if n in there else set()
    if had and not over:
        print(f"database {n}: holds keys already in {to}: left alone")
        bad += 1
        continue
    if n not in there:
        call(to, "database_create", {"req": {"db": n}})
    for key in had - set(keys):
        do(to, n, "DEL", key)
    wrong, gone = [], 0
    for key in keys:
        try:
            kind, left = do(source, n, "TYPE", key), do(source, n, "PTTL", key)
            if kind == b"none":  # its time was over in the meantime
                gone += 1
                continue
            v = value(source, n, key, kind)
            if key in had:
                if do(to, n, "TYPE", key) == kind and value(to, n, key, kind) == v and left <= 0 and do(to, n, "PTTL", key) <= 0:
                    continue
                do(to, n, "DEL", key)
            write(n, key, kind, v)
            if left > 0:
                do(to, n, "PEXPIRE", key, left)
            if do(to, n, "TYPE", key) != kind or value(to, n, key, kind) != v or (do(to, n, "PTTL", key) > 0) != (left > 0):
                wrong.append((key, "not the same afterwards"))
        except RuntimeError as e:
            wrong.append((key, str(e)))
    bad += len(wrong)
    print(f"database {n}: {len(keys)} keys, {len(wrong)} not right, {gone} gone meanwhile")
    for key, why in wrong[:5]:
        print(f"  {key[:60]!r}: {why}")
sys.exit(1 if bad else 0)
