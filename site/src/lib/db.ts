// Build-time data access. Reads only published rows. With no connection string
// (local first run) every query returns an empty list so the site still builds.
import { neon } from '@neondatabase/serverless';
import { marked } from 'marked';

const url = import.meta.env.DATABASE_URL_READONLY;
const sql = url ? neon(url) : null;

async function q<T = any>(strings: TemplateStringsArray, ...values: any[]): Promise<T[]> {
  if (!sql) return [];
  return (await sql(strings, ...values)) as T[];
}

export const md = (s?: string | null) => (s ? (marked.parse(s) as string) : '');

// Table headings from column names: new_york -> New York, day_length -> Day length, utc -> UTC.
const HEADINGS: Record<string, string> = { utc: 'UTC', new_york: 'New York', dpi: 'DPI' };
export const heading = (c: string) => HEADINGS[c] ?? (c.charAt(0).toUpperCase() + c.slice(1)).replaceAll('_', ' ');

export const topics = () => q`
  select id, parent_id, slug, name, intro_md, seo from topics order by sort_order, name`;

export const entitiesByTopic = (topicId: string) => q`
  select e.slug, e.name, e.summary from entities e
  where e.topic_id = ${topicId} and e.status = 'published' and e.locale = 'en' order by e.name`;

export const allEntities = () => q`
  select e.*, t.slug as topic_slug, t.name as topic_name, et.name as type_name, et.fields_schema
  from entities e join topics t on t.id = e.topic_id join entity_types et on et.id = e.type_id
  where e.status = 'published' and e.locale = 'en'`;

export const related = (id: string) => q`
  select l.relation, e.slug, e.name, t.slug as topic_slug from entity_links l
  join entities e on e.id = l.to_id join topics t on t.id = e.topic_id
  where l.from_id = ${id} and e.status = 'published' order by l.sort_order, e.name`;

export const datasetsFor = (entityId: string) => q`
  select d.id, d.slug, d.name, d.columns, d.source_url, d.licence, d.refreshed_at,
    (select coalesce(json_agg(r.data order by r.row_key), '[]') from (
       select * from dataset_rows where dataset_id = d.id order by row_key limit 200) r) as rows
  from datasets d where d.entity_id = ${entityId}`;

export const appsUsingTopic = (topicId: string) => q`
  select slug, name from apps where primary_topic_id = ${topicId} and status = 'live'`;

export const pages = (kind: string) => q`
  select * from pages where kind = ${kind} and status = 'published' and locale = 'en' and app_id is null`;

export const apps = () => q`
  select a.*, t.slug as topic_slug, t.name as topic_name from apps a
  left join topics t on t.id = a.primary_topic_id where a.status in ('testing','live')`;

// The app join uses the same status rule as apps(), so a tool never links to an app page that isn't built.
export const tools = () => q`
  select t.*, a.slug as app_slug, a.name as app_name, a.play_url from tools t
  left join apps a on a.id = t.app_id and a.status in ('testing','live')
  where t.status = 'published'`;

export const site = {
  name: import.meta.env.SITE_NAME || 'Your Hub',
  adsense: import.meta.env.ADSENSE_CLIENT || '',
  ga4: import.meta.env.GA4_ID || '',
};

export const appPage = async (appId: string, slug: string) => (await q`
  select * from pages where app_id = ${appId} and slug = ${slug} and status = 'published' limit 1`)[0];

// Holiday dates per country and year, for the long weekend planner (dates only, small).
export const holidayData = () => q`
  select d.slug, e.name as country, e.facts->>'country_code' as cc,
    (select json_agg(json_build_object('d', r.row_key, 'n', r.data->>'holiday') order by r.row_key)
       from dataset_rows r where r.dataset_id = d.id) as days
  from datasets d join entities e on e.id = d.entity_id
  where d.slug like 'holidays-%' and e.status = 'published' order by e.name, d.slug`;

// City list for the meeting planner (city, country, IANA zone).
export const tzCities = () => q`
  select r.data from dataset_rows r join datasets d on d.id = r.dataset_id
  where d.slug = 'tz-cities' order by r.data->>'city'`;

// Cities with coordinates for the golden hour calculator.
export const sunCities = () => q`
  select r.data from dataset_rows r join datasets d on d.id = r.dataset_id
  where d.slug = 'sun-cities' order by r.data->>'city'`;

// Holiday dates per country and year for the working days calculator.
export const workdayHolidays = () => q`
  select r.data from dataset_rows r join datasets d on d.id = r.dataset_id
  where d.slug = 'workdays-holidays' order by r.data->>'country', r.row_key`;

// Every paper, envelope and photo size for the print size calculator.
export const paperSizes = () => q`
  select r.data from dataset_rows r join datasets d on d.id = r.dataset_id
  where d.slug = 'paper-sizes' order by r.row_key`;

// Every main moon phase (UTC) for the moon calendar.
export const moonPhases = () => q`
  select r.data from dataset_rows r join datasets d on d.id = r.dataset_id
  where d.slug like 'moon-phases-%' order by r.row_key`;
