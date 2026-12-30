#!/usr/bin/env python3
"""StegVerse seat broker — the seat's demand-instantiated form.

llama-server (b7950) carries no systemd socket-activation support,
so the seat's demand form is a broker: systemd holds ONLY the 8791
socket (the standing invitation). An arriving act births this
broker; the broker owns the llama-server backend on 8790 as a child
process and proxies to it.

  - GET /health is answered by the BROKER, from its own state,
    without loading the model: the seat's health means "the
    invitation stands and the backend can be born", exactly as with
    every other demand-instantiated component. The body says plainly
    whether the backend is currently loaded.
  - Any other act is an inference act: the broker births the backend
    if it is not loaded (the act waits while the model loads — the
    load time is measured and logged at every birth), then streams
    the request and response through.
  - When no INFERENCE act has arrived for the idle window, the
    broker dismisses the backend (health probes birth only the
    broker and never keep the weights standing); when no act of any
    kind has arrived for the idle window, the broker then dismisses
    itself. The socket remains; the next act rebirths both.

The backend is started with PR_SET_PDEATHSIG and lives in this
service's cgroup, so no path — broker exit, broker crash, service
stop — can orphan a loaded model. The weights on disk and the
callers' records are the seat's continuity; a loaded model is a
projection of them, born by an act and dismissed by its absence.

Env: SEAT_BROKER_PORT (8791), SEAT_BACKEND_PORT (8790),
SEAT_BROKER_IDLE_EXIT_SECONDS (0 = never; the unit sets 300),
SEAT_MODEL (the GGUF path), SEAT_BACKEND_BIN (llama-server path).
Stdlib only.
"""
import ctypes
import http.client
import json
import os
import queue
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("SEAT_BROKER_PORT", "8791"))
BACKEND_PORT = int(os.environ.get("SEAT_BACKEND_PORT", "8790"))
BACKEND_BIN = os.environ.get(
    "SEAT_BACKEND_BIN",
    "/home/hatch/workspace/hello-cycle/bin/llama-b7950/llama-b7950/"
    "llama-server")
MODEL = os.environ.get(
    "SEAT_MODEL",
    "/home/hatch/workspace/stegverse-ai-weights/"
    "Qwen2.5-Omni-3B__gguf-q4km/Qwen2.5-Omni-3B-Q4_K_M.gguf")
BACKEND_LOG = os.path.join(BASE, "logs", "server.log")
BACKEND_PID_FILE = os.path.join(BASE, "logs", "backend.pid")
BIRTH_TIMEOUT = 240.0

_backend = {"proc": None, "born_at": None, "load_seconds": None,
            "births": 0}
_backend_lock = threading.Lock()
_birth_requests = None  # queue.Queue, created in main()


def _keeper():
    """The one permanent thread that performs every backend birth.

    PR_SET_PDEATHSIG tracks the death of the parent *thread*: a
    backend forked from a per-request handler thread is signalled
    when that handler thread exits at the end of its request (proof
    run 1: the first backend, born from an act's handler thread, was
    killed when the act completed). Births therefore run only here,
    in a thread that lives exactly as long as the broker itself —
    so the death signal means what it is supposed to mean.
    """
    while True:
        job = _birth_requests.get()
        if job is None:
            return
        done, result = job
        try:
            result.append(_start_backend())
        except Exception:
            result.append(False)
        done.set()


def _birth_via_keeper():
    done = threading.Event()
    result = []
    _birth_requests.put((done, result))
    done.wait(BIRTH_TIMEOUT + 30)
    return bool(result and result[0])

_HOP = {"connection", "keep-alive", "proxy-connection", "te",
        "trailers", "transfer-encoding", "upgrade",
        "proxy-authorization", "host"}


def _pdeathsig():
    # PR_SET_PDEATHSIG (1) = SIGTERM (15): the backend dies with the
    # broker, whatever path the broker's own death takes.
    ctypes.CDLL("libc.so.6").prctl(1, 15)


def _backend_alive():
    proc = _backend["proc"]
    return proc is not None and proc.poll() is None


def _backend_ready():
    try:
        conn = http.client.HTTPConnection("127.0.0.1", BACKEND_PORT,
                                          timeout=2)
        conn.request("GET", "/health")
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status == 200
    except Exception:
        return False


def _start_backend():
    os.makedirs(os.path.dirname(BACKEND_LOG), exist_ok=True)
    log = open(BACKEND_LOG, "ab")
    cmd = [BACKEND_BIN, "-m", MODEL,
           "--host", "127.0.0.1", "--port", str(BACKEND_PORT),
           "-c", "4096", "--threads", "2",
           "--alias", "stegverse-seat"]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=log, stderr=log,
                            preexec_fn=_pdeathsig)
    _backend["proc"] = proc
    _backend["born_at"] = t0
    with open(BACKEND_PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(proc.pid))
    while time.time() - t0 < BIRTH_TIMEOUT:
        if proc.poll() is not None:
            print("seat backend DIED during load, exit=%s"
                  % proc.returncode, flush=True)
            _backend["proc"] = None
            return False
        if _backend_ready():
            _backend["load_seconds"] = round(time.time() - t0, 2)
            _backend["births"] += 1
            print("seat backend born: pid=%d load=%.2fs"
                  % (proc.pid, _backend["load_seconds"]), flush=True)
            return True
        time.sleep(0.25)
    print("seat backend birth TIMEOUT after %.0fs" % BIRTH_TIMEOUT,
          flush=True)
    return False


