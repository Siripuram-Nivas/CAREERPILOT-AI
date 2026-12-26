import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { authApi } from '../services/api/authApi';
import { registerTokenHandlers } from '../services/api/client';
import type { AuthTokenData, UserOut } from '../types/api';

interface AuthState {
  user: UserOut | null;
  accessToken: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthTokenData>;
  register: (payload: Parameters<typeof authApi.register>[0]) => Promise<AuthTokenData>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<boolean>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const tokenRef = useRef<string | null>(null);
  tokenRef.current = accessToken;

  // Bumped on every explicit login/register: a refresh exchange that started
  // before that moment must not clobber the fresh session when it settles.
  const sessionGeneration = useRef(0);

  const applyTokens = useCallback((data: AuthTokenData, freshLogin = false) => {
    if (freshLogin) sessionGeneration.current += 1;
    setAccessToken(data.access_token);
    tokenRef.current = data.access_token;
    setUser(data.user);
  }, []);

  const refreshPromiseRef = useRef<Promise<boolean> | null>(null);

  // Single-flight: concurrent callers (StrictMode double-mount, parallel
  // 401s) share one HTTP exchange — parallel exchanges would present the
  // same cookie twice and trip server-side reuse detection.
  const refreshSession = useCallback(async (): Promise<boolean> => {
    if (refreshPromiseRef.current) return refreshPromiseRef.current;
    const promise = (async (): Promise<boolean> => {
      const generationAtStart = sessionGeneration.current;
      try {
        const data = await authApi.refresh();
        if (sessionGeneration.current !== generationAtStart) {
          // A login/register completed meanwhile; keep that session.
          return tokenRef.current !== null;
        }
        applyTokens(data);
        return true;
      } catch {
        if (sessionGeneration.current === generationAtStart) {
          setAccessToken(null);
          tokenRef.current = null;
          setUser(null);
        }
        return tokenRef.current !== null;
      }
    })();
    refreshPromiseRef.current = promise;
    try {
      return await promise;
    } finally {
      if (refreshPromiseRef.current === promise) refreshPromiseRef.current = null;
    }
  }, [applyTokens]);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      /* still clear local session */
    }
    setAccessToken(null);
    tokenRef.current = null;
    setUser(null);
  }, []);

  useEffect(() => {
    registerTokenHandlers({
      getAccessToken: () => tokenRef.current,
      refreshSession,
      onAuthFailure: () => {
          setAccessToken(null);
        tokenRef.current = null;
        setUser(null);
      },
    });
  }, [refreshSession]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const ok = await refreshSession();
      if (ok && !cancelled) {
        try {
          const me = await authApi.me();
          if (!cancelled) setUser(me.user);
        } catch {
          /* keep refresh-derived user */
        }
      }
      if (!cancelled) setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [refreshSession]);

  const login = useCallback(
    async (email: string, password: string) => {
      const data = await authApi.login(email, password);
      applyTokens(data, true);
      return data;
    },
    [applyTokens],
  );

  const register = useCallback(
    async (payload: Parameters<typeof authApi.register>[0]) => {
      const data = await authApi.register(payload);
      applyTokens(data, true);
      return data;
    },
    [applyTokens],
  );

  return (
    <AuthContext.Provider value={{ user, accessToken, loading, login, register, logout, refreshSession }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
