"""Chạy tuần tự các hồ sơ chỉ mục kho thật, ghi log riêng từng hồ sơ."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    output = root / "outputs"
    env = os.environ.copy()
    env.update(PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", VIHIPPO_OUTPUT_DIR=str(output / "hipporag-real"))
    for profile in ("v2", "orig", "v2-fixed"):
        with (output / f"index-real-{profile}.log").open("a", encoding="utf-8") as log:
            log.write(f"\nStarting {profile}\n")
            log.flush()
            result = subprocess.run([sys.executable, "-u", "-m", "scripts.index_real", profile], cwd=root,
                                    env=env, stdout=log, stderr=subprocess.STDOUT, check=False)
            log.write(f"\nProcess exit: {result.returncode}\n")
        if result.returncode:
            raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
