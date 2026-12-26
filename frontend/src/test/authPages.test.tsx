import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { LoginPage, RegisterPage } from '../pages/AuthPages';

const loginMock = vi.fn(async () => ({
  access_token: 'access',
  token_type: 'bearer',
  expires_in: 15,
  user: { id: '1', email: 'a@b.com', full_name: 'A B', is_active: true },
}));
const registerMock = vi.fn(loginMock);

vi.mock('../services/api/authApi', () => ({
  authApi: {
    login: (...args: unknown[]) => loginMock(...(args as [])),
    register: (...args: unknown[]) => registerMock(...(args as [])),
    refresh: async () => { throw new Error('no session'); },
    me: async () => ({ user: { id: '1', email: 'a@b.com', full_name: 'A B', is_active: true }, profile: null }),
    logout: async () => ({}),
  },
}));

function renderPage(ui: React.ReactNode) {
  return render(
    <AuthProvider>
      <MemoryRouter>{ui}</MemoryRouter>
    </AuthProvider>,
  );
}

describe('LoginPage', () => {
  it('validates email format before submitting', async () => {
    const user = userEvent.setup();
    renderPage(<LoginPage />);
    await user.type(screen.getByLabelText(/email/i), 'not-an-email');
    await user.click(screen.getByRole('button', { name: /log in/i }));
    expect(await screen.findByText(/valid email address/i)).toBeInTheDocument();
    expect(loginMock).not.toHaveBeenCalled();
  });

  it('submits valid credentials to the auth API', async () => {
    const user = userEvent.setup();
    renderPage(<LoginPage />);
    await user.type(screen.getByLabelText(/email/i), 'a@b.com');
    await user.type(screen.getByLabelText(/^password$/i), 'SecurePass123');
    await user.click(screen.getByRole('button', { name: /log in/i }));
    expect(loginMock).toHaveBeenCalledWith('a@b.com', 'SecurePass123');
  });
});

describe('RegisterPage', () => {
  it('rejects mismatched passwords client-side', async () => {
    const user = userEvent.setup();
    renderPage(<RegisterPage />);
    await user.type(screen.getByLabelText(/full name/i), 'Test Student');
    await user.type(screen.getByLabelText(/email/i), 'a@b.com');
    await user.type(screen.getByLabelText(/^password$/i), 'SecurePass123');
    await user.type(screen.getByLabelText(/confirm password/i), 'Different123');
    await user.click(screen.getByRole('button', { name: /create account/i }));
    expect(await screen.findByText(/do not match/i)).toBeInTheDocument();
  });
});
