#!/usr/bin/env python3
"""MyKV product page service — serves the announcement at / and the
SV-011 experiment paper at /paper, from the files beside this one.
Stdlib only. Port from MYKV_PORT (default 8824).
"""
import html, json, os, re, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INTERFACE = "http://127.0.0.1:8825"
WORKSPACE_APP = "http://127.0.0.1:8826"
WS_APP = "http://127.0.0.1:8827"

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = """body{font-family:Georgia,serif;max-width:44rem;margin:3rem auto;padding:0 1.2rem;
line-height:1.65;color:#1a1a1a;background:#fdfcf9}h1{font-size:2rem;line-height:1.25}
h2{margin-top:2.2rem;font-size:1.25rem}a{color:#0b5394}hr{border:none;border-top:1px solid #ccc;margin:2rem 0}
.tag{font-family:monospace;font-size:.85rem;color:#555}footer{margin-top:3rem;color:#666;font-size:.9rem}"""

def md_to_html(md):
    out, in_list = [], False
    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("- ") or line.startswith("· "):
            if not in_list:
                out.append("<ul>"); in_list = True
            line = "<li>" + line[2:] + "</li>"
        else:
            if in_list:
                out.append("</ul>"); in_list = False
            if line.startswith("### "):
                line = "<h3>" + line[4:] + "</h3>"
            elif line.startswith("## "):
                line = "<h2>" + line[3:] + "</h2>"
            elif line.startswith("# "):
                line = "<h1>" + line[2:] + "</h1>"
            elif line.strip() == "---":
                line = "<hr>"
            elif line.strip():
                line = "<p>" + line + "</p>"
            else:
                line = ""
        line = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", line)
        line = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", line)
        line = re.sub(r"`([^`]+)`", r"<code>\1</code>", line)
        line = re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', line)
        out.append(line)
    if in_list:
        out.append("</ul>")
    return "\n".join(out)

def page(title, md_file):
    with open(os.path.join(HERE, md_file)) as f:
        body = md_to_html(f.read())
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head>"
            f"<body>{body}<footer>MyKV · StegVerse · the proof is linked, "
            "recompute it.</footer></body></html>").encode()

PAGES = {"/": ("MyKV — a KnowledgeVault with its AI Assistant born in",
               "MYKV__ANNOUNCEMENT__06.md"),
         "/paper": ("Determination by Reconstruction: The SV-011 Experiment",
                    "SV011__EXPERIMENT__PAPER__01.md")}
FAMILY_HOSTS = ("orgkv.stegverse.org", "companykv.stegverse.org",
                "govkv.stegverse.org", "edukv.stegverse.org")
FAMILY_PAGE = ("The KV Family — one Vault grammar, every class of entity",
               "KV__FAMILY__02.md")


API_DOC = {
    "service": "mykv-page",
    "description": "The public face of mykv.stegverse.org: the MyKV "
                   "announcement, the SV-011 experiment paper, and the "
                   "doors into the two apps. The apps serve their own "
                   "contracts at their own /api.json.",
    "endpoints": [
        {"method": "GET", "path": "/",
         "returns": "the MyKV announcement page"},
        {"method": "GET", "path": "/paper",
         "returns": "the SV-011 experiment paper (also /paper.pdf)"},
        {"method": "GET", "path": "/app",
         "returns": "the MyKV app, the single-KV surface"},
        {"method": "GET", "path": "/workspace",
         "returns": "the WorkSpace app, the multi-KV surface"},
        {"method": "GET", "path": "/api.json",
         "returns": "this document"},
    ],
}

class Handler(BaseHTTPRequestHandler):
    def _proxy(self, path, data=None, base=None):
        try:
            req = urllib.request.Request(
                (base or INTERFACE) + path, data=data,
                method="POST" if data is not None else "GET",
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                body = r.read()
                ctype = r.headers.get_content_type()
                raw_ctype = r.headers.get("Content-Type") or ctype
            self.send_response(200)
            self.send_header("Content-Type",
                             "text/html; charset=utf-8" if ctype == "text/html"
                             else raw_ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        except Exception:
            body = b'{"error": "the member surface is not standing"}'
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        if self.path.startswith("/workspace/api/"):
            data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._proxy(self.path[len("/workspace"):], data, base=WS_APP)
            return
        if self.path in ("/enter", "/ask"):
            data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._proxy(self.path, data)
            return
        if self.path.startswith("/api/"):
            data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._proxy(self.path, data, base=WORKSPACE_APP)
            return
        self.send_response(404); self.end_headers()

    def do_GET(self):
        if self.path in ("/api", "/api.json"):
            b = json.dumps(API_DOC, indent=1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path == "/enter":
            self._proxy("/")
            return
        if self.path == "/app":
            self._proxy("/", base=WORKSPACE_APP)
            return
        if self.path == "/workspace":
            self._proxy("/", base=WS_APP)
            return
        if self.path.startswith("/workspace/"):
            self._proxy(self.path[len("/workspace"):], base=WS_APP)
            return
        if self.path in ("/manifest.webmanifest", "/sw.js") or \
                self.path.startswith("/icons/"):
            self._proxy(self.path, base=WORKSPACE_APP)
            return
        if self.path.startswith("/api/"):
            self._proxy(self.path, base=WORKSPACE_APP)
            return
        if self.path == "/health":
            body = b'{"status": "ok", "service": "mykv-page"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path == "/paper.pdf":
            with open(os.path.join(HERE, "SV011__EXPERIMENT__PAPER__01.pdf"),
                      "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        if self.path == "/" and host in FAMILY_HOSTS:
            body = page(*FAMILY_PAGE)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path not in PAGES:
            self.send_response(404); self.end_headers(); return
        body = page(*PAGES[self.path])
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("MYKV_PORT", "8824"))
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
