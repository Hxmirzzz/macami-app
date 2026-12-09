import { CalendarHeart, ChevronRight, Lock, Mail, Music, Settings2, UserPlus } from "lucide-react";
import { motion } from "motion/react";
import { InstallCard } from "../install";
import { NotificationsCard } from "../notifications";
import { Heart3D } from "../Scene";
import { Header, Loading, Problem, useApp, useNotes, useSeen } from "../ui";
import { Dates, usePartner } from "./Partner";

const greeting = () => {
  const h = new Date().getHours();
  return h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches";
};

export function Home() {
  const { go, compose, openSettings, isAdmin } = useApp();
  const { isNew } = useSeen();
  const { partner, loaded } = usePartner();
  const { notes, error, loading } = useNotes();
  const dedications = notes.filter((n) => n.kind === "dedication");
  const fresh = notes.filter(isNew).length;
  const next = notes
    .filter((n) => n.locked && n.unlock_at)
    .sort((a, b) => a.unlock_at!.localeCompare(b.unlock_at!))[0];
  const days = next ? Math.max(1, Math.ceil((new Date(next.unlock_at!).getTime() - Date.now()) / 86_400_000)) : 0;

  return (
    <>
      <Header
        eyebrow={!isAdmin && partner ? `${greeting()}, ${partner.name.split(" ")[0]}` : greeting()}
        title="Macami"
        action={
          <button className="icon-btn" onClick={openSettings} aria-label="Tu cuenta">
            <Settings2 size={20} />
          </button>
        }
      />

      <section className="hero">
        <Heart3D />
        <h2>{loading ? "Un momento…" : dedications[0] ? dedications[0].title : "Su historia empieza aquí"}</h2>
        <p className="muted">
          {loading
            ? "Estamos trayendo sus recuerdos."
            : fresh > 0
            ? `Tienes ${fresh === 1 ? "algo nuevo" : `${fresh} cosas nuevas`} por ver.`
            : dedications[0]
              ? "La última dedicatoria."
              : isAdmin
                ? "La primera canción dedicada se guarda aquí."
                : "Muy pronto habrá algo para ti."}
        </p>
        {!loading && !error && (dedications[0] || isAdmin) && (
          <button className="btn primary" onClick={() => (dedications[0] ? go("cards") : compose("dedication"))}>
            {dedications[0] ? "Abrir las cartas" : "Dedicar una canción"}
          </button>
        )}
      </section>

      {error && <Problem message={error} />}
      {loading && <Loading />}

      {isAdmin && loaded && !partner && (
        <button className="card row" style={{ textAlign: "left" }} onClick={openSettings}>
          <span className="badge small">
            <UserPlus size={19} />
          </span>
          <span className="grow">
            <strong style={{ display: "block" }}>Invita a tu pareja</strong>
            <small>Envíale su enlace para que cree la cuenta.</small>
          </span>
          <ChevronRight size={20} />
        </button>
      )}

      {partner && <Dates partner={partner} />}

      {!isAdmin && <NotificationsCard dismissable />}

      <InstallCard dismissable />

      {isAdmin && (
      <section className="actions">
        {(
          [
            ["Dedicar", Music, () => compose("dedication")],
            ["Carta", Mail, () => compose("open_when")],
            ["Momento", CalendarHeart, () => compose("moment")],
          ] as const
        ).map(([label, Icon, run]) => (
          <motion.button key={label} className="action" whileTap={{ scale: 0.94 }} onClick={run}>
            <span className="badge small">
              <Icon size={20} />
            </span>
            {label}
          </motion.button>
        ))}
      </section>
      )}

      {next && (
        <button className="card row" style={{ textAlign: "left" }} onClick={() => go("cards")}>
          <span className="badge small">
            <Lock size={19} />
          </span>
          <span className="grow">
            <strong className="clip" style={{ display: "block" }}>{next.title}</strong>
            <small>{isAdmin ? "Tu pareja la podrá abrir" : "Se abre"} en {days === 1 ? "1 día" : `${days} días`}</small>
          </span>
          <ChevronRight size={20} />
        </button>
      )}

      {dedications.length > 0 && (
        <section>
          <div className="section-head">
            <h2>Para ti</h2>
            <button className="link" onClick={() => go("cards")}>
              Ver todas
            </button>
          </div>
          <div className="carousel">
            {dedications.slice(0, 8).map((n) => (
              <button key={n.id} className="tile tile-open" onClick={() => {
                history.replaceState(null, "", `#nota=${n.id}`);
                go("cards");
              }}>
                <span className="tile-art">
                  <Mail size={30} />
                </span>
                <span>
                  <strong className="clip">{n.title}</strong>
                  <small className="clip">{n.author ? `De ${n.author}` : "Para ti"}</small>
                </span>
              </button>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
