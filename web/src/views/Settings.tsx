import { useState, type FormEvent } from "react";
import { api, getToken, setToken } from "../api";

export function Settings({ onConnected }: { onConnected: () => void }) {
  const [value, setValue] = useState(getToken());
  const [status, setStatus] = useState("");

  const save = async (e: FormEvent) => {
    e.preventDefault();
    if (!value.trim()) return setStatus("Escribe tu clave.");
    setToken(value);
    setStatus("Probando…");
    try {
      await api.notes();
      setStatus("Conectado. Ya puedes usar tus recuerdos.");
      onConnected();
    } catch (err) {
      setStatus((err as Error).message);
    }
  };

  return (
    <form className="composer" onSubmit={save}>
      <p className="muted">
        La clave es el valor de <code>MACAMI_API_TOKEN</code> de tu archivo <code>backend/.env</code>. Se guarda solo en este
        navegador.
      </p>
      <label>
        Clave privada
        <input type="password" autoComplete="off" value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      <button className="btn primary block" type="submit">
        Guardar y probar
      </button>
      <p role="status" className="muted">{status}</p>
    </form>
  );
}
