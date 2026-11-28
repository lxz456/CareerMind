"""Reject ephemeral storage and placeholder secrets in the cloud profile."""
from sqlalchemy.engine import make_url


def validate_cloud_runtime(settings):
    if not settings.CLOUD_RUN_MODE:
        return
    business = make_url(settings.DATABASE_URL)
    checkpoint = make_url(settings.CHECKPOINT_DATABASE_URL) if settings.CHECKPOINT_DATABASE_URL else None
    if business.drivername != 'postgresql+psycopg' or not business.host:
        raise ValueError('Cloud runtime requires a remote DATABASE_URL (postgresql+psycopg)')
    if checkpoint is None or checkpoint.drivername != 'postgresql' or not checkpoint.host:
        raise ValueError('Cloud runtime requires a remote CHECKPOINT_DATABASE_URL (postgresql)')
    secret = settings.JWT_SECRET_KEY.strip()
    if len(secret) < 32 or secret.lower().startswith(('careermind-dev', 'replace', 'your-')):
        raise ValueError('Cloud runtime requires a random JWT_SECRET_KEY of at least 32 characters')
    if not settings.DASHSCOPE_API_KEY.strip() or settings.DASHSCOPE_API_KEY.lower().startswith(('your-', 'replace')):
        raise ValueError('Cloud runtime requires DASHSCOPE_API_KEY')
    if settings.INTERVIEW_VECTOR_SEARCH_ENABLED:
        raise ValueError('Interview cloud profile requires INTERVIEW_VECTOR_SEARCH_ENABLED=false')
