/* Teletext 2077 service worker. HTML and data are network-first so a new edition cannot be paired with a stale feed. */
const VERSION = 'steuk-33653fd7e52a-5678cd29f9ea-029733de02f3';
const SHELL = ['./offline.html', './styles.css?v=5678cd29f9ea', './app.js?v=029733de02f3', './assets/favicon.svg', './assets/icon-192.png'];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
function isData(url) {
  return /\/(data\/|feed\.|videos\.(xml|atom|json)|catalogue\.js|threads\.js|uk-grid\.js)/.test(url.pathname) || url.pathname.endsWith('.json');
}
async function networkFirst(request) {
  const cache = await caches.open(VERSION);
  try {
    const fresh = await fetch(request);
    if (fresh && fresh.ok) cache.put(request, fresh.clone());
    return fresh;
  } catch (err) {
    const cached = await cache.match(request);
    if (cached) return cached;
    if (request.mode === 'navigate') {
      const offline = await cache.match('./offline.html');
      if (offline) return offline;
    }
    throw err;
  }
}
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin || event.request.method !== 'GET') return;
  const doc = event.request.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/');
  const poster = /\/media\/(posters|fonts)\//.test(url.pathname);
  if (poster) event.respondWith(caches.open(VERSION).then(async (cache) => {
    const hit = await cache.match(event.request);
    const fresh = fetch(event.request).then((res) => { if (res && res.ok) cache.put(event.request, res.clone()); return res; }).catch(() => hit);
    return hit || fresh;
  }));
  else if (doc || isData(url)) event.respondWith(networkFirst(event.request));
});
