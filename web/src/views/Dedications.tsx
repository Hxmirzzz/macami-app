import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { DeleteButton, NoteComposer, Photo, useNotes, useSong } from "../ui";

function Envelope({ note, onClose, onReply }: { note: Note; onClose: () => void; onReply: () => void }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const song = useSong(note.song_id);
  const { play, stop, playing, toggle } = usePlayer();

  useEffect(() => stop, [stop]);

  const openIt = () => {
    setOpen(true);
    if (song) play(song, note.song_start_seconds ?? 0);
  };

  return (
    <motion.div className="overlay" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <button className="ghost close" onClick={onClose}>
        Cerrar
      </button>
      {!open ? (
        <motion.button
          className="envelope"
          onClick={openIt}
          disabled={Boolean(note.song_id) && !song}
          initial={{ scale: 0.6, rotateY: -90 }}
          animate={{ scale: 1, rotateY: 0 }}
          whileHover={{ scale: 1.05, rotateX: 8 }}
          transition={{ type: "spring", stiffness: 120, damping: 14 }}
          aria-label="Abrir la carta"
        >
          <span className="flap" />
          <span className="seal">♥</span>
          <span className="to">{note.title}</span>
        </motion.button>
      ) : (
        <motion.article
          className="letter"
          initial={{ opacity: 0, y: 120, rotateX: 60 }}
          animate={{ opacity: 1, y: 0, rotateX: 0 }}
          transition={{ type: "spring", stiffness: 90, damping: 15 }}
        >
          <h2>{note.title}</h2>
          {note.attachment_ids.map((id) => (
            <Photo key={id} id={id} />
          ))}
          <p className="message">{note.body}</p>
          {note.author && <p className="signature">— {note.author}</p>}
          {song && (
            <div className="row song-chip">
              {song.cover_url && <img className={playing ? "spin" : ""} src={song.cover_url} alt="" />}
              <span>
                <strong>{song.title}</strong>
                <small>{song.artist}</small>
              </span>
              <button onClick={toggle}>{playing ? "Pausa" : "Play"}</button>
            </div>
          )}
          {note.highlighted_line && (
            <motion.p
              className="dedicated-line"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.8 }}
            >
              “{note.highlighted_line}”
            </motion.p>
          )}
          <div className="row">
            <button className="primary" onClick={onReply}>
              Responder con una canción
            </button>
            <button
              onClick={() => {
                void navigator.clipboard.writeText(`${location.origin}/#nota=${note.id}`).then(() => setCopied(true));
              }}
            >
              {copied ? "Enlace copiado" : "Copiar enlace"}
            </button>
          </div>
        </motion.article>
      )}
    </motion.div>
  );
}

export function Dedications() {
  const { notes, error, loading, reload } = useNotes("dedication");
  const [selected, setSelected] = useState<Note | null>(null);
  const [writing, setWriting] = useState<string | null>(null);

  useEffect(() => {
    const id = location.hash.match(/^#nota=([0-9a-f]+)$/)?.[1];
    const found = notes.find((n) => n.id === id);
    if (found) setSelected(found);
  }, [notes]);

  const close = () => {
    setSelected(null);
    history.replaceState(null, "", location.pathname);
  };

  return (
    <section>
      <header className="row spread">
        <h2>Dedicatorias</h2>
        <button className="primary" onClick={() => setWriting(writing === null ? "" : null)}>
          {writing === null ? "Nueva dedicatoria" : "Cancelar"}
        </button>
      </header>
      {writing !== null && (
        <NoteComposer
          key={writing}
          kind="dedication"
          initialTitle={writing}
          onSaved={() => {
            setWriting(null);
            reload();
          }}
        />
      )}
      {error && <p className="error">{error}</p>}
      {!loading && !error && notes.length === 0 && <p className="muted">Escribe la primera dedicatoria.</p>}
      <div className="grid">
        {notes.map((n, i) => (
          <motion.div
            key={n.id}
            className="card"
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.06 }}
            whileHover={{ y: -6, rotate: -1 }}
          >
            <button className="open-card" onClick={() => setSelected(n)}>
              <span className="big">✉</span>
              <strong>{n.title}</strong>
              <small>{n.author ? `De ${n.author}` : "Para ti"}</small>
            </button>
            <DeleteButton id={n.id} onDone={reload} />
          </motion.div>
        ))}
      </div>
      <AnimatePresence>
        {selected && (
          <Envelope
            key={selected.id}
            note={selected}
            onClose={close}
            onReply={() => {
              setWriting(`Re: ${selected.title}`.slice(0, 120));
              close();
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
          />
        )}
      </AnimatePresence>
    </section>
  );
}
