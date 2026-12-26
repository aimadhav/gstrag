import { createElement } from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiClient } from '../src/api';
import { App } from '../src/App';
import { SampleClient } from '../src/sample';
import type { Client, Plan, Query } from '../src/types';

const row = (status = 'queued', id = 'q'): Query => ({
  id, conversation_id: id, parent_query_id: null, question: 'Synthetic streaming question', as_of: null,
  topic_ids: [], status, message: 'Synthetic status', answer: status === 'approved' ? 'Released answer' : null,
  citations: [], approval_kind: status === 'approved' ? 'automatic' : null,
  created_at: '2026-12-26T10:00:00Z', expires_at: '2027-01-25T10:00:00Z',
});
const json = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } });
const flush = async () => { for (let i = 0; i < 20; i++) await Promise.resolve(); };
let fetchMock: ReturnType<typeof vi.fn>;
let stops: (() => void)[];
beforeEach(() => { vi.useFakeTimers(); fetchMock = vi.fn(); vi.stubGlobal('fetch', fetchMock); stops = []; });
afterEach(() => { stops.forEach(stop => stop()); vi.useRealTimers(); });
async function login(expired = vi.fn()) {
  fetchMock.mockResolvedValueOnce(json({ access_token: 'SYNTHETIC_TOKEN' }))
    .mockResolvedValueOnce(json({ id: 'u', username: 'fixture', role: 'user', plan: 'plus' }));
  const client = new ApiClient('/api', expired); await client.login('fixture', 'synthetic-password');
  return client;
}
function stream() {
  let control!: ReadableStreamDefaultController<Uint8Array>;
  const cancelled = vi.fn();
  const body = new ReadableStream<Uint8Array>({ start(controller) { control = controller; }, cancel: cancelled });
  return { response: new Response(body, { headers: { 'Content-Type': 'text/event-stream; charset=utf-8' } }),
    send: (value: string) => control.enqueue(new TextEncoder().encode(value)), control, cancelled };
}
const event = (rows: unknown) => `id: 1\nevent: queries\ndata: ${JSON.stringify(rows)}\n\n`;

