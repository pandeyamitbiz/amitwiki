-- App layer: Play apps and tools that sit on top of the wiki.
create table apps (
  id uuid primary key default uuidv7(),
  slug text not null unique,
  name text not null,
  package_name text unique,
  primary_topic_id uuid references topics(id),
  is_hero boolean not null default false,
  admob_app_id text,
  play_url text,
  status text not null default 'idea' check (status in ('idea','building','testing','live','paused','retired')),
  listing jsonb not null default '{}',          -- store text per locale
  policy_checklist jsonb not null default '{}', -- unique function, own listing, privacy page, 12-tester test
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index apps_topic_idx on apps(primary_topic_id);

-- Guides, topic essays and legal pages (optionally for one app).
create table pages (
  id uuid primary key default uuidv7(),
  kind text not null check (kind in ('guide','static','legal')),
  slug text not null,
  locale text not null default 'en',
  app_id uuid references apps(id) on delete cascade,
  topic_id uuid references topics(id),
  title text not null,
  body_md text,
  seo jsonb not null default '{}',
  status text not null default 'draft' check (status in ('draft','review','published','archived')),
  version int not null default 1,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  published_at timestamptz
);
create unique index pages_slug_uniq on pages(kind, slug, locale, coalesce(app_id, '00000000-0000-0000-0000-000000000000'::uuid));
create index pages_app_idx on pages(app_id);
create index pages_topic_idx on pages(topic_id);

create table tools (
  id uuid primary key default uuidv7(),
  slug text not null unique,
  name text not null,
  app_id uuid references apps(id) on delete set null,
  config jsonb not null default '{}',
  status text not null default 'draft' check (status in ('draft','published','archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index tools_app_idx on tools(app_id);

-- Which wiki content a tool draws on (exactly one target per row).
create table tool_sources (
  id uuid primary key default uuidv7(),
  tool_id uuid not null references tools(id) on delete cascade,
  topic_id uuid references topics(id) on delete cascade,
  entity_type_id uuid references entity_types(id) on delete cascade,
  dataset_id uuid references datasets(id) on delete cascade,
  check (num_nonnulls(topic_id, entity_type_id, dataset_id) = 1)
);
create index tool_sources_tool_idx on tool_sources(tool_id);

create table app_config (
  app_id uuid not null references apps(id) on delete cascade,
  key text not null,
  value jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (app_id, key)
);

create table app_keys (
  id uuid primary key default uuidv7(),
  app_id uuid not null references apps(id) on delete cascade,
  key_hash text not null unique,
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);
create index app_keys_app_idx on app_keys(app_id);

create table installs (
  id uuid primary key,                 -- generated on the device at first launch
  app_id uuid not null references apps(id) on delete cascade,
  user_id text,                        -- Firebase Auth uid, heroes only
  platform text not null default 'android',
  country text, locale text, app_version text,
  first_seen timestamptz not null default now(),
  last_seen timestamptz not null default now()
);
create index installs_app_idx on installs(app_id, last_seen);

create table entitlements (
  id uuid primary key default uuidv7(),
  app_id uuid not null references apps(id) on delete cascade,
  subject text not null,               -- RevenueCat app user id (install id or user id)
  product_id text not null,
  status text not null check (status in ('active','expired','refunded','grace')),
  expires_at timestamptz,
  updated_at timestamptz not null default now(),
  unique (app_id, subject, product_id)
);

create table feedback (
  id uuid primary key default uuidv7(),
  app_id uuid not null references apps(id) on delete cascade,
  install_id uuid references installs(id) on delete set null,
  rating smallint check (rating between 1 and 5),
  message text,
  app_version text,
  status text not null default 'new' check (status in ('new','read','done')),
  created_at timestamptz not null default now()
);
create index feedback_app_idx on feedback(app_id, created_at desc);
