import { Heart, UserRound } from "lucide-react";
import { motion } from "motion/react";
import { useState, type FormEvent } from "react";
import { api, type Session } from "../api";
import { Heart3D } from "../Scene";
import { AuthShell, PasswordInput } from "./auth";

export function Login({ onLogin, notice }: { onLogin: (s: Session) => void; notice?: string }) {
  const [username, setUsername] = useState(localStorage.getItem("macami_user") ?? "");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) return setStatus("Escribe tu usuario y tu contraseña.");
    setBusy(true);
    setStatus("");
    try {
      const session = await api.login(username.trim(), password);
      localStorage.setItem("macami_user", username.trim());
      onLogin(session);
    } catch (err) {
      setStatus((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <AuthShell art={<Heart3D />} title="Hola, otra vez" subtitle={notice ?? "Entra a su rincón privado."}>
      <form className="auth-form" onSubmit={submit}>
        <label className="field">
          <UserRound size={19} />
          <input
            autoComplete="username"
            autoCapitalize="off"
            placeholder="Tu nombre"
            aria-label="Usuario"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
        </label>
        <PasswordInput value={password} onChange={setPassword} label="Contraseña" autoComplete="current-password" />
        {status && (
          <motion.p className="auth-error" role="alert" initial={{ x: 0 }} animate={{ x: [0, -6, 6, -3, 0] }}>
            {status}
          </motion.p>
        )}
        <button className="btn primary block" disabled={busy}>
          <Heart size={18} fill={busy ? "currentColor" : "none"} /> {busy ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </AuthShell>
  );
}

