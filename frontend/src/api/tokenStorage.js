const ACCESS_KEY = "fraudshield_access_token";
const REFRESH_KEY = "fraudshield_refresh_token";

/**
 * Token storage strategy:
 * Uses sessionStorage rather than localStorage so JWT credentials are scoped
 * to the active browser tab and cleared when the tab/browser closes.
 * Limitation: JS-readable storage remains vulnerable if an XSS vulnerability exists;
 * for hardened production deployments, HttpOnly Secure SameSite cookies are recommended.
 */
export const tokenStorage = {
  getAccessToken() {
    return sessionStorage.getItem(ACCESS_KEY);
  },
  getRefreshToken() {
    return sessionStorage.getItem(REFRESH_KEY);
  },
  setTokens(access, refresh) {
    if (access) sessionStorage.setItem(ACCESS_KEY, access);
    if (refresh) sessionStorage.setItem(REFRESH_KEY, refresh);
  },
  clearTokens() {
    sessionStorage.removeItem(ACCESS_KEY);
    sessionStorage.removeItem(REFRESH_KEY);
  },
};
