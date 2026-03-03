from .base import Base
from sqlalchemy.orm import mapped_column,Mapped
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import String
from uuid import uuid4
class User(Base):
  __tablename__ = "users"
  id:Mapped[UUID] = mapped_column(UUID(as_uuid=True),primary_key=True, default=uuid4)
  email:Mapped[str] = mapped_column(String,unique=True,nullable=False)
  hasshed_password:Mapped[str] = mapped_column(String,nullable=False)