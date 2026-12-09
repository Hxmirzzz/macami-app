import { Heart, Link2, Mail, Pause, Play, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { YouTubeClip } from "../youtube";
import { Empty, Loading, NoteActions, Photo, Problem, useApp, useNotes, useSeen, useSong } from "../ui";

function Envelope({ note, onClose }: { note: Note; onClose: () => void }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const song = useSong(note.song_id);
  const { play, stop, playing } = usePlayer();

  useEffect(() => stop, [stop]);

  const replay = () => song && play(song, note.song_start_seconds ?? 0, note.clip_seconds ?? undefined);

  const openIt = () => {
    setOpen(true);
    if (song) replay();
  };

  return (
    <motion.div className="overlay" role="dialog" aria-label={note.title} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <button className="icon-btn" onClick={onClose} aria-label="Cerrar">
        <X size={20} />
      </button>
      {!open ? (
        <>
          <motion.button
            className="envelope"
            onClick={openIt}
            disabled={Boolean(note.song_id) && !song}
            initial={{ scale: 0.6, rotateY: -90 }}
            animate={{ scale: 1, rotateY: 0 }}
            whileTap={{ scale: 0.96, rotateX: 12 }}
            transition={{ type: "spring", stiffness: 120, damping: 14 }}
            aria-label="Abrir la carta"
          >
            <span className="flap" />
            <span className="seal">
              <Heart size={26} fill="currentColor" />
            </span>
            <span className="to clip">{note.title}</span>
          </motion.button>
          <motion.p className="tap-hint" animate={{ opacity: [0.4, 1, 0.4] }} transition={{ repeat: Infinity, duration: 2 }}>
            Toca el sobre para abrirlo
          </motion.p>
        </>
      ) : (
        <motion.article
          className="letter"
          initial={{ opacity: 0, y: 140, rotateX: 55 }}
          animate={{ opacity: 1, y: 0, rotateX: 0 }}
          transition={{ type: "spring", stiffness: 90, damping: 15 }}
        >
          <h1>{note.title}</h1>
          {note.attachment_ids.map((id) => (
            <Photo key={id} id={id} />
          ))}
          <p className="message">{note.body}</p>
          {note.author && <p className="signature">con amor, {note.author}</p>}
          {song && (
            <div className="row chosen">
              {song.cover_url && <img className={playing ? "cover spin" : "cover"} src={song.cover_url} alt="" />}
              <span className="grow">
                <strong className="clip" style={{ display: "block" }}>{song.title}</strong>
                <small className="clip">{song.artist}</small>
              </span>
              <button className="icon-btn" onClick={playing ? stop : replay} aria-label={playing ? "Pausar" : "Reproducir"}>
                {playing ? <Pause size={18} /> : <Play size={18} />}
              </button>
            </div>
          )}
          {note.youtube_id && (
            <YouTubeClip videoId={note.youtube_id} start={note.song_start_seconds ?? 0} length={note.clip_seconds ?? 0} autoplay />
          )}
          {note.highlighted_line && (
            <motion.p className="dedicated-line" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.8 }}>
              “{note.highlighted_line}”
            </motion.p>
          )}
          <button
            className="btn outline block"
            onClick={() => void navigator.clipboard.writeText(`${location.origin}/#nota=${note.id}`).then(() => setCopied(true))}
          >
            <Link2 size={18} /> {copied ? "Enlace copiado" : "Copiar enlace"}
          </button>
        </motion.article>
      )}
    </motion.div>
  );
}

export function Dedications() {
  const { notes, error, loading, reload } = useNotes("dedication");
  const { compose, isAdmin } = useApp();
  const { isNew, markSeen } = useSeen();
  const [selected, setSelected] = useState<Note | null>(null);

  useEffect(() => {
    const id = location.hash.match(/^#nota=([0-9a-f]+)$/)?.[1];
    const found = notes.find((n) => n.id === id);
    if (found) setSelected(found);
  }, [notes]);

  useEffect(() => {
    if (selected) markSeen(selected.id);
  }, [selected, markSeen]);

  const close = () => {
    setSelected(null);
    history.replaceState(null, "", location.pathname);
  };

  if (error) return <Problem message={error} />;
  return (
    <>
      {loading && <Loading />}
      {!loading && notes.length === 0 && (
        <Empty
          icon={Mail}
          title="Aún no hay dedicatorias"
          text={isAdmin ? "Elige una canción, escribe unas palabras y envíaselas." : "Muy pronto aparecerá algo aquí para ti."}
          action={
            isAdmin && (
              <button className="btn primary" onClick={() => compose("dedication")}>
                Escribir la primera
              </button>
            )
          }
        />
      )}
      <div className="tiles">
        {notes.map((n, i) => (
          <motion.div key={n.id} className="tile" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
            {isNew(n) && <span className="chip-new">Nueva</span>}
            <button className="tile-open" onClick={() => setSelected(n)}>
              <span className="tile-art">
                <Mail size={32} />
              </span>
              <span>
                <strong>{n.title}</strong>
                <small>{n.author ? `De ${n.author}` : "Para ti"}</small>
              </span>
            </button>
            <NoteActions note={n} onDone={reload} />
          </motion.div>
        ))}
      </div>
      {createPortal(
        <AnimatePresence>{selected && <Envelope key={selected.id} note={selected} onClose={close} />}</AnimatePresence>,
        document.body,
      )}
    </>
  );
}
