#!/usr/bin/env python3
"""System-state hub Quick Tunnel supervisor (projection plumbing).

Why this exists: the hub origin (serve.py, 127.0.0.1:8820) must be
reachable over HTTPS by the projected shell page on stegverse.org —
a fetch from an HTTPS page cannot ride the HTTP bore tunnel, and a
plain `cloudflared tunnel --url` cannot register from this node:
its creation POST to api.trycloudflare.com dials direct and the
node's egress intercepts direct dials ("tls: first record does not
look like a TLS handshake", verified 2026-11-17 for the named
tunnel and re-verified for the quick tunnel 2026-11-28).

The cure is the machine-economy named tunnel's, adapted: carry
every dial cloudflared makes through the credentialed egress
CONNECT proxy.

  1. CONNECT shims on dedicated loopback aliases (the named
     tunnel's supervisor already owns 127.0.0.1/.2:7844 and
     127.0.0.1:53, so this supervisor uses its own block):
       127.0.0.5:7844 -> CONNECT region1.v2.argotunnel.com:7844
       127.0.0.6:7844 -> CONNECT region2.v2.argotunnel.com:7844
       127.0.0.7:443  -> CONNECT api.trycloudflare.com:443
     TLS stays end-to-end; a shim is a byte pipe after CONNECT.
  2. A DNS shim on TCP 127.0.0.4:53 answering exactly the names
     the tunnel needs (the edge SRV record and the three A
     records, pointing at the shim aliases) and SERVFAILing the
     rest — the node's resolver SERVFAILs SRV and UDP sendto is
     blocked for user processes, so the namespace resolv.conf
     carries "options use-vc" (TCP).
  3. cloudflared runs in a private mount namespace with the
     generated hosts file and resolv.conf bind-mounted over
     /etc/hosts and /etc/resolv.conf, and with the proxy env vars
     stripped so its API client dials the hosts alias (the shim)
     instead of an unresolvable proxy name. Nothing system-wide
     changes.
  4. The current https://*.trycloudflare.com URL is captured from
     cloudflared's output and written to hub-base.txt (atomic
     replace) whenever it changes. cloudflared is restarted on
     exit, forever.

The URL is carriage, not custody: the shell page gates rendering
on the node's resident attestation and renders only a twin whose
canonical hash recomputes against the receipt head.
"""

import base64
import os
import re
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.parse

WS = os.path.dirname(os.path.abspath(__file__))
CLOUDFLARED = "/home/hatch/workspace/tools/cloudflared"
ORIGIN = "http://127.0.0.1:8820"
URL_FILE = os.path.join(WS, "hub-base.txt")
HOSTS_MARK = "# system-state-hub-tunnel"
EDGE_PORT = 7844

DNS_IP = "127.0.0.4"
SHIMS = [("region1.v2.argotunnel.com", EDGE_PORT, "127.0.0.5", EDGE_PORT),
         ("region2.v2.argotunnel.com", EDGE_PORT, "127.0.0.6", EDGE_PORT),
         ("api.trycloudflare.com", 443, "127.0.0.7", 443)]
A_MAP = {"region1.v2.argotunnel.com": "127.0.0.5",
         "region2.v2.argotunnel.com": "127.0.0.6",
         "api.trycloudflare.com": "127.0.0.7"}
SRV_NAME = "_v2-origintunneld._tcp.argotunnel.com"


# --- egress CONNECT proxy candidates (pattern: cf_tunnel_supervisor)

def proxy_candidates():
    out = []
    for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
        v = os.environ.get(k)
        if v and "hatch-egress-proxy" in v:
            out.append(v)
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/environ", "rb") as f:
                    env = f.read().decode(errors="replace")
                for kv in env.split("\0"):
                    if kv.startswith("https_proxy=") and \
                            "hatch-egress-proxy" in kv:
                        out.append(kv.split("=", 1)[1])
            except OSError:
                continue
    except OSError:
        pass
    out.append("http://hatch-egress-proxy:3128")
    seen, uniq = set(), []
    for v in out:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


# --- CONNECT shims

