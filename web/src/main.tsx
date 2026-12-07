import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { getToken } from "./api";
import { PlayerProvider, usePlayer } from "./player";
import { Background } from "./Scene";
import "./styles.css";
import { Dedications } from "./views/Dedications";
import { Games } from "./views/Games";
import { Letters } from "./views/Letters";
import { PlayerView } from "./views/PlayerView";
import { Settings } from "./views/Settings";
import { Story } from "./views/Story";

const TABS = {
  player: ["Música", PlayerView],
  dedications: ["Dedicatorias", Dedications],
  story: ["Historia", Story],
  letters: ["Abrir cuando", Letters],
  games: ["Juegos", Games],
  settings: ["Ajustes", Settings],
} as const;

type Tab = keyof typeof TABS;

function MiniPlayer() {
  const { song, playing, toggle } = usePlayer();
  if (!song) return null;
  return (
    <motion.div className="mini" initial={{ y: 80 }} animate={{ y: 0 }}>
      <span>
        <strong>{song.title}</strong>
        <small>{song.artist}</small>
      </span>
      <button onClick={toggle}>{playing ? "Pausa" : "Play"}</button>
    </motion.div>
  );
}

function App() {
  const [tab, setTab] = useState<Tab>(() =>
    location.hash.startsWith("#nota=") ? "dedications" : getToken() ? "player" : "settings",
  );
  const View = TABS[tab][1];
  return (
    <MotionConfig reducedMotion="user">
      <Background />
      <header className="top">
        <h1>Macami ♥</h1>
        <nav>
          {(Object.keys(TABS) as Tab[]).map((key) => (
            <button key={key} className={key === tab ? "tab on" : "tab"} onClick={() => setTab(key)}>
              {TABS[key][0]}
              {key === tab && <motion.i layoutId="underline" />}
            </button>
          ))}
        </nav>
      </header>
      <main>
        <AnimatePresence mode="wait">
          <motion.div
            key={tab}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.25 }}
          >
            <View />
          </motion.div>
        </AnimatePresence>
      </main>
      {tab !== "player" && <MiniPlayer />}
    </MotionConfig>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <PlayerProvider>
      <App />
    </PlayerProvider>
  </StrictMode>,
);