describe('authenticated query event client', () => {
  it('uses header auth and parses byte-fragmented UTF-8, CRLF, comments, multiline data and multiple events', async () => {
    const client = await login(); const source = stream(); const receive = vi.fn();
    fetchMock.mockResolvedValueOnce(source.response); stops.push(client.watchQueries(receive)); await flush();
    const [url, options] = fetchMock.mock.calls.at(-1)!;
    expect(url).toBe('/api/events/queries'); expect(url).not.toContain('TOKEN');
    expect(options.headers.Authorization).toBe('Bearer SYNTHETIC_TOKEN');
    expect(options.credentials).toBe('omit'); expect(options.signal).toBeInstanceOf(AbortSignal);
    const first = { ...row(), question: 'Synthetic ₹ question', draft_text: 'PRIVATE_DRAFT', packet: { secret: true } };
    const bytes = new TextEncoder().encode(`: heartbeat\r\nid: 1\r\nevent: queries\r\ndata: [\r\ndata: ${JSON.stringify(first)}\r\ndata: ]\r\n\r\n${event([row('approved')])}`);
    for (const byte of bytes) source.control.enqueue(new Uint8Array([byte]));
    await flush(); await vi.advanceTimersByTimeAsync(0);
    expect(receive).toHaveBeenCalledTimes(2);
    expect(receive.mock.calls[0][0][0].question).toBe(first.question);
    expect(receive.mock.calls[0][0][0]).not.toHaveProperty('draft_text');
    expect(receive.mock.calls[0][0][0]).not.toHaveProperty('packet');
    expect(receive.mock.calls[1][0]).toEqual([row('approved')]);
  });

  it('never passes unapproved answers, private citations or incomplete frames to subscribers', async () => {
    const client = await login(); const source = stream(); const receive = vi.fn();
    fetchMock.mockResolvedValueOnce(source.response); stops.push(client.watchQueries(receive)); await flush();
    source.send(event([{ ...row('pending_review'), answer: 'PRIVATE_DRAFT', citations: [{ excerpt: 'PRIVATE_EVIDENCE' }] }]));
    source.send('event: queries\ndata: ['); await flush();
    expect(receive).toHaveBeenCalledOnce(); expect(receive.mock.calls[0][0][0]).toMatchObject({ answer: null, citations: [] });
    expect(JSON.stringify(receive.mock.calls)).not.toContain('PRIVATE');
  });

  it('rejects malformed payloads and restarts from a new connection-local sequence', async () => {
    const client = await login(); const first = stream(); const second = stream(); const receive = vi.fn(); const error = vi.fn();
    fetchMock.mockResolvedValueOnce(first.response).mockResolvedValueOnce(second.response);
    stops.push(client.watchQueries(receive, error)); await flush();
    first.send('event: queries\ndata: {bad}\n\n'); await flush();
    expect(error).toHaveBeenCalledOnce(); expect(receive).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1000); second.send(event([row('approved')])); await flush();
    expect(receive).toHaveBeenCalledWith([row('approved')]);
    expect(fetchMock.mock.calls.at(-1)![1].headers).not.toHaveProperty('Last-Event-ID');
  });

  it('reconnects after EOF with bounded exponential backoff and cancels its timer on unsubscribe', async () => {
    const client = await login(); const first = stream(); const error = vi.fn();
    fetchMock.mockResolvedValueOnce(first.response).mockRejectedValue(new TypeError('offline'));
    const stop = client.watchQueries(vi.fn(), error); stops.push(stop); await flush(); first.control.close(); await flush();
    for (const delay of [1000, 2000, 4000, 8000, 15000, 15000]) {
      const count = fetchMock.mock.calls.length;
      await vi.advanceTimersByTimeAsync(delay - 1); expect(fetchMock).toHaveBeenCalledTimes(count);
      await vi.advanceTimersByTimeAsync(1); expect(fetchMock).toHaveBeenCalledTimes(count + 1);
    }
    stop(); const count = fetchMock.mock.calls.length; await vi.advanceTimersByTimeAsync(60000);
    expect(fetchMock).toHaveBeenCalledTimes(count);
  });

  it.each([403, 404, 405])('stops retrying HTTP %s so polling remains the fallback', async status => {
    const client = await login(); const error = vi.fn(); fetchMock.mockResolvedValueOnce(json({}, status));
    stops.push(client.watchQueries(vi.fn(), error)); await flush(); await vi.advanceTimersByTimeAsync(60000);
    expect(error).toHaveBeenCalledWith(expect.objectContaining({ status })); expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it('expires the current session on 401 without retrying', async () => {
    const expired = vi.fn(); const client = await login(expired); fetchMock.mockResolvedValueOnce(json({}, 401));
    stops.push(client.watchQueries(vi.fn())); await flush(); await vi.advanceTimersByTimeAsync(60000);
    expect(expired).toHaveBeenCalledOnce(); expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it('aborts active reads on logout and ignores a delayed 401 from an older login', async () => {
    const expired = vi.fn(); const client = await login(expired); const source = stream(); const receive = vi.fn();
    fetchMock.mockResolvedValueOnce(source.response); stops.push(client.watchQueries(receive)); await flush();
    const signal = fetchMock.mock.calls.at(-1)![1].signal; client.logout(); await flush();
    expect(signal.aborted).toBe(true); expect(source.cancelled).toHaveBeenCalledOnce(); expect(receive).not.toHaveBeenCalled();
    // Start an old in-flight fetch, then authenticate a new session before it resolves.
    const fresh = await login(expired); let resolve!: (value: Response) => void;
    fetchMock.mockImplementationOnce(() => new Promise<Response>(done => { resolve = done; }));
    stops.push(fresh.watchQueries(receive));
    fetchMock.mockResolvedValueOnce(json({ access_token: 'NEW_SYNTHETIC_TOKEN' }))
      .mockResolvedValueOnce(json({ id: 'other', username: 'other', role: 'user', plan: 'pro' }));
    await fresh.login('other', 'synthetic-password'); resolve(json({}, 401)); await flush();
    expect(expired).not.toHaveBeenCalled();
  });
});

async function openWorkspace(plan: Plan, withStream = true) {
  const client: Client = new SampleClient('user', plan); client.sample = false;
  const user = { id: 'fixture-user', username: 'fixture', role: 'user' as const, plan };
  vi.spyOn(client, 'login').mockResolvedValue(user); vi.spyOn(client, 'me').mockResolvedValue(user);
  vi.spyOn(client, 'notifications').mockResolvedValue([]);
  const queries = vi.spyOn(client, 'queries').mockResolvedValue([row()]);
  let receive!: (rows: Query[]) => void; let fail!: (error: unknown) => void;
  const unsubscribe = vi.fn();
  if (withStream) client.watchQueries = vi.fn((callback, error) => { receive = callback; fail = error!; return unsubscribe; });
  const view = render(createElement(App, { initialClient: client }));
  fireEvent.change(screen.getByLabelText('Username'), { target: { value: 'fixture' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'synthetic-password' } });
  await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Sign in to workspace' })); await flush(); });
  return { client, queries, receive, fail, unsubscribe, ...view };
}

describe('normal workspace entry with query streams', () => {
  it.each(['plus', 'pro'] as const)('delivers released answers for %s without draft exposure or admin access', async plan => {
    const view = await openWorkspace(plan);
    fireEvent.click(screen.getByRole('button', { name: /Synthetic streaming question/ }));
    await act(async () => { view.receive([{ ...row('pending_review'), answer: 'PRIVATE_UNAPPROVED_DRAFT' }]); });
    expect(screen.queryByText('PRIVATE_UNAPPROVED_DRAFT')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Review inbox' })).not.toBeInTheDocument();
    await act(async () => { view.receive([row('approved')]); });
    expect(screen.getByText('Released answer')).toBeInTheDocument();
    expect(document.querySelector('a[href*="/admin/"]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(view.unsubscribe).toHaveBeenCalledOnce();
    await act(async () => { view.receive([row('approved')]); });
    expect(screen.queryByText('Released answer')).not.toBeInTheDocument();
  });

  it('uses 15-second polling on a healthy stream and resumes rapid queued polling after failure', async () => {
    const view = await openWorkspace('plus');
    await act(async () => { view.receive([row()]); await flush(); });
    view.queries.mockClear();
    await act(async () => { await vi.advanceTimersByTimeAsync(14000); }); expect(view.queries).not.toHaveBeenCalled();
    await act(async () => { await vi.advanceTimersByTimeAsync(1000); }); expect(view.queries).toHaveBeenCalledOnce();
    await act(async () => { view.fail(new Error('offline')); await flush(); }); view.queries.mockClear();
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); }); expect(view.queries).toHaveBeenCalledOnce();
    view.unmount(); expect(view.unsubscribe).toHaveBeenCalledOnce();
  });

  it('keeps polling for clients without watchQueries', async () => {
    const view = await openWorkspace('pro', false); view.queries.mockClear();
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); }); expect(view.queries).toHaveBeenCalledOnce();
  });

  it('ignores a poll started before a newer stream update', async () => {
    const view = await openWorkspace('plus');
    await act(async () => { view.receive([row()]); await flush(); });
    let resolve!: (rows: Query[]) => void;
    view.queries.mockImplementationOnce(() => new Promise<Query[]>(done => { resolve = done; }));
    await act(async () => { await vi.advanceTimersByTimeAsync(15000); });
    await act(async () => { view.receive([row('approved')]); resolve([row()]); await flush(); });
    fireEvent.click(screen.getByRole('button', { name: /Synthetic streaming question/ }));
    expect(screen.getByText('Released answer')).toBeInTheDocument();
  });

  it('retains paginated older conversations when the stream contains only the newest 100 rows', async () => {
    const view = await openWorkspace('pro');
    const latest = Array.from({ length: 100 }, (_, index) => ({ ...row('approved', `q-${index}`), question: `Recent question ${index}` }));
    const older = { ...row('approved', 'old'), question: 'Older retained conversation', created_at: '2026-12-25T10:00:00Z' };
    view.queries.mockResolvedValue([...latest, older]);
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
    await act(async () => { view.receive(latest); await flush(); });
    fireEvent.click(screen.getByRole('button', { name: 'Conversation history' }));
    expect(screen.getByRole('button', { name: /Older retained conversation/ })).toBeInTheDocument();
  });

  it('records submission to approved React commit once, without claiming a browser paint measurement', async () => {
    const marks = vi.fn(); const measures = vi.fn();
    const now = performance.now.bind(performance);
    vi.stubGlobal('performance', { now, mark: marks, measure: measures });
    const view = await openWorkspace('pro');
    vi.spyOn(view.client, 'submit').mockResolvedValue({ ...row('queued', 'timed'), question: 'Timed synthetic question' });
    fireEvent.change(screen.getByRole('textbox', { name: 'GST question' }), { target: { value: 'Timed synthetic question' } });
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Send question' })); await flush(); });
    expect(marks).toHaveBeenCalledWith('bharatgst.submit.start', expect.objectContaining({ startTime: expect.any(Number) }));
    await act(async () => { view.receive([{ ...row('approved', 'timed'), question: 'Timed synthetic question' }]); });
    expect(marks).toHaveBeenCalledWith('bharatgst.query.timed.approved.commit', expect.any(Object));
    expect(measures).toHaveBeenCalledWith('bharatgst.query.timed.submit_to_approved.commit', { start: expect.any(Number), end: expect.any(Number) });
    await act(async () => { view.receive([row('approved', 'timed')]); });
    expect(measures).toHaveBeenCalledOnce();
    expect(JSON.stringify(marks.mock.calls)).not.toContain('paint');
  });
});
