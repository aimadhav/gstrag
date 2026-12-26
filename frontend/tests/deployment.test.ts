import { afterEach, describe, expect, it, vi } from 'vitest';
import configure from '../vite.config';

afterEach(() => { vi.unstubAllEnvs(); });

describe('Vercel and self-hosted frontend configuration', () => {
  it('uses the Services-assigned port and root assets for Vercel development', () => {
    vi.stubEnv('PORT', '5297');
    const config = configure({ command: 'serve', mode: 'vercel' });
    expect(config.server?.port).toBe(5297);
    expect(config.server?.strictPort).toBe(true);
    expect(config.base).toBe('/');
    expect(config.server?.proxy).toBeUndefined();
  });

  it('uses a distinct fallback port when run standalone in Vercel mode', () => {
    vi.stubEnv('PORT', '');
    expect(configure({ command: 'serve', mode: 'vercel' }).server?.port).toBe(5174);
  });

  it('preserves the existing local port and FastAPI static-mount build base', () => {
    vi.stubEnv('PORT', '5297');
    expect(configure({ command: 'serve', mode: 'development' }).server?.port).toBe(5173);
    const localProxy = configure({ command: 'serve', mode: 'development' }).server?.proxy?.['/api'];
    if (!localProxy || typeof localProxy === 'string') throw new Error('Expected the local API proxy configuration');
    expect(localProxy.rewrite?.('/api/health')).toBe('/health');
    expect(configure({ command: 'build', mode: 'production' }).base).toBe('/app/');
    expect(configure({ command: 'build', mode: 'vercel' }).base).toBe('/');
  });
});
