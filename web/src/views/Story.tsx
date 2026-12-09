import { Images, Music, Plus } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { YouTubeClip } from "../youtube";
import { Empty, Loading, Header, NoteActions, Photo, Problem, useApp, useNotes, useSong } from "../ui";

const when = (n: Note) => n.event_date ?? n.created_at.slice(0, 10);
const nice = (iso: string) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString("es", { day: "numeric", month: "long", year: "numeric" });

function Moment({ note, reload }: { note: Note; reload: () => void }) {
  const song = useSong(note.song_id);
  const { play } = usePlayer();
  const [video, setVideo] = useState(false);
  return (
    <motion.article
      className="moment card"
      initial={{ opacity: 0, y: 40, scale: 0.95 }}
      whileInView={{ opacity: 1, y: 0, scale: 1 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{ type: "spring", stiffness: 80, damping: 16 }}
    >
      {note.attachment_ids.map((id) => (
        <Photo key={id} id={id} />
      ))}
      <time>{nice(when(note))}</time>
      <h2>{note.title}</h2>
      {note.body && <p className="message">{note.body}</p>}
      {video && note.youtube_id && (
        <YouTubeClip videoId={note.youtube_id} start={note.song_start_seconds ?? 0} length={note.clip_seconds ?? 0} autoplay />
      )}
      <div className="row">
        {note.youtube_id && (
          <button className="btn small" onClick={() => setVideo(!video)}>
            <Music size={15} /> {video ? "Ocultar" : "Nuestra canción"}
          </button>
        )}
        {song && (
          <button className="btn small grow" onClick={() => play(song, note.song_start_seconds ?? 0, note.clip_seconds ?? undefined)}>
            <Music size={15} /> <span className="clip">{song.title}</span>
          </button>
        )}
        <span style={{ marginLeft: "auto" }}>
          <NoteActions note={note} onDone={reload} />
        </span>
      </div>
    </motion.article>
  );
}

export function Story() {
  const { notes, error, loading, reload } = useNotes("moment");
  const { compose, isAdmin } = useApp();
  const sorted = [...notes].sort((a, b) => when(a).localeCompare(when(b)));

  return (
    <>
      <Header
        eyebrow="Momento a momento"
        title="Nuestra historia"
        action={
          isAdmin && (
            <button className="icon-btn" onClick={() => compose("moment")} aria-label="Agregar momento">
              <Plus size={22} />
            </button>
          )
        }
      />
      {error && <Problem message={error} />}
      {loading && <Loading />}
      {!loading && !error && notes.length === 0 && (
        <Empty
          icon={Images}
          title="Su historia empieza aquí"
          text={isAdmin ? "Guarda el primer recuerdo con foto, fecha y canción." : "Los recuerdos de los dos aparecerán aquí."}
          action={
            isAdmin && (
              <button className="btn primary" onClick={() => compose("moment")}>
                Agregar momento
              </button>
            )
          }
        />
      )}
      {sorted.length > 0 && (
        <div className="timeline">
          {sorted.map((n) => (
            <Moment key={n.id} note={n} reload={reload} />
          ))}
        </div>
      )}
    </>
  );
}