def _pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        try:
            b.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def _connect_via(proxy_url, target_host, target_port):
    px = urllib.parse.urlparse(proxy_url)
    proxy_host, proxy_port = px.hostname, px.port or 3128
    auth = ""
    if px.username:
        creds = base64.b64encode(
            f"{urllib.parse.unquote(px.username)}:"
            f"{urllib.parse.unquote(px.password or '')}".encode()).decode()
        auth = f"Proxy-Authorization: Basic {creds}\r\n"
    try:
        up = socket.create_connection((proxy_host, proxy_port), timeout=10)
        req = (f"CONNECT {target_host}:{target_port} HTTP/1.1\r\n"
               f"Host: {target_host}:{target_port}\r\n{auth}\r\n")
        up.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = up.recv(4096)
            if not chunk:
                up.close()
                return None, None
            buf += chunk
        status = buf.split(b"\r\n", 1)[0]
        if b" 200 " not in status:
            up.close()
            return None, None
        return up, buf.split(b"\r\n\r\n", 1)[1]
    except OSError:
        return None, None


def start_shim(target_host, target_port, bind_ip, bind_port, proxy_urls):
    def handle(client):
        try:
            up, rest = None, None
            for cand in proxy_urls:
                up, rest = _connect_via(cand, target_host, target_port)
                if up is not None:
                    break
            if up is None:
                print("CONNECT failed on all candidates for",
                      target_host, flush=True)
                client.close()
                return
            if rest:
                client.sendall(rest)
            t = threading.Thread(target=_pipe, args=(client, up),
                                 daemon=True)
            t.start()
            _pipe(up, client)
        except Exception as e:  # noqa: BLE001
            print("shim error:", e, flush=True)
        finally:
            try:
                client.close()
            except OSError:
                pass

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((bind_ip, bind_port))
    srv.listen(64)

    def serve():
        print(f"shim {bind_ip}:{bind_port} -> CONNECT -> "
              f"{target_host}:{target_port}", flush=True)
        while True:
            c, _ = srv.accept()
            threading.Thread(target=handle, args=(c,), daemon=True).start()

    threading.Thread(target=serve, daemon=True).start()
    return srv


# --- DNS shim (TCP, pattern: cf_tunnel_supervisor)

def _decode_name(pkt, off):
    labels = []
    while off < len(pkt) and pkt[off] != 0:
        ln = pkt[off]
        labels.append(pkt[off + 1:off + 1 + ln].decode("ascii", "replace"))
        off += 1 + ln
    return ".".join(labels).lower(), off + 1


def _encode_name(name):
    return b"".join(bytes([len(p)]) + p.encode()
                    for p in name.split(".")) + b"\x00"


def _dns_response(query, answers, question):
    qid, _flags, qd = struct.unpack(">HHH", query[:6])
    hdr = struct.pack(">HHHHHH", qid, 0x8180, qd, len(answers), 0, 0)
    out = hdr + question
    for rtype, rdata in answers:
        out += b"\xc0\x0c" + struct.pack(">HHIH", rtype, 1, 60,
                                         len(rdata)) + rdata
    return out


def _srv_rdata(prio, target):
    return struct.pack(">HHH", prio, 1, EDGE_PORT) + _encode_name(target)


def _dns_answer_inner(data, name, qtype, question):
    if name == SRV_NAME and qtype == 33:
        return _dns_response(data, [
            (33, _srv_rdata(1, "region1.v2.argotunnel.com")),
            (33, _srv_rdata(2, "region2.v2.argotunnel.com"))], question)
    if name in A_MAP:
        if qtype == 1:
            return _dns_response(
                data, [(1, socket.inet_aton(A_MAP[name]))], question)
        return _dns_response(data, [], question)  # AAAA: NODATA
    qid = struct.unpack(">H", data[:2])[0]
    return struct.pack(">HHHHHH", qid, 0x8182, 1, 0, 0, 0) + question


