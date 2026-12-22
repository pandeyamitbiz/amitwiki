import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api, Row } from '../api';
import { EMPTY_POLICY, Field, TABLES } from '../tables';

function RefSelect({ field, value, onChange }: { field: Field; value: any; onChange: (v: any) => void }) {
  const { data = [] } = useQuery({ queryKey: [field.ref], queryFn: () => api.list(field.ref!) });
  return (
    <select value={value ?? ''} onChange={(e) => onChange(e.target.value || null)}>
      <option value="">None</option>
      {data.map((r) => <option key={r.id} value={r.id}>{r.name ?? r.title ?? r.slug}</option>)}
    </select>
  );
}

// Facts form built from the page type's field list, so every page of a type has the same fields.
function FactsForm({ typeId, value, onChange }: { typeId?: string; value: any; onChange: (v: any) => void }) {
  const { data: type } = useQuery({ queryKey: ['entity_types', typeId], queryFn: () => api.get('entity_types', typeId!), enabled: !!typeId });
  const props: Record<string, { title?: string }> = type?.fields_schema?.properties ?? {};
  if (!typeId) return <p className="muted">Pick a page type to see its fields.</p>;
  return (
    <div className="row">
      {Object.entries(props).map(([k, p]) => (
        <div key={k}><label>{p.title ?? k}</label>
          <input value={value?.[k] ?? ''} onChange={(e) => onChange({ ...value, [k]: e.target.value })} /></div>
      ))}
    </div>
  );
}

export function Edit() {
  const { table = 'entities', id = 'new' } = useParams();
  const def = TABLES[table];
  const nav = useNavigate();
  const qc = useQueryClient();
  const isNew = id === 'new';
  const { data } = useQuery({ queryKey: [table, id], queryFn: () => api.get(table, id), enabled: !isNew });
  const [form, setForm] = useState<Record<string, any>>({});
  const [jsonText, setJsonText] = useState<Record<string, string>>({});
  const [err, setErr] = useState('');

  useEffect(() => {
    const start: Row | Record<string, any> = data ?? (table === 'apps' ? { policy_checklist: EMPTY_POLICY } : {});
    setForm(start);
    setJsonText(Object.fromEntries(def.fields.filter((f) => f.type === 'json').map((f) => [f.key, JSON.stringify(start[f.key] ?? {}, null, 2)])));
  }, [data, table]);

  const save = useMutation({
    mutationFn: async () => {
      const out: Record<string, any> = {};
      for (const f of def.fields) {
        if (f.type === 'json') out[f.key] = JSON.parse(jsonText[f.key] || '{}');
        else if (form[f.key] !== undefined) out[f.key] = f.type === 'number' ? Number(form[f.key]) : form[f.key];
      }
      return isNew ? api.create(table, out) : api.update(table, id, out);
    },
    onSuccess: (row) => { qc.invalidateQueries({ queryKey: [table] }); nav(`/${table}/${row.id}`); setErr(''); },
    onError: (e) => setErr(e instanceof SyntaxError ? 'One of the JSON boxes is not valid JSON.' : String(e)),
  });

  const set = (k: string, v: any) => setForm({ ...form, [k]: v });
  return (
    <>
      <div className="bar">
        <h1>{isNew ? `New ${def.label.toLowerCase()}` : form.name ?? form.title ?? def.label}</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn outline" onClick={() => nav(`/${table}`)}>Back</button>
          <button className="btn" onClick={() => save.mutate()} disabled={save.isPending}>Save</button>
        </div>
      </div>
      {err && <p className="error">{err}</p>}
      <div className="card">
        {def.fields.map((f) => (
          <div key={f.key}>
            <label>{f.label}</label>
            {table === 'entities' && f.key === 'facts'
              ? <FactsForm typeId={form.type_id} value={safeParse(jsonText.facts)} onChange={(v) => setJsonText({ ...jsonText, facts: JSON.stringify(v, null, 2) })} />
              : f.type === 'textarea' ? <textarea value={form[f.key] ?? ''} onChange={(e) => set(f.key, e.target.value)} />
              : f.type === 'json' ? <textarea value={jsonText[f.key] ?? ''} onChange={(e) => setJsonText({ ...jsonText, [f.key]: e.target.value })} />
              : f.type === 'select' ? <select value={form[f.key] ?? f.options![0]} onChange={(e) => set(f.key, e.target.value)}>{f.options!.map((o) => <option key={o}>{o}</option>)}</select>
              : f.type === 'bool' ? <input type="checkbox" style={{ width: 'auto' }} checked={!!form[f.key]} onChange={(e) => set(f.key, e.target.checked)} />
              : f.type === 'ref' ? <RefSelect field={f} value={form[f.key]} onChange={(v) => set(f.key, v)} />
              : <input type={f.type === 'number' ? 'number' : 'text'} value={form[f.key] ?? ''} onChange={(e) => set(f.key, e.target.value)} />}
          </div>
        ))}
      </div>
      {table === 'apps' && !isNew && <AppKey appId={id} />}
      {table === 'datasets' && !isNew && <CsvImport datasetId={id} />}
    </>
  );
}

