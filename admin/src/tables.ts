// One place that describes every admin screen: list columns and form fields.
export type Field = { key: string; label: string; type: 'text' | 'textarea' | 'json' | 'select' | 'bool' | 'ref' | 'number';
  options?: string[]; ref?: string };
export type TableDef = { label: string; group: 'Wiki' | 'Apps' | 'Inbox'; columns: string[]; fields: Field[] };

const status = (opts: string[]): Field => ({ key: 'status', label: 'Status', type: 'select', options: opts });
const seo: Field = { key: 'seo', label: 'SEO (title, description)', type: 'json' };

export const TABLES: Record<string, TableDef> = {
  topics: { label: 'Topics', group: 'Wiki', columns: ['name', 'slug'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'parent_id', label: 'Parent topic', type: 'ref', ref: 'topics' },
    { key: 'intro_md', label: 'Intro (Markdown)', type: 'textarea' }, { key: 'sort_order', label: 'Order', type: 'number' }, seo] },
  entity_types: { label: 'Page types', group: 'Wiki', columns: ['name', 'slug'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'fields_schema', label: 'Fields (JSON Schema: properties with titles)', type: 'json' }] },
  entities: { label: 'Wiki pages', group: 'Wiki', columns: ['name', 'slug', 'locale', 'status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'type_id', label: 'Page type', type: 'ref', ref: 'entity_types' }, { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' },
    { key: 'locale', label: 'Language', type: 'text' }, { key: 'summary', label: 'Summary', type: 'textarea' },
    { key: 'facts', label: 'Facts', type: 'json' }, { key: 'body_md', label: 'Body (Markdown)', type: 'textarea' },
    { key: 'sources', label: 'Sources ([{"title","url"}])', type: 'json' }, seo, status(['draft', 'review', 'published', 'archived'])] },
  datasets: { label: 'Data', group: 'Wiki', columns: ['name', 'slug', 'licence', 'refreshed_at'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' }, { key: 'entity_id', label: 'Wiki page', type: 'ref', ref: 'entities' },
    { key: 'columns', label: 'Columns', type: 'json' }, { key: 'source_url', label: 'Source URL', type: 'text' },
    { key: 'licence', label: 'Licence', type: 'text' }, { key: 'refresh_cron', label: 'Refresh schedule (cron)', type: 'text' }] },
  pages: { label: 'Guides and pages', group: 'Wiki', columns: ['title', 'kind', 'slug', 'status'], fields: [
    { key: 'title', label: 'Title', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'kind', label: 'Kind', type: 'select', options: ['guide', 'static', 'legal'] },
    { key: 'app_id', label: 'For app (legal pages only)', type: 'ref', ref: 'apps' }, { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' },
    { key: 'body_md', label: 'Body (Markdown)', type: 'textarea' }, seo, status(['draft', 'review', 'published', 'archived'])] },
  apps: { label: 'Apps', group: 'Apps', columns: ['name', 'package_name', 'status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'package_name', label: 'Package name', type: 'text' }, { key: 'primary_topic_id', label: 'Main topic', type: 'ref', ref: 'topics' },
    { key: 'is_hero', label: 'Hero app', type: 'bool' }, { key: 'admob_app_id', label: 'AdMob app ID', type: 'text' },
    { key: 'play_url', label: 'Play Store URL', type: 'text' },
    { key: 'listing', label: 'Store text per language ({"en":{"short","full"}})', type: 'json' },
    { key: 'policy_checklist', label: 'Policy checklist', type: 'json' },
    status(['idea', 'building', 'testing', 'live', 'paused', 'retired'])] },
  tools: { label: 'Tools', group: 'Apps', columns: ['name', 'slug', 'status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, { key: 'slug', label: 'Slug', type: 'text' },
    { key: 'app_id', label: 'App', type: 'ref', ref: 'apps' }, { key: 'config', label: 'Settings (summary, about_md, seo_title)', type: 'json' },
    status(['draft', 'published', 'archived'])] },
  feedback: { label: 'Feedback', group: 'Inbox', columns: ['rating', 'message', 'status', 'created_at'], fields: [
    status(['new', 'read', 'done'])] },
};

export const EMPTY_POLICY = { unique_function: false, own_listing: false, privacy_page: false, closed_test_12x14: false };
