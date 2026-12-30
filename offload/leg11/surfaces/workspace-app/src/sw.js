// WorkSpace App service worker.
// Caches ONLY the app shell (the page and its icons) so the installed
// app opens offline. It never intercepts /workspace/api/* (the record
// is live state, always read from the network at query time).
const CACHE = "workspace-app-v1";
const SHELL = ["/workspace", "/workspace/manifest.webmanifest",
  "/workspace/icons/icon-192.png", "/workspace/icons/icon-512.png",
  "/workspace/icons/icon-maskable-512.png",
  "/workspace/icons/apple-touch-icon.png"];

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
  const isShell = path === "/workspace" ||
    path === "/workspace/manifest.webmanifest" ||
    path.startsWith("/workspace/icons/");
  if (!isShell) return;
  if (path === "/workspace") {
    e.respondWith(fetch(e.request).then((r) => {
      const copy = r.clone();
      caches.open(CACHE).then((c) => c.put("/workspace", copy));
      return r;
    }).catch(() => caches.match("/workspace")));
    return;
  }
  e.respondWith(caches.match(e.request)
    .then((hit) => hit || fetch(e.request)));
});
