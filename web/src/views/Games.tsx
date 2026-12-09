import { motion } from "motion/react";
import { useEffect, useMemo, useState } from "react";
import { api, type Song } from "../api";
import { usePlayer } from "../player";
import { Header, Loading, Problem, useNotes } from "../ui";

const shuffle = <T,>(list: T[]) => {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
};

function Quiz({ pool }: { pool: Song[] }) {
  const { play, stop } = usePlayer();
  const [round, setRound] = useState<{ answer: Song; options: Song[] } | null>(null);
  const [picked, setPicked] = useState("");
  const [score, setScore] = useState({ ok: 0, total: 0 });

  useEffect(() => stop, [stop]);

  const next = () => {
    const options = shuffle(pool).slice(0, 4);
    const answer = options[Math.floor(Math.random() * options.length)];
    setRound({ answer, options });
    setPicked("");
    play(answer, 0, 5);
  };

  return (
    <div className="card stack">
      <h3>Adivina la canción en 5 segundos</h3>
      <p className="muted">
        Aciertos: {score.ok} de {score.total}
      </p>
      {pool.length < 4 ? (
        <p className="muted">Cargando canciones…</p>
      ) : (
        <>
          <div className="row wrap">
            <button className="btn primary" onClick={next}>
              {round ? "Siguiente" : "Empezar"}
            </button>
            {round && <button className="btn" onClick={() => play(round.answer, 0, 5)}>Repetir audio</button>}
          </div>
          <div className="options">
            {round?.options.map((o) => (
              <button
                key={o.id}
                disabled={Boolean(picked)}
                className={picked && o.id === round.answer.id ? "option good" : picked === o.id ? "option bad" : "option"}
                onClick={() => {
                  setPicked(o.id);
                  setScore((s) => ({ ok: s.ok + (o.id === round.answer.id ? 1 : 0), total: s.total + 1 }));
                }}
              >
                {o.title} · {o.artist}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export function Games() {
  const { notes, error, loading } = useNotes();
  const { play } = usePlayer();
  const [ours, setOurs] = useState<Song[]>([]);
  const [chart, setChart] = useState<Song[]>([]);

  useEffect(() => {
    api.chart().then(setChart).catch(() => {});
  }, []);

  useEffect(() => {
    const ids = [...new Set(notes.map((n) => n.song_id).filter((id): id is string => Boolean(id)))];
    let alive = true;
    Promise.all(ids.slice(0, 30).map((id) => api.song(id).catch(() => null))).then(
      (songs) => alive && setOurs(songs.filter((s): s is Song => s !== null)),
    );
    return () => {
      alive = false;
    };
  }, [notes]);

  const pool = useMemo(() => (ours.length >= 4 ? ours : [...ours, ...chart.filter((c) => !ours.some((o) => o.id === c.id))]), [ours, chart]);
  const day = Math.floor(Date.now() / 86_400_000);
  const today = ours.length ? ours[day % ours.length] : chart[day % (chart.length || 1)];

  const count = (kind: string) => notes.filter((n) => n.kind === kind).length;
  const artists = notes.reduce<Record<string, number>>((acc, n) => {
    const artist = ours.find((s) => s.id === n.song_id)?.artist;
    if (artist) acc[artist] = (acc[artist] ?? 0) + 1;
    return acc;
  }, {});
  const topArtist = Object.entries(artists).sort((a, b) => b[1] - a[1])[0]?.[0];
  const months = notes.reduce<Record<string, number>>((acc, n) => {
    const m = n.created_at.slice(0, 7);
    acc[m] = (acc[m] ?? 0) + 1;
    return acc;
  }, {});
  const max = Math.max(1, ...Object.values(months));

  return (
    <>
      <Header eyebrow="Para jugar juntos" title="Juegos" />
      {error && <Problem message={error} />}
      {loading && <Loading />}
      {today && (
        <div className="card row">
          {today.cover_url && <img className="cover" src={today.cover_url} alt="" />}
          <span className="grow">
            <small>Canción del día</small>
            <strong className="clip" style={{ display: "block" }}>{today.title}</strong>
            <small className="clip">{today.artist}</small>
          </span>
          <button className="btn primary small" onClick={() => play(today)}>
            Escuchar
          </button>
        </div>
      )}
      <Quiz pool={pool} />
      <h2>Nosotros en números</h2>
      <div className="stats">
        {[
          ["Dedicatorias", loading ? "…" : count("dedication")],
          ["Momentos", loading ? "…" : count("moment")],
          ["Cartas", loading ? "…" : count("open_when")],
          ["Artista #1", topArtist ?? "—"],
        ].map(([label, value]) => (
          <motion.div key={label} className="card" whileInView={{ scale: [0.8, 1.05, 1] }} viewport={{ once: true }}>
            <small>{label}</small>
            <strong>{value}</strong>
          </motion.div>
        ))}
      </div>
      <div className="card stack">
        <h3>Recuerdos creados por mes</h3>
        {Object.entries(months)
          .sort()
          .map(([m, n]) => (
            <div className="bar" key={m}>
              <span>{m}</span>
              <motion.i initial={{ width: 0 }} whileInView={{ width: `${(n / max) * 70}%` }} viewport={{ once: true }} />
              <b>{n}</b>
            </div>
          ))}
      </div>
    </>
  );
}
