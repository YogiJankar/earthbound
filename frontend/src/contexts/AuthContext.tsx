import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getStoredToken, setStoredToken } from '../services/api';
import type { User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  devVerificationToken: string | null;
  refreshUser: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    username: string;
    avatar_key: string;
    preferred_language: string;
    city_name: string;
    interests: string[];
    privacy_consent: boolean;
  }) => Promise<void>;
  logout: () => Promise<void>;
  clearDevVerificationToken: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [devVerificationToken, setDevVerificationToken] = useState<string | null>(null);

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await api.login(email, password);
    setStoredToken(res.access_token);
    setUser(res.user);
    setDevVerificationToken(null);
  }, []);

  const register = useCallback(
    async (payload: {
      email: string;
      password: string;
      username: string;
      avatar_key: string;
      preferred_language: string;
      city_name: string;
      interests: string[];
      privacy_consent: boolean;
    }) => {
      const res = await api.register(payload);
      setStoredToken(res.access_token);
      setUser(res.user);
      setDevVerificationToken(res.dev_verification_token || null);
    },
    []
  );

  const logout = useCallback(async () => {
    try {
      if (getStoredToken()) {
        await api.logout();
      }
    } catch {
      // clear local session regardless
    }
    setStoredToken(null);
    setUser(null);
    setDevVerificationToken(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        devVerificationToken,
        refreshUser,
        login,
        register,
        logout,
        clearDevVerificationToken: () => setDevVerificationToken(null),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
