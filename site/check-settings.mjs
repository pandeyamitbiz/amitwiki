// Stops a Cloudflare build that would publish an empty site or one with placeholder names.
// Local builds and CI are not checked: they may run without a database.
const need = {
  SITE_URL: 'https://yourdomain.com, with no slash at the end',
  SITE_NAME: 'the name shown on every page',
  DEVELOPER_NAME: 'named on the privacy and terms pages',
  CONTACT_EMAIL: 'shown on the contact and privacy pages',
  DATABASE_URL_READONLY: "the site_reader role's connection string for Neon's main branch",
};

export function problems(env) {
  const out = Object.entries(need).filter(([k]) => !env[k]?.trim()).map(([k, why]) => `${k} is missing: ${why}`);
  if (env.SITE_URL && (!/^https:\/\/[a-z0-9.-]+\.[a-z]+$/.test(env.SITE_URL) || env.SITE_URL.includes('yourhub.com')))
    out.push('SITE_URL must be your real address, like https://yourdomain.com');
  if (/^postgres(ql)?:\/\/neondb_owner:/.test(env.DATABASE_URL_READONLY ?? ''))
    out.push('DATABASE_URL_READONLY uses the owner role. Use site_reader, which can only read');
  return out;
}

if (process.env.CF_PAGES === '1') {
  const found = problems(process.env);
  if (found.length) {
    console.error(`Build stopped. Fix these in Cloudflare: Settings > Variables and Secrets.\n- ${found.join('\n- ')}`);
    process.exit(1);
  }
}
