import { LogOut } from "lucide-react";
import { InstallCard } from "../install";
import { NotificationsCard } from "../notifications";
import { useApp } from "../ui";
import { PartnerPanel } from "./Partner";

export function Settings() {
  const { isAdmin, logout } = useApp();
  return (
    <div className="composer">
      {isAdmin ? (
        <PartnerPanel />
      ) : (
        <>
          <p>Aquí aparece todo lo que te dejen con cariño.</p>
          <NotificationsCard />
        </>
      )}
      <InstallCard />
      <button className="btn outline block" onClick={logout}>
        <LogOut size={18} /> Cerrar sesión
      </button>
    </div>
  );
}
