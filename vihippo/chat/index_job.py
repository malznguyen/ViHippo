"""python -m vihippo.chat.index_job <job_id>

Tiến trình riêng. Khi thoát, hệ điều hành thu hồi bộ nhớ của engine.
"""
from __future__ import annotations

import sys

from .jobs import execute


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("Thiếu mã job.", file=sys.stderr)
        return 2
    execute(args[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
