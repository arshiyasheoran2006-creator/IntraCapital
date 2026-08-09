from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from app.models.schemas import Opportunity, ValidationRequest, ValidationResponse
from app.database.sqlite_db import (
    get_all_opportunities,
    get_opportunity_by_id,
    update_opportunity_metrics
)
from app.agents.opportunity_engine import discover_new_business_opportunity

router = APIRouter(prefix="/api/opportunities", tags=["Venture Opportunities"])

@router.get("", response_model=List[Opportunity])
async def list_opportunities(
    category: Optional[str] = Query(None),
    asset_type: Optional[str] = Query(None),
    min_score: Optional[float] = Query(None),
    sort_by: Optional[str] = Query("highest")
):
    """Retrieve AI-discovered business opportunities ranked by overall potential score."""
    opps = get_all_opportunities()

    if category and category != "All Categories":
        opps = [o for o in opps if o["category"].lower() == category.lower()]
    if asset_type and asset_type != "All Asset Types":
        opps = [o for o in opps if o["asset_type"].lower() == asset_type.lower()]
    if min_score is not None:
        opps = [o for o in opps if o["overall_score"] >= min_score]

    if sort_by == "highest":
        opps.sort(key=lambda x: x["overall_score"], reverse=True)
    elif sort_by == "lowest":
        opps.sort(key=lambda x: x["overall_score"])

    return opps

@router.get("/{opp_id}", response_model=Opportunity)
async def get_opportunity(opp_id: str):
    """Retrieve full detail for a single opportunity including Business Model Canvas and evidence sources."""
    opp = get_opportunity_by_id(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return opp

@router.post("/{opp_id}/validate", response_model=ValidationResponse)
async def validate_opportunity_hypothesis(opp_id: str, payload: ValidationRequest):
    """Validate assumptions by adjusting metrics sliders and recalculating live opportunity score."""
    existing = get_opportunity_by_id(opp_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    orig_score = existing["overall_score"]

    # Calculate weighted average adjusted score
    adj_metrics = {
        "market_potential": payload.market_potential,
        "feasibility": payload.feasibility,
        "strategic_fit": payload.strategic_fit,
        "asset_reusability": payload.asset_reusability,
        "confidence": payload.confidence
    }

    # Weights: Market (0.25), Feasibility (0.20), Fit (0.20), Reusability (0.20), Confidence (0.15)
    calc_score = round((
        payload.market_potential * 0.25 +
        payload.feasibility * 0.20 +
        payload.strategic_fit * 0.20 +
        payload.asset_reusability * 0.20 +
        payload.confidence * 0.15
    ), 1)

    score_change = round(calc_score - orig_score, 1)

    update_opportunity_metrics(opp_id, adj_metrics, calc_score)

    impact_analysis = (
        f"Reducing or increasing assumptions affects the overall score by {score_change:+.1f} points. "
        f"Market Potential ({payload.market_potential:.0f}) and Strategic Fit ({payload.strategic_fit:.0f}) have the strongest influence."
    )

    return {
        "opportunity_id": opp_id,
        "original_score": orig_score,
        "adjusted_score": calc_score,
        "score_change": score_change,
        "metrics": adj_metrics,
        "key_impact_analysis": impact_analysis
    }

@router.post("/discover")
async def trigger_opportunity_discovery(query: Optional[str] = "Thermal sensor data and cold chain logistics"):
    """Run LangGraph + IBM Granite RAG pipeline to discover a new business opportunity from enterprise data."""
    new_opp = discover_new_business_opportunity(query or "Cold chain logistics")
    return new_opp
