import { useCallback, useEffect, useState } from "react";
import { authApi } from "../api/authApi";
import { extractApiError, registerAuthHandlers } from "../api/client";
import { tokenStorage } from "../api/tokenStorage";
import { AuthContext } from "./useAuth";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [permissionError, setPermissionError] = useState(null);

  const logout = useCallback(() => {
    tokenStorage.clearTokens();
    setUser(null);
    setPermissionError(null);
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = tokenStorage.getAccessToken();
    if (!token) {
      setUser(null);
      setIsLoading(false);
      return null;
    }

    try {
      const profile = await authApi.getProfile();
      setUser(profile);
      return profile;
    } catch {
      tokenStorage.clearTokens();
      setUser(null);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    registerAuthHandlers({
      onUnauthorized: () => {
        setUser(null);
      },
      onForbidden: (msg) => {
        setPermissionError(msg);
      },
    });
    refreshProfile();
  }, [refreshProfile]);

  const login = useCallback(async (username, password) => {
    setPermissionError(null);
    try {
      const tokens = await authApi.login(username, password);
      tokenStorage.setTokens(tokens.access, tokens.refresh);
      const profile = await authApi.getProfile();
      setUser(profile);
      return profile;
    } catch (error) {
      tokenStorage.clearTokens();
      throw new Error(extractApiError(error, "Invalid username or password."));
    }
  }, []);

  const value = {
    user,
    isAuthenticated: Boolean(user),
    isLoading,
    permissionError,
    clearPermissionError: () => setPermissionError(null),
    login,
    logout,
    refreshProfile,
    isAdmin: user?.role === "ADMIN",
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
