import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api';
import { TABLES } from '../tables';

export function List() {
  const { table = 'entities' } = useParams();
  const def = TABLES[table];
  const nav = useNavigate();
  const [q, setQ] = useState('');
  const { data = [], error, isLoading } = useQuery({ queryKey: [table], queryFn: () => api.list(table) });
  const rows = data.filter((r) => !q || JSON.stringify(r).toLowerCase().includes(q.toLowerCase()));
  return (
    <>
      <div className="bar">
        <h1>{def.label}</h1>
        {table !== 'feedback' && <Link className="btn" to={`/${table}/new`}>New</Link>}
      </div>
      <input placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginBottom: 16 }} />
      {isLoading && <p className="muted">Loading…</p>}
      {error && <p className="error">{String(error)}</p>}
      <table>
        <thead><tr>{def.columns.map((c) => <th key={c}>{c.replace('_', ' ')}</th>)}</tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} onClick={() => nav(`/${table}/${r.id}`)}>
              {def.columns.map((c) => <td key={c}>{c === 'status' ? <span className={`badge ${r[c]}`}>{r[c]}</span> : String(r[c] ?? '')}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
