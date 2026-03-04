from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Request, HTTPException
from app.db.user import User
from app.schemas import UserCreate,UserInDb,UserUpdate
from typing import Any
from sqlalchemy import select
from uuid import UUID
async def create_user(db:AsyncSession,user:UserCreate):
  unserialized_user = UserInDb(**user.model_dump(exclude={"password"}),hasshed_password=f"abcdef{user.password}ghigk")
  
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



async def redis_rate_limiter(request: Request):
    client_ip = request.client.host
    key = f"throttle:{client_ip}"

    current = request.app.state.redis.incr(key)

    if current == 1:
        request.app.state.redis.expire(key, 10)

    if current > 5:
        raise HTTPException(status_code=429, detail="Too many requests")

    return