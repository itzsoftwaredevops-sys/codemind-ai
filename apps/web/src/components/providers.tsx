"use client";

import * as React from "react";
import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from "@tanstack/react-query";
import type { User } from "@codemind/shared";
import { apiClient, setAccessToken } from "@/lib/api";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  refetchUser: () => Promise<void>;
  setSessionUser: (user: User | null, accessToken?: string | null) => void;
  logout: () => Promise<void>;
}

const AuthContext = React.createContext<AuthContextValue | null>(null);

function AuthProviderInner({ children }: { children: React.ReactNode }): React.ReactElement {
  const queryClient = useQueryClient();

  const { data: user = null, isLoading, refetch } = useQuery<User | null>({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      try {
        return await apiClient.getMe();
      } catch {
        return null;
      }
    },
    retry: false,
    staleTime: 60_000,
  });

  const setSessionUser = React.useCallback(
    (nextUser: User | null, accessToken?: string | null) => {
      const prevUser = queryClient.getQueryData<User | null>(["auth", "me"]);
      if (prevUser?.id && prevUser.id !== nextUser?.id) {
        queryClient.clear();
      }
      if (accessToken !== undefined) {
        setAccessToken(accessToken);
      }
      queryClient.setQueryData(["auth", "me"], nextUser);
    },
    [queryClient]
  );

  const logout = React.useCallback(async () => {
    await apiClient.logout();
    queryClient.clear();
    queryClient.setQueryData(["auth", "me"], null);
  }, [queryClient]);

  const refetchUser = React.useCallback(async () => {
    await refetch();
  }, [refetch]);

  return (
    <AuthContext.Provider value={{ user, isLoading, refetchUser, setSessionUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function Providers({ children }: { children: React.ReactNode }): React.ReactElement {
  const [queryClient] = React.useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            refetchOnWindowFocus: false,
            retry: 1,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProviderInner>{children}</AuthProviderInner>
    </QueryClientProvider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = React.useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside Providers");
  }
  return ctx;
}
