// Solo guarda la "carcasa" de la app. Nunca guarda /api: cartas y fotos no
// quedan en la caché del navegador.
const CACHE = "macami-shell-v2";
const SHELL = "/";
const SLOW_MS = 4000;
// Sin esto, un "Vary: Origin" del servidor impide encontrar los archivos guardados.
const lookup = (key) => caches.match(key, { ignoreVary: true });

// Las páginas de error o de "despertando" del hosting no traen nuestra CSP:
// así no se guardan ni se muestran en lugar de la app.
const isOurs = (response) => response.ok && response.headers.has("content-security-policy");

const put = async (key, response) => (await caches.open(CACHE)).put(key, response);

// Guarda la carcasa y sus archivos desde la instalación, para que la app abra
// aunque el servidor esté caído en la siguiente visita.
async function precache() {
  const page = await fetch(SHELL, { cache: "no-cache" });
  if (!isOurs(page)) return;
  const html = await page.clone().text();
  await put(SHELL, page);
  const assets = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map((m) => m[1]);
  await (await caches.open(CACHE)).addAll(assets);
}

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(precache().catch(() => {}));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

// Abrir la app: si el servidor falla (502, sin red) o tarda, se muestra la copia
// guardada y la propia app reintenta los datos.
function openPage(event) {
  const network = fetch(event.request).then(async (response) => {
    if (isOurs(response)) await put(SHELL, response.clone());
    return response;
  });
  event.waitUntil(network.catch(() => {}));
  return lookup(SHELL).then((cached) => {
    if (!cached) return network;
    const slow = new Promise((resolve) => setTimeout(resolve, SLOW_MS, cached));
    const fresh = network.then(
      (response) => (isOurs(response) ? response : cached),
      () => cached,
    );
    return Promise.race([fresh, slow]);
  });
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api")) return;
  if (request.mode === "navigate") {
    event.respondWith(openPage(event));
    return;
  }
  const save = (response) => {
    if (isOurs(response)) void put(request, response.clone());
    return response;
  };
  if (url.pathname.startsWith("/assets/")) {
    event.respondWith(lookup(request).then((hit) => hit || fetch(request).then(save)));
  } else {
    event.respondWith(
      fetch(request).then(
        (response) => (response.ok ? save(response) : lookup(request).then((hit) => hit || response)),
        () => lookup(request),
      ),
    );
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
