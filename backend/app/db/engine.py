from sqlalchemy import create_engine

from backend.app.core.config import get_settings


settings = get_settings()


engine = create_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    pool_pre_ping=True,
    connect_args={
        "connect_timeout": settings.db_connect_timeout,
    },
    echo=False,
    hide_parameters=True,
)