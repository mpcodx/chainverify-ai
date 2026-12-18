"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/services/api";
import type { TokenPairResponse, User } from "@/types/api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  setSession: (pair: TokenPairResponse) => void;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token =
      typeof window !== "undefined" ? localStorage.getItem("cv_access_token") : null;
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
    } catch {
      localStorage.removeItem("cv_access_token");
      localStorage.removeItem("cv_refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const setSession = useCallback((pair: TokenPairResponse) => {
    localStorage.setItem("cv_access_token", pair.access_token);
    localStorage.setItem("cv_refresh_token", pair.refresh_token);
    setUser(pair.user);
  }, []);

  const logout = useCallback(async () => {
    const refresh = localStorage.getItem("cv_refresh_token");
    try {
      await api.logout(refresh);
    } catch {
      // clear locally regardless
    }
    localStorage.removeItem("cv_access_token");
    localStorage.removeItem("cv_refresh_token");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, setSession, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
