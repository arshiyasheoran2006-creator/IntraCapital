from fastapi import APIRouter
from app.database.sqlite_db import get_analytics_from_sqlite

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("")
async def get_analytics():
    """Retrieve aggregate monitoring metrics, top flagged users, and category totals."""
    return get_analytics_from_sqlite()
