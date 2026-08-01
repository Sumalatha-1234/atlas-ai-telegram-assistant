"""Simple liveness/readiness endpoint for load balancers / Docker healthchecks."""
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    return {"status": "ok", "service": "atlas-ai"}
