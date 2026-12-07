import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, type Kind, type LyricsData, type NewNote, type Note, type Song } from "./api";

export function useNotes(kind?: Kind) {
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
  useEffect(reload, [reload]);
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
      className="ghost danger"
      onClick={(e) => {
        e.stopPropagation();
        if (!sure) return setSure(true);
        api.deleteNote(id).then(onDone);
      }}
      onBlur={() => setSure(false)}
    >
      {sure ? "¿Seguro? Borrar" : "Borrar"}
    </button>
  );
}

export function SongSearch({ onPick }: { onPick: (s: Song) => void }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Song[]>([]);
  const [status, setStatus] = useState("");

  const run = async () => {
    if (!q.trim()) return;
    setStatus("Buscando…");
    try {
      const found = await api.search(q.trim());
      setResults(found);
      setStatus(found.length ? "" : "Sin resultados.");
    } catch (e) {
      setStatus((e as Error).message);
    }
  };

  return (
    <div>
      <div className="row">
        <input
          value={q}
          placeholder="Canción o artista"
          aria-label="Buscar canción"
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              void run();
            }
          }}
        />
        <button type="button" onClick={run}>
          Buscar
        </button>
      </div>
      {status && <p className="muted">{status}</p>}
      <SongList songs={results} onPick={onPick} />
    </div>
  );
}

export function SongList({ songs, onPick }: { songs: Song[]; onPick: (s: Song) => void }) {
  return (
    <ul className="songs">
      {songs.map((s) => (
        <li key={s.id}>
          <button type="button" className="song" onClick={() => onPick(s)}>
            {s.cover_url && <img src={s.cover_url} alt="" />}
            <span>
              <strong>{s.title}</strong>
              <small>{s.artist}</small>
            </span>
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
    setStatus("Guardando…");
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
    <form className="panel composer" onSubmit={submit}>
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
        <textarea value={body} maxLength={5000} rows={4} onChange={(e) => setBody(e.target.value)} />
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
      <label>
        Foto (opcional, máx. 5 MB)
        <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>
      <fieldset>
        <legend>Canción (opcional)</legend>
        {song ? (
          <>
            <p>
              <strong>{song.title}</strong> · {song.artist}{" "}
              <button type="button" className="ghost" onClick={() => setSong(null)}>
                Cambiar
              </button>
            </p>
            <label>
              Empieza en el segundo {start} del fragmento
              <input type="range" min={0} max={25} value={start} onChange={(e) => setStart(Number(e.target.value))} />
            </label>
            {lyrics && (
              <>
                <p className="muted">Toca la línea que quieres dedicar:</p>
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
      </fieldset>
      <div className="row">
        <button type="submit" className="primary" disabled={saving}>
          Guardar
        </button>
        <span className="muted" role="status">
          {status}
        </span>
      </div>
    </form>
  );
}
