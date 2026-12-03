"""Map verified reference-graph locations to corpus passage identifiers.

Only passage segmentation is taken from the corpus parser; parser relations and
inferred validity are deliberately ignored.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from vihippo.corpus import load_corpus


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def evidence_pids(evidence: str, doc, passages: dict) -> list[str]:
    if not evidence or doc is None:
        return []
    normalize = lambda value: " ".join(unicodedata.normalize("NFC", value).split())
    needle = normalize(evidence)
    return [pid for pid in doc.passages if needle in normalize(passages[pid].text)]


def location_pids(location: str | None, doc, passages: dict) -> list[str]:
    """Return only unambiguous article/clause locations; never guess a clause."""
    if not location or doc is None:
        return []
    clause_list = r"\d+(?:\s*(?:,|và)\s*(?:khoản\s+)?\d+)*"
    forward = re.fullmatch(
        rf"\s*Điều\s+(\d+)(?:\s+khoản\s+({clause_list}))?(?:\s+điểm\s+\w+)?\s*",
        location, re.IGNORECASE,
    )
    reverse = re.fullmatch(
        rf"\s*(?:điểm\s+\w+\s+)?khoản\s+({clause_list})\s*,?\s*Điều\s+(\d+)\s*",
        location, re.IGNORECASE,
    )
    if forward:
        article = int(forward.group(1))
        clauses = {int(n) for n in re.findall(r"\d+", forward.group(2) or "")}
    elif reverse:
        clauses = {int(n) for n in re.findall(r"\d+", reverse.group(1))}
        article = int(reverse.group(2))
    else:
        return []
    return [pid for pid in doc.passages if passages[pid].dieu == article
            and (not clauses or passages[pid].khoan in clauses)]


def map_anchors(corpus, manifest: list[dict], graph: list[dict]) -> tuple[list[dict], dict[str, list[str]]]:
    by_file = {doc.file: doc for doc in corpus.docs.values() if doc.file}
    documents = {}
    for row in manifest:
        path = Path(row["txt_path"].replace("\\", "/"))
        doc = by_file.get(f"{path.parent.name}__{path.name}")
        if doc is None:
            raise ValueError(f"Không tìm thấy văn bản trong corpus_flat: {row['doc_key']}")
        documents[row["doc_key"]] = doc
    mapped = []
    for relation in graph:
        row = dict(relation)
        for side in ("src", "dst"):
            row[f"{side}_pids"] = location_pids(
                row.get(f"{side}_loc"), documents.get(row.get(f"{side}_doc_key")), corpus.passages
            )
        row["src_pids"] = list(dict.fromkeys(row["src_pids"] + evidence_pids(
            row.get("evidence", ""), documents.get(row.get("src_doc_key")), corpus.passages
        )))
        mapped.append(row)
    return mapped, {key: list(doc.passages) for key, doc in documents.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flat", type=Path, default=Path("data/corpus_flat"))
    parser.add_argument("--manifest", type=Path, default=Path("data/corpus_manifest.jsonl"))
    parser.add_argument("--graph", type=Path, default=Path("data/reference_graph.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/qgen/anchors.json"))
    args = parser.parse_args()
    corpus = load_corpus(args.flat, reference_date="2026-12-03")
    relations, documents = map_anchors(corpus, read_jsonl(args.manifest), read_jsonl(args.graph))
    counts = Counter(bool(r["src_pids"]) + bool(r["dst_pids"]) for r in relations)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"relations": relations, "documents": documents}, ensure_ascii=False,
                                      indent=2) + "\n", encoding="utf-8")
    print(f"Both endpoints: {counts[2]}; one endpoint: {counts[1]}; neither: {counts[0]}")


if __name__ == "__main__":
    main()
