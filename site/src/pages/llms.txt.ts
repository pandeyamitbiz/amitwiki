// llms.txt: a plain map of the wiki for AI search tools (https://llmstxt.org).
import { allEntities, pages, site, topics } from '../lib/db';

export async function GET({ site: base }: { site?: URL }) {
  const root = base?.toString().replace(/\/$/, '') ?? '';
  const ts = await topics();
  const es = await allEntities();
  const gs = await pages('guide');
  const lines = [`# ${site.name}`, '', '> Clear facts, live data and free tools, kept up to date and checked against their sources.', ''];
  for (const t of ts) {
    const inTopic = es.filter((e) => e.topic_slug === t.slug);
    if (!inTopic.length) continue;
    lines.push(`## ${t.name}`, '');
    for (const e of inTopic) lines.push(`- [${e.name}](${root}/${t.slug}/${e.slug}): ${e.summary ?? ''}`);
    lines.push('');
  }
  if (gs.length) {
    lines.push('## Guides', '');
    for (const g of gs) lines.push(`- [${g.title}](${root}/guides/${g.slug})`);
  }
  return new Response(lines.join('\n'), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}
