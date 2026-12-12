/* Service worker de la Academia: «red primero, caché como respaldo».
   - Siempre intenta la red, así cada despliegue en Vercel se ve al instante.
   - Guarda una copia de los archivos estáticos y de las lecciones .md que visitas,
     para poder abrirlas sin conexión.
   - Solo actúa sobre peticiones GET del mismo origen (no toca YouTube ni otros sitios).
   index.html lo registra solo en https: o en localhost. */
"use strict";
const CACHE = "academia-v4";
const CORE = ["./", "index.html", "styles.css", "manifest.webmanifest",
  "icons/icon.svg", "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png",
  "js/data.js", "js/manifest.js", "js/videos.js", "js/markdown.js", "js/widgets.js", "js/sync.js", "js/app.js"];
const CACHEABLE = /\.(?:html|css|js|md|svg|png|webmanifest|json)$/i;

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("academia-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  const isPage = req.mode === "navigate";
  if (!isPage && !CACHEABLE.test(url.pathname)) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const res = await fetch(req);
      if (res.ok && res.type === "basic") cache.put(isPage ? "index.html" : req, res.clone());
      return res;
    } catch (err) {
      const hit = await cache.match(isPage ? "index.html" : req, {ignoreSearch: true});
      if (hit) return hit;
      if (isPage) { const home = await cache.match("./"); if (home) return home; }
      return new Response("Sin conexión y sin copia guardada de este recurso.", {status: 503, headers: {"Content-Type": "text/plain; charset=utf-8"}});
    }
  })());
});
