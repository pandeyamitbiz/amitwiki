// What changed on one row, and a way back.
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Activity, api, errorText, when } from '../api';
import { TABLES } from '../tables';

const short = (v: unknown) => {
  const s = typeof v === 'string' ? v : JSON.stringify(v ?? '');
  return s.length > 80 ? `${s.slice(0, 80)}…` : s || 'empty';
};

export function Changes({ a }: { a: Activity }) {
  if (a.action !== 'update' && a.action !== 'settings') return null;
  const keys = Object.keys(a.after ?? {}).filter((k) => JSON.stringify(a.before?.[k]) !== JSON.stringify(a.after?.[k]));
  return <ul className="changes">{keys.map((k) => <li key={k}><b>{k.replaceAll('_', ' ')}</b>: {short(a.before?.[k])} → {short(a.after?.[k])}</li>)}</ul>;
}

export function History({ table, id }: { table: string; id: string }) {
  const qc = useQueryClient();
  const { data = [] } = useQuery({ queryKey: ['activity', id], queryFn: () => api.activity({ target_id: id, limit: 20 }) });
  const [msg, setMsg] = useState('');
  const undo = async (a: Activity) => {
    const known = TABLES[table].fields.map((f) => f.key);
    const back = Object.fromEntries(Object.entries(a.before ?? {}).filter(([k]) => known.includes(k)));
    if (!confirm('Put these fields back to how they were before this change?')) return;
    try {
      await api.update(table, id, back);
      setMsg('Put back.');
      qc.invalidateQueries({ queryKey: [table] });
      qc.invalidateQueries({ queryKey: ['activity'] });
    } catch (e) { setMsg(errorText(e)); }
  };
  if (!data.length) return null;
  return (
    <div className="card">
      <h2>History</h2>
      {msg && <p role="status">{msg}</p>}
      {data.map((a) => (
        <div className="entry" key={a.id}>
          <div className="line"><span>{a.action.replace('_', ' ')} <span className="muted">{when(a.at)}, {a.actor_email}</span></span>
            {a.action === 'update' && a.target_table === table && <button className="btn outline small" onClick={() => undo(a)}>Undo</button>}</div>
          <Changes a={a} />
        </div>
      ))}
    </div>
  );
}
