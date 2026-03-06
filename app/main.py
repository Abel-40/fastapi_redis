from fastapi import FastAPI,Request,Depends,HTTPException
from typing import Dict,Any
from app.config import settings,get_db,UserAlreadyExistError
from redis.asyncio import Redis
from contextlib import asynccontextmanager
from redis.exceptions import ConnectionError
from app.services import create_user,update_user,delete_user,get_all_user,get_user,response_formatter,rate_limit_dependency
from app.schemas import UserOut,APIResponse,UserUpdate,UserCreate
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID,uuid4
import orjson
import asyncio
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        redis_client = Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=False
        )

        # Force actual connection test
        await redis_client.ping()

        app.state.redis = redis_client
        print("Redis connected successfully")

    except ConnectionError as e:
        print("Redis connection failed:", str(e))
        raise RuntimeError("Failed to connect to Redis") from e

    yield

    await app.state.redis.close()
  
app = FastAPI(lifespan=lifespan)
# @app.on_event("startup")
# async def startup():
#   app.state.redis = Redis(host=settings.REDIS_HOST,port=settings.REDIS_PORT,decode_responses=True)

# @app.on_event("shutdown")
# async def shutdown():
#   await app.state.redis.close()


# we access redis inside the endpoint using app.state.redis.set() or .get()


@app.get("/health")
async def health():
  return {"status":f"ok"}
@app.post("/create_user",response_model=APIResponse[UserOut])
async def create_user_endpoint(user_data:UserCreate, db:AsyncSession = Depends(get_db)):
  try:
    user_form = await create_user(db=db,user=user_data)
  except UserAlreadyExistError:
    raise HTTPException(status_code=409,detail="user with email already exist")
  return response_formatter(source="database",data=UserOut.model_validate(user_form).model_dump(mode="json"))
@app.get("/users/{user_id}",response_model=APIResponse[UserOut])
async def read_user(request:Request, user_id:UUID ,db:AsyncSession = Depends(get_db)):
  cached_key = f"user:{user_id}"
  
  cached_user = await request.app.state.redis.get(cached_key)
  
  if cached_user:
    return response_formatter(source="cache",data=orjson.loads(cached_user))
  user = await get_user(db=db,user_id=user_id)
  
  if not user:
    raise HTTPException(status_code=404,detail="user with this Id doesn't exist")
  await request.app.state.redis.set(cached_key,UserOut.model_validate(user).model_dump_json(),ex=60)
  
  return response_formatter(source="database",data=UserOut.model_validate(user).model_dump(mode="json"))

@app.put("/users/{user_id}",response_model=APIResponse[UserOut])
async def update_user_endpoint(request:Request,user_id:UUID, user_data:UserUpdate,db:AsyncSession = Depends(get_db)):
  updated_user = await update_user(db=db,user_id=user_id,user_data=user_data)
  await request.app.state.redis.delete(f"user:{user_id}")
  
  return response_formatter(source="database",data=UserOut.model_validate(updated_user).model_dump(mode="json"))


@app.get("/limited")
async def limited(allowed: bool = Depends(rate_limit_dependency(window=15, limit=5))):
    return {"message": "allowed"}


@app.post("/tasks")
async def create_task(request:Request,data:str):
  task_id = str(uuid4())
  await request.app.state.redis.rpush("task_queue",orjson.dumps({"task_id":task_id,"data":data}))
  return {"placed_task":data}
@app.post("/tasks/process")
async def process_task(request:Request):
  task_json = await request.app.state.redis.lpop("task_queue")
  
  if not task_json:
    return {"message":"No tasks"}
  task = orjson.loads(task_json)
  
  await asyncio.sleep(5)
  
  await request.app.state.redis.hset(f"task:{task['task_id']}",mapping={"status":"completed","result":"processed successfully"})
  
  return {"processed": task["task_id"]}


