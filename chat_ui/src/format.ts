export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  if (!y || !m || !d) return iso;
  return `${d}/${m}/${y}`;
}

export function documentHref(docId: string, pid?: string | null): string {
  const params = new URLSearchParams({ id: docId });
  if (pid) params.set("pid", pid);
  return `/documents/view?${params.toString()}`;
}