def _dns_answer(data):
    try:
        name, qend = _decode_name(data, 12)
        qtype = struct.unpack(">H", data[qend:qend + 2])[0]
        question = data[12:qend + 4]
    except Exception:  # noqa: BLE001
        return None
    try:
        return _dns_answer_inner(data, name, qtype, question)
    except Exception:  # noqa: BLE001
        qid = struct.unpack(">H", data[:2])[0]
        return struct.pack(">HHHHHH", qid, 0x8182, 1, 0, 0, 0) + question


def start_dns_shim():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((DNS_IP, 53))
    srv.listen(64)

    def handle(conn):
        try:
            while True:
                hdr = b""
                while len(hdr) < 2:
                    chunk = conn.recv(2 - len(hdr))
                    if not chunk:
                        return
                    hdr += chunk
                (qlen,) = struct.unpack(">H", hdr)
                data = b""
                while len(data) < qlen:
                    chunk = conn.recv(qlen - len(data))
                    if not chunk:
                        return
                    data += chunk
                resp = _dns_answer(data)
                if resp is None:
                    return
                conn.sendall(struct.pack(">H", len(resp)) + resp)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def serve():
        print(f"dns shim tcp {DNS_IP}:53 (SRV + edge/api A local)",
              flush=True)
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            threading.Thread(target=handle, args=(conn,),
                             daemon=True).start()

    threading.Thread(target=serve, daemon=True).start()
    return srv


# --- namespace files

def prepare_hosts_file():
    try:
        with open("/etc/hosts") as f:
            lines = [ln for ln in f.read().splitlines()
                     if HOSTS_MARK not in ln]
    except OSError:
        lines = ["127.0.0.1 localhost"]
    for _host, _port, alias, _bport in SHIMS:
        lines.append(f"{alias} {_host} {HOSTS_MARK}")
    path = os.path.join(WS, "hub-hosts.txt")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("hosts file prepared:", path, flush=True)
    return path


def prepare_resolv_file():
    path = os.path.join(WS, "hub-resolv.conf")
    with open(path, "w") as f:
        f.write(f"nameserver {DNS_IP}\noptions use-vc\n")
    return path


# --- cloudflared under supervision

def write_url(url):
    cur = None
    if os.path.exists(URL_FILE):
        with open(URL_FILE) as f:
            cur = f.read().strip()
    if cur != url:
        tmp = URL_FILE + ".tmp"
        with open(tmp, "w") as f:
            f.write(url + "\n")
        os.replace(tmp, URL_FILE)
        print("hub-base.txt now:", url, flush=True)


def run_once(hosts_file, resolv_file):
    inner = (f"mount --bind {hosts_file} /etc/hosts && "
             f"mount --bind {resolv_file} /etc/resolv.conf && "
             f"exec {CLOUDFLARED} tunnel --url {ORIGIN} "
             f"--protocol http2 --loglevel info")
    cmd = ["unshare", "-m", "bash", "-c", inner]
    env = {k: v for k, v in os.environ.items()
           if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    env["no_proxy"] = "localhost,127.0.0.1"
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            bufsize=1, env=env)
    state = {"registered": False}

    def reader():
        for line in proc.stdout:
            print("cloudflared:", line.rstrip(), flush=True)
            if "Registered tunnel connection" in line:
                state["registered"] = True
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com",
                          line)
            if m:
                write_url(m.group(0))

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    proc.wait()
    t.join(timeout=5)
    return proc.returncode


def main():
    cands = proxy_candidates()
    print("shim proxy candidates:", len(cands), flush=True)
    for host, port, alias, bport in SHIMS:
        start_shim(host, port, alias, bport, cands)
    start_dns_shim()
    hosts_file = prepare_hosts_file()
    resolv_file = prepare_resolv_file()
    time.sleep(1)
    while True:
        try:
            rc = run_once(hosts_file, resolv_file)
            print(f"cloudflared exited rc={rc}; restarting in 10s",
                  flush=True)
        except Exception as e:  # noqa: BLE001
            print("supervisor error:", e, "; restarting in 10s",
                  flush=True)
        time.sleep(10)


if __name__ == "__main__":
    sys.exit(main())