function safeParse(s?: string) { try { return JSON.parse(s || '{}'); } catch { return {}; } }

function AppKey({ appId }: { appId: string }) {
  const [key, setKey] = useState('');
  return (
    <div className="card" style={{ marginTop: 24 }}>
      <h2>App key</h2>
      <p className="muted">Makes a new key for the Flutter app. It is shown once; only its hash is stored.</p>
      {key ? <code>{key}</code> : <button className="btn outline" onClick={async () => setKey((await api.newKey(appId)).app_key)}>Make a new key</button>}
    </div>
  );
}

function CsvImport({ datasetId }: { datasetId: string }) {
  const qc = useQueryClient();
  const { data: rows = [] } = useQuery({ queryKey: ['rows', datasetId], queryFn: () => api.datasetRows(datasetId) });
  const [text, setText] = useState('');
  const [key, setKey] = useState('');
  const [replace, setReplace] = useState(false);
  const [msg, setMsg] = useState('');
  const headers = text.split('\n')[0]?.split(',').map((h) => h.trim().replace(/^\uFEFF/, '')).filter(Boolean) ?? [];
  const cols = rows.length ? Object.keys(rows[0].data) : [];
  const run = async () => {
    try {
      const r = await api.importCsv(datasetId, text, key || headers[0], replace);
      setMsg(`Imported ${r.rows} rows.`);
      qc.invalidateQueries({ queryKey: ['rows', datasetId] });
    } catch (e) { setMsg(String(e)); }
  };
  return (
    <div className="card" style={{ marginTop: 24 }}>
      <h2>Rows</h2>
      <p className="muted">Paste a CSV with a header row, or pick a file. Rows are matched by the key column.</p>
      <input type="file" accept=".csv,text/csv" onChange={async (e) => { const f = e.target.files?.[0]; if (f) setText(await f.text()); }} />
      <label>CSV</label>
      <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="code,name,value" />
      <div className="row">
        <div><label>Key column</label>
          <select value={key || headers[0] || ''} onChange={(e) => setKey(e.target.value)}>{headers.map((h) => <option key={h}>{h}</option>)}</select></div>
        <div><label>Rows not in the file</label>
          <select value={replace ? 'remove' : 'keep'} onChange={(e) => setReplace(e.target.value === 'remove')}>
            <option value="keep">Keep them</option><option value="remove">Remove them</option></select></div>
      </div>
      <p style={{ marginTop: 16 }}><button className="btn" disabled={!text.trim()} onClick={run}>Import rows</button> <span className="muted">{msg}</span></p>
      {rows.length > 0 && (
        <table style={{ marginTop: 16 }}>
          <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{rows.slice(0, 50).map((r) => <tr key={r.row_key}>{cols.map((c) => <td key={c}>{String(r.data[c] ?? '')}</td>)}</tr>)}</tbody>
        </table>
      )}
    </div>
  );
}
