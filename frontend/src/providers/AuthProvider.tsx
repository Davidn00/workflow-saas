import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { api } from "@/lib/api/client";
import { tokenStore } from "@/lib/auth/token-store";
import type { TokenResponse, User } from "@/types";
import { useQueryClient } from "@tanstack/react-query";

interface LoginInput {
  email: string;
  password: string;
}

interface RegisterInput {
  email: string;
  password: string;
  full_name: string;
}

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (data: LoginInput) => Promise<void>;
  register: (data: RegisterInput) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const queryClient = useQueryClient();
  const loadProfile = useCallback(async () => {
    const response = await api.get<User>("/users/me");

    setUser(response.data);
  }, []);

  // Restore the authenticated session after a page reload.
  useEffect(() => {
    let mounted = true;

    async function restoreSession() {
      try {
        const refreshToken = tokenStore.getRefreshToken();

        if (!refreshToken) {
          return;
        }

        // Refresh tokens are rotated by the backend.
        const response = await api.post<TokenResponse>(
          "/auth/refresh",
          { refresh_token: refreshToken },
        );

        tokenStore.setAccessToken(response.data.access_token);
        tokenStore.setRefreshToken(response.data.refresh_token);

        const profile = await api.get<User>("/users/me");

        if (mounted) {
          setUser(profile.data);
        }
      } catch {
        tokenStore.clear();

        if (mounted) {
          setUser(null);
        }
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    }

    void restoreSession();

    return () => {
      mounted = false;
    };
  }, []);

  // The HTTP client notifies the provider when refresh fails.
  useEffect(() => {
    const handleUnauthorized = () => {
      tokenStore.clear();
      queryClient.clear();
      setUser(null);
    };

    window.addEventListener(
      "workflow:unauthorized",
      handleUnauthorized,
    );

    return () => {
      window.removeEventListener(
        "workflow:unauthorized",
        handleUnauthorized,
      );
    };
  }, []);

  const login = useCallback(async (data: LoginInput) => {
    const response = await api.post<TokenResponse>(
      "/auth/login",
      data,
    );

    queryClient.clear();

    tokenStore.setAccessToken(response.data.access_token);
    tokenStore.setRefreshToken(response.data.refresh_token);

    try {
      await loadProfile();
    } catch (error) {
      // A failed profile request must not leave a partial session.
      tokenStore.clear();
      setUser(null);
      throw error;
    }
  }, [loadProfile, queryClient]);

  const register = useCallback(async (data: RegisterInput) => {
    await api.post<User>("/auth/register", data);

    // Registration does not automatically create an authenticated
    // session in the current backend implementation.
  }, []);

  const logout = useCallback(async () => {
    const refreshToken = tokenStore.getRefreshToken();

    try {
      if (refreshToken) {
        await api.post("/auth/logout", {
          refresh_token: refreshToken,
        });
      }
    } finally {
      // Clear local state even when the API is temporarily unavailable.
      tokenStore.clear();
      queryClient.clear();
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      isLoading,
      isAuthenticated: Boolean(user),
      login,
      register,
      logout,
      refreshProfile: loadProfile,
    }),
    [user, isLoading, login, register, logout, loadProfile],
  );

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used inside AuthProvider.",
    );
  }

  return context;
}