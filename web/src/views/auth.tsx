import { Eye, EyeOff, LockKeyhole } from "lucide-react";
import { motion } from "motion/react";
import { useState, type ReactNode } from "react";

/** Marco común de entrada y registro. */
export function AuthShell({ art, title, subtitle, children }: { art?: ReactNode; title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="auth">
      <div className="auth-hero">
        {art}
        <p className="auth-brand">Macami</p>
      </div>
      <motion.div className="auth-card" initial={{ y: 60, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ type: "spring", damping: 24 }}>
        <h1>{title}</h1>
        <p className="muted">{subtitle}</p>
        {children}
      </motion.div>
    </div>
  );
}

export function PasswordInput({ value, onChange, label, autoComplete }: { value: string; onChange: (v: string) => void; label: string; autoComplete: string }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="field">
      <LockKeyhole size={19} />
      <input
        type={visible ? "text" : "password"}
        autoComplete={autoComplete}
        placeholder={label}
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <button type="button" onClick={() => setVisible(!visible)} aria-label={visible ? "Ocultar contraseña" : "Ver contraseña"}>
        {visible ? <EyeOff size={19} /> : <Eye size={19} />}
      </button>
    </div>
  );
}
