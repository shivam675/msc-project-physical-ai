from fastapi import APIRouter

from app.config import SERVICE_NAME

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"ok": True, "service": SERVICE_NAME}

