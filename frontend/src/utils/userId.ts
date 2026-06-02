const STORAGE_KEY = "ykt_user_id";
const COOKIE_NAME = "ykt_uid";
const COOKIE_MAX_AGE = 365 * 24 * 60 * 60; // 1 year

/**
 * Read cookie value by name.
 */
function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  const value = match?.[2];
  return value ? decodeURIComponent(value) : null;
}

/**
 * Write cookie with long expiry.
 */
function setCookie(name: string, value: string, maxAge: number) {
  document.cookie = `${name}=${encodeURIComponent(value)}; max-age=${maxAge}; path=/; SameSite=Lax`;
}

/**
 * Get or create a stable user identifier.
 *
 * Uses a dual-write strategy:
 * - localStorage (survives same-browser reloads)
 * - Cookie (survives server restarts, read by backend directly)
 *
 * Priority: cookie > localStorage > generate new UUID.
 */
export function getUserId(): string {
  // 1. Try reading from cookie (backend can also read this)
  let uid = getCookie(COOKIE_NAME);

  // 2. Fallback to localStorage
  if (!uid) {
    uid = localStorage.getItem(STORAGE_KEY);
  }

  // 3. Generate new UUID if neither exists
  if (!uid) {
    uid = crypto.randomUUID();
  }

  // 4. Sync both storage locations
  localStorage.setItem(STORAGE_KEY, uid);
  setCookie(COOKIE_NAME, uid, COOKIE_MAX_AGE);

  return uid;
}
