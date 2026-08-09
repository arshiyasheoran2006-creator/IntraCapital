from fastapi import APIRouter
from app.database.sqlite_db import get_all_company_assets
from app.database.vector_db import vector_db

router = APIRouter(prefix="/api/assets", tags=["Company Assets"])

@router.get("")
async def list_company_assets():
    """Retrieve indexed company data assets (Patents, Customer Signals, Sensor Data, Logistics Reports)."""
    return get_all_company_assets()

@router.post("/search")
async def search_assets(query: str):
    """Search company asset chunks via ChromaDB vector semantic search."""
    return vector_db.search_venture_evidence(query, n_results=5)
