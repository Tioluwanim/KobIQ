/** Only same-app paths are accepted as post-login destinations, so a crafted link can't send people elsewhere. */
export function safeAppPath(value: string | null | undefined, fallback = "/app"): string {
  if (!value || !value.startsWith("/app") || value.startsWith("//") || value.includes("\\") || /[\r\n]/.test(value)) return fallback;
  return value;
}
