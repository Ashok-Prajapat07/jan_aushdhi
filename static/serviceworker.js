const CACHE_NAME = 'aushadhi-pos-v1';
const ASSETS_TO_CACHE = [
  '/',
  '/login/',
  '/static/manifest.json',
  '/static/css/custom.css'
];

// Install Event
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(ASSETS_TO_CACHE).catch(err => {
        console.warn("Failed to pre-cache assets: ", err);
      });
    })
  );
  self.skipWaiting();
});

// Activate Event
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    })
  );
  self.clients.claim();
});

// Fetch Event
self.addEventListener('fetch', (event) => {
  // Let the browser handle POST requests and django-admin/POS API calls directly
  if (event.request.method !== 'GET') return;

  event.respondWith(
    fetch(event.request)
      .then((response) => {
        // If valid response, return it
        return response;
      })
      .catch(() => {
        // Offline: try to serve from cache
        return caches.match(event.request).then((cachedResponse) => {
          if (cachedResponse) {
            return cachedResponse;
          }
          // If the request was for a page navigation, we can render a simple offline message
          if (event.request.headers.get('accept').includes('text/html')) {
            return new Response(`
              <!DOCTYPE html>
              <html lang="en">
              <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Offline - Aushadhi POS</title>
                <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
              </head>
              <body class="bg-slate-50 flex items-center justify-center min-h-screen text-slate-800">
                <div class="bg-white p-8 rounded-lg shadow-md max-w-md text-center border border-slate-100">
                  <div class="text-sky-500 text-6xl mb-4">⚠️</div>
                  <h1 class="text-2xl font-bold text-slate-900 mb-2">You are Offline</h1>
                  <p class="text-slate-600 mb-6">It looks like you are not connected to the internet. The POS requires a connection to save new sales, but you can view cached dashboards once connected again.</p>
                  <button onclick="window.location.reload()" class="bg-sky-500 hover:bg-sky-600 text-white font-medium py-2.5 px-5 rounded-lg transition-colors">
                    Retry Connection
                  </button>
                </div>
              </body>
              </html>
            `, {
              headers: { 'Content-Type': 'text/html' }
            });
          }
        });
      })
  );
});
