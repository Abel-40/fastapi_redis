from pydantic_settings import BaseSettings
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pwdlib import PasswordHash
BASE_DIR = Path(__file__).resolve().parents[1]
class Settings(BaseSettings):
  DB_URL:str
  DB_USER:str
  DB_PASSWORD:str
  DB_NAME:str
  REDIS_HOST:str
  REDIS_PORT:str
  
  class Config:
    env_file = BASE_DIR/".env"
    
settings = Settings()

engine = create_async_engine(url=settings.DB_URL,echo=True,pool_size=10,max_overflow=5)
AsyncLocalSession = async_sessionmaker(bind=engine,expire_on_commit=False,autoflush=False)


async def get_db():
 async with AsyncLocalSession() as session:
   yield session
   

password_hash = PasswordHash.recommended()

def hash_password(password_to_hash:str):
  return password_hash.hash(password=password_to_hash)

def verify_password(password_to_verify):
  return password_hash.verify(password=password_to_verify,hash=hash_password(password_to_hash=password_to_verify))


class UserAlreadyExistError(Exception):
  pass