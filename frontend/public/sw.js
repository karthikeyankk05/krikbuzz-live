// Offline scorecard and wicket notifications.
const CACHE = 'krikbuzz-v1'
// Public match data only. Never cache anything that needs a login.
const PUBLIC_DATA = /\/api\/matches\/demo(\/leaderboard|\/summaries)?$/

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE)
    const page = await fetch('/index.html', { cache: 'reload' })
    const html = await page.clone().text()
    await cache.put('/index.html', page)
    // A Set: addAll() fails if the same file is listed twice.
    const assets = new Set([...html.matchAll(/(?:src|href)="(\/[^"]+)"/g)].map((m) => m[1]))
    await cache.addAll([...assets])
    await self.skipWaiting()
  })())
})

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key)
    await self.clients.claim()
  })())
})

async function networkFirst(request, fallback = request) {
  const cache = await caches.open(CACHE)
  try {
    const response = await fetch(request)
    if (response.ok) await cache.put(fallback, response.clone())
    return response
  } catch (error) {
    const saved = await cache.match(fallback, { ignoreVary: true })
    if (saved) return saved
    throw error
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(CACHE)
  const saved = await cache.match(request, { ignoreVary: true })
  if (saved) return saved
  const response = await fetch(request)
  if (response.ok) await cache.put(request, response.clone())
  return response
}

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  if (request.mode === 'navigate') event.respondWith(networkFirst(request, '/index.html'))
  else if (PUBLIC_DATA.test(url.pathname)) event.respondWith(networkFirst(request))
  else if (url.origin === self.location.origin) event.respondWith(cacheFirst(request))
})

self.addEventListener('push', (event) => {
  const data = event.data ? event.data.json() : { title: 'Krikbuzz Live', body: '' }
  event.waitUntil(self.registration.showNotification(data.title, {
    body: data.body, icon: '/icon-192.png', tag: 'wicket',
  }))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  event.waitUntil(self.clients.openWindow('/live'))
})
