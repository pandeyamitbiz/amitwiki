import { useQuery } from '@tanstack/react-query';
import { useDeferredValue } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { api, errorText, when } from '../api';
import { Pick } from '../fields';
import { TABLES } from '../tables';

const PAGE = 50;
const HEAD: Record<string, string> = { topic_id: 'Topic', app_id: 'App', updated_at: 'Last changed', refreshed_at: 'Last loaded', package_name: 'Package' };

export function List() {
  const { table = '' } = useParams();
  const def = TABLES[table];
  // Kept in the address, so Back returns to the same search.
  const [params, setParams] = useSearchParams();
  const get = (k: string) => params.get(k) ?? '';
  const set = (k: string, v: string) => {
    const next = new URLSearchParams(params);
    if (v) next.set(k, v); else next.delete(k);
    if (k !== 'page') next.delete('page');
    setParams(next, { replace: true });
  };
  const page = Math.max(0, Number(get('page')) || 0);
  const o = useDeferredValue(JSON.stringify({ q: get('q'), status: get('status'), topic_id: get('topic_id'), app_id: get('app_id'), limit: PAGE, offset: page * PAGE }));
  const { data, error, isLoading } = useQuery({ queryKey: [table, 'list', o], queryFn: () => api.list(table, JSON.parse(o)), enabled: !!def,
    placeholderData: (prev, q) => (q?.queryKey[0] === table ? prev : undefined) });
  const needs = (c: string) => !!def && [...def.columns, ...(def.filters ?? [])].includes(c);
  const { data: topics = [] } = useQuery({ queryKey: ['options', 'topics'], queryFn: () => api.options('topics'), enabled: needs('topic_id') });
  const { data: apps = [] } = useQuery({ queryKey: ['options', 'apps'], queryFn: () => api.options('apps'), enabled: needs('app_id') });
  if (!def) return <p className="error">There is no such screen.</p>;

  const cell = (r: Record<string, any>, c: string) =>
    c === 'status' ? <span className={`badge ${r[c]}`}>{r[c]}</span>
      : c.endsWith('_at') ? when(r[c])
      : c === 'topic_id' ? topics.find((t) => t.id === r[c])?.label ?? ''
      : c === 'app_id' ? apps.find((t) => t.id === r[c])?.label ?? ''
      : String(r[c] ?? '');
  const statuses = def.fields.find((f) => f.key === 'status')?.options ?? [];
  const total = data?.total ?? 0;
  return (
    <>
      <div className="bar"><h1>{def.label}</h1><Link className="btn" to={`/${table}/new`}>New</Link></div>
      <div className="filters">
        <input type="search" aria-label="Search" placeholder="Search" value={get('q')} onChange={(e) => set('q', e.target.value)} />
        {def.filters?.includes('topic_id') && <Pick table="topics" label="Topic" none="Every topic" value={get('topic_id') || null} onChange={(v) => set('topic_id', v ?? '')} />}
        {def.filters?.includes('app_id') && <Pick table="apps" label="App" none="Every app" value={get('app_id') || null} onChange={(v) => set('app_id', v ?? '')} />}
        {def.filters?.includes('status') && <select aria-label="Status" value={get('status')} onChange={(e) => set('status', e.target.value)}>
          <option value="">Every status</option>{statuses.map((s) => <option key={s}>{s}</option>)}</select>}
      </div>
      {isLoading && <p className="muted">Loading…</p>}
      {error && <p className="error" role="alert">{errorText(error)}</p>}
      {data && total === 0 && <p className="muted">Nothing here{params.size ? ' for this search' : ' yet'}.</p>}
      {data && total > 0 && <>
        <div className="scroll"><table>
          <thead><tr>{def.columns.map((c) => <th key={c}>{HEAD[c] ?? c}</th>)}</tr></thead>
          <tbody>{data.rows.map((r) => (
            <tr key={r.id}>{def.columns.map((c, i) => <td key={c}>{i === 0 ? <Link to={`/${table}/${r.id}`}>{cell(r, c)}</Link> : cell(r, c)}</td>)}</tr>
          ))}</tbody>
        </table></div>
        <div className="bar" style={{ marginTop: 16 }}>
          <span className="muted">{page * PAGE + 1} to {Math.min(total, (page + 1) * PAGE)} of {total}</span>
          <div className="actions">
            <button className="btn outline small" disabled={page === 0} onClick={() => set('page', String(page - 1))}>Previous</button>
            <button className="btn outline small" disabled={(page + 1) * PAGE >= total} onClick={() => set('page', String(page + 1))}>Next</button>
          </div>
        </div>
      </>}
    </>
  );
}
