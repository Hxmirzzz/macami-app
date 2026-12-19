export type Song = {
  id: string;
  title: string;
  artist: string;
  album: string;
  duration_seconds: number;
  cover_url: string | null;
};

export type Video = { id: string; title: string; channel: string; thumbnail: string };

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
  clip_seconds: number | null;
  youtube_id: string | null;
  attachment_ids: string[];
  created_at: string;
  locked: boolean;
};

export type NewNote = Partial<Omit<Note, "id" | "created_at" | "locked">> & { kind: Kind; title: string };

export type Session = { token: string; role: "admin" | "viewer" };

export type Partner = { name: string; birthday: string | null; anniversary: string | null; about: string };

export type Registration = Partner & { token: string; password: string };

const SESSION_KEY = "macami_session";
export const SESSION_EXPIRED = "macami:expired";
// Cubre un reinicio del servidor (unos 30 segundos en total).
const RETRY_WAITS_MS = [1000, 2000, 4000, 8000, 15000];

export function getSession(): Session | null {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) ?? "null");
  } catch {
    return null;
  }
}
export const saveSession = (s: Session | null) =>
  s ? localStorage.setItem(SESSION_KEY, JSON.stringify(s)) : localStorage.removeItem(SESSION_KEY);

async function request(path: string, init: RequestInit = {}, auth = false): Promise<Response> {
  const headers = new Headers(init.headers);
  if (auth) headers.set("Authorization", `Bearer ${getSession()?.token ?? ""}`);
  // Solo las lecturas se reintentan: repetir un envío podría duplicarlo.
  const waits = init.method && init.method !== "GET" ? [] : RETRY_WAITS_MS;
  let res: Response | null = null;
  for (let attempt = 0; ; attempt++) {
    res = await fetch(`/api${path}`, { ...init, headers }).catch(() => null);
    const down = !res || [502, 503, 504].includes(res.status);
    if (!down || attempt >= waits.length) break;
    await new Promise((resolve) => setTimeout(resolve, waits[attempt]));
  }
  if (!res) throw new Error("No hay conexión. Inténtalo en un momento.");
  if (!res.ok) {
    if (res.status === 401 && auth) window.dispatchEvent(new Event(SESSION_EXPIRED));
    const data = await res.json().catch(() => null);
    const error = new Error(typeof data?.detail === "string" ? data.detail : `Error ${res.status}`);
    throw Object.assign(error, { status: res.status });
  }
  return res;
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  search: (q: string): Promise<Song[]> =>
    request(`/songs/search?q=${encodeURIComponent(q)}`).then((r) => r.json()),
  videos: (q: string): Promise<Video[]> =>
    request(`/youtube/search?q=${encodeURIComponent(q)}`, {}, true).then((r) => r.json()),
  chart: (): Promise<Song[]> => request("/songs/chart?limit=12").then((r) => r.json()),
  song: (id: string): Promise<Song> => request(`/songs/${id}`).then((r) => r.json()),
  lyrics: (id: string): Promise<LyricsData> =>
    request(`/songs/${id}/lyrics?estimate=true`).then((r) => r.json()),
  notes: (kind?: Kind): Promise<Note[]> =>
    request(`/notes${kind ? `?kind=${kind}` : ""}`, {}, true).then((r) => r.json()),
  login: (username: string, password: string): Promise<Session> =>
    request("/auth/login", json("POST", { username, password })).then((r) => r.json()),
  checkInvite: (token: string) => request("/invites/check", json("POST", { token })),
  register: (data: Registration): Promise<Session> => request("/register", json("POST", data)).then((r) => r.json()),
  invite: (): Promise<{ token: string }> => request("/invites", { method: "POST" }, true).then((r) => r.json()),
  profile: (): Promise<{ partner: Partner | null }> => request("/profile", {}, true).then((r) => r.json()),
  removePartner: () => request("/partner", { method: "DELETE" }, true),
  pushKey: (): Promise<{ publicKey: string }> => request("/push/key", {}, true).then((r) => r.json()),
  pushSubscribe: (subscription: PushSubscriptionJSON) => request("/push/subscribe", json("POST", subscription), true),
  pushUnsubscribe: (endpoint: string) => request("/push/unsubscribe", json("POST", { endpoint }), true),
  pushStatus: (): Promise<{ devices: number }> => request("/push/status", {}, true).then((r) => r.json()),
  pushTest: (): Promise<{ sent: number; results: { service: string; ok: boolean; detail: string }[] }> => request("/push/test", { method: "POST" }, true).then((r) => r.json()),
  createNote: (note: NewNote): Promise<Note> => request("/notes", json("POST", note), true).then((r) => r.json()),
  updateNote: (id: string, note: NewNote): Promise<Note> =>
    request(`/notes/${id}`, json("PUT", note), true).then((r) => r.json()),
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
