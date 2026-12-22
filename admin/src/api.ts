// All calls go to the FastAPI /admin endpoints. Cloudflare Access adds the sign-in token itself.
const BASE = import.meta.env.VITE_API_BASE ?? '';

function message(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((d) => d.msg).join('. '); // FastAPI's own validation errors
  return fallback;
}

async function call<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      method,
      credentials: 'include',
      ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
    });
  } catch {
    throw new Error('The API did not answer. Check that it is running and that you are signed in.');
  }
  if (!res.ok) throw new Error(message((await res.json().catch(() => ({}))).detail, `The API answered with error ${res.status}.`));
  return res.json();
}

export type Row = Record<string, any> & { id: string };
export type Option = { id: string; label: string };
export type Link = { to_id: string; relation: string; name?: string; topic?: string };
export type Source = { kind: string; target_id: string; name?: string };
export type Overview = {
  topics: { id: string; name: string; published: number; waiting: number }[];
  apps: { id: string; name: string; status: string; installs: number; active_7d: number; new_7d: number;
    rating: number | null; new_feedback: number; pro: number }[];
  todo: { tbl: string; id: string; label: string; why: string }[];
};
export type Activity = { id: string; actor_email: string; action: string; target_table: string; target_id: string | null;
  before: Record<string, any> | null; after: Record<string, any> | null; at: string; label: string | null };
export type Published = { version: number; created_by: string; created_at: string };
export type PublishStatus = { ready: boolean; site: Published | null;
  apps: { slug: string; name: string; status: string; files: number; bytes: number; last: Published | null; changed: boolean }[] };

const query = (o: Record<string, string | number | undefined>) =>
  new URLSearchParams(Object.entries(o).filter(([, v]) => v !== undefined && v !== '').map(([k, v]) => [k, String(v)])).toString();

export const api = {
  overview: () => call<Overview>('/admin/overview'),
  activity: (o: { limit?: number; offset?: number; target_id?: string }) => call<Activity[]>(`/admin/activity?${query(o)}`),
  list: (table: string, o: Record<string, string | number | undefined> = {}) =>
    call<{ total: number; rows: Row[] }>(`/admin/${table}?${query(o)}`),
  options: (table: string) => call<Option[]>(`/admin/options/${table}`),
  get: (table: string, id: string) => call<Row>(`/admin/${table}/${id}`),
  create: (table: string, data: object) => call<Row>(`/admin/${table}`, 'POST', data),
  update: (table: string, id: string, data: object) => call<Row>(`/admin/${table}/${id}`, 'PATCH', data),
  links: (id: string) => call<Link[]>(`/admin/entities/${id}/links`),
  saveLinks: (id: string, links: Link[]) => call<Link[]>(`/admin/entities/${id}/links`, 'PUT', links),
  sources: (id: string) => call<Source[]>(`/admin/tools/${id}/sources`),
  saveSources: (id: string, s: Source[]) => call<Source[]>(`/admin/tools/${id}/sources`, 'PUT', s),
  config: (id: string) => call<Record<string, any>>(`/admin/apps/${id}/config`),
  saveConfig: (id: string, c: Record<string, any>) => call<Record<string, any>>(`/admin/apps/${id}/config`, 'PUT', c),
  keys: (id: string) => call<{ id: string; created_at: string; revoked_at: string | null }[]>(`/admin/apps/${id}/keys`),
  newKey: (id: string) => call<{ app_key: string }>(`/admin/apps/${id}/keys`, 'POST'),
  revokeKey: (id: string, key: string) => call(`/admin/apps/${id}/keys/${key}/revoke`, 'POST'),
  publishStatus: () => call<PublishStatus>('/admin/publish/status'),
  history: (slug: string) => call<Published[]>(`/admin/publish/history/${slug}`),
  publishApp: (slug: string) => call<{ version: number }>(`/admin/publish/app/${slug}`, 'POST'),
  rollback: (slug: string, version: number) => call<{ version: number }>(`/admin/publish/app/${slug}/rollback/${version}`, 'POST'),
  publishSite: () => call<{ ok: boolean }>('/admin/publish/site', 'POST'),
  importCsv: (id: string, csv: string, key_column: string, replace: boolean) =>
    call<{ rows: number }>(`/admin/datasets/${id}/rows`, 'POST', { csv, key_column, replace }),
  datasetRows: (id: string) => call<{ row_key: string; data: Record<string, any> }[]>(`/admin/datasets/${id}/rows`),
};

export const when = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '';
export const errorText = (e: unknown) => (e instanceof Error ? e.message : String(e));
