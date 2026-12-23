// Related wiki pages, and the content a tool (and its app) draws on.
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { api, errorText, Link, Source } from '../api';
import { Pick } from '../fields';

export function Links({ entityId }: { entityId: string }) {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ['links', entityId], queryFn: () => api.links(entityId) });
  const { data: names = [] } = useQuery({ queryKey: ['options', 'entities'], queryFn: () => api.options('entities') });
  const [rows, setRows] = useState<Link[]>([]);
  const [msg, setMsg] = useState('');
  useEffect(() => { if (data) setRows(data); }, [data]);
  const change = (r: Link[]) => { setRows(r); setMsg('Not saved yet'); };
  const save = async () => {
    try {
      qc.setQueryData(['links', entityId], await api.saveLinks(entityId, rows.map(({ to_id, relation }) => ({ to_id, relation }))));
      setMsg('Saved');
    } catch (e) { setMsg(errorText(e)); }
  };
  return (
    <div className="card">
      <h2>Related pages</h2>
      <p className="muted">Shown beside the page on the site, in this order.</p>
      {rows.map((r, i) => (
        <div className="line" key={r.to_id + r.relation}>
          <span>{r.name ?? names.find((n) => n.id === r.to_id)?.label} {r.topic && <span className="muted">in {r.topic}</span>}</span>
          <button className="btn outline small" disabled={i === 0} onClick={() => change([...rows.slice(0, i - 1), r, rows[i - 1], ...rows.slice(i + 1)])}>Move up</button>
          <button className="btn outline small" onClick={() => change(rows.filter((x) => x !== r))}>Remove</button>
        </div>
      ))}
      <Pick table="entities" label="Add a related page" none="Add a page…" value={null}
        onChange={(v) => v && !rows.some((r) => r.to_id === v) && change([...rows, { to_id: v, relation: 'related' }])} />
      <p><button className="btn" onClick={save}>Save related pages</button> <span className="muted" role="status">{msg}</span></p>
    </div>
  );
}

const KINDS: Record<string, string> = { topics: 'Topic', entity_types: 'Page type', datasets: 'Data table' };

export function ToolSources({ toolId }: { toolId: string }) {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ['sources', toolId], queryFn: () => api.sources(toolId) });
  const [rows, setRows] = useState<Source[]>([]);
  const [kind, setKind] = useState('topics');
  const [msg, setMsg] = useState('');
  const { data: names = [] } = useQuery({ queryKey: ['options', kind], queryFn: () => api.options(kind) });
  useEffect(() => { if (data) setRows(data); }, [data]);
  const change = (r: Source[]) => { setRows(r); setMsg('Not saved yet'); };
  const save = async () => {
    try {
      qc.setQueryData(['sources', toolId], await api.saveSources(toolId, rows.map((r) => ({ kind: r.kind, target_id: r.target_id }))));
      qc.invalidateQueries({ queryKey: ['publish'] });
      setMsg('Saved');
    } catch (e) { setMsg(errorText(e)); }
  };
  return (
    <div className="card">
      <h2>Content this tool uses</h2>
      <p className="muted">Publishing the tool's app sends these pages and tables to phones. A topic brings all its pages and tables.</p>
      {rows.map((r) => (
        <div className="line" key={r.kind + r.target_id}>
          <span>{r.name} <span className="muted">{KINDS[r.kind]}</span></span>
          <button className="btn outline small" onClick={() => change(rows.filter((x) => x !== r))}>Remove</button>
        </div>
      ))}
      <div className="line">
        <select aria-label="Kind of content" value={kind} onChange={(e) => setKind(e.target.value)}>
          {Object.entries(KINDS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
        <Pick table={kind} label="Content to add" none="Add…" value={null}
          onChange={(v) => v && !rows.some((r) => r.target_id === v) && change([...rows, { kind, target_id: v, name: names.find((n) => n.id === v)?.label }])} />
      </div>
      <p><button className="btn" onClick={save}>Save content</button> <span className="muted" role="status">{msg}</span></p>
    </div>
  );
}
