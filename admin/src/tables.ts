// One place that describes every admin screen: list columns and form fields.
export type Field = { key: string; label: string; type:
  | 'text' | 'textarea' | 'markdown' | 'json' | 'select' | 'bool' | 'ref' | 'number'
  | 'seo' | 'facts' | 'sources' | 'strings' | 'listing' | 'checklist';
  options?: string[]; ref?: string; help?: string };
export type TableDef = { label: string; group: 'Wiki' | 'Apps'; columns: string[]; fields: Field[]; filters?: ('status' | 'topic_id' | 'app_id')[] };

const slug: Field = { key: 'slug', label: 'Address (slug)', type: 'text', help: 'Small letters, numbers and dashes. Changing it later breaks old links.' };
const status = (opts: string[]): Field => ({ key: 'status', label: 'Status', type: 'select', options: opts });
const seo: Field = { key: 'seo', label: 'Search result', type: 'seo' };

export const TABLES: Record<string, TableDef> = {
  topics: { label: 'Topics', group: 'Wiki', columns: ['name', 'slug'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'parent_id', label: 'Parent topic', type: 'ref', ref: 'topics' },
    { key: 'intro_md', label: 'Intro (Markdown)', type: 'markdown' }, { key: 'sort_order', label: 'Order', type: 'number' }, seo] },
  entity_types: { label: 'Page types', group: 'Wiki', columns: ['name', 'slug'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'fields_schema', label: 'Fields (JSON Schema: properties with titles)', type: 'json' }] },
  entities: { label: 'Wiki pages', group: 'Wiki', columns: ['name', 'topic_id', 'status', 'updated_at'], filters: ['topic_id', 'status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'type_id', label: 'Page type', type: 'ref', ref: 'entity_types' }, { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' },
    { key: 'locale', label: 'Language', type: 'text' }, { key: 'summary', label: 'Summary', type: 'textarea' },
    { key: 'facts', label: 'Facts', type: 'facts' }, { key: 'body_md', label: 'Body (Markdown)', type: 'markdown' },
    { key: 'sources', label: 'Sources', type: 'sources' }, seo, status(['draft', 'review', 'published', 'archived'])] },
  datasets: { label: 'Data', group: 'Wiki', columns: ['name', 'topic_id', 'licence', 'refreshed_at'], filters: ['topic_id'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' }, { key: 'entity_id', label: 'Wiki page', type: 'ref', ref: 'entities' },
    { key: 'columns', label: 'Columns, in display order', type: 'strings' }, { key: 'source_url', label: 'Source URL', type: 'text' },
    { key: 'licence', label: 'Licence', type: 'text' }, { key: 'refresh_cron', label: 'Refresh schedule (cron)', type: 'text' }] },
  pages: { label: 'Guides and pages', group: 'Wiki', columns: ['title', 'kind', 'status', 'updated_at'], filters: ['topic_id', 'status'], fields: [
    { key: 'title', label: 'Title', type: 'text' }, slug,
    { key: 'kind', label: 'Kind', type: 'select', options: ['guide', 'static', 'legal'] },
    { key: 'app_id', label: 'For app (legal pages only)', type: 'ref', ref: 'apps' }, { key: 'topic_id', label: 'Topic', type: 'ref', ref: 'topics' },
    { key: 'body_md', label: 'Body (Markdown)', type: 'markdown' }, seo, status(['draft', 'review', 'published', 'archived'])] },
  apps: { label: 'Apps', group: 'Apps', columns: ['name', 'package_name', 'status'], filters: ['status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'package_name', label: 'Package name', type: 'text' }, { key: 'primary_topic_id', label: 'Main topic', type: 'ref', ref: 'topics' },
    { key: 'is_hero', label: 'Hero app', type: 'bool' }, { key: 'admob_app_id', label: 'AdMob app ID', type: 'text' },
    { key: 'play_url', label: 'Play Store URL', type: 'text' },
    { key: 'listing', label: 'Store text', type: 'listing' },
    { key: 'policy_checklist', label: 'Policy checklist', type: 'checklist' },
    status(['idea', 'building', 'testing', 'live', 'paused', 'retired'])] },
  tools: { label: 'Tools', group: 'Apps', columns: ['name', 'app_id', 'status'], filters: ['app_id', 'status'], fields: [
    { key: 'name', label: 'Name', type: 'text' }, slug,
    { key: 'app_id', label: 'App', type: 'ref', ref: 'apps' }, { key: 'config', label: 'Settings (summary, about_md, seo_title)', type: 'json' },
    status(['draft', 'published', 'archived'])] },
};

// Google Play rules every app has to meet before release (the plan's "Play Store risks" section).
export const POLICY: Record<string, string> = {
  unique_function: 'Does something none of your other apps does',
  own_listing: 'Has its own description, screenshots and icon',
  privacy_page: 'Its privacy page names the app and the developer',
  closed_test_12x14: 'Closed test done: 12 testers for 14 days in a row',
};
