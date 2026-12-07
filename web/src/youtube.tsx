import { Pause, Play, Search } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { api, type Video } from "./api";
import { usePlayer } from "./player";

/** Reconoce los enlaces habituales de YouTube (o el id suelto). */
export function youtubeId(text: string): string | null {
  const value = text.trim();
  if (/^[\w-]{11}$/.test(value)) return value;
  try {
    const url = new URL(value.includes("://") ? value : `https://${value}`);
    const host = url.hostname.replace(/^(www|m|music)\./, "");
    let id: string | null = null;
    if (host === "youtu.be") id = url.pathname.slice(1).split("/")[0];
    else if (host === "youtube.com" || host === "youtube-nocookie.com") {
      id = url.searchParams.get("v") ?? url.pathname.match(/^\/(?:shorts|embed|live)\/([\w-]{11})/)?.[1] ?? null;
    }
    return id && /^[\w-]{11}$/.test(id) ? id : null;
  } catch {
    return null;
  }
}

type YTPlayer = {
  playVideo: () => void;
  pauseVideo: () => void;
  seekTo: (seconds: number, allowSeekAhead: boolean) => void;
  getCurrentTime: () => number;
  getDuration: () => number;
  getPlayerState: () => number;
  destroy: () => void;
};
type YTApi = { Player: new (el: HTMLElement, options: object) => YTPlayer };
declare global {
  interface Window {
    YT?: YTApi;
    onYouTubeIframeAPIReady?: () => void;
  }
}

let apiPromise: Promise<YTApi> | null = null;
function loadApi(): Promise<YTApi> {
  apiPromise ??= new Promise((resolve, reject) => {
    if (window.YT?.Player) return resolve(window.YT);
    window.onYouTubeIframeAPIReady = () => resolve(window.YT!);
    const script = document.createElement("script");
    script.src = "https://www.youtube.com/iframe_api";
    script.onerror = () => {
      apiPromise = null;
      reject(new Error("sin YouTube"));
    };
    document.head.append(script);
  });
  return apiPromise;
}

const PLAYING = 1;
const ENDED = 0;

/** Reproductor oficial (visible, como exige YouTube) limitado al trozo elegido. */
function useYouTube(videoId: string, start: number, length: number, loop: boolean, autoplay: boolean) {
  const host = useRef<HTMLDivElement>(null);
  const player = useRef<YTPlayer | null>(null);
  const range = useRef({ start, length });
  range.current = { start, length };
  const [duration, setDuration] = useState(0);
  const [time, setTime] = useState(start);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState("");
  const { stop } = usePlayer();

  useEffect(() => {
    let alive = true;
    let timer = 0;
    setDuration(0);
    setError("");
    stop(); // que no suenen dos canciones a la vez
    loadApi()
      .then((YT) => {
        if (!alive || !host.current) return;
        const mount = document.createElement("div");
        host.current.replaceChildren(mount);
        player.current = new YT.Player(mount, {
          host: "https://www.youtube-nocookie.com",
          videoId,
          width: "100%",
          height: "100%",
          playerVars: { playsinline: 1, rel: 0, autoplay: autoplay ? 1 : 0, start: range.current.start },
          events: {
            onReady: () => alive && setDuration(Math.floor(player.current!.getDuration())),
            onError: () => alive && setError("Este video no se puede reproducir fuera de YouTube. Prueba con otro."),
          },
        });
        timer = window.setInterval(() => {
          const p = player.current;
          if (!p?.getPlayerState) return;
          const state = p.getPlayerState();
          const now = p.getCurrentTime();
          setPlaying(state === PLAYING);
          setTime(now);
          setDuration((d) => d || Math.floor(p.getDuration()));
          const { start: from, length: size } = range.current;
          const over = state === ENDED || (size > 0 && state === PLAYING && now >= from + size);
          if (!over) return;
          if (loop) {
            p.seekTo(from, true);
            p.playVideo();
          } else if (state === PLAYING) p.pauseVideo();
        }, 200);
      })
      .catch(() => alive && setError("No se pudo cargar YouTube. Revisa tu conexión."));
    return () => {
      alive = false;
      clearInterval(timer);
      player.current?.destroy?.();
      player.current = null;
    };
  }, [videoId, loop, autoplay, stop]);

  const playFrom = useCallback((seconds: number, commit = true) => {
    player.current?.seekTo?.(seconds, commit);
    player.current?.playVideo?.();
  }, []);
  const pause = useCallback(() => player.current?.pauseVideo?.(), []);

  return { host, duration, time, playing, error, playFrom, pause };
}

/** Lo que ve quien recibe la canción. */
export function YouTubeClip({ videoId, start, length, autoplay = false }: { videoId: string; start: number; length: number; autoplay?: boolean }) {
  const { host, error, playFrom } = useYouTube(videoId, start, length, false, autoplay);
  return (
    <div className="stack">
      <div className="video" ref={host} />
      {error ? (
        <p className="muted" role="alert">{error}</p>
      ) : (
        <button type="button" className="btn outline block" onClick={() => playFrom(start)}>
          <Play size={17} /> {start || length ? "Escuchar mi parte" : "Escuchar"}
        </button>
      )}
      <a className="link" href={`https://youtu.be/${videoId}?t=${start}`} target="_blank" rel="noreferrer">
        Abrir en YouTube
      </a>
    </div>
  );
}

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const LENGTHS = [15, 20, 30, 0];

