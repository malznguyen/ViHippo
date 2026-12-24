"""Lỗi chat được phép hiện ra UI. Thông điệp phải là tiếng Việt, không chứa endpoint hay key."""
from __future__ import annotations


class ChatError(Exception):
    """Thông điệp của lớp này được gửi nguyên văn cho trình duyệt."""


MISSING_INDEX = "Chỉ mục chưa sẵn sàng. Hãy chạy python -m vihippo.chat.bootstrap."
LOAD_FAILED = "Không nạp được chỉ mục. Hãy thử lại."
INDEX_MISMATCH = "Chỉ mục không khớp cấu hình. Hãy kiểm tra file .env."
GENERIC_FAILURE = "Không trả lời được lúc này. Hãy thử lại."
