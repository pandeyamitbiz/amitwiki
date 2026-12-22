import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { api, errorText } from '../api';

const Stat = ({ n, label, to }: { n: number; label: string; to?: string }) => {
  const inner = <><strong>{n.toLocaleString()}</strong><span>{label}</span></>;
  return to ? <Link className="stat" to={to}>{inner}</Link> : <div className="stat">{inner}</div>;
};
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);

// Many pages with the same problem take one line, not a screen.
function Group({ why, rows }: { why: string; rows: { tbl: string; id: string; label: string }[] }) {
  const link = (t: (typeof rows)[number]) => <Link key={t.id} to={`/${t.tbl}/${t.id}`}>{t.label}</Link>;
  if (rows.length === 1) return <li>{link(rows[0])} <span className="muted">{why}</span></li>;
  return <li><details><summary>{why}: {rows.length}</summary><div className="many">{rows.map(link)}</div></details></li>;
}

export function Overview() {
  const { data, error } = useQuery({ queryKey: ['overview'], queryFn: api.overview });
  const { data: pub } = useQuery({ queryKey: ['publish'], queryFn: api.publishStatus });
  if (error) return <><h1>Overview</h1><p className="error" role="alert">{errorText(error)}</p></>;
  if (!data) return <p className="muted">Loading…</p>;
  const unpublished = pub?.apps.filter((a) => a.changed && a.status !== 'idea' && a.status !== 'retired') ?? [];
  return (
    <>
      <h1>Overview</h1>
      <div className="stats">
        <Stat n={sum(data.topics.map((t) => t.published))} label="wiki pages published" to="/entities?status=published" />
        <Stat n={sum(data.topics.map((t) => t.waiting))} label="drafts and reviews" to="/entities?status=draft" />
        <Stat n={sum(data.apps.map((a) => a.installs))} label="app installs" />
        <Stat n={sum(data.apps.map((a) => a.active_7d))} label="active in the last 7 days" />
        <Stat n={sum(data.apps.map((a) => a.new_feedback))} label="new messages" to="/feedback" />
      </div>

      <h2>Needs attention</h2>
      {data.todo.length === 0 && unpublished.length === 0 && <p className="muted">Nothing right now.</p>}
      <ul className="todo">
        {unpublished.map((a) => <li key={a.slug}><Link to="/publish">{a.name}</Link> <span className="muted">{a.last ? 'Has changes that are not published' : 'Has never been published'}</span></li>)}
        {[...new Set(data.todo.map((t) => t.why))].map((why) => <Group key={why} why={why} rows={data.todo.filter((t) => t.why === why)} />)}
      </ul>

      <h2>Apps</h2>
      <div className="scroll"><table>
        <thead><tr><th>App</th><th>Status</th><th>Installs</th><th>New, 7 days</th><th>Active, 7 days</th><th>Pro</th><th>Rating</th><th>New messages</th></tr></thead>
        <tbody>{data.apps.map((a) => (
          <tr key={a.id}><td><Link to={`/apps/${a.id}`}>{a.name}</Link></td><td><span className={`badge ${a.status}`}>{a.status}</span></td>
            <td>{a.installs}</td><td>{a.new_7d}</td><td>{a.active_7d}</td><td>{a.pro}</td><td>{a.rating ?? 'None yet'}</td>
            <td>{a.new_feedback ? <Link to={`/feedback?app_id=${a.id}`}>{a.new_feedback}</Link> : 0}</td></tr>
        ))}</tbody>
      </table></div>

      <h2>Topics</h2>
      <div className="scroll"><table>
        <thead><tr><th>Topic</th><th>Published pages</th><th>Drafts and reviews</th></tr></thead>
        <tbody>{data.topics.map((t) => <tr key={t.id}><td><Link to={`/entities?topic_id=${t.id}`}>{t.name}</Link></td><td>{t.published}</td><td>{t.waiting}</td></tr>)}</tbody>
      </table></div>
    </>
  );
}
