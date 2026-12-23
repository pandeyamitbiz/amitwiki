// The form controls that are more than a plain text box.
import { useQuery } from '@tanstack/react-query';
import { marked } from 'marked';
import { useState } from 'react';
import { api } from './api';
import { POLICY } from './tables';

type P<T> = { value: T; onChange: (v: T) => void };

export function Pick({ table, value, onChange, none = 'None', label }: P<string | null> & { table: string; none?: string; label?: string }) {
  const { data = [] } = useQuery({ queryKey: ['options', table], queryFn: () => api.options(table) });
  return (
    <select aria-label={label} value={value ?? ''} onChange={(e) => onChange(e.target.value || null)}>
      <option value="">{none}</option>
      {data.map((r) => <option key={r.id} value={r.id}>{r.label}</option>)}
    </select>
  );
}

// Shown in a frame with no script rights, so text pasted from elsewhere cannot run in the admin.
export function Markdown({ id, value, onChange }: P<string> & { id: string }) {
  const [preview, setPreview] = useState(false);
  const css = 'body{font:16px/1.6 Inter,sans-serif;color:#14233c;margin:16px}table{border-collapse:collapse}th,td{border:1px solid #e6dfd4;padding:8px 12px;text-align:left}';
  return (
    <>
      <div className="tabs">
        <button type="button" className={preview ? '' : 'on'} onClick={() => setPreview(false)}>Write</button>
        <button type="button" className={preview ? 'on' : ''} onClick={() => setPreview(true)}>Preview</button>
        <span className="muted">{value.trim() ? value.trim().split(/\s+/).length : 0} words</span>
      </div>
      {preview
        ? <iframe className="preview" title="Preview" sandbox="" srcDoc={`<style>${css}</style>${marked.parse(value)}`} />
        : <textarea id={id} value={value} onChange={(e) => onChange(e.target.value)} />}
    </>
  );
}

const Count = ({ n, max }: { n: number; max: number }) => <span className={n > max ? 'error' : 'muted'}>{n} of {max} characters</span>;

export function Seo({ value, onChange }: P<Record<string, any>>) {
  const { title = '', description = '' } = value ?? {};
  return (
    <div className="sub">
      <label htmlFor="seo-title">Title in Google</label>
      <input id="seo-title" value={title} onChange={(e) => onChange({ ...value, title: e.target.value })} />
      <Count n={title.length} max={60} />
      <label htmlFor="seo-desc">Description in Google</label>
      <textarea id="seo-desc" className="short" value={description} onChange={(e) => onChange({ ...value, description: e.target.value })} />
      <Count n={description.length} max={160} />
    </div>
  );
}

// Built from the page type's field list, so every page of a type has the same fields.
export function Facts({ typeId, value, onChange }: P<Record<string, any>> & { typeId?: string }) {
  const { data: type } = useQuery({ queryKey: ['entity_types', typeId], queryFn: () => api.get('entity_types', typeId!), enabled: !!typeId });
  if (!typeId) return <p className="muted">Pick a page type to see its fields.</p>;
  const props: Record<string, { title?: string }> = type?.fields_schema?.properties ?? {};
  return (
    <div className="row">
      {Object.entries(props).map(([k, p]) => {
        const v = value?.[k];
        const number = typeof v === 'number'; // a number stays a number after editing
        return (
          <div key={k}><label htmlFor={`fact-${k}`}>{p.title ?? k}</label>
            <input id={`fact-${k}`} type={number ? 'number' : 'text'} step="any" value={v ?? ''}
              onChange={(e) => onChange({ ...value, [k]: number && e.target.value !== '' ? Number(e.target.value) : e.target.value })} /></div>
        );
      })}
    </div>
  );
}

export function Sources({ value, onChange }: P<{ title?: string; url: string }[]>) {
  const rows = Array.isArray(value) ? value : [];
  const set = (i: number, k: 'title' | 'url', v: string) => onChange(rows.map((r, n) => (n === i ? { ...r, [k]: v } : r)));
  return (
    <div className="sub">
      {rows.map((s, i) => (
        <div className="line" key={i}>
          <input aria-label={`Source ${i + 1} name`} placeholder="Name" value={s.title ?? ''} onChange={(e) => set(i, 'title', e.target.value)} />
          <input aria-label={`Source ${i + 1} link`} type="url" placeholder="https://" value={s.url} onChange={(e) => set(i, 'url', e.target.value)} />
          <button type="button" className="btn outline small" onClick={() => onChange(rows.filter((_, n) => n !== i))}>Remove</button>
        </div>
      ))}
      <button type="button" className="btn outline small" onClick={() => onChange([...rows, { title: '', url: '' }])}>Add a source</button>
    </div>
  );
}

export function Strings({ id, value, onChange }: P<string[]> & { id: string }) {
  // Kept as typed, so a comma or a space is not swallowed half way through a word.
  const [text, setText] = useState((Array.isArray(value) ? value : []).join(', '));
  return <input id={id} value={text} placeholder="code, name, value"
    onChange={(e) => { setText(e.target.value); onChange(e.target.value.split(',').map((x) => x.trim()).filter(Boolean)); }} />;
}

export function Listing({ value, onChange }: P<Record<string, { short?: string; full?: string }>>) {
  const [add, setAdd] = useState('');
  const langs = Object.keys(value ?? {});
  const set = (l: string, k: 'short' | 'full', v: string) => onChange({ ...value, [l]: { ...value[l], [k]: v } });
  return (
    <div className="sub">
      {langs.map((l) => (
        <div key={l}>
          <label htmlFor={`short-${l}`}>Short description ({l})</label>
          <input id={`short-${l}`} value={value[l]?.short ?? ''} onChange={(e) => set(l, 'short', e.target.value)} />
          <Count n={(value[l]?.short ?? '').length} max={80} />
          <label htmlFor={`full-${l}`}>Full description ({l})</label>
          <textarea id={`full-${l}`} value={value[l]?.full ?? ''} onChange={(e) => set(l, 'full', e.target.value)} />
          <Count n={(value[l]?.full ?? '').length} max={4000} />
        </div>
      ))}
      <div className="line" style={{ marginTop: 16 }}>
        <input aria-label="Language code" placeholder="Language code, such as en or de" value={add} onChange={(e) => setAdd(e.target.value)} />
        <button type="button" className="btn outline small" disabled={!/^[a-z]{2}(-[A-Z]{2})?$/.test(add) || langs.includes(add)}
          onClick={() => { onChange({ ...value, [add]: {} }); setAdd(''); }}>Add language</button>
      </div>
    </div>
  );
}

export function Checklist({ value, onChange }: P<Record<string, boolean>>) {
  return (
    <div className="sub">
      {Object.entries(POLICY).map(([k, text]) => (
        <label className="check" key={k}><input type="checkbox" checked={!!value?.[k]} onChange={(e) => onChange({ ...value, [k]: e.target.checked })} />{text}</label>
      ))}
    </div>
  );
}
