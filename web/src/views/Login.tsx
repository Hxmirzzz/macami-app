import { Heart, Lock } from "lucide-react";
import { motion } from "motion/react";
import { useState, type FormEvent } from "react";
import { api, type Session } from "../api";
import { Heart3D } from "../Scene";

export function Login({ onLogin }: { onLogin: (s: Session) => void }) {
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!password) return setStatus("Escribe tu clave.");
    setBusy(true);
    setStatus("");
    try {
      onLogin(await api.login(password));
    } catch (err) {
      setStatus((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <div className="app login">
      <motion.div className="login-box" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }}>
        <Heart3D />
        <h1>Macami</h1>
        <p className="muted">Un lugar solo para nosotros.</p>
        <form className="composer" onSubmit={submit}>
          <label>
            Tu clave
            <input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          <button className="btn primary block" disabled={busy}>
            {busy ? <Heart size={18} /> : <Lock size={18} />} {busy ? "Entrando…" : "Entrar"}
          </button>
          <p className="muted" role="alert">{status}</p>
        </form>
      </motion.div>
    </div>
  );
}