def ensure_backend():
    """True iff the backend is loaded and answering. Births it if
    needed; concurrent acts serialize on the birth, not on failure."""
    if _backend_alive() and _backend_ready():
        return True
    with _backend_lock:
        if _backend_alive() and _backend_ready():
            return True
        if not _backend_alive():
            # A backend answering without a proc handle can only be
            # an adopted survivor of a previous broker; accept it.
            if _backend_ready():
                print("seat backend adopted (already answering)",
                      flush=True)
                return True
            return _birth_via_keeper()
        # Alive but not ready: still loading under another act's
        # birth, or wedged. Wait for readiness.
        t0 = time.time()
        while time.time() - t0 < BIRTH_TIMEOUT:
            if _backend_ready():
                return True
            if not _backend_alive():
                return _birth_via_keeper()
            time.sleep(0.25)
        return False


def stop_backend(reason):
    proc = _backend["proc"]
    if proc is not None and proc.poll() is None:
        print("seat backend dismissed (%s): pid=%d" % (reason, proc.pid),
              flush=True)
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
    _backend["proc"] = None
    try:
        os.remove(BACKEND_PID_FILE)
    except Exception:
        pass


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _send_json(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _health(self):
        self._send_json(200, {
            "status": "ok",
            "service": "stegverse-seat",
            "form": "demand-instantiated (broker)",
            "backend": "loaded" if _backend_alive() else "unloaded",
            "backend_pid": (_backend["proc"].pid
                            if _backend_alive() else None),
            "backend_births": _backend["births"],
            "last_load_seconds": _backend["load_seconds"],
            "model": os.path.basename(MODEL),
            "note": "health is answered by the broker and never loads "
                    "the model; an inference act births the backend",
        })

    def _proxy(self):
        if self.path.split("?")[0] == "/health" and \
                self.command == "GET":
            return self._health()
        # An inference act: stamp the inference clock the backend's
        # dismissal reads (health acts never touch it).
        self.server.last_inference = time.time()
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        if not ensure_backend():
            return self._send_json(502, {
                "error": "BACKEND_BIRTH_FAILED",
                "failed_predicate": "llama-server loaded and answering "
                                    "on 127.0.0.1:%d" % BACKEND_PORT,
                "detail": "see logs/server.log",
            })
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() not in _HOP
                   and k.lower() != "content-length"}
        if body is not None:
            headers["Content-Length"] = str(len(body))
        conn = http.client.HTTPConnection("127.0.0.1", BACKEND_PORT,
                                          timeout=900)
        try:
            conn.request(self.command, self.path, body=body,
                         headers=headers)
            resp = conn.getresponse()
            self.send_response(resp.status, resp.reason)
            has_length = False
            for k, v in resp.getheaders():
                lk = k.lower()
                if lk in _HOP:
                    continue
                if lk == "content-length":
                    has_length = True
                self.send_header(k, v)
            if not has_length:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            while True:
                chunk = resp.read(16384)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        finally:
            conn.close()

    do_GET = _proxy
    do_POST = _proxy
    do_PUT = _proxy
    do_DELETE = _proxy
    do_HEAD = _proxy


class StampedServer(ThreadingHTTPServer):
    """Server that stamps every act it serves and counts in-flight
    acts; the idle watchdog reads these stamps. A generation in
    flight is an act in flight — the busy count is what stands
    between a long generation and a mid-answer dismissal."""

    daemon_threads = True
    last_activity = 0.0
    last_inference = 0.0
    busy = 0

    def process_request(self, request, client_address):
        self.last_activity = time.time()
        self.busy += 1
        try:
            super().process_request(request, client_address)
        except Exception:
            self.busy -= 1
            raise

    def shutdown_request(self, request):
        self.last_activity = time.time()
        self.busy = max(0, self.busy - 1)
        super().shutdown_request(request)


def _idle_watchdog(server, idle_secs):
    while True:
        time.sleep(2)
        now = time.time()
        # The expensive tenant is the backend: it dismisses on
        # INFERENCE idleness alone, so the fleet's health probes —
        # which birth only the broker — never keep the weights
        # standing. A generation in flight is an act in flight; the
        # busy count guards it.
        if _backend_alive() and server.busy == 0 and \
                now - server.last_inference > idle_secs:
            print("seat backend idle exit: %ds without an inference "
                  "act" % idle_secs, flush=True)
            stop_backend("inference idle")
        if server.busy == 0 and now - server.last_activity > idle_secs:
            print("seat-broker idle exit: %ds without an act"
                  % idle_secs, flush=True)
            stop_backend("broker idle")
            threading.Thread(target=server.shutdown,
                             daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    global _birth_requests
    _birth_requests = queue.Queue()
    threading.Thread(target=_keeper, daemon=True,
                     name="backend-keeper").start()
    idle_secs = int(os.environ.get("SEAT_BROKER_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        # Demand instantiation: systemd holds the listening socket and
        # started this process BECAUSE an act arrived on it.
        server = StampedServer(("127.0.0.1", PORT), Handler,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print("seat-broker instantiated by an act on %s (backend "
              "unloaded until an inference act)"
              % (server.server_address,), flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), Handler)
        server.last_activity = time.time()
        print("seat-broker listening on 127.0.0.1:%d" % PORT, flush=True)
    server.last_inference = server.last_activity
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
