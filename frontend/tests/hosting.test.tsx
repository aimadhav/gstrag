import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { App } from '../src/App';
import { ApiClient } from '../src/api';

it('renders the storage setup message from a real-shaped login 503 response', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: 'hosting_storage_unconfigured' }), {
    status: 503, headers: { 'Content-Type': 'application/json' },
  }));
  vi.stubGlobal('fetch', fetchMock);
  render(<App initialClient={new ApiClient('/api')} />);
  fireEvent.change(screen.getByLabelText('Username'), { target: { value: 'fixture' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'synthetic-password-fixture' } });
  fireEvent.submit(screen.getByLabelText('Username').closest('form')!);
  expect(await screen.findByRole('alert')).toHaveTextContent('not connected to persistent storage yet');
  expect(screen.getByRole('alert')).toHaveTextContent('Sign-in and live research');
  expect(fetchMock.mock.calls[0][0]).toBe('/api/auth/token');
  expect(screen.queryByText(/Sample data only/)).not.toBeInTheDocument();
});
