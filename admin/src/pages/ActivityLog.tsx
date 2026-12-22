import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorText, when } from '../api';
import { Changes } from '../panels/History';
import { TABLES } from '../tables';

const PAGE = 50;
export function ActivityLog() {
  const [page, setPage] = useState(0);
  const { data, error } = useQuery({ queryKey: ['activity', 'all', page], queryFn: () => api.activity({ limit: PAGE, offset: page * PAGE }) });
  return (
    <>
      <h1>Activity</h1>
      <p className="muted">Every change made in this admin. Content loaded by the import scripts is not listed.</p>
      {error && <p className="error" role="alert">{errorText(error)}</p>}
      {data?.length === 0 && <p className="muted">Nothing {page ? 'older' : 'yet'}.</p>}
      {!!data?.length && <div className="card">{data.map((a) => {
        const table = ['app_config', 'app_keys'].includes(a.target_table) ? 'apps' : a.target_table;
        return (
          <div className="entry" key={a.id}>
            <span>{a.action.replace('_', ' ')}: {TABLES[table] && a.target_id ? <Link to={`/${table}/${a.target_id}`}>{a.label ?? table}</Link> : a.label ?? table} <span className="muted">{when(a.at)}, {a.actor_email}</span></span>
            <Changes a={a} />
          </div>
        );
      })}</div>}
      <div className="actions">
        <button className="btn outline small" disabled={page === 0} onClick={() => setPage(page - 1)}>Newer</button>
        <button className="btn outline small" disabled={(data?.length ?? 0) < PAGE} onClick={() => setPage(page + 1)}>Older</button>
      </div>
    </>
  );
}
