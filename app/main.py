from fastapi import FastAPI,Request
from app.config import settings
from redis.asyncio import Redis
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app:FastAPI):
  app.state.redis = Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT,decode_responses=True)
  yield
  app.state.redis.close()
  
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

@app.get("/set")
async def set_value(request:Request):
  
  await request.app.state.redis.set("name", "Abel")
  return {"message": "Value set"}

@app.get("/get")
async def get_value(request:Request):
  value = await request.app.state.redis.get("name")
  return {"value": value}