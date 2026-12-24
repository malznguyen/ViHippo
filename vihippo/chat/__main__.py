"""python -m vihippo.chat — chạy app tại 127.0.0.1:8766."""
from __future__ import annotations

import os

import uvicorn

from .paths import fake_enabled


def main() -> None:
    host = "127.0.0.1"
    port = int(os.getenv("VIHIPPO_CHAT_PORT", "8766"))
    if fake_enabled():
        print("ViHippo chat: dữ liệu giả lập (không gọi Azure).", flush=True)
    uvicorn.run("vihippo.chat.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
