from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime

# --- Watchtower Monitoring Schemas ---
class EventCreate(BaseModel):
    user_id: str = Field(..., description="Unique user identifier or session token")
    action_type: str = Field(..., description="Type of user action (click, form_submit, page_view, login, failed_login, purchase, sensitive_access)")
    element: str = Field(default="", description="DOM element, button, input or URL target")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp of event execution")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional contextual metadata (IP, User-Agent, payload, failed_count, etc.)")

class EventResponse(BaseModel):
    id: str
    user_id: str
    action_type: str
    element: str
    timestamp: str
    metadata: Dict[str, Any]
    category: str  # "Normal", "Under Review", "Flagged"
    confidence_score: float
    explanation: str
    risk_factors: List[str] = []
    human_status: Optional[str] = None
    human_notes: Optional[str] = None
    reviewed_at: Optional[str] = None

class ReviewUpdate(BaseModel):
    status: str = Field(..., description="New category: Normal, Under Review, or Flagged")
    notes: Optional[str] = Field(default="", description="Notes or rationale from admin review")
    reviewer: Optional[str] = Field(default="admin", description="Admin identifier")

# --- Venture Intelligence Schemas ---
class OpportunityMetrics(BaseModel):
    market_potential: float = Field(..., description="Score 0-100")
    feasibility: float = Field(..., description="Score 0-100")
    strategic_fit: float = Field(..., description="Score 0-100")
    asset_reusability: float = Field(..., description="Score 0-100")
    confidence: float = Field(..., description="Score 0-100")

class BusinessModelCanvas(BaseModel):
    target_customer: str
    value_proposition: str
    revenue_model: str
    go_to_market: str
    key_resources: str
    key_activities: str
    cost_drivers: str
    first_validation: str

class Opportunity(BaseModel):
    id: str
    rank: int
    title: str
    tagline: str
    overall_score: float
    category: str
    asset_type: str
    metrics: OpportunityMetrics
    evidence_sources: List[str]
    canvas: Optional[BusinessModelCanvas] = None
    created_at: str

class ValidationRequest(BaseModel):
    opportunity_id: str
    market_potential: float
    feasibility: float
    strategic_fit: float
    asset_reusability: float
    confidence: float

class ValidationResponse(BaseModel):
    opportunity_id: str
    original_score: float
    adjusted_score: float
    score_change: float
    metrics: OpportunityMetrics
    key_impact_analysis: str

class CompanyAsset(BaseModel):
    id: str
    title: str
    asset_type: str  # "Patents", "Customer Signals", "Logistics Reports", "IoT Sensor Data", "Research Papers"
    summary: str
    chunks_count: int
    created_at: str

class AnalyticsSummary(BaseModel):
    total_events: int
    normal_count: int
    under_review_count: int
    flagged_count: int
    flagged_percentage: float
    top_suspicious_users: List[Dict[str, Any]]
    action_type_breakdown: Dict[str, int]
    recent_flagged: List[EventResponse]
    # Venture Intelligence summary
    assets_analyzed: int
    documents_processed: int
    knowledge_chunks: int
    opportunities_found: int
    avg_confidence: float
    top_score: float
    top_opportunity_name: str
