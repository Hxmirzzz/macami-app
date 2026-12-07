import { ArrowLeft, ArrowRight, Heart, UserRound } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState, type FormEvent } from "react";
import { api, type Session } from "../api";
import { Heart3D } from "../Scene";
import { AuthShell, PasswordInput } from "./auth";

const STEPS = [
  ["¿Cómo te llamas?", "Alguien especial preparó esto para ti."],
  ["Tus fechas importantes", "Para que no se escape ninguna. Son opcionales."],
  ["Tu contraseña", "Solo tú la conocerás. Mínimo 8 caracteres."],
] as const;

export function Register({ token, onDone, onInvalid }: { token: string; onDone: (s: Session, name: string) => void; onInvalid: (message: string) => void }) {
  const [step, setStep] = useState(0);
  const [name, setName] = useState("");
  const [birthday, setBirthday] = useState("");
  const [anniversary, setAnniversary] = useState("");
  const [about, setAbout] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.checkInvite(token).catch((e: Error) => onInvalid(e.message));
  }, [token]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setStatus("");
    if (step === 0 && !name.trim()) return setStatus("Escribe tu nombre.");
    if (step < 2) return setStep(step + 1);
    if (password.length < 8) return setStatus("Usa al menos 8 caracteres.");
    if (password !== repeat) return setStatus("Las contraseñas no coinciden.");
    setBusy(true);
    try {
      const session = await api.register({
        token,
        name: name.trim(),
        password,
        birthday: birthday || null,
        anniversary: anniversary || null,
        about,
      });
      onDone(session, name.trim());
    } catch (err) {
      setStatus((err as Error).message);
      setBusy(false);
    }
  };

  return (
    <AuthShell art={<Heart3D />} title={STEPS[step][0]} subtitle={STEPS[step][1]}>
      <div className="dots" aria-label={`Paso ${step + 1} de 3`}>
        {STEPS.map((_, i) => (
          <motion.i key={i} animate={{ width: i === step ? 28 : 8 }} className={i <= step ? "on" : ""} />
        ))}
      </div>
      <form className="auth-form" onSubmit={submit}>
        <AnimatePresence mode="wait">
          <motion.div key={step} className="stack" initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }} transition={{ duration: 0.2 }}>
            {step === 0 && (
              <label className="field">
                <UserRound size={19} />
                <input autoFocus autoComplete="username" maxLength={60} placeholder="Tu nombre" aria-label="Tu nombre" value={name} onChange={(e) => setName(e.target.value)} />
              </label>
            )}
            {step === 1 && (
              <>
                <label>
                  Tu cumpleaños
                  <input type="date" value={birthday} onChange={(e) => setBirthday(e.target.value)} />
                </label>
                <label>
                  Nuestro aniversario
                  <input type="date" value={anniversary} onChange={(e) => setAnniversary(e.target.value)} />
                </label>
                <label>
                  Algo importante para ti
                  <textarea rows={3} maxLength={500} placeholder="Tu flor favorita, un lugar, un antojo…" value={about} onChange={(e) => setAbout(e.target.value)} />
                </label>
                <small>Quien te invitó podrá ver tu nombre y estos datos.</small>
              </>
            )}
            {step === 2 && (
              <>
                <PasswordInput value={password} onChange={setPassword} label="Contraseña nueva" autoComplete="new-password" />
                <PasswordInput value={repeat} onChange={setRepeat} label="Repite la contraseña" autoComplete="new-password" />
              </>
            )}
          </motion.div>
        </AnimatePresence>
        {status && <p className="auth-error" role="alert">{status}</p>}
        <div className="row">
          {step > 0 && (
            <button type="button" className="icon-btn" onClick={() => setStep(step - 1)} aria-label="Atrás">
              <ArrowLeft size={20} />
            </button>
          )}
          <button className="btn primary block" disabled={busy}>
            {step < 2 ? "Continuar" : busy ? "Creando…" : "Crear mi cuenta"}
            {step < 2 ? <ArrowRight size={18} /> : <Heart size={18} />}
          </button>
        </div>
      </form>
    </AuthShell>
  );
}
