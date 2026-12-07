import { Music as MusicIcon, Pause, Play, RotateCcw, RotateCw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, type Song, type Video } from "../api";
import { usePlayer } from "../player";
import { Vinyl } from "../Scene";
import { Empty, Header, Problem, Sheet, SongList, SongSearch, useApp } from "../ui";
import { YouTubeClip, YouTubeSearch } from "../youtube";

const fmt = (s: number) => `0:${String(Math.floor(s)).padStart(2, "0")}`;

function Lyrics() {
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
    <div className="stack">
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
        <label>
          ¿La letra va desfasada? Ajústala
          <input type="range" min={0} max={Math.max(60, (song?.duration_seconds ?? 200) - 30)} value={offset} onChange={(e) => setOffset(Number(e.target.value))} />
        </label>
      )}
    </div>
  );
}

export function NowPlaying() {
  const { song, playing, time, duration, error, toggle, seek } = usePlayer();
  if (!song) return <Empty icon={MusicIcon} title="Nada sonando" text="Elige una canción en Música." />;
  return (
    <div className="now">
      <Vinyl cover={song.cover_url} />
      <div>
        <h2>{song.title}</h2>
        <p className="muted">{song.artist}</p>
      </div>
      <div>
        <input type="range" aria-label="Posición" min={0} max={duration} step={0.1} value={time} onChange={(e) => seek(Number(e.target.value))} />
        <div className="times">
          <span>{fmt(time)}</span>
          <span>{fmt(duration)}</span>
        </div>
      </div>
      <div className="controls">
        <button className="icon-btn" onClick={() => seek(time - 5)} aria-label="Retroceder 5 segundos">
          <RotateCcw size={20} />
        </button>
        <button className="play" onClick={toggle} aria-label={playing ? "Pausar" : "Reproducir"}>
          {playing ? <Pause size={30} /> : <Play size={30} />}
        </button>
        <button className="icon-btn" onClick={() => seek(time + 5)} aria-label="Adelantar 5 segundos">
          <RotateCw size={20} />
        </button>
      </div>
      {error && <p className="muted" role="alert">{error}</p>}
      <Lyrics />
    </div>
  );
}

export function Music() {
  const { song, play } = usePlayer();
  const { openPlayer } = useApp();
  const [chart, setChart] = useState<Song[]>([]);
  const [error, setError] = useState("");
  const [video, setVideo] = useState<Video | null>(null);

  useEffect(() => {
    api.chart().then(setChart).catch((e: Error) => setError(e.message));
  }, []);

  const pick = (s: Song) => {
    play(s);
    openPlayer();
  };

  return (
    <>
      <Header eyebrow="Su banda sonora" title="Música" />
      <YouTubeSearch onPick={setVideo} fallback={<SongSearch onPick={pick} activeId={song?.id} />}>
        <h2>Populares hoy</h2>
        <p className="muted">Fragmentos de 30 segundos. Busca arriba para oír una completa.</p>
        {error && <Problem message={error} />}
        <SongList songs={chart} onPick={pick} activeId={song?.id} />
      </YouTubeSearch>
      <Sheet open={video !== null} title={video?.title ?? ""} onClose={() => setVideo(null)}>
        {video && <YouTubeClip videoId={video.id} start={0} length={0} autoplay />}
      </Sheet>
    </>
  );
}
