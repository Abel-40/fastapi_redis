from pydantic import BaseModel,ConfigDict
from typing import Optional,TypeVar,Generic

class UserBase(BaseModel):
  name:str
  email:str
  bio:str
  
class UserCreate(UserBase):
  password:str

class UserInDb(UserBase):
  hasshed_password:str

class UserOut(UserBase):
  id:str
  
  model_config = ConfigDict(from_attributes=True)
  
  
class UserUpdate(BaseModel):
  name:Optional[str]
  bio:Optional[str]
  
T = TypeVar("T")
class APIResponse(BaseModel,Generic[T]):
  source:str
  data:T