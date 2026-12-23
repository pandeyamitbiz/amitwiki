import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api, errorText } from '../api';
import { AppKeys, AppSettings } from '../panels/AppPanels';
import { CsvImport } from '../panels/CsvImport';
import { History } from '../panels/History';
import { Links, ToolSources } from '../panels/Relations';
import { Checklist, Facts, Listing, Markdown, Pick, Seo, Sources, Strings } from '../fields';
import { Field, TABLES } from '../tables';

const LISTS = ['sources', 'strings'];
const OBJECTS = ['json', 'seo', 'facts', 'listing', 'checklist'];
const empty = (f: Field) => LISTS.includes(f.type) ? [] : OBJECTS.includes(f.type) ? {}
  : f.type === 'select' ? f.options![0] : f.type === 'bool' ? false : f.type === 'number' ? 0 : f.type === 'ref' ? null
  : f.key === 'locale' ? 'en' : '';
const slugify = (s: string) => s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export function Edit() {
  const { table = '', id = 'new' } = useParams();
  const { data, error } = useQuery({ queryKey: [table, id], queryFn: () => api.get(table, id), enabled: id !== 'new' && !!TABLES[table] });
  if (!TABLES[table]) return <p className="error">There is no such screen.</p>;
  if (error) return <p className="error">{errorText(error)}</p>;
  if (id !== 'new' && !data) return <p className="muted">Loading…</p>;
  return <Form key={`${table}/${id}/${data?.version ?? data?.updated_at ?? ''}`} table={table} id={id} row={data ?? {}} />;
}

function Form({ table, id, row }: { table: string; id: string; row: Record<string, any> }) {
  const def = TABLES[table];
  const nav = useNavigate();
  const qc = useQueryClient();
  const isNew = id === 'new';
  const start = useMemo(() => Object.fromEntries(def.fields.map((f) => [f.key, row[f.key] ?? empty(f)])), []);
  const [form, setForm] = useState<Record<string, any>>(start);
  const [json, setJson] = useState<Record<string, string>>(() =>
    Object.fromEntries(def.fields.filter((f) => f.type === 'json').map((f) => [f.key, JSON.stringify(start[f.key], null, 2)])));
  const [msg, setMsg] = useState('');

  const changes = () => {
    const out: Record<string, any> = {};
    for (const f of def.fields) {
      let v = form[f.key];
      if (f.type === 'json') {
        try { v = JSON.parse(json[f.key] || '{}'); } catch { throw new Error(`"${f.label}" is not valid JSON.`); }
      }
      if (f.type === 'sources') v = v.filter((s: any) => s.url?.trim());
      if (f.type === 'text' && v === '' && (isNew || row[f.key] == null)) continue; // left blank: the database keeps its own default
      if (isNew || JSON.stringify(v) !== JSON.stringify(row[f.key] ?? empty(f))) out[f.key] = v === '' && f.type === 'text' ? null : v;
    }
    return out;
  };
  let dirty = true;
  try { dirty = Object.keys(changes()).length > 0; } catch { /* half-typed JSON counts as a change */ }

  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  const save = useMutation({
    mutationFn: async () => {
      const out = changes();
      return isNew ? api.create(table, out) : api.update(table, id, out);
    },
    onSuccess: (saved) => {
      qc.setQueryData([table, saved.id], saved);
      for (const k of [[table, 'list'], ['options', table], ['activity'], ['overview'], ['publish']]) qc.invalidateQueries({ queryKey: k });
      if (isNew) nav(`/${table}/${saved.id}`, { replace: true });
    },
    onError: (e) => setMsg(errorText(e)),
  });
  const set = (k: string, v: any) => { setMsg(''); setForm((f) => ({ ...f, [k]: v })); };
  const setName = (k: string, v: string) => {
    set(k, v);
    if (isNew && 'slug' in form && form.slug === slugify(form[k] ?? '')) set('slug', slugify(v));
  };

  const control = (f: Field) => {
    const v = form[f.key];
    const on = (x: any) => set(f.key, x);
    switch (f.type) {
      case 'facts': return <Facts typeId={form.type_id} value={v} onChange={on} />;
      case 'seo': return <Seo value={v} onChange={on} />;
      case 'sources': return <Sources value={v} onChange={on} />;
      case 'strings': return <Strings id={f.key} value={v} onChange={on} />;
      case 'listing': return <Listing value={v} onChange={on} />;
      case 'checklist': return <Checklist value={v} onChange={on} />;
      case 'markdown': return <Markdown id={f.key} value={v ?? ''} onChange={on} />;
      case 'textarea': return <textarea id={f.key} className="short" value={v ?? ''} onChange={(e) => on(e.target.value)} />;
      case 'json': return <textarea id={f.key} value={json[f.key]} onChange={(e) => { setMsg(''); setJson({ ...json, [f.key]: e.target.value }); }} />;
      case 'select': return <select id={f.key} value={v} onChange={(e) => on(e.target.value)}>{f.options!.map((o) => <option key={o}>{o}</option>)}</select>;
      case 'bool': return <input id={f.key} type="checkbox" checked={!!v} onChange={(e) => on(e.target.checked)} />;
      case 'ref': return <Pick table={f.ref!} label={f.label} value={v} onChange={on} />;
      case 'number': return <input id={f.key} type="number" value={v ?? 0} onChange={(e) => on(Number(e.target.value))} />;
      default: return <input id={f.key} value={v ?? ''} onChange={(e) => (['name', 'title'].includes(f.key) ? setName(f.key, e.target.value) : on(e.target.value))} />;
    }
  };

  return (
    <>
      <div className="bar sticky">
        <h1>{isNew ? `New: ${def.label.toLowerCase()}` : row.name ?? row.title}</h1>
        <div className="actions">
          <span className="muted">{save.isPending ? 'Saving…' : dirty ? (isNew ? '' : 'Not saved yet') : 'Saved'}</span>
          <button className="btn outline" onClick={() => { if (!dirty || isNew || confirm('Leave without saving your changes?')) nav(`/${table}`); }}>Back</button>
          <button className="btn" onClick={() => save.mutate()} disabled={save.isPending || !dirty}>Save</button>
        </div>
      </div>
      {msg && <p className="error" role="alert">{msg}</p>}
      <div className="card">
        {def.fields.map((f) => (
          <div key={f.key}>
            <label htmlFor={f.key}>{f.label}</label>
            {control(f)}
            {f.help && <p className="muted help">{f.help}</p>}
          </div>
        ))}
      </div>
      {!isNew && table === 'entities' && <Links entityId={id} />}
      {!isNew && table === 'tools' && <ToolSources toolId={id} />}
      {!isNew && table === 'apps' && <><AppSettings appId={id} /><AppKeys appId={id} /></>}
      {!isNew && table === 'datasets' && <CsvImport datasetId={id} />}
      {!isNew && <History table={table} id={id} />}
    </>
  );
}
