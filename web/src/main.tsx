import "@fontsource-variable/fraunces";
import "@fontsource-variable/plus-jakarta-sans";
import { Gamepad2, Heart, Images, Mail, Music, Pause, Play, type LucideIcon } from "lucide-react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { getSession, saveSession, SESSION_EXPIRED, type Kind, type Note, type Session } from "./api";
import { disableNotifications } from "./notifications";
import { PlayerProvider, usePlayer } from "./player";
import "./styles.css";
import { AppContext, forgetData, NoteComposer, Sheet, type Tab } from "./ui";
import { Cards } from "./views/Cards";
import { Games } from "./views/Games";
import { Home } from "./views/Home";
import { Login } from "./views/Login";
import { Register } from "./views/Register";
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

function App({ session, logout }: { session: Session; logout: () => void }) {
  const [tab, setTab] = useState<Tab>(() => (location.hash.startsWith("#nota=") ? "cards" : "home"));
  const [composing, setComposing] = useState<{ kind: Kind; note?: Note } | null>(null);
  const [settings, setSettings] = useState(false);
  const [player, setPlayer] = useState(false);
  const [version, setVersion] = useState(0);
  const View = TABS[tab][2];
  const isAdmin = session.role === "admin";

  // Lo que envíes aparece sin recargar: al volver a la app y cada 30 segundos.
  useEffect(() => {
    const refresh = () => document.visibilityState === "visible" && setVersion((v) => v + 1);
    const timer = setInterval(refresh, 30_000);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, []);

  const go = (next: Tab) => {
    setTab(next);
    window.scrollTo({ top: 0 });
  };

  return (
    <AppContext.Provider
      value={{
        go,
        version,
        compose: (kind) => setComposing({ kind }),
        edit: (note) => setComposing({ kind: note.kind, note }),
        logout,
        isAdmin,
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

        <Sheet open={composing !== null} title={composing ? (composing.note ? "Editar" : TITLES[composing.kind]) : ""} onClose={() => setComposing(null)}>
          {composing && (
            <NoteComposer
              kind={composing.kind}
              note={composing.note}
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
        <Sheet open={settings} title="Tu cuenta" onClose={() => setSettings(false)}>
          <Settings />
        </Sheet>
      </MotionConfig>
    </AppContext.Provider>
  );
}

const inviteFromUrl = () => location.hash.match(/^#invitacion=([\w-]+)$/)?.[1] ?? null;

function Root() {
  const [session, setSession] = useState(getSession);
  const [invite, setInvite] = useState(inviteFromUrl);
  const [notice, setNotice] = useState<string>();
  const { stop } = usePlayer();

  const change = (next: Session | null) => {
    forgetData(); // otra cuenta no debe ver lo que quedó en memoria
    saveSession(next);
    setSession(next);
    if (!next) stop();
  };

  useEffect(() => {
    const expired = () => change(null);
    window.addEventListener(SESSION_EXPIRED, expired);
    return () => window.removeEventListener(SESSION_EXPIRED, expired);
  });

  // El enlace abierto en una pestaña que ya estaba en la app también cuenta.
  useEffect(() => {
    const onHash = () => setInvite(inviteFromUrl());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const leaveInvite = () => {
    history.replaceState(null, "", location.pathname);
    setInvite(null);
  };

  if (invite) {
    return (
      <Register
        token={invite}
        onDone={(next, name) => {
          localStorage.setItem("macami_user", name);
          leaveInvite();
          change(next);
        }}
        onInvalid={(message) => {
          leaveInvite();
          setNotice(message);
        }}
      />
    );
  }

  // Primero se da de baja este dispositivo (necesita la sesión) y luego se sale.
  const logout = () => void disableNotifications().catch(() => {}).finally(() => change(null));

  return session ? (
    <App session={session} logout={logout} />
  ) : (
    <Login onLogin={change} notice={notice} />
  );
}

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  void navigator.serviceWorker.register("/sw.js");
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <PlayerProvider>
      <Root />
    </PlayerProvider>
  </StrictMode>,
);
