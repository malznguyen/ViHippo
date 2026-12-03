"""Write the selected dev parameters to defaults before touching test rankings."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def rewrite_defaults(source, selected):
    for env, value in (("VIHIPPO_RRF_WEIGHT_DENSE", selected["rrf_weight_dense"]),
                       ("VIHIPPO_VALIDITY_MODE", selected["validity_mode"]),
                       ("VIHIPPO_DOC_SEED_WEIGHT", selected["doc_seed_weight"])):
        pattern = rf'(os\.getenv\("{env}", ")[^"]*("\))'
        source, count = re.subn(pattern, lambda match, v=value: match.group(1) + str(v) + match.group(2), source)
        if count != 1:
            raise ValueError(f"expected one default for {env}, got {count}")
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    parser.add_argument("--config", type=Path, default=Path("vihippo/config.py"))
    args = parser.parse_args()
    if (args.run / "tuned-test" / "ranks.jsonl").exists() or (args.run / "test_retrieval_summary.json").exists():
        raise RuntimeError("test retrieval has already started; cannot relock parameters")
    tuning = json.loads((args.run / "dev_tuning.json").read_text(encoding="utf-8"))
    if (tuning.get("split") != "dev"
            or tuning.get("dataset_sha256") != hashlib.sha256(args.dataset.read_bytes()).hexdigest()
            or tuning.get("retrieval_sha256") != hashlib.sha256((args.run / "ranks.jsonl").read_bytes()).hexdigest()):
        raise ValueError("dev tuning and inputs do not match")
    from vihippo.eval.dataset import load_questions

    dev_ids = {q.id for q in load_questions(args.dataset) if q.split == "dev"}
    ranks = [json.loads(line) for line in (args.run / "dev_selected_ranks.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(dev_ids) != 60 or len(ranks) != 60 or {row["id"] for row in ranks} != dev_ids:
        raise ValueError("selected dev rankings are missing, duplicated, or incomplete")
    selected = tuning["selected"]
    source = args.config.read_text(encoding="utf-8")
    args.config.write_text(rewrite_defaults(source, selected), encoding="utf-8")
    receipt = {"dataset_sha256": tuning["dataset_sha256"],
               "tuning_sha256": hashlib.sha256((args.run / "dev_tuning.json").read_bytes()).hexdigest(),
               "dev_ranks_sha256": hashlib.sha256((args.run / "dev_selected_ranks.jsonl").read_bytes()).hexdigest(),
               "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest()}
    (args.run / "dev_lock.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(selected, ensure_ascii=False))


if __name__ == "__main__":
    main()
