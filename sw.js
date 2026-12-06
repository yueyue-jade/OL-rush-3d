/* =========================================================================
   sw.js — Service Worker（讓遊戲可離線、可安裝）
   策略：
   1. 安裝時預先快取「App 外殼」（頁面、manifest、圖示）與 Three.js。
   2. 開啟頁面（navigate）：網路優先，失敗時回傳快取的 index.html。
   3. Three.js（CDN）：快取優先，沒有才連網並存起來。
   4. 其他同網域檔案：先回傳快取、同時背景更新（stale-while-revalidate）。
   更新遊戲內容後，請把下方 CACHE_VERSION 加 1，舊快取會在啟用時自動清掉。
   ========================================================================= */
const CACHE_VERSION = 'v1';
const CACHE_NAME = 'office-rush-' + CACHE_VERSION;

// 同網域的 App 外殼（路徑相對於 sw.js 所在資料夾）
const APP_SHELL = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/maskable-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png'
];

// Three.js r128（與 index.html 使用的主要 CDN 相同）
const THREE_URL = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
const CDN_HOSTS = ['cdnjs.cloudflare.com', 'cdn.jsdelivr.net', 'unpkg.com'];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(APP_SHELL);
    // Three.js 單獨處理：離線安裝時即使抓不到也不讓整個安裝失敗
    try {
      await cache.add(new Request(THREE_URL, { mode: 'cors' }));
    } catch (err) {
      /* 待確認：第一次安裝時若沒網路，Three.js 會在之後第一次連網時補存 */
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.startsWith('office-rush-') && k !== CACHE_NAME).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // 1) 頁面導覽：網路優先，離線時退回快取的 index.html
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        const cache = await caches.open(CACHE_NAME);
        cache.put(req, fresh.clone()).catch(() => {});
        return fresh;
      } catch (err) {
        const cached = (await caches.match(req)) || (await caches.match('./index.html')) || (await caches.match('./'));
        return cached || new Response('目前離線，且尚未快取遊戲。請連線後再開啟一次。', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
      }
    })());
    return;
  }

  // 2) Three.js 與備援 CDN：快取優先
  if (CDN_HOSTS.includes(url.hostname)) {
    event.respondWith((async () => {
      const cached = await caches.match(req);
      if (cached) return cached;
      try {
        const res = await fetch(req);
        if (res && (res.ok || res.type === 'opaque')) {
          const cache = await caches.open(CACHE_NAME);
          cache.put(req, res.clone()).catch(() => {});
        }
        return res;
      } catch (err) {
        return Response.error();
      }
    })());
    return;
  }

  // 3) 同網域其他檔案：stale-while-revalidate
  if (url.origin === self.location.origin) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const cached = await cache.match(req);
      const network = fetch(req).then((res) => {
        if (res && res.ok) cache.put(req, res.clone()).catch(() => {});
        return res;
      }).catch(() => null);
      return cached || (await network) || Response.error();
    })());
  }
});
