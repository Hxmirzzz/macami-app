import { Cake, Copy, Heart, Send, UserPlus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, type Partner } from "../api";
import { NotificationStatus } from "../notifications";
import { useApp } from "../ui";

export function usePartner() {
  const { version } = useApp();
  const [partner, setPartner] = useState<Partner | null>(null);
  const [loaded, setLoaded] = useState(false);
  const reload = useCallback(() => {
    api
      .profile()
      .then((p) => {
        setPartner(p.partner);
        setLoaded(true);
      })
      .catch(() => {});
  }, []);
  useEffect(reload, [reload, version]);
  return { partner, loaded, reload };
}

/** Próxima vez que se celebra una fecha (hoy cuenta como 0 días). */
function upcoming(iso: string) {
  const [year, month, day] = iso.split("-").map(Number);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const next = new Date(today.getFullYear(), month - 1, day);
  if (next < today) next.setFullYear(next.getFullYear() + 1);
  return { days: Math.round((next.getTime() - today.getTime()) / 86_400_000), years: next.getFullYear() - year };
}

export function Dates({ partner }: { partner: Partner }) {
  const items = (
    [
      ["anniversary", "Aniversario", Heart],
      ["birthday", "Cumpleaños", Cake],
    ] as const
  ).filter(([key]) => partner[key]);
  if (!items.length) return null;
  return (
    <section className="stats">
      {items.map(([key, label, Icon]) => {
        const { days, years } = upcoming(partner[key]!);
        return (
          <div className="card" key={key}>
            <span className="badge small">
              <Icon size={19} />
            </span>
            <small style={{ marginTop: 10 }}>
              {label}
              {key === "anniversary" && years > 0 ? ` · ${years} ${years === 1 ? "año" : "años"}` : ""}
            </small>
            <strong>{days === 0 ? "¡Hoy!" : days === 1 ? "Mañana" : `${days} días`}</strong>
          </div>
        );
      })}
    </section>
  );
}

/** Panel de quien administra: invitar, ver la cuenta o reiniciarla. */
export function PartnerPanel() {
  const { partner, loaded, reload } = usePartner();
  const [link, setLink] = useState("");
  const [status, setStatus] = useState("");
  const [sure, setSure] = useState(false);

  const invite = () => {
    setStatus("");
    api
      .invite()
      .then(({ token }) => setLink(`${location.origin}/#invitacion=${token}`))
      .catch((e: Error) => setStatus(e.message));
  };
  const copy = () => void navigator.clipboard.writeText(link).then(() => setStatus("Enlace copiado."));

  return (
    <div className="card stack">
      <h3>{partner ? partner.name : "Tu pareja"}</h3>
      {partner ? (
        <>
          <p className="muted">Ya creó su cuenta.</p>
          <NotificationStatus />
          {partner.birthday && <p>Cumpleaños: {partner.birthday}</p>}
          {partner.anniversary && <p>Aniversario: {partner.anniversary}</p>}
          {partner.about && <p className="message">{partner.about}</p>}
        </>
      ) : (
        loaded && <p className="muted">Envíale el enlace para que cree su cuenta. Sirve una sola vez y dura 7 días.</p>
      )}

      {link ? (
        <>
          <input readOnly value={link} aria-label="Enlace de invitación" onFocus={(e) => e.target.select()} />
          {"share" in navigator && (
            <button className="btn primary block" onClick={() => void navigator.share({ title: "Macami", text: "Tengo algo para ti ♥", url: link }).catch(() => {})}>
              <Send size={18} /> Enviar
            </button>
          )}
          <button className="btn outline block" onClick={copy}>
            <Copy size={18} /> Copiar enlace
          </button>
        </>
      ) : (
        <button className="btn primary block" onClick={invite}>
          <UserPlus size={18} /> {partner ? "Nuevo enlace (si olvidó su contraseña)" : "Invitar a mi pareja"}
        </button>
      )}

      {partner && (
        <button
          className={sure ? "delete sure" : "delete"}
          onBlur={() => setSure(false)}
          onClick={() => {
            if (!sure) return setSure(true);
            api.removePartner().then(() => {
              setSure(false);
              reload();
            });
          }}
        >
          {sure ? "¿Seguro? Se cerrará su sesión" : "Eliminar su cuenta"}
        </button>
      )}
      {status && <p className="muted" role="status">{status}</p>}
    </div>
  );
}
