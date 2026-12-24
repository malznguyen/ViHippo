import type { RelationInfo } from "../types";

export type GroupedRelation = {
  key: string;
  kind: string;
  label: string;
  direction: "in" | "out";
  doc_id: string;
  pid: string | null;
  short: string;
  external: boolean;
  count: number;
};

export function groupRelations(relations: RelationInfo[]): GroupedRelation[] {
  const map = new Map<string, GroupedRelation>();
  for (const rel of relations) {
    const key = `${rel.direction}|${rel.kind}|${rel.doc_id}`;
    const found = map.get(key);
    if (found) {
      found.count += 1;
      if (!found.pid && rel.pid) found.pid = rel.pid;
    } else {
      map.set(key, {
        key,
        kind: rel.kind,
        label: rel.label,
        direction: rel.direction,
        doc_id: rel.doc_id,
        pid: rel.pid,
        short: rel.short,
        external: rel.external,
        count: 1,
      });
    }
  }
  return [...map.values()];
}

export function relationPhrase(rel: GroupedRelation): string {
  const label = rel.label.charAt(0).toUpperCase() + rel.label.slice(1);
  const base = rel.direction === "out" ? `${label}: ${rel.short}` : `Được ${rel.label} bởi ${rel.short}`;
  return rel.count > 1 ? `${base} · ${rel.count} điểm` : base;
}
