-- Operations: every publish and every admin change.
create table publishes (
  id uuid primary key default uuidv7(),
  scope text not null check (scope in ('site','app','dataset')),
  app_id uuid references apps(id) on delete set null,
  dataset_id uuid references datasets(id) on delete set null,
  version int not null,
  file_path text,
  checksum text,
  created_by text not null,
  created_at timestamptz not null default now()
);
create index publishes_app_idx on publishes(app_id, created_at desc);

create table admin_audit (
  id uuid primary key default uuidv7(),
  actor_email text not null,
  action text not null,
  target_table text not null,
  target_id uuid,
  before jsonb,
  after jsonb,
  at timestamptz not null default now()
);
create index admin_audit_target_idx on admin_audit(target_table, target_id);
