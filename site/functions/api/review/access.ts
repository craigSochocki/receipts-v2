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

export async function checkAccess(
  request: Request,
  env: AccessEnv,
  now: Date,
  getKeys: FetchKeys = fetchKeys,
): Promise<Checked> {
  const team = env.ACCESS_TEAM_DOMAIN?.trim();
  const audience = env.ACCESS_AUD?.trim();
  if (!team || !audience) {
    return { ok: false, status: 503, reason: 'Saving is not set up yet: the Access settings are missing.' };
  }
  const refused = { ok: false, status: 401, reason: 'Sign in through Cloudflare Access to save.' } as const;
  const token = request.headers.get('Cf-Access-Jwt-Assertion');
  const parts = token?.split('.');
  if (!parts || parts.length !== 3) return refused;

  try {
    const [head, body, signature] = parts;
    const header = decodeJson(head);
    const claims = decodeJson(body);
    if (header.alg !== 'RS256') return refused;

    const { keys } = await getKeys(`https://${team}/cdn-cgi/access/certs`);
    const jwk = keys.find((key) => key.kid === header.kid);
    if (!jwk) return refused;
    const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, [
      'verify',
    ]);
    const signed = new TextEncoder().encode(`${head}.${body}`);
    const valid = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, base64UrlBytes(signature), signed);
    if (!valid) return refused;

    const audiences: unknown[] = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
    const seconds = now.getTime() / 1000;
    if (!audiences.includes(audience)) return refused;
    if (claims.iss !== `https://${team}`) return refused;
    if (typeof claims.exp !== 'number' || claims.exp < seconds) return refused;
    return { ok: true, email: String(claims.email ?? '') };
  } catch {
    return refused;
  }
}
