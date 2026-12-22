/* Safer Than Ever service worker. Section pages are stale-while-revalidate so a channel change can paint from cache. Stories and data stay network-first. */
const VERSION = 'steuk-6765d0f3ba1b-94b5c1d9235c-4f6d272d36d1';
const SHELL = ['./offline.html', './index.html', './videos.html', './live.html', './map.html', './stats.html', './styles.css?v=94b5c1d9235c', './app.js?v=4f6d272d36d1', './assets/favicon.svg', './assets/icon-192.png', './assets/icon-512.png', './manifest.webmanifest'];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
function isData(url) {
  return /\/(data\/|feed\.|videos\.(xml|atom|json)|catalogue\.js|threads\.js|uk-grid\.js|place-coords\.js|briefing\.js)/.test(url.pathname) || url.pathname.endsWith('.json');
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
  const section = /\/(index|live|videos|map|stats|cases|methodology|quiz|recap|briefing|embed)\.html$/.test(url.pathname) || /\/$/.test(url.pathname);
  const poster = /\/media\/(posters|fonts|og)\//.test(url.pathname);
  if (poster || section) event.respondWith(caches.open(VERSION).then(async (cache) => {
    const hit = await cache.match(event.request);
    const fresh = fetch(event.request).then((res) => { if (res && res.ok) cache.put(event.request, res.clone()); return res; }).catch(() => hit);
    return hit || fresh;
  }));
  else if (doc || isData(url)) event.respondWith(networkFirst(event.request));
});