/** Elegir cualquier parte de la canción completa. */
export function YouTubeTrimmer({ videoId, start, length, onChange }: { videoId: string; start: number; length: number; onChange: (start: number, length: number) => void }) {
  const { host, duration, time, playing, error, playFrom, pause } = useYouTube(videoId, start, length, true, false);
  const track = useRef<HTMLDivElement>(null);
  const grab = useRef<number | null>(null);
  const latest = useRef(start);
  const [dragging, setDragging] = useState(false);

  const size = length || Math.max(duration - start, 0);
  const last = Math.max(duration - (length || 1), 0);
  const clamp = (v: number, max = last) => Math.round(Math.max(0, Math.min(v, max)));

  const secondsAt = (clientX: number) => {
    const box = track.current!.getBoundingClientRect();
    return ((clientX - box.left) / box.width) * duration;
  };
  const drag = (clientX: number) => {
    const from = clamp(secondsAt(clientX) - grab.current!);
    if (from === latest.current) return;
    latest.current = from;
    onChange(from, length);
    playFrom(from, false);
  };
  const down = (e: PointerEvent<HTMLDivElement>) => {
    if (!duration) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const at = secondsAt(e.clientX);
    grab.current = length && at >= start && at <= start + length ? at - start : length / 2;
    latest.current = -1;
    setDragging(true);
    drag(e.clientX);
  };
  const up = () => {
    if (grab.current === null) return;
    grab.current = null;
    setDragging(false);
    playFrom(Math.max(latest.current, 0), true);
  };
  const jump = (from: number, nextLength = length) => {
    const to = clamp(from, Math.max(duration - (nextLength || 1), 0));
    onChange(to, nextLength);
    playFrom(to);
  };
  const key = (e: KeyboardEvent) => {
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    jump(start + step);
  };

  const percent = (s: number) => `${duration ? Math.min(s / duration, 1) * 100 : 0}%`;

  return (
    <div className="trimmer">
      <div className="video" ref={host} />
      {error ? (
        <p className="auth-error" role="alert">{error}</p>
      ) : (
        <>
          <p className="trim-hint">{duration ? "Desliza para elegir cualquier parte" : "Cargando la canción…"}</p>
          <div
            ref={track}
            className={dragging ? "timeline-track dragging" : "timeline-track"}
            role="slider"
            tabIndex={0}
            aria-label="Parte de la canción"
            aria-valuemin={0}
            aria-valuemax={last}
            aria-valuenow={start}
            aria-valuetext={`Desde ${clock(start)}`}
            onPointerDown={down}
            onPointerMove={(e) => grab.current !== null && drag(e.clientX)}
            onPointerUp={up}
            onPointerCancel={up}
            onKeyDown={key}
          >
            <div className="window" style={{ left: percent(start), width: percent(size) }} />
            <i className="head" style={{ left: percent(time) }} />
          </div>
          <div className="trim-bar">
            <button type="button" className="trim-play" disabled={!duration} onClick={() => (playing ? pause() : playFrom(start))} aria-label={playing ? "Pausar" : "Escuchar"}>
              {playing ? <Pause size={20} /> : <Play size={20} />}
            </button>
            <button type="button" className="nudge" onClick={() => jump(start - 1)} aria-label="Un segundo antes">−1s</button>
            <span className="trim-time">
              {clock(start)} – {length ? clock(start + length) : "final"}
            </span>
            <button type="button" className="nudge" onClick={() => jump(start + 1)} aria-label="Un segundo después">+1s</button>
          </div>
          <div className="clip-options wide" role="group" aria-label="Duración">
            {LENGTHS.map((l) => (
              <button type="button" key={l} className={l === length ? "on" : ""} aria-pressed={l === length} onClick={() => jump(start, l)}>
                {l ? `${l}s` : "Hasta el final"}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

/**
 * Buscador dentro de la app. Si el servidor no tiene clave de YouTube,
 * muestra `fallback` (la búsqueda de 30 s).
 */
export function YouTubeSearch({ onPick, fallback, children }: { onPick: (v: Video) => void; fallback: ReactNode; children?: ReactNode }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Video[] | null>(null);
  const [status, setStatus] = useState("");
  const [missing, setMissing] = useState(false);

  const run = async () => {
    const text = q.trim();
    if (!text) return;
    // Pegar un enlace también funciona, sin gastar búsquedas.
    const direct = text.includes("youtu") ? youtubeId(text) : null;
    if (direct) return onPick({ id: direct, title: "Video de YouTube", channel: "", thumbnail: "" });
    setStatus("Buscando…");
    try {
      const found = await api.videos(text);
      setResults(found);
      setStatus(found.length ? "" : "No encontramos esa canción.");
    } catch (e) {
      if ((e as { status?: number }).status === 501) setMissing(true);
      else setStatus((e as Error).message);
    }
  };

  if (missing) return <>{fallback}</>;

  return (
    <div className="stack">
      <div className="search">
        <Search size={18} />
        <input
          type="search"
          enterKeyHint="search"
          value={q}
          placeholder="Canción o artista"
          aria-label="Buscar canción completa"
          onChange={(e) => {
            setQ(e.target.value);
            if (!e.target.value) {
              setResults(null);
              setStatus("");
            }
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              void run();
            }
          }}
        />
        <button type="button" className="btn primary small" onClick={run}>
          Buscar
        </button>
      </div>
      {status && <p className="muted" role="status">{status}</p>}
      {results ? (
        <ul className="songs">
          {results.map((v) => (
            <li key={v.id}>
              <button type="button" className="song" onClick={() => onPick(v)}>
                <img src={v.thumbnail} alt="" loading="lazy" />
                <span className="grow">
                  <strong className="clip">{v.title}</strong>
                  <small className="clip">{v.channel}</small>
                </span>
                <Play size={18} className="song-play" />
              </button>
            </li>
          ))}
        </ul>
      ) : (
        children
      )}
    </div>
  );
}
