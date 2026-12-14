import { describe, expect, test } from 'vitest';
import { handle, LIVE_ORIGIN } from './[[path]]';

describe('a deploy with no data bucket bound', () => {
  test('a preview reads the live site\'s data', async () => {
    const asked: string[] = [];
    const fetcher = (async (input: RequestInfo | URL) => {
      asked.push(String(input));
      return new Response('{"snapshot":"2026-12-14"}');
    }) as typeof fetch;
    const response = await handle(new Request('https://branch.receipts-v2.pages.dev/data/latest'), {}, undefined, undefined, fetcher);
    expect(asked).toEqual([`${LIVE_ORIGIN}/data/latest`]);
    expect(await response.text()).toBe('{"snapshot":"2026-12-14"}');
  });

  test('the live site never fetches itself', async () => {
    const response = await handle(new Request(`${LIVE_ORIGIN}/data/latest`), {}, undefined, undefined, (() => {
      throw new Error('fetched itself');
    }) as typeof fetch);
    expect(response.status).toBe(503);
  });
});
