from .base import Base
from sqlalchemy.orm import mapped_column,Mapped
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import String,Text
from uuid import uuid4
class User(Base):
  __tablename__ = "users"
  id:Mapped[UUID] = mapped_column(UUID(as_uuid=True),primary_key=True, default=uuid4)
  name:Mapped[str] = mapped_column(String,nullable=False)
  email:Mapped[str] = mapped_column(String,unique=True,nullable=False)
  bio:Mapped[str] = mapped_column(Text)
  hasshed_password:Mapped[str] = mapped_column(String,nullable=False)