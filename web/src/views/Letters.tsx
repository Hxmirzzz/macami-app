import { Lock, MailOpen, Play } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useState } from "react";
import type { Note } from "../api";
import { usePlayer } from "../player";
import { YouTubeClip } from "../youtube";
import { Empty, Loading, NoteActions, Photo, Problem, Sheet, useApp, useNotes, useSeen, useSong } from "../ui";

function countdown(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  return d > 0 ? `${d} d ${h} h` : `${h} h ${m} min ${s % 60} s`;
}

function Content({ note }: { note: Note }) {
  const song = useSong(note.song_id);
  const { play } = usePlayer();
  return (
    <div className="stack">
      {note.attachment_ids.map((id) => (
        <Photo key={id} id={id} />
      ))}
      <p className="message">{note.body}</p>
      {note.author && <p className="signature">con amor, {note.author}</p>}
      {note.youtube_id && <YouTubeClip videoId={note.youtube_id} start={note.song_start_seconds ?? 0} length={note.clip_seconds ?? 0} />}
      {song && (
        <button className="btn primary block" onClick={() => play(song, note.song_start_seconds ?? 0, note.clip_seconds ?? undefined)}>
          <Play size={18} /> Escuchar {song.title}
        </button>
      )}
    </div>
  );
}

function Tile({ note, now, reload, onOpen, fresh }: { note: Note; now: number; reload: () => void; onOpen: () => void; fresh: boolean }) {
  const { isAdmin } = useApp();
  const [shake, setShake] = useState(0);
  const remaining = note.unlock_at ? new Date(note.unlock_at).getTime() - now : 0;
  const due = note.locked && remaining <= 0;

  useEffect(() => {
    if (due) reload();
  }, [due, reload]);

  return (
    <motion.div
      key={shake}
      className={note.locked ? "tile locked" : "tile"}
      animate={shake ? { x: [0, -8, 8, -5, 5, 0] } : { x: 0 }}
    >
      {fresh && <span className="chip-new">Nueva</span>}
      <button className="tile-open" onClick={() => (note.locked && !isAdmin ? setShake((s) => s + 1) : onOpen())}>
        <span className="tile-art">{note.locked ? <Lock size={30} /> : <MailOpen size={32} />}</span>
        <span>
          <strong>{note.title}</strong>
          <small>{note.locked ? `Se abre en ${countdown(remaining)}` : "Toca para abrir"}</small>
        </span>
      </button>
      <NoteActions note={note} onDone={reload} />
    </motion.div>
  );
}

export function Letters() {
  const { notes, error, loading, reload } = useNotes("open_when");
  const { compose, isAdmin } = useApp();
  const { isNew, markSeen } = useSeen();
  const [now, setNow] = useState(Date.now());
  const [selected, setSelected] = useState<Note | null>(null);

  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  if (error) return <Problem message={error} />;
  return (
    <>
      {loading && <Loading />}
      {!loading && notes.length === 0 && (
        <Empty
          icon={Lock}
          title="Cartas para después"
          text={isAdmin ? "Déjale palabras para cuando te extrañe o para una fecha especial." : "Aquí aparecerán cartas guardadas para ti."}
          action={
            isAdmin && (
              <button className="btn primary" onClick={() => compose("open_when")}>
                Escribir una carta
              </button>
            )
          }
        />
      )}
      <div className="tiles">
        {notes.map((n) => (
          <Tile
            key={n.id}
            note={n}
            now={now}
            reload={reload}
            fresh={isNew(n)}
            onOpen={() => {
              markSeen(n.id);
              setSelected(n);
            }}
          />
        ))}
      </div>
      <Sheet open={selected !== null} title={selected?.title ?? ""} onClose={() => setSelected(null)}>
        {selected && <Content note={selected} />}
      </Sheet>
    </>
  );
}
