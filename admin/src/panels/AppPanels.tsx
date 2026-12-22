// Settings sent to one app, and its keys.
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { api, errorText, when } from '../api';

type House = { name: string; package: string; tagline: string };
// The defaults are the ones in flutter/hub_core/lib/src/remote_settings.dart.
const NUMBERS = [
  { key: 'interstitial_cap', label: 'Full-screen ads per session', fallback: 1, min: 0, max: 5 },
  { key: 'interstitial_delay_s', label: 'Seconds before the first full-screen ad', fallback: 120, min: 30, max: 3600 },
  { key: 'rate_after_sessions', label: 'Sessions before asking for a rating', fallback: 4, min: 1, max: 100 },
];

export function AppSettings({ appId }: { appId: string }) {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ['config', appId], queryFn: () => api.config(appId) });
  const [c, setC] = useState<Record<string, any>>({});
  const [msg, setMsg] = useState('');
  useEffect(() => { if (data) setC(data); }, [data]);
  const set = (k: string, v: any) => { setMsg('Not saved yet'); setC({ ...c, [k]: v }); };
  const ads: House[] = c.house_ads ?? [];
  const setAd = (i: number, k: keyof House, v: string) => set('house_ads', ads.map((a, n) => (n === i ? { ...a, [k]: v } : a)));

  const save = async () => {
    if (c.kill_switch?.trim() && !data?.kill_switch
      && !confirm('With a stop message set, the app shows only that message once you publish. Save it?')) return;
    const out: Record<string, any> = {};
    for (const k of [...NUMBERS.map((n) => n.key), 'banners_on', 'min_version', 'kill_switch', 'house_ads']) {
      const v = c[k];
      const blank = v == null || v === '' || (typeof v === 'string' && !v.trim()) || (Array.isArray(v) && !v.length);
      if (!blank || data?.[k] !== undefined) out[k] = blank ? null : v;
    }
    try {
      qc.setQueryData(['config', appId], await api.saveConfig(appId, out));
      qc.invalidateQueries({ queryKey: ['publish'] });
      setMsg('Saved. Publish the app to send this to phones.');
    } catch (e) { setMsg(errorText(e)); }
  };

  return (
    <div className="card">
      <h2>App settings</h2>
      <p className="muted">Leave a box empty to use the app's own default. Changes reach phones after you publish the app.</p>
      <div className="row">
        {NUMBERS.map((n) => (
          <div key={n.key}><label htmlFor={n.key}>{n.label}</label>
            <input id={n.key} type="number" min={n.min} max={n.max} placeholder={`Default: ${n.fallback}`} value={c[n.key] ?? ''}
              onChange={(e) => set(n.key, e.target.value === '' ? null : Number(e.target.value))} /></div>
        ))}
        <div><label htmlFor="banners_on">Banner ads</label>
          <select id="banners_on" value={c.banners_on == null ? '' : String(c.banners_on)} onChange={(e) => set('banners_on', e.target.value === '' ? null : e.target.value === 'true')}>
            <option value="">Default: on</option><option value="true">On</option><option value="false">Off</option></select></div>
        <div><label htmlFor="min_version">Oldest version allowed</label>
          <input id="min_version" placeholder="Such as 1.2.0" value={c.min_version ?? ''} onChange={(e) => set('min_version', e.target.value)} /></div>
        <div><label htmlFor="kill_switch">Stop message (turns the app off)</label>
          <input id="kill_switch" placeholder="Empty: the app works normally" value={c.kill_switch ?? ''} onChange={(e) => set('kill_switch', e.target.value)} /></div>
      </div>
      <h3>House ads</h3>
      <p className="muted">Your other apps, shown when AdMob has nothing to show.</p>
      {ads.map((a, i) => (
        <div className="line" key={i}>
          <input aria-label={`House ad ${i + 1} app name`} placeholder="App name" value={a.name} onChange={(e) => setAd(i, 'name', e.target.value)} />
          <input aria-label={`House ad ${i + 1} package`} placeholder="com.example.app" value={a.package} onChange={(e) => setAd(i, 'package', e.target.value)} />
          <input aria-label={`House ad ${i + 1} text`} placeholder="One short line" value={a.tagline} onChange={(e) => setAd(i, 'tagline', e.target.value)} />
          <button className="btn outline small" onClick={() => set('house_ads', ads.filter((_, n) => n !== i))}>Remove</button>
        </div>
      ))}
      <button className="btn outline small" onClick={() => set('house_ads', [...ads, { name: '', package: '', tagline: '' }])}>Add a house ad</button>
      <p><button className="btn" onClick={save}>Save settings</button> <span className="muted" role="status">{msg}</span></p>
    </div>
  );
}

export function AppKeys({ appId }: { appId: string }) {
  const qc = useQueryClient();
  const { data = [] } = useQuery({ queryKey: ['keys', appId], queryFn: () => api.keys(appId) });
  const [key, setKey] = useState('');
  const [msg, setMsg] = useState('');
  const run = async (fn: () => Promise<void>) => {
    try { await fn(); setMsg(''); qc.invalidateQueries({ queryKey: ['keys', appId] }); } catch (e) { setMsg(errorText(e)); }
  };
  return (
    <div className="card">
      <h2>App keys</h2>
      <p className="muted">The key goes in the Flutter app so the API knows which app is calling. It is shown once; only a fingerprint of it is stored.</p>
      {data.map((k) => (
        <div className="line" key={k.id}>
          <span>Made {when(k.created_at)} {k.revoked_at && <span className="muted">turned off {when(k.revoked_at)}</span>}</span>
          {!k.revoked_at && <button className="btn outline small" onClick={() => confirm('Apps that use this key can no longer send installs or feedback, or check Pro. Turn it off?')
            && run(async () => { await api.revokeKey(appId, k.id); })}>Turn off</button>}
        </div>
      ))}
      {key && <p>New key, copy it now: <code>{key}</code></p>}
      <button className="btn outline" onClick={() => run(async () => setKey((await api.newKey(appId)).app_key))}>Make a new key</button>
      {msg && <p className="error" role="alert">{msg}</p>}
    </div>
  );
}
