"""Runs in a container: sends the calls of calls.json to hero_router and the bytes of wire.json to the Redis server, and
prints the answers as JSON lines. Usage: driver.py SERVICE REDIS_SOCKET FOLDER"""
import http.client, json, os, socket, sys, threading, time

service, redis, folder = sys.argv[1:4]
router = os.path.expanduser("~/hero/var/sockets/local/hero_router/rpc.sock")


class Unix(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(30)
        self.sock.connect(router)


line = Unix("x")
for domain, method, params in json.load(open(f"{folder}/calls.json")):
    if domain == "sleep":
        time.sleep(params)
        print(json.dumps("slept"))
        continue
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    line.request("POST", f"/local/{service}/api/{domain}/rpc", body, {"content-type": "application/json"})
    answer = json.loads(line.getresponse().read())
    print(json.dumps(answer["result"] if "result" in answer else {"error": [answer["error"]["code"], answer["error"]["message"]]}))

for sent in json.load(open(f"{folder}/wire.json")):
    s = socket.socket(socket.AF_UNIX)
    s.connect(redis)
    s.settimeout(20)

    def send():
        try:
            s.sendall(sent.encode("latin1"))
            s.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    threading.Thread(target=send, daemon=True).start()
    got = b""
    try:
        while part := s.recv(65536):
            got += part
    except TimeoutError:
        got += b"<no end>"
    except ConnectionResetError:
        got += b"<reset>"
    print(json.dumps(got.decode("latin1")))
