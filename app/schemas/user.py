from pydantic import BaseModel, EmailStr

class UserBase(BaseModel):
    email: EmailStr
    is_active: bool = True
    role: str = "user"       

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    scopes: str = ""

    model_config = {"from_attributes": True}