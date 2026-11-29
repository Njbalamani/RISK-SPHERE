import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  get,
  getOrganizationSlug,
  getToken,
  patch,
  post,
  setOrganizationSlug,
  setToken,
} from "../api/client";
import type { AuthUser, OrganizationAccess } from "../types";

interface AuthContextValue {
  user: AuthUser | null;
  organization: OrganizationAccess | null;
  organizations: OrganizationAccess[];
  role: string | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  switchOrganization: (slug: string) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  can: (...roles: string[]) => boolean;
}

interface MeResponse {
  user: AuthUser;
  organization: OrganizationAccess | null;
  role: string | null;
  role_label: string | null;
  organizations: OrganizationAccess[];
}

interface LoginResponse {
  token: string;
  user: AuthUser;
  organizations: OrganizationAccess[];
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [organization, setOrganization] = useState<OrganizationAccess | null>(null);
  const [organizations, setOrganizations] = useState<OrganizationAccess[]>([]);
  const [role, setRole] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setOrganization(null);
      setOrganizations([]);
      setRole(null);
      setLoading(false);
      return;
    }
    try {
      const me = await get<MeResponse>("/auth/me/");
      setUser(me.user);
      setOrganization(me.organization);
      setOrganizations(me.organizations);
      setRole(me.role);
      const active = getOrganizationSlug();
      if (!active && me.organization) {
        setOrganizationSlug(me.organization.slug);
      }
    } catch {
      setToken(null);
      setUser(null);
      setOrganization(null);
      setOrganizations([]);
      setRole(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const handler = () => void refresh();
    window.addEventListener("risksphere:unauthorized", handler);
    return () => window.removeEventListener("risksphere:unauthorized", handler);
  }, [refresh]);

  const login = useCallback(
    async (username: string, password: string) => {
      const response = await post<LoginResponse>("/auth/login/", { username, password });
      setToken(response.token);
      const preferred =
        response.organizations.find((item) => item.is_default) || response.organizations[0];
      setOrganizationSlug(preferred?.slug || null);
      await refresh();
    },
    [refresh],
  );

  const logout = useCallback(async () => {
    try {
      await post("/auth/logout/", {});
    } catch {
      setToken(null);
    }
    setToken(null);
    setOrganizationSlug(null);
    setUser(null);
    setOrganization(null);
    setOrganizations([]);
    setRole(null);
  }, []);

  const switchOrganization = useCallback(
    async (slug: string) => {
      setOrganizationSlug(slug);
      setLoading(true);
      await refresh();
    },
    [refresh],
  );

  const changePassword = useCallback(
    async (currentPassword: string, newPassword: string) => {
      const response = await post<{ token: string }>("/auth/password/change/", {
        current_password: currentPassword,
        new_password: newPassword,
        new_password_confirm: newPassword,
      });
      setToken(response.token);
      await refresh();
    },
    [refresh],
  );

  const can = useCallback(
    (...roles: string[]) => Boolean(role && roles.includes(role)),
    [role],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      organization,
      organizations,
      role,
      loading,
      login,
      logout,
      refresh,
      switchOrganization,
      changePassword,
      can,
    }),
    [
      user,
      organization,
      organizations,
      role,
      loading,
      login,
      logout,
      refresh,
      switchOrganization,
      changePassword,
      can,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}

export async function updateProfile(values: Record<string, unknown>): Promise<void> {
  await patch("/auth/me/", values);
}
