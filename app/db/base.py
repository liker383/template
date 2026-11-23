from sqlalchemy import MetaData
from sqlalchemy.orm import declarative_base

from app.core.config import cfg

settings = cfg.db.project
metadata = MetaData(
    schema=settings.schema_project,
    naming_convention=cfg.db.naming_convention,
)
DbBase = declarative_base(metadata=metadata)
