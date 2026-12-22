-- Sample data for the dev branch only. Never run on main.
insert into topics (id, slug, name, intro_md, seo) values
 ('01900000-0000-7000-8000-000000000001','travel','Travel','Facts and live data for travellers.','{"description":"Airports, routes and travel data."}'),
 ('01900000-0000-7000-8000-000000000002','airports','Airports','Every major airport: codes, terminals and delays.','{}');
update topics set parent_id = '01900000-0000-7000-8000-000000000001' where slug = 'airports';
insert into entity_types (id, slug, name, fields_schema) values
 ('01900000-0000-7000-8000-000000000010','airport','Airport',
  '{"properties":{"iata":{"title":"IATA code"},"city":{"title":"City"},"terminals":{"title":"Terminals"}}}');
insert into entities (id, type_id, topic_id, slug, name, summary, facts, body_md, sources, status, published_at) values
 ('01900000-0000-7000-8000-000000000020','01900000-0000-7000-8000-000000000010','01900000-0000-7000-8000-000000000002',
  'heathrow','London Heathrow','The UK''s busiest airport.','{"iata":"LHR","city":"London","terminals":4}',
  '## Getting there\n\nThe Elizabeth line runs to all terminals.','[{"title":"Heathrow Airport","url":"https://www.heathrow.com"}]','published',now()),
 ('01900000-0000-7000-8000-000000000021','01900000-0000-7000-8000-000000000010','01900000-0000-7000-8000-000000000002',
  'jfk','New York JFK','New York''s main international airport.','{"iata":"JFK","city":"New York","terminals":5}',
  'Sample text.','[]','published',now());
insert into entity_links (from_id, to_id, relation) values
 ('01900000-0000-7000-8000-000000000020','01900000-0000-7000-8000-000000000021','route');
insert into datasets (id, slug, name, entity_id, columns, licence) values
 ('01900000-0000-7000-8000-000000000030','lhr-delays','Average delay by terminal','01900000-0000-7000-8000-000000000020','["terminal","avg_min"]','sample');
insert into dataset_rows (dataset_id, row_key, data) values
 ('01900000-0000-7000-8000-000000000030','T2','{"terminal":"T2","avg_min":12}'),
 ('01900000-0000-7000-8000-000000000030','T5','{"terminal":"T5","avg_min":9}');
insert into apps (id, slug, name, package_name, primary_topic_id, status, listing) values
 ('01900000-0000-7000-8000-000000000040','flight-delay','Flight Delay Check','com.example.flightdelay',
  '01900000-0000-7000-8000-000000000002','live','{"en":{"short":"Sample app for testing.","full":"Sample."}}');
insert into tools (id, slug, name, app_id, config, status) values
 ('01900000-0000-7000-8000-000000000050','delay-checker','Delay checker','01900000-0000-7000-8000-000000000040','{"summary":"Sample tool."}','published');
insert into tool_sources (tool_id, topic_id, dataset_id) values
 ('01900000-0000-7000-8000-000000000050','01900000-0000-7000-8000-000000000002',null),
 ('01900000-0000-7000-8000-000000000050',null,'01900000-0000-7000-8000-000000000030');
insert into pages (kind, slug, title, body_md, status, published_at) values
 ('static','about','About','Sample about page.','published',now()),
 ('guide','heathrow-transfers','Heathrow transfers explained','Sample guide.','published',now());
