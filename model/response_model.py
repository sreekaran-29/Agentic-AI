from pydantic import BaseModel
from typing import Any

class ResponseModel(BaseModel):
    data: str | dict | list | Any
    message: str
    status_code: int
    is_success: bool