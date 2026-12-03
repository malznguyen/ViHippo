"""Cấu hình chung cho ViHippo (đọc từ biến môi trường, có giá trị mặc định)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEMO_CORPUS_DIR = DATA_DIR / "demo" / "corpus"
CORPUS_DIR = Path(os.getenv("VIHIPPO_CORPUS_DIR", DEMO_CORPUS_DIR))
OUTPUT_DIR = Path(os.getenv("VIHIPPO_OUTPUT_DIR", ROOT / "outputs" / "hipporag"))  # đồ thị, embedding, OpenIE, cache LLM
RUNS_DIR = ROOT / "outputs" / "runs"  # kết quả đánh giá

# Ngày tham chiếu khi xét hiệu lực. Cố định để kết quả chạy lại được.
REFERENCE_DATE = os.getenv("VIHIPPO_REFERENCE_DATE", "2026-11-13")

# Deployment được kiểm tra khi thực sự cần embedding; BM25 không cần Azure.
EMBEDDING_PROVIDER = os.getenv("VIHIPPO_EMBEDDING_PROVIDER", "azure")
EMBEDDING_MODEL = (os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "") if EMBEDDING_PROVIDER == "azure"
                   else os.getenv("VIHIPPO_EMBEDDING", "BAAI/bge-m3"))


def embedding_settings():
    provider = os.getenv("VIHIPPO_EMBEDDING_PROVIDER", "azure").strip().lower()
    if provider not in {"azure", "local"}:
        raise ValueError(f"VIHIPPO_EMBEDDING_PROVIDER không hợp lệ: {provider!r}")
    if provider == "local":
        return provider, os.getenv("VIHIPPO_EMBEDDING", "BAAI/bge-m3")
    deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "").strip()
    if not deployment:
        raise ValueError("Thiếu AZURE_OPENAI_EMBEDDING_DEPLOYMENT; hãy cấu hình deployment embedding Azure")
    return provider, deployment


# Ablation (a): số âm tiết mỗi khối; 0 dùng trung vị kho, chồng lấn mặc định 10%.
FIXED_CHUNK_SYLLABLES = int(os.getenv("VIHIPPO_FIXED_CHUNK_SYLLABLES", "0"))
FIXED_CHUNK_OVERLAP = float(os.getenv("VIHIPPO_FIXED_CHUNK_OVERLAP", "0.1"))

# Gộp PPR và truy xuất vector trong ViHippo.
FUSE_DENSE = os.getenv("VIHIPPO_FUSE_DENSE", "true").lower() in ("1", "true", "yes", "on")
RRF_K = int(os.getenv("VIHIPPO_RRF_K", "60"))
RRF_WEIGHT_DENSE = float(os.getenv("VIHIPPO_RRF_WEIGHT_DENSE", "1.0"))

# Số lần thử lại khi OpenIE trả dữ liệu hỏng.
OPENIE_MAX_RETRIES = min(2, max(0, int(os.getenv("VIHIPPO_OPENIE_MAX_RETRIES", "2"))))

# Lược đồ quan hệ OpenIE (tầng 2 trong đề cương).
PROMPT_VERSION = os.getenv("VIHIPPO_PROMPT_VERSION", "v2")

# Chuẩn hoá câu hỏi và hạt giống văn bản (ViHippo theo đề cương).
NORMALIZE_QUERY = os.getenv("VIHIPPO_NORMALIZE_QUERY", "true").lower() in ("1", "true", "yes", "on")
DOC_SEED_WEIGHT = float(os.getenv("VIHIPPO_DOC_SEED_WEIGHT", "1.0"))  # Chỉ điều chỉnh trên dev.

# Xét mốc thời gian khi lọc hiệu lực cho cả ViHippo và đối chứng lai.
TEMPORAL_SCOPE = os.getenv("VIHIPPO_TEMPORAL_SCOPE", "true").lower() in ("1", "true", "yes", "on")

# Lọc hiệu lực (ablation d trong đề cương).
VALIDITY_MODE = os.getenv("VIHIPPO_VALIDITY_MODE", "penalty")

# Tham số truy xuất
TOP_K = 5  # = qa_top_k mặc định của HippoRAG 2 (paper §4.4); đề cương dùng Recall@5
SUPERSEDED_FACTOR = float(os.getenv("VIHIPPO_SUPERSEDED_FACTOR", "0.5"))  # giảm điểm đoạn đã bị sửa
BELONG_WEIGHT = 0.5  # cạnh đoạn văn – văn bản chứa nó


def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
