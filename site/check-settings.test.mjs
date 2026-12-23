import assert from 'node:assert/strict';
import test from 'node:test';
import { problems } from './check-settings.mjs';

const good = { SITE_URL: 'https://example.com', SITE_NAME: 'A', DEVELOPER_NAME: 'B', CONTACT_EMAIL: 'c@example.com', DATABASE_URL_READONLY: 'postgresql://site_reader:x@h/db' };
test('complete settings pass', () => assert.deepEqual(problems(good), []));
test('every missing setting is named', () => assert.equal(problems({}).length, 5));
test('placeholder address and owner role are refused', () => {
  assert.equal(problems({ ...good, SITE_URL: 'https://yourhub.com' }).length, 1);
  assert.equal(problems({ ...good, SITE_URL: 'https://example.com/' }).length, 1);
  assert.equal(problems({ ...good, DATABASE_URL_READONLY: 'postgresql://neondb_owner:x@h/db' }).length, 1);
});
