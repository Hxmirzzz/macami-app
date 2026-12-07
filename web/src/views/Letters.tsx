import { motion } from "motion/react";
import { useEffect, useState } from "react";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { DeleteButton, NoteComposer, Photo, useNotes, useSong } from "../ui";

function countdown(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(s / 86400)} d ${Math.floor((s % 86400) / 3600)} h ${Math.floor((s % 3600) / 60)} min ${s % 60} s`;
}

function Letter({ note, now, reload }: { note: Note; now: number; reload: () => void }) {
  const [flipped, setFlipped] = useState(false);
  const song = useSong(note.song_id);
  const { play } = usePlayer();
  const remaining = note.unlock_at ? new Date(note.unlock_at).getTime() - now : 0;

  useEffect(() => {
    if (note.locked && remaining <= 0) reload();
  }, [note.locked, remaining <= 0, reload]);

  return (
    <motion.div className="flip" layout>
      <motion.div className="flip-inner" animate={{ rotateY: flipped ? 180 : 0 }} transition={{ type: "spring", stiffness: 80, damping: 14 }}>
        <div className="face card" inert={flipped}>
          <button
            className="open-card"
            onClick={() => !note.locked && setFlipped(true)}
            aria-disabled={note.locked}
          >
            <span className="big">{note.locked ? "🔒" : "💌"}</span>
            <strong>{note.title}</strong>
            <small>{note.locked ? `Se abre en ${countdown(remaining)}` : "Toca para abrir"}</small>
          </button>
          <DeleteButton id={note.id} onDone={reload} />
        </div>
        <div className="face back card" inert={!flipped}>
          <div className="scroll">
            <p className="message">{note.body}</p>
            {note.attachment_ids.map((id) => (
              <Photo key={id} id={id} />
            ))}
            {note.author && <p className="signature">— {note.author}</p>}
          </div>
          <div className="row">
            {song && <button onClick={() => play(song, note.song_start_seconds ?? 0)}>♪ Escuchar</button>}
            <button className="ghost" onClick={() => setFlipped(false)}>
              Cerrar
            </button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

export function Letters() {
  const { notes, error, loading, reload } = useNotes("open_when");
  const [writing, setWriting] = useState(false);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <section>
      <header className="row spread">
        <h2>Abrir cuando…</h2>
        <button className="primary" onClick={() => setWriting(!writing)}>
          {writing ? "Cancelar" : "Nueva carta"}
        </button>
      </header>
      {writing && (
        <NoteComposer
          kind="open_when"
          onSaved={() => {
            setWriting(false);
            reload();
          }}
        />
      )}
      {error && <p className="error">{error}</p>}
      {!loading && !error && notes.length === 0 && <p className="muted">Deja una carta para más adelante.</p>}
      <div className="grid">
        {notes.map((n) => (
          <Letter key={n.id} note={n} now={now} reload={reload} />
        ))}
      </div>
    </section>
  );
}
