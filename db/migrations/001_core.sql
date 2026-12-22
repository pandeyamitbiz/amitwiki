-- Wiki core: the knowledge every page, tool and app draws on.
create table topics (
  id uuid primary key default uuidv7(),
  parent_id uuid references topics(id) on delete restrict,
  slug text not null unique,
  name text not null,
  intro_md text,
  sort_order int not null default 0,
  seo jsonb not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index topics_parent_idx on topics(parent_id);

-- What kind of thing a wiki page describes, and the fields it carries (JSON Schema).
create table entity_types (
  id uuid primary key default uuidv7(),
  slug text not null unique,
  name text not null,
  fields_schema jsonb not null default '{}',
  created_at timestamptz not null default now()
);

-- One row per wiki page (per locale).
create table entities (
  id uuid primary key default uuidv7(),
  type_id uuid not null references entity_types(id),
  topic_id uuid not null references topics(id),
  slug text not null,
  locale text not null default 'en',
  name text not null,
  summary text,
  facts jsonb not null default '{}',
  body_md text,
  sources jsonb not null default '[]',
  seo jsonb not null default '{}',
  status text not null default 'draft' check (status in ('draft','review','published','archived')),
  version int not null default 1,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  published_at timestamptz,
  unique (topic_id, slug, locale)
);
create index entities_type_idx on entities(type_id);
create index entities_status_idx on entities(status, published_at);
create index entities_facts_gin on entities using gin (facts);

-- The wiki graph: how entities relate.
create table entity_links (
  from_id uuid not null references entities(id) on delete cascade,
  to_id uuid not null references entities(id) on delete cascade,
  relation text not null,
  sort_order int not null default 0,
  primary key (from_id, to_id, relation)
);
create index entity_links_to_idx on entity_links(to_id);

-- Structured data behind pages and tools.
create table datasets (
  id uuid primary key default uuidv7(),
  slug text not null unique,
  name text not null,
  topic_id uuid references topics(id),
  entity_id uuid references entities(id) on delete set null,
  columns jsonb not null default '[]',
  source_url text,
  licence text,
  refresh_cron text,
  file_key text,              -- big datasets live in R2; this is the pointer
  refreshed_at timestamptz,
  created_at timestamptz not null default now()
);
create index datasets_topic_idx on datasets(topic_id);
create index datasets_entity_idx on datasets(entity_id);

create table dataset_rows (
  dataset_id uuid not null references datasets(id) on delete cascade,
  row_key text not null,
  data jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (dataset_id, row_key)
);

-- Images and files in R2.
create table media (
  id uuid primary key default uuidv7(),
  r2_key text not null unique,
  alt text,
  credit text,
  licence text,
  width int, height int,
  created_at timestamptz not null default now()
);
