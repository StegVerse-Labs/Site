// KV Workspace App service worker.
// Caches ONLY the app shell (the page and its icons) so the installed
// app opens offline. It never intercepts /api/* (the record is live
// state, always read from the network at query time) and never touches
// any other path on this origin (the announcement, the paper, /enter).
const CACHE = "kv-workspace-v1";
const SHELL = ["/app", "/manifest.webmanifest",
  "/icons/icon-192.png", "/icons/icon-512.png",
  "/icons/icon-maskable-512.png", "/icons/apple-touch-icon.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL))
    .then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const path = new URL(e.request.url).pathname;
  const isShell = path === "/app" || path === "/manifest.webmanifest" ||
    path.startsWith("/icons/");
  if (!isShell) return; // everything else: the network, untouched
  if (path === "/app") {
    // network first for the page itself, cache as the offline fallback
    e.respondWith(fetch(e.request).then((r) => {
      const copy = r.clone();
      caches.open(CACHE).then((c) => c.put("/app", copy));
      return r;
    }).catch(() => caches.match("/app")));
    return;
  }
  e.respondWith(caches.match(e.request)
    .then((hit) => hit || fetch(e.request)));
});
