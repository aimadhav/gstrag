import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { App } from '../src/App';
import { ApiError } from '../src/api';
import { SampleClient } from '../src/sample';

async function home(client?: SampleClient) {
  const user = userEvent.setup(); render(<App initialClient={client} />);
  if (client) {
    await user.type(screen.getByRole('textbox', { name: 'Username' }), 'fixture');
    await user.type(screen.getByLabelText('Password'), 'fixture-password');
    await user.click(screen.getByRole('button', { name: 'Sign in to workspace' }));
  } else await user.click(screen.getByRole('button', { name: 'Preview workspace' }));
  await screen.findByRole('region', { name: 'Question starters' }); return user;
}

describe('Reference-inspired research redesign', () => {
  it('opens on the new landing page without inventing tools or enabling user uploads', async () => {
    const fetch = vi.fn(); vi.stubGlobal('fetch', fetch); await home();
    expect(screen.getByRole('heading', { name: /Clear GST answers\s*for a stronger Bharat\./ })).toBeInTheDocument();
    expect(screen.getByText('Bharat')).toBeInTheDocument();
    expect(within(screen.getByRole('region', { name: 'Question starters' })).getAllByRole('button')).toHaveLength(4);
    expect(screen.queryByText('Approved by admin')).not.toBeInTheDocument();
    expect(screen.queryByText(/Rate Finder|ITC Eligibility Checker|HSN\/SAC Finder|Legal Library/)).not.toBeInTheDocument();
    expect(document.querySelector('input[type="file"]')).toBeNull();
    expect(document.querySelector('input[type="date"]')).toBeNull();
    expect(screen.queryByLabelText('Transaction date')).not.toBeInTheDocument();
    expect(screen.queryByRole('combobox', { name: 'Topic' })).not.toBeInTheDocument();
    expect(screen.getByText(/Not affiliated with the Government of India/)).toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  });
  it('fills a question starter without submitting it', async () => {
    const user = await home(); await user.click(screen.getByRole('button', { name: /Explain a provision/ }));
    expect((screen.getByRole('textbox', { name: 'GST question' }) as HTMLTextAreaElement).value).toContain('composite supply');
    expect(screen.getByRole('textbox', { name: 'GST question' })).toHaveFocus();
    expect(screen.queryByText('Awaiting admin review')).not.toBeInTheDocument();
  });
  it('opens a focused conversation with reference cards and a working back action', async () => {
    const user = await home();
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies/ }));
    expect(screen.getByRole('heading', { name: 'How should I distinguish composite and mixed supplies?' })).toBeInTheDocument();
    expect(screen.queryByRole('complementary', { name: 'Research sidebar' })).not.toBeInTheDocument();
    const sources = within(screen.getByRole('region', { name: 'Answer sources' }));
    expect(sources.getAllByRole('article')).toHaveLength(2);
    expect(sources.getByText('Firm book · p. 12')).toBeInTheDocument();
    expect(sources.queryByRole('link')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Back to history' }));
    expect(screen.getByRole('heading', { name: 'A record of your questions.' })).toBeInTheDocument();
  });
  it('copies only the approved answer and its public references', async () => {
    const user = await home(); const copy = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue();
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies/ }));
    await user.click(screen.getByRole('button', { name: 'Copy approved answer' }));
    expect(await screen.findByRole('button', { name: 'Answer copied' })).toBeInTheDocument();
    const text = copy.mock.calls[0][0];
    expect(text).toContain('Book explanation'); expect(text).toContain('S1: Firm GST book · sample reference (Firm book, p. 12)');
    expect(text).not.toContain('/admin/'); expect(text).not.toContain('pdf_url');
  });
  it('reports clipboard failure instead of displaying a false copied state', async () => {
    const user = await home(); vi.spyOn(navigator.clipboard, 'writeText').mockRejectedValue(new Error('clipboard unavailable'));
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies/ }));
    await user.click(screen.getByRole('button', { name: 'Copy approved answer' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Copy unavailable. Select the answer text to copy.');
    expect(screen.queryByRole('button', { name: 'Answer copied' })).not.toBeInTheDocument();
  });
  it('prefills a follow-up idea without auto-sending or losing the conversation link', async () => {
    const client = new SampleClient('user'); const submit = vi.spyOn(client, 'submit'); const user = await home(client);
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies/ }));
    await user.click(within(screen.getByRole('region', { name: 'Follow-up ideas' })).getByRole('button', { name: 'Which exceptions should I check?' }));
    expect(screen.getByRole('textbox', { name: 'GST question' })).toHaveValue('Which exceptions should I check?');
    expect(screen.getByRole('textbox', { name: 'GST question' })).toHaveFocus(); expect(submit).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Send question' }));
    expect(within(await screen.findByRole('status')).getByRole('heading', { name: 'Awaiting admin review' })).toBeInTheDocument();
    expect(submit).toHaveBeenCalledWith({ question: 'Which exceptions should I check?', parent_query_id: 'sample-approved' });
    expect(screen.queryByRole('region', { name: 'Follow-up ideas' })).not.toBeInTheDocument();
  });
  it('keeps role switching out of the masthead and opens dismissible sidebar demo controls', async () => {
    const user = await home();
    expect(document.querySelector('.sample-banner')).toBeNull();
    expect(screen.getByText('Demo', { exact: true })).toBeInTheDocument();
    expect(screen.getByText('Sample data only. No API calls or tax advice.')).toBeInTheDocument();
    expect(screen.queryByRole('combobox', { name: 'Preview as' })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Demo controls' }));
    const modal = within(screen.getByRole('dialog', { name: 'Demo controls' }));
    expect(modal.getByRole('combobox', { name: 'Preview as' })).toHaveValue('pro');
    expect(modal.getByText(/This does not change real account permissions/)).toBeInTheDocument();
    await user.click(modal.getByRole('button', { name: 'Close Demo controls' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });
  it('switches to admin and back through demo controls without network requests', async () => {
    const fetch = vi.fn(); vi.stubGlobal('fetch', fetch); const user = await home();
    await user.click(screen.getByRole('button', { name: 'Demo controls' }));
    await user.selectOptions(screen.getByRole('combobox', { name: 'Preview as' }), 'admin');
    expect(await screen.findByRole('heading', { name: 'Considered answers start here.' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Review inbox' })).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Demo controls' }));
    await user.selectOptions(screen.getByRole('combobox', { name: 'Preview as' }), 'pro');
    await screen.findByRole('region', { name: 'Question starters' });
    expect(screen.queryByRole('button', { name: 'Review inbox' })).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  });
  it('does not offer demo role switching in an authenticated non-preview workspace', async () => {
    const client = new SampleClient('user'); client.sample = false;
    await home(client);
    expect(screen.queryByRole('button', { name: 'Demo controls' })).not.toBeInTheDocument();
    expect(screen.queryByText('Demo', { exact: true })).not.toBeInTheDocument();
    expect(screen.queryByRole('combobox', { name: 'Preview as' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument();
  });
  it('submits a plain question without hidden date or topic defaults', async () => {
    const client = new SampleClient('user'); const submit = vi.spyOn(client, 'submit');
    const user = await home(client);
    await user.type(screen.getByRole('textbox', { name: 'GST question' }), 'Explain composite supply.');
    await user.click(screen.getByRole('button', { name: 'Send question' }));
    expect(within(await screen.findByRole('status')).getByRole('heading', { name: 'Awaiting admin review' })).toBeInTheDocument();
    expect(submit).toHaveBeenCalledWith({ question: 'Explain composite supply.' });
    const row = (await client.queries())[0];
    expect(row.as_of).toBeNull(); expect(row.topic_ids).toEqual([]);
  });
  it('keeps the follow-up link without silently inheriting a historic date or topic', async () => {
    const client = new SampleClient('user'); const submit = vi.spyOn(client, 'submit');
    const user = await home(client);
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies/ }));
    await user.type(screen.getByRole('textbox', { name: 'GST question' }), 'What additional facts matter?');
    await user.click(screen.getByRole('button', { name: 'Send question' }));
    expect(within(await screen.findByRole('status')).getByRole('heading', { name: 'Awaiting admin review' })).toBeInTheDocument();
    expect(submit).toHaveBeenCalledWith({ question: 'What additional facts matter?', parent_query_id: 'sample-approved' });
    expect(document.querySelector('input[type="date"]')).toBeNull();
    expect(screen.queryByRole('combobox', { name: 'Topic' })).not.toBeInTheDocument();
  });
  it('opens the published catalogue from the notification shortcut', async () => {
    const user = await home();
    await user.click(within(screen.getByRole('region', { name: 'Research shortcuts' })).getByRole('button', { name: /Notification search/ }));
    expect(await screen.findByRole('heading', { name: 'Updates in your workspace.' })).toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Search published notifications' })).toBeInTheDocument();
  });
  it('opens retained conversations from the history shortcut', async () => {
    const user = await home();
    await user.click(within(screen.getByRole('region', { name: 'Research shortcuts' })).getByRole('button', { name: /Conversation history/ }));
    expect(await screen.findByRole('button', { name: /How should I distinguish composite and mixed supplies.*Approved by admin/ })).toBeInTheDocument();
  });
  it('clears an unsent draft through the new-question shortcut without submitting', async () => {
    const user = await home();
    await user.type(screen.getByRole('textbox', { name: 'GST question' }), 'Unsent draft');
    await user.click(within(screen.getByRole('region', { name: 'Research shortcuts' })).getByRole('button', { name: /Ask a new question/ }));
    expect(screen.getByRole('textbox', { name: 'GST question' })).toHaveValue('');
    expect(screen.queryByText('Awaiting admin review')).not.toBeInTheDocument();
  });
  it('resets a draft when New question is pressed even while already on the landing page', async () => {
    const user = await home(); await user.type(screen.getByRole('textbox', { name: 'GST question' }), 'Unsent question');
    await user.click(screen.getByRole('button', { name: 'New question' }));
    expect(screen.getByRole('textbox', { name: 'GST question' })).toHaveValue('');
  });
  it('opens, searches and asks about an available notification', async () => {
    const user = await home(); await user.click(screen.getByRole('button', { name: 'See all' }));
    await screen.findByRole('heading', { name: 'Updates in your workspace.' });
    await user.type(screen.getByRole('textbox', { name: 'Search published notifications' }), 'example B');
    expect(screen.queryByText('Sample notification · example A')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Ask about this' }));
    expect((screen.getByRole('textbox', { name: 'GST question' }) as HTMLTextAreaElement).value).toContain('Sample notification · example B');
    expect(screen.queryByRole('button', { name: /Download PDF|View PDF/ })).not.toBeInTheDocument();
  });
  it('shows a genuine empty notification state', async () => {
    const client = new SampleClient('user'); vi.spyOn(client, 'notifications').mockResolvedValue([]);
    const user = await home(client); await user.click(screen.getByRole('button', { name: 'Notifications' }));
    expect(await screen.findByRole('heading', { name: 'No published notifications yet.' })).toBeInTheDocument();
    expect(screen.queryByText('Sample notification · example A')).not.toBeInTheDocument();
  });
  it('shows errors instead of substituting made-up notification updates', async () => {
    const client = new SampleClient('user'); vi.spyOn(client, 'notifications').mockRejectedValue(new ApiError(503, 'notification_catalog_unavailable'));
    const user = await home(client); await user.click(screen.getByRole('button', { name: 'Notifications' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'No published notifications yet.' })).not.toBeInTheDocument();
    expect(screen.queryByText('Sample notification · example A')).not.toBeInTheDocument();
  });
  it('refreshes the catalogue when newly published entries become available', async () => {
    const client = new SampleClient('user'); const list = await client.notifications();
    vi.spyOn(client, 'notifications').mockResolvedValueOnce([]).mockResolvedValue(list);
    const user = await home(client); await user.click(screen.getByRole('button', { name: 'Notifications' }));
    await screen.findByRole('heading', { name: 'No published notifications yet.' });
    await user.click(screen.getByRole('button', { name: 'Refresh notifications' }));
    expect(await screen.findByRole('heading', { name: 'Sample notification · example B' })).toBeInTheDocument();
  });
  it('keeps retained approved answers accessible from history', async () => {
    const user = await home(); await user.click(screen.getByRole('button', { name: 'Conversation history' }));
    await user.click(screen.getByRole('button', { name: /How should I distinguish composite and mixed supplies.*Approved by admin/ }));
    expect(await screen.findByText('Approved by admin')).toBeInTheDocument();
    expect(screen.getByText(/Firm book · p. 12/)).toBeInTheDocument();
    expect(document.querySelector('a[href*="/admin/"]')).toBeNull();
  });
});
