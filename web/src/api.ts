export type Song = {
  id: string;
  title: string;
  artist: string;
  album: string;
  duration_seconds: number;
  cover_url: string | null;
};

export type LyricsData = { source: string; synced: boolean; lines: { t: number; text: string }[] };

export type Kind = "dedication" | "open_when" | "moment";

export type Note = {
  id: string;
  kind: Kind;
  title: string;
  body: string;
  author: string;
  song_id: string | null;
  song_start_seconds: number | null;
  highlighted_line: string | null;
  unlock_at: string | null;
  event_date: string | null;
  attachment_ids: string[];
  created_at: string;
  locked: boolean;
};

export type NewNote = Partial<Omit<Note, "id" | "created_at" | "locked">> & { kind: Kind; title: string };

const TOKEN_KEY = "macami_token";
export const getToken = () => localStorage.getItem(TOKEN_KEY) ?? "";
export const setToken = (t: string) => localStorage.setItem(TOKEN_KEY, t.trim());

async function request(path: string, init: RequestInit = {}, auth = false): Promise<Response> {
  const headers = new Headers(init.headers);
  if (auth) headers.set("Authorization", `Bearer ${getToken()}`);
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { ...init, headers });
  } catch {
    throw new Error("No hay conexión con la API. ¿Está corriendo el backend?");
  }
  if (!res.ok) {
    if (res.status === 401) throw new Error("Clave incorrecta. Revísala en Ajustes.");
    const data = await res.json().catch(() => null);
    throw new Error(typeof data?.detail === "string" ? data.detail : `Error ${res.status}`);
  }
  return res;
}

export const api = {
  search: (q: string): Promise<Song[]> =>
    request(`/songs/search?q=${encodeURIComponent(q)}`).then((r) => r.json()),
  chart: (): Promise<Song[]> => request("/songs/chart?limit=12").then((r) => r.json()),
  song: (id: string): Promise<Song> => request(`/songs/${id}`).then((r) => r.json()),
  lyrics: (id: string): Promise<LyricsData> =>
    request(`/songs/${id}/lyrics?estimate=true`).then((r) => r.json()),
  notes: (kind?: Kind): Promise<Note[]> =>
    request(`/notes${kind ? `?kind=${kind}` : ""}`, {}, true).then((r) => r.json()),
  createNote: (note: NewNote): Promise<Note> =>
    request(
      "/notes",
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(note) },
      true,
    ).then((r) => r.json()),
  deleteNote: (id: string) => request(`/notes/${id}`, { method: "DELETE" }, true),
  upload: (file: File): Promise<{ id: string }> =>
    request("/media", { method: "POST", headers: { "Content-Type": file.type }, body: file }, true).then((r) =>
      r.json(),
    ),
  /** Devuelve una URL mostrable (firmada en Supabase, o blob local). */
  async mediaUrl(id: string): Promise<string> {
    const res = await request(`/media/${id}`, {}, true);
    if (res.headers.get("content-type")?.includes("application/json")) return (await res.json()).url;
    return URL.createObjectURL(await res.blob());
  },
};
