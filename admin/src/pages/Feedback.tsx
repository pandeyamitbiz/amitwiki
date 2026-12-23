import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, errorText, when } from '../api';
import { Pick } from '../fields';

export function Feedback() {
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const status = params.get('status') ?? 'new';
  const app = params.get('app_id');
  const [msg, setMsg] = useState('');
  const { data: apps = [] } = useQuery({ queryKey: ['options', 'apps'], queryFn: () => api.options('apps') });
  const { data, error } = useQuery({ queryKey: ['feedback', status, app],
    queryFn: () => api.list('feedback', { status: status === 'all' ? '' : status, app_id: app ?? '', limit: 200 }) });
  const mark = async (id: string, to: string) => {
    try {
      await api.update('feedback', id, { status: to });
      setMsg('');
      qc.invalidateQueries({ queryKey: ['feedback'] });
      qc.invalidateQueries({ queryKey: ['overview'] });
    } catch (e) { setMsg(errorText(e)); }
  };
  const set = (k: string, v: string | null) => { const n = new URLSearchParams(params); if (v) n.set(k, v); else n.delete(k); setParams(n, { replace: true }); };
  return (
    <>
      <h1>Feedback</h1>
      <div className="filters">
        <select aria-label="Status" value={status} onChange={(e) => set('status', e.target.value)}>
          <option value="new">New</option><option value="read">Read</option><option value="done">Done</option><option value="all">All</option></select>
        <Pick table="apps" label="App" none="Every app" value={app} onChange={(v) => set('app_id', v)} />
      </div>
      {(msg || error) && <p className="error" role="alert">{msg || errorText(error)}</p>}
      {data?.rows.length === 0 && <p className="muted">No messages here.</p>}
      {data && data.total > data.rows.length && <p className="muted">The newest {data.rows.length} of {data.total} are shown.</p>}
      {data?.rows.map((f) => (
        <div className="card" key={f.id}>
          <div className="line"><b>{apps.find((a) => a.id === f.app_id)?.label}</b>
            <span>{f.rating ? `${f.rating} of 5 stars` : 'No rating'}</span>
            <span className="muted">{when(f.created_at)}{f.app_version && `, version ${f.app_version}`}</span>
            <span className={`badge ${f.status}`}>{f.status}</span></div>
          <p className="message">{f.message || <span className="muted">No message</span>}</p>
          <div className="actions">
            {f.status === 'new' && <button className="btn outline small" onClick={() => mark(f.id, 'read')}>Mark as read</button>}
            {f.status !== 'done' && <button className="btn small" onClick={() => mark(f.id, 'done')}>Done</button>}
            {f.status === 'done' && <button className="btn outline small" onClick={() => mark(f.id, 'new')}>Open again</button>}
          </div>
        </div>
      ))}
    </>
  );
}
