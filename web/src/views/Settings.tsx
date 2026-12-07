import { LogOut } from "lucide-react";
import { InstallCard } from "../install";
import { useApp } from "../ui";

export function Settings() {
  const { isAdmin, logout } = useApp();
  return (
    <div className="composer">
      <p>
        {isAdmin
          ? "Entraste como quien administra: puedes crear, editar y borrar."
          : "Aquí aparece todo lo que te dejen con cariño."}
      </p>
      <InstallCard />
      <button className="btn outline block" onClick={logout}>
        <LogOut size={18} /> Cerrar sesión
      </button>
    </div>
  );
}
