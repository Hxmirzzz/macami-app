import { useState, type FormEvent } from "react";
import { api, getToken, setToken } from "../api";

export function Settings() {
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
    } catch (err) {
      setStatus((err as Error).message);
    }
  };

  return (
    <form className="panel composer" onSubmit={save}>
      <h2>Ajustes</h2>
      <p className="muted">
        La clave es el valor de <code>MACAMI_API_TOKEN</code> de tu archivo <code>backend/.env</code>. Se guarda solo en este
        navegador.
      </p>
      <label>
        Clave privada
        <input type="password" autoComplete="off" value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      <div className="row">
        <button className="primary" type="submit">
          Guardar y probar
        </button>
        <span role="status">{status}</span>
      </div>
    </form>
  );
}
