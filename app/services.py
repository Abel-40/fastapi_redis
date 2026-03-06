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





def rate_limit_dependency(window: int, limit: int):
    """Factory function that creates a rate limiter dependency"""
    
    async def dependency(request: Request):
        client_ip = request.client.host
        key = f"throttle:{client_ip}"
        now = time.time()
        window_start = now - window
        
        redis = request.app.state.redis
        
        # Phase 1: Cleanup + Count
        pipe = redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        results = await pipe.execute()
        
        request_count = results[1]
        
        if request_count >= limit:
            # ⚠️ Raise HTTP exception when rate limited
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Try again later."
            )
        
        # Phase 2: Add new request
        pipe = redis.pipeline()
        pipe.zadd(key, {str(uuid4()): now})
        pipe.expire(key, window)
        await pipe.execute()
        
        return True  # Allowed
    
    return dependency  # Return the callable, don't execute it


