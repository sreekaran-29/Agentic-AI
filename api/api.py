from fastapi import APIRouter
from api.prompt import router as prompt_ns

api_router = APIRouter()


api_router.include_router(prompt_ns, prefix="/agent", tags=["Prompt API"])
