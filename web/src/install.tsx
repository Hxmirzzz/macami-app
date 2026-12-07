import { Download, Share, Smartphone, X } from "lucide-react";
import { useSyncExternalStore, useState } from "react";

type InstallEvent = Event & { prompt: () => Promise<void> };

let deferred: InstallEvent | null = null;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

// El navegador lanza este aviso muy pronto: se captura al cargar el módulo.
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferred = e as InstallEvent;
  emit();
});
window.addEventListener("appinstalled", () => {
  deferred = null;
  emit();
});

export const isAppMode = () =>
  window.matchMedia("(display-mode: standalone)").matches ||
  (navigator as Navigator & { standalone?: boolean }).standalone === true;

const isIos = () => /iphone|ipad|ipod/i.test(navigator.userAgent);

const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => void listeners.delete(l);
};

/** Tarjeta para pasar de "modo web" a "modo app". */
export function InstallCard({ dismissable = false }: { dismissable?: boolean }) {
  const prompt = useSyncExternalStore(subscribe, () => deferred);
  const [hidden, setHidden] = useState(() => dismissable && localStorage.getItem("macami_no_install") === "1");

  if (isAppMode() || hidden) return null;

  return (
    <div className="card stack install">
      <div className="row">
        <span className="badge small">
          <Smartphone size={20} />
        </span>
        <span className="grow">
          <strong style={{ display: "block" }}>Úsala como app</strong>
          <small>Con su icono y a pantalla completa.</small>
        </span>
        {dismissable && (
          <button
            className="delete"
            aria-label="Ocultar"
            onClick={() => {
              localStorage.setItem("macami_no_install", "1");
              setHidden(true);
            }}
          >
            <X size={18} />
          </button>
        )}
      </div>
      {prompt ? (
        <button
          className="btn primary block"
          onClick={() => {
            void prompt.prompt();
            deferred = null;
            emit();
          }}
        >
          <Download size={18} /> Instalar
        </button>
      ) : isIos() ? (
        <p className="muted">
          En Safari toca <Share size={14} aria-label="Compartir" /> Compartir y luego “Agregar a pantalla de inicio”.
        </p>
      ) : (
        <p className="muted">Abre el menú del navegador y elige “Instalar app” o “Agregar a pantalla de inicio”.</p>
      )}
    </div>
  );
}
