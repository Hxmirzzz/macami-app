import { Bell, BellRing, X } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "./api";
import { isAppMode } from "./install";

const supported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
const isIos = () => /iphone|ipad|ipod/i.test(navigator.userAgent);

function keyBytes(base64url: string) {
  const base64 = base64url.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((base64url.length + 3) % 4);
  return Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
}

async function currentSubscription() {
  if (!supported()) return null;
  const registration = await navigator.serviceWorker.getRegistration();
  return (await registration?.pushManager.getSubscription()) ?? null;
}

async function subscribe() {
  const { publicKey } = await api.pushKey();
  const registration = await navigator.serviceWorker.ready;
  const options = { userVisibleOnly: true, applicationServerKey: keyBytes(publicKey) };
  let subscription: PushSubscription;
  try {
    subscription = await registration.pushManager.subscribe(options);
  } catch {
    // Quedó una suscripción con otra clave: se reemplaza.
    await (await registration.pushManager.getSubscription())?.unsubscribe();
    subscription = await registration.pushManager.subscribe(options);
  }
  await api.pushSubscribe(subscription.toJSON());
}

/** Al cerrar sesión, este dispositivo deja de recibir avisos. */
export async function disableNotifications() {
  const subscription = await currentSubscription();
  if (!subscription) return;
  await api.pushUnsubscribe(subscription.endpoint).catch(() => {});
  await subscription.unsubscribe();
}

export function NotificationsCard({ dismissable = false }: { dismissable?: boolean }) {
  const [state, setState] = useState<"loading" | "off" | "on" | "denied">("loading");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [hidden, setHidden] = useState(() => dismissable && localStorage.getItem("macami_no_push") === "1");

  useEffect(() => {
    if (!supported()) return setState("off");
    if (Notification.permission === "denied") return setState("denied");
    void currentSubscription()
      .then(async (s) => {
        if (!s) return setState("off");
        // Solo cuenta como activado si el servidor lo registra.
        await api.pushSubscribe(s.toJSON());
        setState("on");
      })
      .catch((e: Error) => {
        setState("off");
        setStatus(`No quedó registrado: ${e.message}`);
      });
  }, []);

  if (hidden || state === "loading" || (dismissable && state === "on")) return null;

  const needsInstall = isIos() && !isAppMode();
  const activate = async () => {
    setBusy(true);
    setStatus("");
    try {
      // El permiso solo se puede pedir tras un toque.
      if ((await Notification.requestPermission()) !== "granted") return setState("denied");
      await subscribe();
      setState("on");
    } catch (e) {
      setStatus((e as Error).message || "No se pudieron activar los avisos.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card stack">
      <div className="row">
        <span className="badge small">{state === "on" ? <BellRing size={20} /> : <Bell size={20} />}</span>
        <span className="grow">
          <strong style={{ display: "block" }}>{state === "on" ? "Avisos activados" : "Que no se te escape nada"}</strong>
          <small>{state === "on" ? "Te avisaremos cuando haya algo nuevo." : "Recibe un aviso cuando te dejen algo."}</small>
        </span>
        {dismissable && (
          <button
            className="delete"
            aria-label="Ocultar"
            onClick={() => {
              localStorage.setItem("macami_no_push", "1");
              setHidden(true);
            }}
          >
            <X size={18} />
          </button>
        )}
      </div>
      {state !== "on" &&
        (needsInstall ? (
          <p className="muted">En iPhone, primero agrega la app a tu pantalla de inicio y ábrela desde su icono.</p>
        ) : !supported() ? (
          <p className="muted">Este navegador no permite avisos.</p>
        ) : state === "denied" ? (
          <p className="muted">Los avisos están bloqueados. Actívalos en los ajustes de tu celular o del navegador.</p>
        ) : (
          <button className="btn primary block" onClick={activate} disabled={busy}>
            <Bell size={18} /> {busy ? "Activando…" : "Activar avisos"}
          </button>
        ))}
      {state === "on" && (
        <button
          className="btn outline block"
          onClick={() =>
            void navigator.serviceWorker.ready
              .then((r) => r.showNotification("Macami ♥", { body: "Así se verán tus avisos", icon: "/icon-192.png" }))
              .then(() => setStatus("Enviado. Si no lo ves, el celular está bloqueando las notificaciones."))
              .catch((e: Error) => setStatus(e.message))
          }
        >
          Probar en este celular
        </button>
      )}
      {status && <p className="muted" role="status">{status}</p>}
    </div>
  );
}

/** Lo que ve quien administra: cuántos dispositivos reciben y un aviso de prueba. */
export function NotificationStatus() {
  const [devices, setDevices] = useState<number | null>(null);
  const [status, setStatus] = useState("");

  useEffect(() => {
    api.pushStatus().then((s) => setDevices(s.devices)).catch(() => {});
  }, []);

  if (devices === null) return null;
  if (devices === 0) return <p className="muted">Todavía no ha activado los avisos en su celular.</p>;
  return (
    <>
      <p className="muted">
        Recibe avisos en {devices === 1 ? "1 dispositivo" : `${devices} dispositivos`}.
      </p>
      <button
        className="btn outline block"
        onClick={() =>
          api
            .pushTest()
            .then((r) =>
              setStatus(
                r.results
                  .map((d) =>
                    d.ok
                      ? `${d.service} aceptó el aviso. Si no aparece, revisa las notificaciones de ese celular.`
                      : `${d.service} no lo entregó: ${d.detail}.`,
                  )
                  .join(" ") || "Ningún celular tiene los avisos activados.",
              ),
            )
            .catch((e: Error) => setStatus(e.message))
        }
      >
        <BellRing size={18} /> Enviar aviso de prueba
      </button>
      {status && <p className="muted" role="status">{status}</p>}
    </>
  );
}
