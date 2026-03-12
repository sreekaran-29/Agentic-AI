from pydantic import BaseModel, EmailStr, Field

class UserBase(BaseModel):
    name: str = Field(..., min_length=1, description="Name is required and cannot be empty")
    email: EmailStr = Field(..., description="Valid email is required")
    age: int = Field(..., gt=0, description="Age must be greater than 0")
    role: str = Field(..., min_length=1, description="Role is required and cannot be empty")

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    name: str | None = Field(None, min_length=1)
    email: EmailStr | None = None
    age: int | None = Field(None, gt=0)
    role: str | None = Field(None, min_length=1)

class UserOut(UserBase):
    id: str

    class Config:
        orm_mode = True
