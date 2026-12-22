import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Fragment, useState } from 'react';
import { api, errorText, when } from '../api';

function Versions({ slug, run }: { slug: string; run: (label: string, fn: () => Promise<{ version?: number }>) => void }) {
  const { data = [] } = useQuery({ queryKey: ['publish', 'history', slug], queryFn: () => api.history(slug) });
  return (
    <>
      <p className="muted">Going back sends an earlier version to phones again. It does not change the content in the admin, so your next publish replaces it.</p>
      {data.map((v, i) => (
        <div className="line" key={v.version}><span>Version {v.version} <span className="muted">{when(v.created_at)}, {v.created_by}</span></span>
          {i === 0 ? <span className="muted">Live now</span>
            : <button className="btn outline small" onClick={() => confirm(`Send version ${v.version} to phones again?`)
              && run(`Went back to version ${v.version}`, () => api.rollback(slug, v.version))}>Go back to this</button>}</div>
      ))}
    </>
  );
}

export function Publish() {
  const qc = useQueryClient();
  const { data, error } = useQuery({ queryKey: ['publish'], queryFn: api.publishStatus });
  const [open, setOpen] = useState('');
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState<{ text: string; bad?: boolean }[]>([]);
  const run = async (label: string, fn: () => Promise<{ version?: number }>) => {
    setBusy(true);
    try {
      const r = await fn();
      setLog((l) => [{ text: `${label}${r.version ? `, now version ${r.version}` : ''}.` }, ...l]);
    } catch (e) { setLog((l) => [{ text: `${label}: this did not work. ${errorText(e)}`, bad: true }, ...l]); }
    setBusy(false);
    qc.invalidateQueries({ queryKey: ['publish'] });
  };
  return (
    <>
      <div className="bar"><h1>Publish</h1>
        <button className="btn" disabled={busy} onClick={() => run('Site rebuild started', api.publishSite as () => Promise<{ version?: number }>)}>Rebuild wiki site</button></div>
      <p className="muted">Rebuilding the site puts every published wiki page live. Publishing an app sends its content and settings to the CDN, and phones pick them up at the next launch.</p>
      {data?.site && <p className="muted">Site last rebuilt {when(data.site.created_at)}.</p>}
      {data && !data.ready && <p className="notice">Publishing apps is not set up yet: the API needs the R2 settings.</p>}
      {error && <p className="error" role="alert">{errorText(error)}</p>}
      <div role="status">{log.map((l, i) => <p key={log.length - i} className={l.bad ? 'error' : 'ok'}>{l.text}</p>)}</div>
      {data && <div className="scroll"><table>
        <thead><tr><th>App</th><th>Live version</th><th>Content</th><th></th></tr></thead>
        <tbody>{data.apps.map((a) => (
          <Fragment key={a.slug}>
            <tr><td>{a.name} <span className={`badge ${a.status}`}>{a.status}</span></td>
              <td>{a.last ? <>{a.last.version} <span className="muted">{when(a.last.created_at)}</span></> : <span className="muted">Never published</span>}</td>
              <td>{a.last && !a.changed ? 'Up to date' : a.last ? 'Changed since' : `${a.files} files, ${Math.round(a.bytes / 1024)} KB`}</td>
              <td className="end"><div className="actions">
                {a.last && <button className="btn outline small" onClick={() => setOpen(open === a.slug ? '' : a.slug)}>Versions</button>}
                <button className="btn small" disabled={busy || !data.ready || (!!a.last && !a.changed)} onClick={() => run(`${a.name} published`, () => api.publishApp(a.slug))}>Publish</button></div></td></tr>
            {open === a.slug && <tr><td colSpan={4}><Versions slug={a.slug} run={run} /></td></tr>}
          </Fragment>
        ))}</tbody>
      </table></div>}
    </>
  );
}
