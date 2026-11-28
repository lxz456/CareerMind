# CareerMind AI Configuration
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache

class Settings(BaseSettings):
    # App
    APP_NAME: str = "CareerMind AI"
    APP_VERSION: str = "1.0.0"
    APP_DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./careermind.db"
    CHECKPOINT_DB_PATH: str = "./data/langgraph_checkpoints.db"
    # Optional remote PostgreSQL saver, used by the CloudBase interview image.
    CHECKPOINT_DATABASE_URL: str = ""
    CLOUD_RUN_MODE: bool = False
    INTERVIEW_VECTOR_SEARCH_ENABLED: bool = True

    # JWT
    JWT_SECRET_KEY: str = "careermind-dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # LLM Configuration
    LLM_PROVIDER: str = "dashscope"  # 当前仅支持 DashScope（OpenAI 兼容协议）
    # 千问 / 阿里云百炼 DashScope（OpenAI 兼容接口）
    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_MODEL: str = "qwen-plus"
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_TEMPERATURE: float = 0.3
    LLM_ENABLE_THINKING: bool = False
    LLM_JSON_MODE: bool = True
    # Per-attempt transport timeout and total operation timeout including retries.
    LLM_TIMEOUT_SECONDS: float = 120.0
    LLM_OPERATION_TIMEOUT_SECONDS: float = 250.0
    LLM_MAX_RETRIES: int = 1

    # Embedding（千问：text-embedding-v3 / text-embedding-v4）
    EMBEDDING_MODEL: str = "text-embedding-v3"
    # 单次 Embedding 请求的文本数量；DashScope v3 上限为 10。
    EMBEDDING_BATCH_SIZE: int = 10
    EMBEDDING_TIMEOUT_SECONDS: float = 45.0
    EMBEDDING_MAX_RETRIES: int = 1
    EMBEDDING_QUERY_TIMEOUT_SECONDS: float = Field(default=4.0, gt=0, le=60)

    # File Upload
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = "./uploads"

    # CORS
    CORS_ORIGINS: list = [
        "http://localhost:5173", "http://localhost:3000",
        "http://127.0.0.1:5173", "http://127.0.0.1:3000",
        "http://localhost:5174", "http://127.0.0.1:5174",
    ]

    # Vector Store
    CHROMA_PERSIST_DIR: str = "./chroma_db"

    # 数据源 API（RAG 采集）
    TAVILY_API_KEY: str = ""
    # 国内岗位通过独立 Python 环境中的 job_radar stdio MCP 查询。
    JOBRADAR_PYTHON: str = ""
    JOBRADAR_HOME: str = "./data/jobradar"
    JOBRADAR_TIMEOUT_SECONDS: float = Field(default=90.0, gt=0, le=300)
    JOBRADAR_MAX_RESULTS: int = Field(default=10, ge=1, le=20)
    TAVILY_TIMEOUT_SECONDS: float = 30.0
    EXTERNAL_API_MAX_RETRIES: int = 1
    EXTERNAL_API_RETRY_BACKOFF_SECONDS: float = 1.0
    TAVILY_MAX_RESULTS: int = 10                   # 单次采集最大网页数
    LEARNING_RESOURCE_CONCURRENCY: int = Field(default=3, ge=1, le=3)
    INTERVIEW_RAG_MIN_SCORE: float = 0.5          # 面试题与目标岗位的最低余弦相似度

    # 知识中心 Hybrid Search + 本地 BGE Rerank
    HYBRID_CANDIDATE_LIMIT: int = 50
    HYBRID_RRF_K: int = 60
    RERANK_FINAL_LIMIT: int = 20
    KNOWLEDGE_RERANK_CANDIDATE_LIMIT: int = Field(default=6, ge=1, le=100)
    KNOWLEDGE_VECTOR_TIMEOUT_SECONDS: float = Field(default=5.0, gt=0, le=60)
    KNOWLEDGE_RERANK_TIMEOUT_SECONDS: float = Field(default=8.0, gt=0, le=60)
    KNOWLEDGE_VECTOR_MIN_SCORE: float = Field(default=0.35, ge=0, le=1)
    KNOWLEDGE_RERANK_MIN_SCORE: float = Field(default=0.1, ge=0, le=1)
    KNOWLEDGE_STARTUP_PRELOAD: bool = True
    BGE_RERANK_MODEL: str = "BAAI/bge-reranker-v2-m3"
    BGE_RERANK_MODEL_DIR: str = "./venv/models/bge-reranker-v2-m3"
    BGE_RERANK_DEVICE: str = "auto"
    BGE_RERANK_BATCH_SIZE: int = 8
    BGE_RERANK_MAX_LENGTH: int = 512
    BGE_RERANK_TIMEOUT_SECONDS: float = 20.0
    BGE_RERANK_CPU_INT8: bool = True

    # Single-machine demo: readable console logging.
    LOG_LEVEL: str = "INFO"

    # Agent
    AGENT_RECURSION_LIMIT: int = 25

    model_config = {"env_file": ".env", "extra": "allow"}

@lru_cache()
def get_settings() -> Settings:
    return Settings()
