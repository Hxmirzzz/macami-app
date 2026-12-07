import { motion, useScroll, useSpring } from "motion/react";
import { useState } from "react";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { DeleteButton, NoteComposer, Photo, useNotes, useSong } from "../ui";

const when = (n: Note) => n.event_date ?? n.created_at.slice(0, 10);
const nice = (iso: string) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString("es", { day: "numeric", month: "long", year: "numeric" });

function Moment({ note, side, reload }: { note: Note; side: number; reload: () => void }) {
  const song = useSong(note.song_id);
  const { play } = usePlayer();
  return (
    <motion.article
      className={`moment ${side % 2 ? "right" : "left"}`}
      initial={{ opacity: 0, x: side % 2 ? 80 : -80, rotateY: side % 2 ? -25 : 25 }}
      whileInView={{ opacity: 1, x: 0, rotateY: 0 }}
      viewport={{ once: true, amount: 0.3 }}
      transition={{ type: "spring", stiffness: 70, damping: 16 }}
    >
      <time>{nice(when(note))}</time>
      <h3>{note.title}</h3>
      {note.attachment_ids.map((id) => (
        <Photo key={id} id={id} />
      ))}
      <p>{note.body}</p>
      <div className="row">
        {song && (
          <button onClick={() => play(song, note.song_start_seconds ?? 0)}>♪ {song.title}</button>
        )}
        <DeleteButton id={note.id} onDone={reload} />
      </div>
    </motion.article>
  );
}

export function Story() {
  const { notes, error, loading, reload } = useNotes("moment");
  const [writing, setWriting] = useState(false);
  const { scrollYProgress } = useScroll();
  const progress = useSpring(scrollYProgress, { stiffness: 90, damping: 20 });
  const sorted = [...notes].sort((a, b) => when(a).localeCompare(when(b)));

  return (
    <section>
      <header className="row spread">
        <h2>Nuestra historia</h2>
        <button className="primary" onClick={() => setWriting(!writing)}>
          {writing ? "Cancelar" : "Agregar momento"}
        </button>
      </header>
      <motion.div className="progress" style={{ scaleX: progress }} />
      {writing && (
        <NoteComposer
          kind="moment"
          onSaved={() => {
            setWriting(false);
            reload();
          }}
        />
      )}
      {error && <p className="error">{error}</p>}
      {!loading && !error && notes.length === 0 && <p className="muted">Agrega el primer momento juntos.</p>}
      <div className="timeline">
        {sorted.map((n, i) => (
          <Moment key={n.id} note={n} side={i} reload={reload} />
        ))}
      </div>
    </section>
  );
}
