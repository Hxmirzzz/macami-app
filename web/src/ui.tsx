import { Camera, Play, Search, Trash2, X, type LucideIcon } from "lucide-react";
import { AnimatePresence, motion, useDragControls } from "motion/react";
import { createContext, useCallback, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { api, type Kind, type LyricsData, type NewNote, type Note, type Song } from "./api";

export type Tab = "home" | "music" | "cards" | "story" | "games";

export const AppContext = createContext<{
  go: (tab: Tab) => void;
  compose: (kind: Kind, title?: string) => void;
  openSettings: () => void;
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
  const { openSettings } = useApp();
  return (
    <div className="card stack" role="alert">
      <p>{message}</p>
      <button className="btn" onClick={openSettings}>
        Revisar conexión
      </button>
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

export function DeleteButton({ id, onDone }: { id: string; onDone: () => void }) {
  const [sure, setSure] = useState(false);
  return (
    <button
      className={sure ? "delete sure" : "delete"}
      aria-label="Borrar"
      onClick={() => {
        if (!sure) return setSure(true);
        api.deleteNote(id).then(onDone);
      }}
      onBlur={() => setSure(false)}
    >
      <Trash2 size={15} />
      {sure && "¿Borrar?"}
    </button>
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

export function NoteComposer({ kind, initialTitle = "", onSaved }: { kind: Kind; initialTitle?: string; onSaved: () => void }) {
  const [title, setTitle] = useState(initialTitle);
  const [body, setBody] = useState("");
  const [author, setAuthor] = useState(localStorage.getItem("macami_author") ?? "");
  const [date, setDate] = useState("");
  const [song, setSong] = useState<Song | null>(null);
  const [start, setStart] = useState(0);
  const [lyrics, setLyrics] = useState<LyricsData | null>(null);
  const [line, setLine] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setLyrics(null);
    setLine("");
    let alive = true;
    if (song && kind === "dedication") api.lyrics(song.id).then((l) => alive && setLyrics(l)).catch(() => {});
    return () => {
      alive = false;
    };
  }, [song, kind]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return setStatus("Ponle un título.");
    setSaving(true);
    setStatus("");
    try {
      const attachments = file ? [(await api.upload(file)).id] : [];
      const note: NewNote = {
        kind,
        title: title.trim(),
        body,
        author,
        song_id: song?.id ?? null,
        song_start_seconds: song ? start : null,
        highlighted_line: line || null,
        attachment_ids: attachments,
        unlock_at: kind === "open_when" && date ? new Date(`${date}T00:00:00`).toISOString() : null,
        event_date: kind === "moment" && date ? date : null,
      };
      localStorage.setItem("macami_author", author);
      await api.createNote(note);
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
        {file ? file.name : "Agregar una foto"}
        <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>

      <div className="stack">
        <h3>Canción</h3>
        {song ? (
          <>
            <div className="row chosen">
              {song.cover_url && <img className="cover" src={song.cover_url} alt="" />}
              <span className="grow">
                <strong className="clip" style={{ display: "block" }}>{song.title}</strong>
                <small className="clip">{song.artist}</small>
              </span>
              <button type="button" className="link" onClick={() => setSong(null)}>
                Cambiar
              </button>
            </div>
            <label>
              Empieza en el segundo {start}
              <input type="range" min={0} max={25} value={start} onChange={(e) => setStart(Number(e.target.value))} />
            </label>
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
          <SongSearch onPick={setSong} />
        )}
      </div>

      <div className="save">
        {status && <p className="muted" role="alert">{status}</p>}
        <button type="submit" className="btn primary block" disabled={saving}>
          {saving ? "Guardando…" : "Guardar"}
        </button>
      </div>
    </form>
  );
}
