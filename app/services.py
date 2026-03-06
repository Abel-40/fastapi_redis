from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Request, HTTPException
from app.db.user import User
from app.schemas import UserCreate,UserInDb,UserUpdate
from app.config import hash_password,UserAlreadyExistError
from typing import Any
from sqlalchemy import select
from uuid import UUID,uuid4
from fastapi import Request, HTTPException, status, Depends
import time
async def create_user(db:AsyncSession,user:UserCreate):
  stmt = select(User).where(User.email == user.email)
  check_existing_user = await db.scalar(stmt)
  if check_existing_user:
    raise UserAlreadyExistError
  unserialized_user = UserInDb(**user.model_dump(exclude={"password"}),hasshed_password=hash_password(user.password))
  
  user_db = User(**unserialized_user.model_dump())
  db.add(user_db)
  await db.commit()
  await db.refresh(user_db)
  return user_db
  
async def get_all_user(db:AsyncSession):
  stmt = select(User)
  query = await db.scalars(stmt)
  result = query.all()
  
  return result

async def get_user(db:AsyncSession,user_id:UUID):
  stmt = select(User).where(User.id == user_id)
  result = await db.scalar(stmt)
  return result

async def update_user(db:AsyncSession,user_id:UUID,user_data:UserUpdate):
  user = await get_user(db,user_id=user_id)
  if not user:
    return None
  
  for key, value in user_data.model_dump(exclude_unset=True).items():
    setattr(user,key,value)
  await db.commit()
  await db.refresh(user)
  
  return user

async def delete_user(db:AsyncSession,user_id:UUID):
  user = await get_user(db,user_id=user_id)
  
  if not user:
    return None
  db.delete(user)
  await db.commit()
  
  return True


def response_formatter(source:str,data:Any):
  return {"source":source,"data":data}



# ✅ Lua script as a Python triple-quoted string
RATE_LIMIT_SCRIPT = """
local key = KEYS[1]
local window_start = tonumber(ARGV[1])
local limit = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local request_id = ARGV[4]
local window = tonumber(ARGV[5])

redis.call('ZREMRANGEBYSCORE', key, 0, window_start)
local current_count = redis.call('ZCARD', key)
if current_count >= limit then
    return 0
end
redis.call('ZADD', key, now, request_id)
redis.call('EXPIRE', key, window)
return 1
"""

def rate_limit_dependency(window: int, limit: int):
    """Factory function that creates an atomic rate limiter using Lua"""
    
    async def dependency(request: Request):
        client_ip = request.client.host
        key = f"throttle:{client_ip}"
        now = time.time()
        window_start = now - window
        request_id = str(uuid4())
        
        redis_client = request.app.state.redis
        
        # Register script (uses EVALSHA under the hood)
        script = redis_client.register_script(RATE_LIMIT_SCRIPT)
        
        # Execute atomically
        result = await script(
            keys=[key],
            args=[window_start, limit, now, request_id, window]
        )
        
        if result == 0:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Try again later."
            )
        
        return True
    
    return dependency


