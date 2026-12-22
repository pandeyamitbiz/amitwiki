import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { api } from '../api';

export function Publish() {
  const { data: apps = [] } = useQuery({ queryKey: ['apps'], queryFn: () => api.list('apps') });
  const [log, setLog] = useState<string[]>([]);
  const add = (s: string) => setLog((l) => [s, ...l]);
  const run = async (label: string, fn: () => Promise<any>) => {
    try { const r = await fn(); add(`${label}: done ${r.version ? `(version ${r.version})` : ''}`); }
    catch (e) { add(`${label}: failed, ${String(e)}`); }
  };
  return (
    <>
      <div className="bar"><h1>Publish</h1>
        <button className="btn" onClick={() => run('Wiki site', api.publishSite)}>Rebuild wiki site</button></div>
      <p className="muted">Rebuilding the site puts every published wiki page live. Publishing an app sends its content and settings to the CDN, and the app picks them up on its next launch.</p>
      <table><thead><tr><th>App</th><th>Status</th><th></th></tr></thead><tbody>
        {apps.map((a) => <tr key={a.id}><td>{a.name}</td><td><span className={`badge ${a.status}`}>{a.status}</span></td>
          <td style={{ textAlign: 'right' }}><button className="btn outline" onClick={() => run(a.name, () => api.publishApp(a.slug))}>Publish app content</button></td></tr>)}
      </tbody></table>
      {log.length > 0 && <div className="card" style={{ marginTop: 24 }}>{log.map((l, i) => <p key={i}>{l}</p>)}</div>}
    </>
  );
}
