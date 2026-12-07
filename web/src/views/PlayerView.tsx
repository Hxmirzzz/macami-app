import { motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { api, type Song } from "../api";
import { usePlayer } from "../player";
import { Vinyl } from "../Scene";
import { SongList, SongSearch } from "../ui";

const fmt = (s: number) => `0:${String(Math.floor(s)).padStart(2, "0")}`;

export function Lyrics() {
  const { lyrics, lyricsState, time, offset, setOffset, song } = usePlayer();
  const box = useRef<HTMLDivElement>(null);
  const estimated = lyrics?.source.endsWith("+estimated") ?? false;
  const clock = time + (estimated ? 0 : offset);
  let active = -1;
  lyrics?.lines.forEach((l, i) => {
    if (l.t <= clock) active = i;
  });

  useEffect(() => {
    const el = box.current?.querySelector<HTMLElement>(".on");
    if (el && box.current) box.current.scrollTo({ top: el.offsetTop - box.current.clientHeight / 2, behavior: "smooth" });
  }, [active]);

  if (lyricsState === "loading") return <p className="muted">Buscando la letra…</p>;
  if (lyricsState !== "ok" || !lyrics) return <p className="muted">Esta canción no tiene letra disponible.</p>;
  return (
    <>
      <div className="lyrics" ref={box}>
        {lyrics.lines.map((l, i) => (
          <p key={i} className={i === active ? "on" : ""}>
            {l.text}
          </p>
        ))}
      </div>
      {estimated ? (
        <p className="muted">Tiempos aproximados.</p>
      ) : (
        <label className="muted">
          Ajustar letra: el fragmento empieza en el segundo {offset}
          <input type="range" min={0} max={Math.max(60, (song?.duration_seconds ?? 200) - 30)} value={offset} onChange={(e) => setOffset(Number(e.target.value))} />
        </label>
      )}
    </>
  );
}

export function PlayerView() {
  const { song, playing, time, duration, error, play, toggle, seek } = usePlayer();
  const [chart, setChart] = useState<Song[]>([]);
  const [chartError, setChartError] = useState("");

  useEffect(() => {
    api.chart().then(setChart).catch((e: Error) => setChartError(e.message));
  }, []);

  return (
    <div className="two-columns">
      <section className="panel center">
        <Vinyl cover={song?.cover_url ?? null} />
        {song ? (
          <motion.div key={song.id} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="now">
            <h2>{song.title}</h2>
            <p className="muted">{song.artist}</p>
            <div className="row">
              <button className="primary" onClick={toggle}>
                {playing ? "Pausa" : "Play"}
              </button>
              <span>{fmt(time)}</span>
              <input type="range" aria-label="Posición" min={0} max={duration} step={0.1} value={time} onChange={(e) => seek(Number(e.target.value))} />
              <span>{fmt(duration)}</span>
            </div>
            {error && <p className="error">{error}</p>}
            <Lyrics />
          </motion.div>
        ) : (
          <p className="muted">Elige una canción para empezar.</p>
        )}
      </section>
      <section className="panel">
        <h2>Buscar</h2>
        <SongSearch onPick={(s) => play(s)} />
        <h2>Populares</h2>
        {chartError && <p className="error">{chartError}</p>}
        <SongList songs={chart} onPick={(s) => play(s)} />
      </section>
    </div>
  );
}
