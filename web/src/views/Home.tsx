import { CalendarHeart, ChevronRight, Lock, Mail, Music, Settings2 } from "lucide-react";
import { motion } from "motion/react";
import { Heart3D } from "../Scene";
import { Header, Problem, useApp, useNotes } from "../ui";

const greeting = () => {
  const h = new Date().getHours();
  return h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches";
};

export function Home() {
  const { go, compose, openSettings } = useApp();
  const { notes, error } = useNotes();
  const dedications = notes.filter((n) => n.kind === "dedication");
  const next = notes
    .filter((n) => n.locked && n.unlock_at)
    .sort((a, b) => a.unlock_at!.localeCompare(b.unlock_at!))[0];
  const days = next ? Math.max(1, Math.ceil((new Date(next.unlock_at!).getTime() - Date.now()) / 86_400_000)) : 0;

  return (
    <>
      <Header
        eyebrow={greeting()}
        title="Macami"
        action={
          <button className="icon-btn" onClick={openSettings} aria-label="Ajustes">
            <Settings2 size={20} />
          </button>
        }
      />

      <section className="hero">
        <Heart3D />
        <h2>{dedications[0] ? dedications[0].title : "Empiecen su historia"}</h2>
        <p className="muted">{dedications[0] ? "Hay una dedicatoria esperando." : "La primera canción dedicada se guarda aquí."}</p>
        <button className="btn primary" onClick={() => (dedications[0] ? go("cards") : compose("dedication"))}>
          {dedications[0] ? "Abrir mis cartas" : "Dedicar una canción"}
        </button>
      </section>

      {error && <Problem message={error} />}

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

      {next && (
        <button className="card row" style={{ textAlign: "left" }} onClick={() => go("cards")}>
          <span className="badge small">
            <Lock size={19} />
          </span>
          <span className="grow">
            <strong className="clip" style={{ display: "block" }}>{next.title}</strong>
            <small>Se abre en {days === 1 ? "1 día" : `${days} días`}</small>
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
