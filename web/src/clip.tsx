import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { Song } from "./api";
import { usePlayer } from "./player";

export const PREVIEW = 30;
export const CLIPS = [15, 20, 30];
export const DEFAULT_CLIP = 15;
const BARS = 56;

const clock = (s: number) => `0:${String(s).padStart(2, "0")}`;
const clamp = (v: number, max: number) => Math.max(0, Math.min(v, max));
/** Onda de relleno mientras se analiza el audio (o si el navegador no puede). */
const placeholder = Array.from({ length: BARS }, (_, i) => 0.35 + 0.25 * Math.abs(Math.sin(i * 0.7) * Math.cos(i * 0.23)));

function useWaveform(songId: string) {
  const [peaks, setPeaks] = useState(placeholder);
  useEffect(() => {
    let alive = true;
    setPeaks(placeholder);
    fetch(`/api/songs/${songId}/audio`)
      .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject()))
      .then((buffer) => new OfflineAudioContext(1, 1, 44100).decodeAudioData(buffer))
      .then((audio) => {
        const samples = audio.getChannelData(0);
        const size = Math.floor(samples.length / BARS);
        const raw = Array.from({ length: BARS }, (_, bar) => {
          let sum = 0;
          for (let i = bar * size; i < (bar + 1) * size; i += 16) sum += samples[i] * samples[i];
          return Math.sqrt(sum / (size / 16));
        });
        const max = Math.max(...raw) || 1;
        if (alive) setPeaks(raw.map((v) => 0.15 + 0.85 * (v / max)));
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [songId]);
  return peaks;
}

/** Recorte al estilo de las historias: arrastra la ventana y escucha en vivo. */
export function ClipPicker({ song, start, length, onChange }: { song: Song; start: number; length: number; onChange: (start: number, length: number) => void }) {
  const { play, stop, setSegment, position, playing, song: current } = usePlayer();
  const sounding = playing && current?.id === song.id;
  const peaks = useWaveform(song.id);
  const track = useRef<HTMLDivElement>(null);
  const grab = useRef<number | null>(null);
  const head = useRef<HTMLElement>(null);
  const [dragging, setDragging] = useState(false);

  useEffect(() => stop, [stop]);

  // La línea que avanza dentro del trozo elegido.
  useEffect(() => {
    if (!sounding) return;
    let frame = 0;
    const move = () => {
      if (head.current) head.current.style.left = `${clamp(position() / PREVIEW, 1) * 100}%`;
      frame = requestAnimationFrame(move);
    };
    move();
    return () => cancelAnimationFrame(frame);
  }, [sounding, position]);

  const listen = (from: number, size: number) => {
    if (sounding) setSegment(from, size);
    else play(song, from, size, true);
  };

  const choose = (from: number, size: number) => {
    if (from === start && size === length) return;
    onChange(from, size);
    listen(from, size);
  };

  const secondsAt = (clientX: number) => {
    const box = track.current!.getBoundingClientRect();
    return ((clientX - box.left) / box.width) * PREVIEW;
  };

  const down = (e: PointerEvent<HTMLDivElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    const at = secondsAt(e.clientX);
    // Si tocas dentro de la ventana la arrastras; fuera, salta centrada ahí.
    grab.current = at >= start && at <= start + length ? at - start : length / 2;
    setDragging(true);
    const from = Math.round(clamp(at - grab.current, PREVIEW - length));
    onChange(from, length);
    listen(from, length);
  };
  const move = (e: PointerEvent<HTMLDivElement>) => {
    if (grab.current === null) return;
    choose(Math.round(clamp(secondsAt(e.clientX) - grab.current, PREVIEW - length)), length);
  };
  const up = () => {
    grab.current = null;
    setDragging(false);
  };

  const key = (e: KeyboardEvent) => {
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    choose(clamp(start + step, PREVIEW - length), length);
  };

  return (
    <div className="trimmer">
      <p className="trim-hint">{length === PREVIEW ? "Sonarán los 30 segundos completos" : "Desliza para elegir la parte"}</p>
      <div
        ref={track}
        className={dragging ? "wave dragging" : "wave"}
        role="slider"
        tabIndex={0}
        aria-label="Parte de la canción"
        aria-valuemin={0}
        aria-valuemax={PREVIEW - length}
        aria-valuenow={start}
        aria-valuetext={`De ${clock(start)} a ${clock(start + length)}`}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerCancel={up}
        onKeyDown={key}
      >
        {peaks.map((peak, i) => {
          const at = ((i + 0.5) / BARS) * PREVIEW;
          return <span key={i} className={at >= start && at <= start + length ? "in" : ""} style={{ height: `${peak * 100}%` }} />;
        })}
        <div className="window" style={{ left: `${(start / PREVIEW) * 100}%`, width: `${(length / PREVIEW) * 100}%` }} />
        {sounding && <i ref={head} className="head" />}
      </div>
      <div className="trim-bar">
        <button type="button" className="trim-play" onClick={() => (sounding ? stop() : play(song, start, length, true))} aria-label={sounding ? "Pausar" : "Escuchar"}>
          {sounding ? <Pause size={20} /> : <Play size={20} />}
        </button>
        <span className="trim-time">
          {clock(start)} – {clock(start + length)}
        </span>
        <div className="clip-options" role="group" aria-label="Duración">
          {CLIPS.map((c) => (
            <button type="button" key={c} className={c === length ? "on" : ""} aria-pressed={c === length} onClick={() => choose(Math.min(start, PREVIEW - c), c)}>
              {c}s
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
