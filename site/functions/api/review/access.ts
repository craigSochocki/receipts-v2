// Checks the Cloudflare Access token on a request to the admin API. Access sits in front of
// /receipts/review, /dev and /api/review; this second check means a request that reached the
// function some other way (a preview URL, a missing Access rule) still can't write.
// Fails closed: with ACCESS_TEAM_DOMAIN or ACCESS_AUD unset, nothing is allowed.

export interface AccessEnv {
  ACCESS_TEAM_DOMAIN?: string; // e.g. receipts.cloudflareaccess.com
  ACCESS_AUD?: string; // the Access application's Application Audience (AUD) tag
}

export type Checked = { ok: true; email: string } | { ok: false; status: 401 | 503; reason: string };

interface Jwk extends JsonWebKey {
  kid: string;
}

type FetchKeys = (url: string) => Promise<{ keys: Jwk[] }>;

const fetchKeys: FetchKeys = async (url) => (await fetch(url)).json();

function base64UrlBytes(text: string): Uint8Array<ArrayBuffer> {
  const base64 = text.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(text.length / 4) * 4, '=');
  return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
}

const decodeJson = (part: string) => JSON.parse(new TextDecoder().decode(base64UrlBytes(part)));

// Accepts the team domain as typed in the dashboard: "team", "team.cloudflareaccess.com" or a full URL.
export function teamHost(value: string): string {
  const host = value.trim().replace(/^https?:\/\//, '').replace(/\/.*$/, '').toLowerCase();
  return host.includes('.') ? host : `${host}.cloudflareaccess.com`;
}

// Access sends the token in a header; the CF_Authorization cookie carries the same token.
function tokenOf(request: Request): string | null {
  const header = request.headers.get('Cf-Access-Jwt-Assertion');
  if (header) return header;
  const cookie = request.headers.get('Cookie') ?? '';
  return cookie.match(/(?:^|;\s*)CF_Authorization=([^;]+)/)?.[1] ?? null;
}

export async function checkAccess(
  request: Request,
  env: AccessEnv,
  now: Date,
  getKeys: FetchKeys = fetchKeys,
): Promise<Checked> {
  const team = env.ACCESS_TEAM_DOMAIN?.trim() ? teamHost(env.ACCESS_TEAM_DOMAIN) : '';
  const audience = env.ACCESS_AUD?.trim();
  if (!team || !audience) {
    return { ok: false, status: 503, reason: 'Saving is not set up yet: ACCESS_TEAM_DOMAIN or ACCESS_AUD is missing.' };
  }
  const refused = (why: string) => ({ ok: false, status: 401, reason: `Access check failed: ${why}` }) as const;
  const parts = tokenOf(request)?.split('.');
  if (!parts || parts.length !== 3) return refused('no Access sign-in came with the request.');

  let header;
  let claims;
  try {
    header = decodeJson(parts[0]);
    claims = decodeJson(parts[1]);
  } catch {
    return refused("the sign-in token couldn't be read.");
  }
  const audiences: unknown[] = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
  if (!audiences.includes(audience)) return refused("the token's audience doesn't match ACCESS_AUD.");
  if (claims.iss !== `https://${team}`) {
    return refused(`the token comes from ${String(claims.iss)}, not ACCESS_TEAM_DOMAIN (${team}).`);
  }
  if (typeof claims.exp !== 'number' || claims.exp < now.getTime() / 1000) return refused('the sign-in expired.');
  if (header.alg !== 'RS256') return refused('the token is not signed the way Access signs.');

  let keys: Jwk[];
  try {
    ({ keys } = await getKeys(`https://${team}/cdn-cgi/access/certs`));
  } catch {
    return refused(`couldn't read the signing keys from ${team}.`);
  }
  const jwk = keys.find((key) => key.kid === header.kid);
  if (!jwk) return refused('no signing key matches the token.');
  try {
    const { kid: _kid, ...publicKey } = jwk;
    const key = await crypto.subtle.importKey(
      'jwk',
      publicKey,
      { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' },
      false,
      ['verify'],
    );
    const signed = new TextEncoder().encode(`${parts[0]}.${parts[1]}`);
    if (!(await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, base64UrlBytes(parts[2]), signed))) {
      return refused("the token's signature doesn't check out.");
    }
  } catch {
    return refused("the token's signature couldn't be checked.");
  }
  return { ok: true, email: String(claims.email ?? '') };
}
