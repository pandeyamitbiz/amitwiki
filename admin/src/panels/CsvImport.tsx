import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { api, errorText } from '../api';

export function CsvImport({ datasetId }: { datasetId: string }) {
  const qc = useQueryClient();
  const { data: rows = [] } = useQuery({ queryKey: ['rows', datasetId], queryFn: () => api.datasetRows(datasetId) });
  const [text, setText] = useState('');
  const [key, setKey] = useState('');
  const [replace, setReplace] = useState(false);
  const [msg, setMsg] = useState('');
  const headers = text.split('\n')[0]?.split(',').map((h) => h.trim().replace(/^\uFEFF/, '')).filter(Boolean) ?? [];
  const cols = rows.length ? Object.keys(rows[0].data) : [];
  const run = async () => {
    if (replace && !confirm('Rows that are not in this file will be deleted. Import it?')) return;
    try {
      const r = await api.importCsv(datasetId, text, key || headers[0], replace);
      setMsg(`Imported ${r.rows} rows.`);
      qc.invalidateQueries({ queryKey: ['rows', datasetId] });
      qc.invalidateQueries({ queryKey: ['datasets', datasetId] }); // the import also sets the column list
    } catch (e) { setMsg(errorText(e)); }
  };
  return (
    <div className="card">
      <h2>Rows</h2>
      <p className="muted">Paste a CSV with a header row, or pick a file. Rows are matched by the key column.</p>
      <input aria-label="CSV file" type="file" accept=".csv,text/csv" onChange={async (e) => { const f = e.target.files?.[0]; if (f) setText(await f.text()); }} />
      <label htmlFor="csv">CSV</label>
      <textarea id="csv" value={text} onChange={(e) => setText(e.target.value)} placeholder="code,name,value" />
      <div className="row">
        <div><label htmlFor="csv-key">Key column</label>
          <select id="csv-key" value={key || headers[0] || ''} onChange={(e) => setKey(e.target.value)}>{headers.map((h) => <option key={h}>{h}</option>)}</select></div>
        <div><label htmlFor="csv-rest">Rows not in the file</label>
          <select id="csv-rest" value={replace ? 'remove' : 'keep'} onChange={(e) => setReplace(e.target.value === 'remove')}>
            <option value="keep">Keep them</option><option value="remove">Remove them</option></select></div>
      </div>
      <p style={{ marginTop: 16 }}><button className="btn" disabled={!text.trim()} onClick={run}>Import rows</button> <span className="muted">{msg}</span></p>
      {rows.length > 0 && (
        <div className="scroll"><table>
          <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{rows.slice(0, 50).map((r) => <tr key={r.row_key}>{cols.map((c) => <td key={c}>{String(r.data[c] ?? '')}</td>)}</tr>)}</tbody>
        </table>
          {rows.length > 50 && <p className="muted">The first 50 rows are shown.</p>}</div>
      )}
    </div>
  );
}
