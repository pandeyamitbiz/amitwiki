// All calls go to the FastAPI /admin endpoints. Cloudflare Access adds the sign-in token itself.
const BASE = import.meta.env.VITE_API_BASE ?? '';

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail ?? res.statusText);
  return res.json();
}

export type Row = Record<string, any> & { id: string };
export const api = {
  list: (table: string) => call<Row[]>(`/admin/${table}?limit=500`),
  get: (table: string, id: string) => call<Row>(`/admin/${table}/${id}`),
  create: (table: string, data: object) => call<Row>(`/admin/${table}`, { method: 'POST', body: JSON.stringify(data) }),
  update: (table: string, id: string, data: object) => call<Row>(`/admin/${table}/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  publishApp: (slug: string) => call<{ version: number; files: string[] }>(`/admin/publish/app/${slug}`, { method: 'POST' }),
  publishSite: () => call<{ ok: boolean }>(`/admin/publish/site`, { method: 'POST' }),
  importCsv: (id: string, csv: string, key_column: string, replace: boolean) =>
    call<{ rows: number; columns: string[] }>(`/admin/datasets/${id}/rows`, { method: 'POST', body: JSON.stringify({ csv, key_column, replace }) }),
  datasetRows: (id: string) => call<{ row_key: string; data: Record<string, any> }[]>(`/admin/datasets/${id}/rows`),
  newKey: (appId: string) => call<{ app_key: string }>(`/admin/apps/${appId}/keys`, { method: 'POST' }),
};
