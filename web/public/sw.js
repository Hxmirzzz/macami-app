// Solo guarda la "carcasa" de la app. Nunca guarda /api: cartas y fotos no
// quedan en la caché del navegador.
const CACHE = "macami-shell-v1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api")) return;
  const save = (response) => {
    if (response.ok) {
      const copy = response.clone();
      caches.open(CACHE).then((c) => c.put(request, copy));
    }
    return response;
  };
  if (url.pathname.startsWith("/assets/")) {
    event.respondWith(caches.match(request).then((hit) => hit || fetch(request).then(save)));
  } else {
    event.respondWith(fetch(request).then(save).catch(() => caches.match(request)));
  }
});

// ---------- Avisos ----------
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data.json();
  } catch {
    // aviso sin contenido: se muestra el texto por defecto
  }
  event.waitUntil(
    self.registration.showNotification(data.title || "Macami ♥", {
      body: data.body || "Tienes algo nuevo",
      icon: "/icon-192.png",
      badge: "/icon-192.png",
      tag: "macami-nuevo",
      renotify: true,
      data: { url: data.url || "/" },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const open = windows.find((w) => new URL(w.url).origin === self.location.origin);
      return open ? open.focus() : self.clients.openWindow(event.notification.data.url);
    }),
  );
});
