import { Camera, Pencil, Play, Search, Trash2, X, type LucideIcon } from "lucide-react";
import { AnimatePresence, motion, useDragControls } from "motion/react";
import { createContext, useCallback, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { api, type Kind, type LyricsData, type NewNote, type Note, type Song } from "./api";
import { ClipPicker, DEFAULT_CLIP, PREVIEW } from "./clip";
import { usePlayer } from "./player";
import { youtubeId, YouTubeTrimmer } from "./youtube";

export type Tab = "home" | "music" | "cards" | "story" | "games";

export const AppContext = createContext<{
  go: (tab: Tab) => void;
  compose: (kind: Kind) => void;
  openSettings: () => void;
  edit: (note: Note) => void;
  logout: () => void;
  isAdmin: boolean;
  openPlayer: () => void;
  /** Cambia cada vez que se guarda algo, para recargar listas. */
  version: number;
}>(null!);
export const useApp = () => useContext(AppContext);

export function useNotes(kind?: Kind) {
  const { version } = useApp();
  const [notes, setNotes] = useState<Note[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const reload = useCallback(() => {
    api
      .notes(kind)
      .then((n) => {
        setNotes(n);
        setError("");
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [kind]);
  useEffect(reload, [reload, version]);
  return { notes, error, loading, reload };
}

const SEEN_KEY = "macami_seen";
const readSeen = (): string[] => {
  try {
    return JSON.parse(localStorage.getItem(SEEN_KEY) ?? "[]");
  } catch {
    return [];
  }
};

export function useSeen() {
  const { isAdmin } = useApp();
  const [seen, setSeen] = useState(readSeen);
  const markSeen = useCallback((id: string) => {
    const next = [...new Set([...readSeen(), id])];
    localStorage.setItem(SEEN_KEY, JSON.stringify(next));
    setSeen(next);
  }, []);
  const isNew = (note: Note) => !isAdmin && !note.locked && !seen.includes(note.id);
  return { isNew, markSeen };
}

export function useSong(id: string | null) {
  const [song, setSong] = useState<Song | null>(null);
  useEffect(() => {
    setSong(null);
    let alive = true;
    if (id) api.song(id).then((s) => alive && setSong(s)).catch(() => {});
    return () => {
      alive = false;
    };
  }, [id]);
  return song;
}

export function Header({ eyebrow, title, action }: { eyebrow: string; title: string; action?: ReactNode }) {
  return (
    <header className="header">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
      </div>
      {action}
    </header>
  );
}

export function Empty({ icon: Icon, title, text, action }: { icon: LucideIcon; title: string; text: string; action?: ReactNode }) {
  return (
    <div className="card empty">
      <span className="badge">
        <Icon size={26} />
      </span>
      <h2>{title}</h2>
      <p className="muted">{text}</p>
      {action}
    </div>
  );
}

export function Problem({ message }: { message: string }) {
  return (
    <div className="card stack" role="alert">
      <p>{message}</p>
    </div>
  );
}

/** Hoja inferior estilo app: se cierra tocando fuera o arrastrando el encabezado. */
export function Sheet({ open, title, full, onClose, children }: { open: boolean; title: string; full?: boolean; onClose: () => void; children: ReactNode }) {
  const drag = useDragControls();
  useEffect(() => {
    if (!open) return;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);
  return createPortal(
    <AnimatePresence>
      {open && (
        <motion.div className="scrim" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.div
            className={full ? "sheet full" : "sheet"}
            role="dialog"
            aria-label={title}
            onClick={(e) => e.stopPropagation()}
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            drag="y"
            dragListener={false}
            dragControls={drag}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.6 }}
            onDragEnd={(_, info) => info.offset.y > 120 && onClose()}
          >
            <div className="sheet-head" onPointerDown={(e) => drag.start(e)} style={{ touchAction: "none" }}>
              <h2>{title}</h2>
              <button className="icon-btn" onClick={onClose} aria-label="Cerrar">
                <X size={20} />
              </button>
            </div>
            <div className="sheet-body">{children}</div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
}

export function Photo({ id }: { id: string }) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    let alive = true;
    let made = "";
    api
      .mediaUrl(id)
      .then((u) => {
        made = u;
        if (alive) setUrl(u);
      })
      .catch(() => {});
    return () => {
      alive = false;
      if (made.startsWith("blob:")) URL.revokeObjectURL(made);
    };
  }, [id]);
  return url ? <img className="photo" src={url} alt="Recuerdo adjunto" /> : null;
}

/** Editar y borrar: solo para quien administra. */
export function NoteActions({ note, onDone }: { note: Note; onDone: () => void }) {
  const { isAdmin, edit } = useApp();
  const [sure, setSure] = useState(false);
  if (!isAdmin) return null;
  return (
    <div className="note-actions">
      <button className="delete" aria-label={`Editar ${note.title}`} onClick={() => edit(note)}>
        <Pencil size={15} />
      </button>
      <button
        className={sure ? "delete sure" : "delete"}
        aria-label={`Borrar ${note.title}`}
        onClick={() => {
          if (!sure) return setSure(true);
          api.deleteNote(note.id).then(onDone);
        }}
        onBlur={() => setSure(false)}
      >
        <Trash2 size={15} />
        {sure && "¿Borrar?"}
      </button>
    </div>
  );
}

export function SongSearch({ onPick, activeId, children }: { onPick: (s: Song) => void; activeId?: string; children?: ReactNode }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Song[] | null>(null);
  const [status, setStatus] = useState("");

  const run = async () => {
    if (!q.trim()) return;
    setStatus("Buscando…");
    try {
      const found = await api.search(q.trim());
      setResults(found);
      setStatus(found.length ? "" : "No encontramos esa canción.");
    } catch (e) {
      setStatus((e as Error).message);
    }
  };

  return (
    <div className="stack">
      <div className="search">
        <Search size={18} />
        <input
          type="search"
          enterKeyHint="search"
          value={q}
          placeholder="Canción o artista"
          aria-label="Buscar canción"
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
      {status && <p className="muted">{status}</p>}
      {results ? <SongList songs={results} onPick={onPick} activeId={activeId} /> : children}
    </div>
  );
}

export function SongList({ songs, onPick, activeId }: { songs: Song[]; onPick: (s: Song) => void; activeId?: string }) {
  return (
    <ul className="songs">
      {songs.map((s) => (
        <li key={s.id}>
          <button type="button" className={s.id === activeId ? "song on" : "song"} onClick={() => onPick(s)}>
            {s.cover_url ? <img src={s.cover_url} alt="" loading="lazy" /> : <span className="cover" />}
            <span className="grow">
              <strong className="clip">{s.title}</strong>
              <small className="clip">{s.artist}</small>
            </span>
            <Play size={18} className="song-play" />
          </button>
        </li>
      ))}
    </ul>
  );
}

export function NoteComposer({ kind, note, onSaved }: { kind: Kind; note?: Note; onSaved: () => void }) {
  const initialDate =
    kind === "moment" ? (note?.event_date ?? "") : note?.unlock_at ? new Date(note.unlock_at).toLocaleDateString("en-CA") : "";
  const [title, setTitle] = useState(note?.title ?? "");
  const [body, setBody] = useState(note?.body ?? "");
  const [author, setAuthor] = useState(note?.author ?? localStorage.getItem("macami_author") ?? "");
  const [date, setDate] = useState(initialDate);
  const [songId, setSongId] = useState(note?.song_id ?? null);
  const [videoId, setVideoId] = useState(note?.youtube_id ?? null);
  const [source, setSource] = useState<"youtube" | "deezer">(note?.song_id ? "deezer" : "youtube");
  const [videoStart, setVideoStart] = useState(note?.youtube_id ? (note.song_start_seconds ?? 0) : 0);
  const [videoLength, setVideoLength] = useState(note?.youtube_id ? (note.clip_seconds ?? 0) : DEFAULT_CLIP);
  const [link, setLink] = useState("");
  const [picked, setPicked] = useState<Song | null>(null);
  const loaded = useSong(picked ? null : songId);
  const song = picked ?? loaded;
  const { play, stop } = usePlayer();
  const [length, setLength] = useState(note ? (note.clip_seconds ?? PREVIEW) : DEFAULT_CLIP);
  const [start, setStart] = useState(Math.min(note?.song_start_seconds ?? 0, PREVIEW - (note ? (note.clip_seconds ?? PREVIEW) : DEFAULT_CLIP)));
  const [lyrics, setLyrics] = useState<LyricsData | null>(null);
  const [line, setLine] = useState(note?.highlighted_line ?? "");
  const [photos, setPhotos] = useState(note?.attachment_ids ?? []);
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setLyrics(null);
    let alive = true;
    if (songId && kind === "dedication") api.lyrics(songId).then((l) => alive && setLyrics(l)).catch(() => {});
    return () => {
      alive = false;
    };
  }, [songId, kind]);

  const chooseLink = (value: string) => {
    setLink(value);
    const id = youtubeId(value);
    if (!id) return;
    setVideoId(id);
    setVideoStart(0);
    setVideoLength(DEFAULT_CLIP);
    chooseSong(null);
    setLink("");
  };

  const chooseSong = (next: Song | null) => {
    setPicked(next);
    setSongId(next?.id ?? null);
    setLine("");
    setStart(0);
    setLength(DEFAULT_CLIP);
    // Suena desde el mismo toque: así el celular permite reproducir.
    if (next) play(next, 0, DEFAULT_CLIP, true);
    else stop();
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return setStatus("Ponle un título.");
    setSaving(true);
    setStatus("");
    try {
      const attachments = file ? [(await api.upload(file)).id] : photos;
      const data: NewNote = {
        kind,
        title: title.trim(),
        body,
        author,
        // Una nota lleva una sola canción: video de YouTube o fragmento de Deezer.
        song_id: videoId ? null : songId,
        song_start_seconds: videoId ? videoStart : songId ? start : null,
        clip_seconds: videoId ? videoLength : songId ? length : null,
        youtube_id: videoId ?? (note?.youtube_id ? "" : null),
        highlighted_line: line || null,
        attachment_ids: attachments,
        unlock_at:
          kind !== "open_when" || !date
            ? null
            : date === initialDate
              ? (note?.unlock_at ?? null)
              : new Date(`${date}T00:00:00`).toISOString(),
        event_date: kind === "moment" && date ? date : null,
      };
      localStorage.setItem("macami_author", author);
      await (note ? api.updateNote(note.id, data) : api.createNote(data));
      onSaved();
    } catch (err) {
      setStatus((err as Error).message);
      setSaving(false);
    }
  };

  return (
    <form className="composer" onSubmit={submit}>
      <label>
        Título
        <input
          value={title}
          maxLength={120}
          placeholder={kind === "open_when" ? "Cuando me extrañes" : kind === "moment" ? "Nuestro primer viaje" : "Para ti"}
          onChange={(e) => setTitle(e.target.value)}
        />
      </label>
      <label>
        Mensaje
        <textarea value={body} maxLength={5000} rows={4} placeholder="Escribe lo que sientes…" onChange={(e) => setBody(e.target.value)} />
      </label>
      <label>
        De parte de
        <input value={author} maxLength={60} onChange={(e) => setAuthor(e.target.value)} />
      </label>
      {kind !== "dedication" && (
        <label>
          {kind === "moment" ? "Fecha del momento" : "Se abre a partir de (opcional)"}
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
      )}
      <label className="file-drop">
        <Camera size={22} />
        {file ? file.name : photos.length ? "Cambiar la foto" : "Agregar una foto"}
        <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>

      {photos.length > 0 && !file && (
        <button type="button" className="link" onClick={() => setPhotos([])}>
          Quitar la foto actual
        </button>
      )}

      <div className="stack">
        <h3>Canción</h3>
        {!videoId && !songId && (
          <div className="clip-options wide" role="group" aria-label="Origen de la canción">
            <button type="button" className={source === "youtube" ? "on" : ""} onClick={() => setSource("youtube")}>
              YouTube (completa)
            </button>
            <button type="button" className={source === "deezer" ? "on" : ""} onClick={() => setSource("deezer")}>
              Buscar (30 s)
            </button>
          </div>
        )}
        {videoId ? (
          <>
            <YouTubeTrimmer
              videoId={videoId}
              start={videoStart}
              length={videoLength}
              onChange={(s, l) => {
                setVideoStart(s);
                setVideoLength(l);
              }}
            />
            <button type="button" className="link" onClick={() => setVideoId(null)}>
              Cambiar canción
            </button>
            {kind === "dedication" && (
              <label>
                Frase que quieres dedicar (opcional)
                <input value={line} maxLength={300} placeholder="Escribe la frase de la canción" onChange={(e) => setLine(e.target.value)} />
              </label>
            )}
          </>
        ) : !songId && source === "youtube" ? (
          <>
            <label>
              Pega el enlace de YouTube
              <input type="url" inputMode="url" value={link} placeholder="https://youtu.be/…" onChange={(e) => chooseLink(e.target.value)} />
            </label>
            {link && <p className="auth-error">Ese enlace no parece de un video de YouTube.</p>}
            <a className="link" href="https://www.youtube.com" target="_blank" rel="noreferrer">
              Abrir YouTube para copiar el enlace
            </a>
          </>
        ) : songId && !song ? (
          <p className="muted">Cargando la canción…</p>
        ) : song ? (
          <>
            <div className="row chosen">
              {song.cover_url && <img className="cover" src={song.cover_url} alt="" />}
              <span className="grow">
                <strong className="clip" style={{ display: "block" }}>{song.title}</strong>
                <small className="clip">{song.artist}</small>
              </span>
              <button type="button" className="link" onClick={() => chooseSong(null)}>
                Cambiar
              </button>
            </div>
            <ClipPicker
              song={song}
              start={start}
              length={length}
              onChange={(s, l) => {
                setStart(s);
                setLength(l);
              }}
            />
            {lyrics && (
              <>
                <p className="muted">Toca la línea que quieres dedicar.</p>
                <div className="pick-lines">
                  {lyrics.lines.map((l, i) => (
                    <button type="button" key={i} className={line === l.text ? "line on" : "line"} onClick={() => setLine(line === l.text ? "" : l.text)}>
                      {l.text}
                    </button>
                  ))}
                </div>
              </>
            )}
          </>
        ) : (
          <SongSearch onPick={chooseSong} />
        )}
      </div>

      <div className="save">
        {status && <p className="muted" role="alert">{status}</p>}
        <button type="submit" className="btn primary block" disabled={saving}>
          {saving ? "Guardando…" : note ? "Guardar cambios" : "Enviar"}
        </button>
      </div>
    </form>
  );
}
