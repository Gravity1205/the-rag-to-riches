import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "RAG to RICHES"
    API_V1_STR: str = "/api"
    DEBUG: bool = True

    # Storage Paths
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    CHROMA_DB_DIR: Path = BASE_DIR / "data" / "chroma"
    SQLITE_DB_PATH: Path = BASE_DIR / "data" / "rag.db"
    BM25_INDEX_PATH: Path = BASE_DIR / "data" / "bm25.pkl"

    # LLM Settings
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    LLM_PROVIDER: str = "anthropic"  # 'anthropic', 'openai', or 'mock'
    LLM_MODEL: str = "claude-3-5-sonnet-20240620"  # or 'gpt-4o' / 'gpt-3.5-turbo' / 'claude-3-haiku-20240307'

    # Embedding & Reranking Models
    # Local open embedding model by default (zero API cost)
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # or 'bge-small-en-v1.5' or 'text-embedding-3-large'
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"  # fast local reranker

    # RAG Pipeline Tuning Parameters
    DEFAULT_CHUNK_SIZE: int = 500  # Target tokens/words per chunk
    DEFAULT_CHUNK_OVERLAP: int = 100
    HYBRID_TOP_K: int = 15
    RERANK_TOP_N: int = 5
    RRF_K_CONSTANT: int = 60
    MAX_CONTEXT_TOKENS: int = 3000

    # Feature Toggles (used for Ablation & Comparison)
    ENABLE_SEMANTIC_CHUNKING: bool = True
    ENABLE_HYBRID_SEARCH: bool = True
    ENABLE_RERANKING: bool = True
    ENABLE_QUERY_REWRITE: bool = True
    ENABLE_SELF_CHECK: bool = True

    # Telemetry / Cost Estimation (approx $ per 1M tokens)
    INPUT_COST_PER_1M: float = 3.00   # Sonnet 3.5 pricing ($3/1M in)
    OUTPUT_COST_PER_1M: float = 15.00 # Sonnet 3.5 pricing ($15/1M out)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def init_directories(self):
        """Ensure all required data directories exist."""
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

settings = Settings()
settings.init_directories()
