"""Random commands on few keys, so that types, lengths and expiries meet. The same seed gives the same list."""
import random


def commands(seed, count):
    r = random.Random(seed)
    key = lambda: r.choice(["a", "b", "c", "d", "e"]) + r.choice(["", "", ":1", ":2"])
    val = lambda: r.choice(["x", "y", "zz", "", "1", "-7", "2.5", "long" * r.randint(1, 90)])
    mem = lambda: "m%d" % r.randint(0, 30)
    num = lambda: str(r.randint(-6, 12))
    score = lambda: r.choice(["1", "2", "2.5", "-3", "0", "1e5", "(2", "inf", "-inf"])
    plain = lambda: r.choice(["1", "2", "2.5", "-3", "0", "1e5", "0.1"])
    many = lambda f, n=4: [f() for _ in range(r.randint(1, n))]
    shapes = [
        lambda: ["SET", key(), val()], lambda: ["GET", key()], lambda: ["APPEND", key(), val()], lambda: ["INCRBY", key(), num()], lambda: ["INCRBYFLOAT", key(), plain()], lambda: ["GETRANGE", key(), num(), num()], lambda: ["SETRANGE", key(), str(r.randint(0, 9)), val()],
        lambda: ["DEL", *many(key, 2)], lambda: ["EXISTS", *many(key)], lambda: ["TYPE", key()], lambda: ["EXPIRE", key(), "1000"], lambda: ["PERSIST", key()], lambda: ["MSET", *[x for _ in range(2) for x in (key(), val())]], lambda: ["MGET", *many(key)], lambda: ["SETNX", key(), val()], lambda: ["DBSIZE"], lambda: ["KEYS", r.choice(["*", "a*", "?:1"])],
        lambda: ["HSET", key(), *[x for _ in range(2) for x in (mem(), val())]], lambda: ["HGET", key(), mem()], lambda: ["HDEL", key(), *many(mem)], lambda: ["HGETALL", key()], lambda: ["HLEN", key()], lambda: ["HINCRBY", key(), mem(), num()], lambda: ["HMGET", key(), *many(mem)], lambda: ["HSETNX", key(), mem(), val()],
        lambda: ["LPUSH", key(), *many(val)], lambda: ["RPUSH", key(), *many(val)], lambda: ["LPOP", key()], lambda: ["RPOP", key(), str(r.randint(0, 3))], lambda: ["LRANGE", key(), num(), num()], lambda: ["LTRIM", key(), num(), num()], lambda: ["LREM", key(), str(r.randint(-2, 2)), val()], lambda: ["LINSERT", key(), r.choice(["BEFORE", "AFTER"]), val(), val()], lambda: ["LSET", key(), num(), val()], lambda: ["LINDEX", key(), num()], lambda: ["RPOPLPUSH", key(), key()], lambda: ["LPOS", key(), val(), "COUNT", "0"], lambda: ["LLEN", key()],
        lambda: ["SADD", key(), *many(mem, 8)], lambda: ["SREM", key(), *many(mem, 8)], lambda: ["SMEMBERS", key()], lambda: ["SINTER", key(), key()], lambda: ["SUNIONSTORE", key(), key(), key()], lambda: ["SDIFFSTORE", key(), key(), key()], lambda: ["SINTERCARD", "2", key(), key()], lambda: ["SMOVE", key(), key(), mem()], lambda: ["SCARD", key()],
        lambda: ["ZADD", key(), *[x for _ in range(3) for x in (plain(), mem())]], lambda: ["ZADD", key(), r.choice(["NX", "XX", "GT", "LT", "CH"]), plain(), mem()], lambda: ["ZREM", key(), *many(mem, 6)], lambda: ["ZRANGE", key(), num(), num(), "WITHSCORES"], lambda: ["ZRANGEBYSCORE", key(), score(), score()], lambda: ["ZREMRANGEBYSCORE", key(), score(), score()], lambda: ["ZREMRANGEBYRANK", key(), num(), num()], lambda: ["ZINCRBY", key(), plain(), mem()], lambda: ["ZRANK", key(), mem()], lambda: ["ZREVRANGE", key(), num(), num()], lambda: ["ZPOPMIN", key(), str(r.randint(0, 2))], lambda: ["ZCOUNT", key(), score(), score()], lambda: ["ZCARD", key()],
        lambda: ["XADD", key(), "%d-%d" % (r.randint(1, 60), r.randint(0, 3)), mem(), val()], lambda: ["XRANGE", key(), "-", "+", "COUNT", str(r.randint(1, 5))], lambda: ["XTRIM", key(), "MAXLEN", str(r.randint(0, 6))], lambda: ["XDEL", key(), "%d-%d" % (r.randint(1, 60), r.randint(0, 3))], lambda: ["XLEN", key()], lambda: ["XREVRANGE", key(), "+", "-", "COUNT", "3"],
    ]
    for i in range(count):
        yield ["FLUSHDB"] if i % 700 == 699 else r.choice(shapes)()
