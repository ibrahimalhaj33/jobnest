/*
 * Authentication state for the whole app.
 *
 * The token is kept in localStorage so a page refresh keeps the user signed in;
 * on mount the stored token is verified against /auth/me/ before the interface
 * is shown, which also discards tokens the server no longer accepts.
 */

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';

import { authApi } from './api/services';
import { clearToken, getToken, setToken } from './api/client';
import { isTwoFactorChallenge, type Role, type TwoFactorChallenge, type User } from './types';

interface AuthContextValue {
  user: User | null;
  /** True while the stored token is being checked on first load. */
  initialising: boolean;
  /**
   * Sign in. Resolves to a challenge when the account has two-factor
   * authentication on, in which case no session is created until
   * `completeTwoFactor` succeeds.
   */
  login: (email: string, password: string) => Promise<TwoFactorChallenge | null>;
  completeTwoFactor: (challenge: string, code: string) => Promise<void>;
  register: (data: {
    full_name: string;
    email: string;
    password: string;
    password_confirm: string;
    role: Role;
    company_name?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [initialising, setInitialising] = useState(true);

  useEffect(() => {
    let cancelled = false;

    // Without a stored token there is nothing to verify, and asking anyway
    // would fail with a 401 on every first visit.
    if (!getToken()) {
      setInitialising(false);
      return;
    }

    authApi
      .me()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        // No token, or one the server has since invalidated.
        clearToken();
      })
      .finally(() => {
        if (!cancelled) setInitialising(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await authApi.login(email, password);
    if (isTwoFactorChallenge(result)) return result;

    setToken(result.token);
    setUser(result.user);
    return null;
  }, []);

  const completeTwoFactor = useCallback(async (challenge: string, code: string) => {
    const { token, user: signedIn } = await authApi.verifyLogin(challenge, code);
    setToken(token);
    setUser(signedIn);
  }, []);

  const register = useCallback<AuthContextValue['register']>(async (data) => {
    const { token, user: created } = await authApi.register(data);
    setToken(token);
    setUser(created);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Clearing the local session matters more than the server round trip.
    }
    clearToken();
    setUser(null);
  }, []);

  const refresh = useCallback(async () => {
    setUser(await authApi.me());
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, initialising, login, completeTwoFactor, register, logout, refresh }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside an AuthProvider');
  return context;
}
