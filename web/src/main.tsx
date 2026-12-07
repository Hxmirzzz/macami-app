import "@fontsource-variable/fraunces";
import "@fontsource-variable/plus-jakarta-sans";
import { Gamepad2, Heart, Images, Mail, Music, Pause, Play, type LucideIcon } from "lucide-react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import type { Kind } from "./api";
import { PlayerProvider, usePlayer } from "./player";
import "./styles.css";
import { AppContext, NoteComposer, Sheet, type Tab } from "./ui";
import { Cards } from "./views/Cards";
import { Games } from "./views/Games";
import { Home } from "./views/Home";
import { Music as MusicView, NowPlaying } from "./views/PlayerView";
import { Settings } from "./views/Settings";
import { Story } from "./views/Story";

const TABS: Record<Tab, [string, LucideIcon, () => React.ReactNode]> = {
  home: ["Inicio", Heart, Home],
  music: ["Música", Music, MusicView],
  cards: ["Cartas", Mail, Cards],
  story: ["Historia", Images, Story],
  games: ["Juegos", Gamepad2, Games],
};

const TITLES: Record<Kind, string> = { dedication: "Nueva dedicatoria", open_when: "Carta para después", moment: "Nuevo momento" };

function MiniPlayer({ onOpen }: { onOpen: () => void }) {
  const { song, playing, toggle } = usePlayer();
  if (!song) return null;
  return (
    <motion.div className="mini" initial={{ y: 40, opacity: 0 }} animate={{ y: 0, opacity: 1 }}>
      <button className="mini-info" onClick={onOpen} aria-label="Abrir reproductor">
        {song.cover_url && <img className={playing ? "cover spin" : "cover"} src={song.cover_url} alt="" />}
        <span className="grow">
          <strong className="clip">{song.title}</strong>
          <small className="clip">{song.artist}</small>
        </span>
      </button>
      <button className="icon-btn" onClick={toggle} aria-label={playing ? "Pausar" : "Reproducir"}>
        {playing ? <Pause size={20} /> : <Play size={20} />}
      </button>
    </motion.div>
  );
}

function App() {
  const [tab, setTab] = useState<Tab>(() => (location.hash.startsWith("#nota=") ? "cards" : "home"));
  const [composing, setComposing] = useState<{ kind: Kind; title: string } | null>(null);
  const [settings, setSettings] = useState(false);
  const [player, setPlayer] = useState(false);
  const [version, setVersion] = useState(0);
  const View = TABS[tab][2];

  const go = (next: Tab) => {
    setTab(next);
    window.scrollTo({ top: 0 });
  };

  return (
    <AppContext.Provider
      value={{
        go,
        version,
        compose: (kind, title = "") => setComposing({ kind, title }),
        openSettings: () => setSettings(true),
        openPlayer: () => setPlayer(true),
      }}
    >
      <MotionConfig reducedMotion="user">
        <div className="app">
          <AnimatePresence mode="wait">
            <motion.main
              key={tab}
              className="screen"
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
            >
              <View />
            </motion.main>
          </AnimatePresence>
        </div>

        <div className="dock">
          <MiniPlayer onOpen={() => setPlayer(true)} />
          <nav className="nav">
            {(Object.keys(TABS) as Tab[]).map((key) => {
              const [label, Icon] = TABS[key];
              return (
                <button key={key} className={key === tab ? "on" : ""} aria-current={key === tab ? "page" : undefined} onClick={() => go(key)}>
                  {key === tab && <motion.i layoutId="pill" />}
                  <Icon size={21} />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>

        <Sheet open={composing !== null} title={composing ? TITLES[composing.kind] : ""} onClose={() => setComposing(null)}>
          {composing && (
            <NoteComposer
              kind={composing.kind}
              initialTitle={composing.title}
              onSaved={() => {
                setComposing(null);
                setVersion((v) => v + 1);
              }}
            />
          )}
        </Sheet>
        <Sheet open={player} title="Sonando" full onClose={() => setPlayer(false)}>
          <NowPlaying />
        </Sheet>
        <Sheet open={settings} title="Ajustes" onClose={() => setSettings(false)}>
          <Settings onConnected={() => setVersion((v) => v + 1)} />
        </Sheet>
      </MotionConfig>
    </AppContext.Provider>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <PlayerProvider>
      <App />
    </PlayerProvider>
  </StrictMode>,
);
