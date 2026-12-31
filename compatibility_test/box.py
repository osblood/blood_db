"""A container with a small Hero in it: hero_router and one of the two databases."""
import os, pathlib, subprocess

REPO = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("PATH_BIN", pathlib.Path.home() / "hero/bin"))
# Built with: lab_rust build . --release --package hero_db_server,hero_db_redis, in the repo hero_db.
RUST = pathlib.Path(os.environ.get("RUST_HERO_DB", pathlib.Path.home() / "hero/build/target/linux-x86_64/release"))
IMAGE = "localhost/test_blood_proxy_python:1"
SERVERS = {
    "rust": ("hero_db", "hero_db --server", "hero_db_redis --server", "hero_db_redis"),
    "blood": ("blood_db", "hdb --server", "hdb --redis", "blood_db_redis"),
}


class Box:
    def __init__(self, who, name, extra=()):
        self.who, self.name = who, f"test_blood_db_{name}_{who}"
        self.service, self.server, self.redis, redis_name = SERVERS[who]
        self.sockets = "/root/hero/var/sockets/local"
        self.redis_socket = f"{self.sockets}/{redis_name}/resp.sock"
        self.folder = REPO / "target" / name / who
        subprocess.run(["podman", "rm", "-f", "-t", "0", self.name], capture_output=True)
        self.folder.mkdir(parents=True, exist_ok=True)
        files = [BIN / "hero_router"] + ([RUST / "hero_db", RUST / "hero_db_redis"] if who == "rust" else [REPO / "target/hdb"]) + list(extra)
        for f in files:
            subprocess.run(["cp", str(f), str(self.folder / f.name)], check=True)
        subprocess.run(["podman", "run", "-d", "--rm", "--init", "--name", self.name, "--network", "none", "--memory", "8g", "-v", f"{self.folder}:/opt/box:ro",
                        "--entrypoint", "sleep", IMAGE, "3600"], check=True, capture_output=True)

    def sh(self, script, ok=True, timeout=120):
        r = subprocess.run(["podman", "exec", self.name, "bash", "-c", "export HOME=/root PATH=/opt/box:$PATH HERO_DB_ROUTER_WAIT_S=5; cd; " + script], capture_output=True, text=True, timeout=timeout)
        if ok and r.returncode:
            raise SystemExit(f"{self.who}: {script[:300]}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
        return r.stdout

    def start(self, redis=True, on="", router_on=""):
        """`on`: the processors of the database, as for taskset."""
        t = lambda cpus: f"taskset -c {cpus} " if cpus else ""
        self.sh(f"{t(router_on)}setsid hero_router --server > router.log 2>&1 < /dev/null & for i in $(seq 200); do test -S {self.sockets}/hero_router/rpc.sock && exit 0; sleep 0.05; done; cat ~/router.log; exit 1")
        self.sh(f"{t(on)}setsid {self.server} > db.log 2>&1 < /dev/null & for i in $(seq 400); do test -S {self.sockets}/{self.service}/rpc_bin.sock && exit 0; sleep 0.05; done; cat ~/db.log; exit 1")
        if redis:
            self.sh(f"setsid {self.redis} > redis.log 2>&1 < /dev/null & for i in $(seq 200); do test -S {self.redis_socket} && exit 0; sleep 0.05; done; cat ~/redis.log; exit 1")
        self.pid = self.sh(f"pgrep -o -f '^{self.server}'").strip()

    def end(self):
        subprocess.run(["podman", "rm", "-f", "-t", "0", self.name], capture_output=True)
