import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiRequest, registerTokenHandlers, ApiError } from '../services/api/client';

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

afterEach(() => {
  vi.restoreAllMocks();
  sessionStorage.clear();
});

describe('api client', () => {
  it('parses success envelope data', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(200, { success: true, data: { hello: 'world' } })));
    registerTokenHandlers({ getAccessToken: () => 'tok', refreshSession: async () => false, onAuthFailure: () => {} });
    await expect(apiRequest('/api/v1/profile')).resolves.toEqual({ hello: 'world' });
  });

  it('throws ApiError with backend code/message on error envelope', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(404, { success: false, error: { code: 'ERR_NOT_FOUND', message: 'Career not found' } })));
    registerTokenHandlers({ getAccessToken: () => 'tok', refreshSession: async () => false, onAuthFailure: () => {} });
    await expect(apiRequest('/api/v1/careers/nope', { auth: false })).rejects.toMatchObject({
      status: 404, code: 'ERR_NOT_FOUND', message: 'Career not found',
    } satisfies Partial<ApiError>);
  });

  it('refreshes once on 401 and retries the original request', async () => {
    let access = 'expired-token';
    let refreshCalls = 0;
    registerTokenHandlers({
      getAccessToken: () => access,
      refreshSession: async () => {
        refreshCalls += 1;
        access = 'fresh-token';
        return true;
      },
      onAuthFailure: () => { throw new Error('should not be called'); },
    });
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
      const auth = (init?.headers as Record<string, string>)?.Authorization;
      if (auth === 'Bearer fresh-token') {
        return jsonResponse(200, { success: true, data: { ok: true } });
      }
      return jsonResponse(401, { success: false, error: { code: 'ERR_UNAUTHORIZED', message: 'Invalid or expired token' } });
    });
    vi.stubGlobal('fetch', fetchMock);
    await expect(apiRequest('/api/v1/profile')).resolves.toEqual({ ok: true });
    expect(refreshCalls).toBe(1);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('does not retry indefinitely when refresh fails', async () => {
    let failures = 0;
    registerTokenHandlers({
      getAccessToken: () => 'expired',
      refreshSession: async () => false,
      onAuthFailure: () => { failures += 1; },
    });
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(401, { success: false, error: { code: 'ERR_UNAUTHORIZED', message: 'nope' } })));
    await expect(apiRequest('/api/v1/profile')).rejects.toMatchObject({ status: 401 });
    expect(failures).toBe(1);
  });

  it('sends credentials (cookies) and no JS token storage', async () => {
    let seenCredentials: string | undefined;
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) => {
      seenCredentials = init?.credentials;
      return jsonResponse(200, { success: true, data: { ok: true } });
    }));
    registerTokenHandlers({ getAccessToken: () => 'tok', refreshSession: async () => false, onAuthFailure: () => {} });
    await apiRequest('/api/v1/profile');
    expect(seenCredentials).toBe('include');
    expect(sessionStorage.getItem('cp_refresh_token')).toBeNull();
  });
});
