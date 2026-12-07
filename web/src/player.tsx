import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api, type LyricsData, type Song } from "./api";

type PlayerApi = {
  song: Song | null;
  lyrics: LyricsData | null;
  lyricsState: "idle" | "loading" | "none" | "ok";
  playing: boolean;
  time: number;
  duration: number;
  offset: number;
  error: string;
  /** Nivel de graves 0..1, leído por la escena 3D en cada frame. */
  level: { current: number };
  play: (song: Song, startAt?: number, stopAfter?: number) => void;
  toggle: () => void;
  seek: (t: number) => void;
  setOffset: (s: number) => void;
  stop: () => void;
};

const Ctx = createContext<PlayerApi | null>(null);
export const usePlayer = () => useContext(Ctx)!;

export function PlayerProvider({ children }: { children: ReactNode }) {
  const audioRef = useRef<HTMLAudioElement>(new Audio());
  const analyser = useRef<AnalyserNode | null>(null);
  const audioCtx = useRef<AudioContext | null>(null);
  const level = useRef(0);
  const stopAt = useRef<number | null>(null);
  const wanted = useRef("");

  const [song, setSong] = useState<Song | null>(null);
  const [lyrics, setLyrics] = useState<LyricsData | null>(null);
  const [lyricsState, setLyricsState] = useState<PlayerApi["lyricsState"]>("idle");
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(30);
  const [offset, setOffsetState] = useState(30);
  const [error, setError] = useState("");

  useEffect(() => {
    const a = audioRef.current;
    const onTime = () => {
      setTime(a.currentTime);
      if (stopAt.current !== null && a.currentTime >= stopAt.current) a.pause();
    };
    const onMeta = () => Number.isFinite(a.duration) && setDuration(a.duration);
    const onPlay = () => setPlaying(true);
    const onPause = () => setPlaying(false);
    a.addEventListener("timeupdate", onTime);
    a.addEventListener("loadedmetadata", onMeta);
    a.addEventListener("play", onPlay);
    a.addEventListener("pause", onPause);

    let frame = 0;
    const data = new Uint8Array(64);
    const loop = () => {
      let target = 0;
      if (analyser.current && !a.paused) {
        analyser.current.getByteFrequencyData(data);
        target = data.slice(0, 8).reduce((s, v) => s + v, 0) / (8 * 255);
      }
      level.current += (target - level.current) * 0.2;
      frame = requestAnimationFrame(loop);
    };
    loop();
    return () => {
      cancelAnimationFrame(frame);
      a.pause();
      a.removeEventListener("timeupdate", onTime);
      a.removeEventListener("loadedmetadata", onMeta);
      a.removeEventListener("play", onPlay);
      a.removeEventListener("pause", onPause);
    };
  }, []);

  const ensureAnalyser = () => {
    if (!audioCtx.current) {
      const ctx = new AudioContext();
      const node = ctx.createAnalyser();
      node.fftSize = 128;
      ctx.createMediaElementSource(audioRef.current).connect(node);
      node.connect(ctx.destination);
      audioCtx.current = ctx;
      analyser.current = node;
    }
    void audioCtx.current.resume();
  };

  const play = useCallback((next: Song, startAt = 0, stopAfter?: number) => {
    const a = audioRef.current;
    ensureAnalyser();
    wanted.current = next.id;
    stopAt.current = stopAfter ? startAt + stopAfter : null;
    setError("");
    setSong(next);
    setTime(startAt);
    a.src = `/api/songs/${next.id}/audio`;
    // El salto solo es fiable cuando el navegador ya conoce la duración.
    a.onloadedmetadata = () => {
      if (startAt > 0) a.currentTime = startAt;
    };
    a.play().catch(() => setError("No se pudo reproducir. Pulsa play o prueba otra canción."));

    const saved = Number(localStorage.getItem(`offset:${next.id}`) ?? 30);
    setOffsetState(saved);
    setLyrics(null);
    setLyricsState("loading");
    api
      .lyrics(next.id)
      .then((l) => {
        if (wanted.current !== next.id) return;
        setLyrics(l);
        setLyricsState("ok");
      })
      .catch(() => wanted.current === next.id && setLyricsState("none"));
  }, []);

  const toggle = useCallback(() => {
    const a = audioRef.current;
    stopAt.current = null;
    if (a.paused) void a.play().catch(() => setError("No se pudo reproducir."));
    else a.pause();
  }, []);

  const seek = useCallback((t: number) => {
    const a = audioRef.current;
    stopAt.current = null;
    a.currentTime = Math.max(0, Math.min(t, a.duration || 30));
    setTime(a.currentTime);
  }, []);

  const setOffset = (s: number) => {
    setOffsetState(s);
    if (song) localStorage.setItem(`offset:${song.id}`, String(s));
  };

  const stop = useCallback(() => audioRef.current.pause(), []);

  return (
    <Ctx.Provider
      value={{ song, lyrics, lyricsState, playing, time, duration, offset, error, level, play, toggle, seek, setOffset, stop }}
    >
      {children}
    </Ctx.Provider>
  );
}
