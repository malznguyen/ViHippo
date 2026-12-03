"""Run v2 and orig in parallel; start v2-fixed after either succeeds."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    output = root / "outputs"
    env = os.environ.copy()
    env.update(PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", VIHIPPO_OUTPUT_DIR=str(output / "hipporag-real"))
    running = {}

    def launch(profile, workers):
        log = (output / f"index-real-{profile}.log").open("a", encoding="utf-8")
        log.write(f"\nStarting {profile}, workers={workers}\n")
        log.flush()
        profile_env = {**env, "VIHIPPO_OPENIE_WORKERS": str(workers)}
        process = subprocess.Popen([sys.executable, "-u", "-m", "scripts.index_real", profile], cwd=root,
                                   env=profile_env, stdout=log, stderr=subprocess.STDOUT)
        running[profile] = (process, log)

    launch("v2", 24)
    launch("orig", 16)
    fixed_started = False
    failures = []
    while running:
        for profile, (process, log) in list(running.items()):
            if (code := process.poll()) is None:
                continue
            log.write(f"\nProcess exit: {code}\n")
            log.close()
            del running[profile]
            if code:
                failures.append(profile)
            elif not fixed_started and profile in {"v2", "orig"}:
                fixed_started = True
                launch("v2-fixed", 16)
        if running:
            time.sleep(3)
    if failures:
        raise SystemExit("Failed profiles: " + ", ".join(failures))


if __name__ == "__main__":
    main()
