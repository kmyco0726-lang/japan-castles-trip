const CACHE_VERSION = 'jp-trip-offline-v1';
const PRECACHE_ASSETS = [
  './',
  './index.html',
  './timetables_b64.js',
  './spots_data.js',
  './manifest.json',
  './jrpass_map.jpg',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_VERSION)
      .then((cache) => cache.addAll(PRECACHE_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE_VERSION).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Network-First: 有網路時優先抓最新版並更新快取；斷網時自動讀取本機快取
  event.respondWith(
    fetch(req)
      .then((networkRes) => {
        if (networkRes && networkRes.status === 200 && networkRes.type === 'basic') {
          const cloned = networkRes.clone();
          caches.open(CACHE_VERSION).then((cache) => cache.put(req, cloned)).catch(() => {});
        }
        return networkRes;
      })
      .catch(async () => {
        const cached = await caches.match(req, { ignoreSearch: true });
        if (cached) return cached;
        if (req.mode === 'navigate') {
          const fallback = await caches.match('./index.html');
          if (fallback) return fallback;
        }
        return new Response('離線快取中無此資源', {
          status: 503,
          headers: { 'Content-Type': 'text/plain; charset=utf-8' }
        });
      })
  );
});

self.addEventListener('message', (event) => {
  if (!event.data || event.data.type !== 'FORCE_REFRESH_CACHE') return;
  event.waitUntil(
    caches.open(CACHE_VERSION)
      .then(async (cache) => {
        await Promise.all(
          PRECACHE_ASSETS.map(async (asset) => {
            const res = await fetch(asset, { cache: 'reload' });
            if (res && res.ok) await cache.put(asset, res);
          })
        );
        const clients = await self.clients.matchAll({ includeUncontrolled: true });
        clients.forEach((client) => {
          client.postMessage({ type: 'CACHE_READY', version: CACHE_VERSION, count: PRECACHE_ASSETS.length });
        });
      })
      .catch(async (err) => {
        const clients = await self.clients.matchAll({ includeUncontrolled: true });
        clients.forEach((client) => {
          client.postMessage({ type: 'CACHE_ERROR', message: String(err && err.message || err) });
        });
      })
  );
});
