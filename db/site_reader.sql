-- The website build's own database login. It can read content and nothing else: no installs, feedback,
-- purchases, app keys or admin log. Run once on Neon's main branch, in the SQL Editor.
-- Replace the password first (30 or more letters and digits), and never commit the real one.
create role site_reader login password 'REPLACE_ME';
grant usage on schema public to site_reader;
grant select on topics, entity_types, entities, entity_links, datasets, dataset_rows, tools, tool_sources, apps, pages
  to site_reader;
