from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from typing import Optional
from app.models.schemas import EventResponse, ReviewUpdate
from app.database.sqlite_db import (
    get_events_from_sqlite,
    get_event_by_id_sqlite,
    update_event_review_sqlite
)
from app.database.vector_db import vector_db
from app.routers.websockets import manager

router = APIRouter(prefix="/api/events", tags=["Events"])

@router.get("")
async def list_events(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None)
):
    """Retrieve paginated activity logs with search/filter capabilities."""
    result = get_events_from_sqlite(
        page=page,
        limit=limit,
        user_id=user_id,
        category=category,
        action_type=action_type,
        search=search
    )
    return result

@router.get("/{event_id}")
async def get_event_details(event_id: str):
    """Get complete event record plus vector similarity RAG context from ChromaDB."""
    event = get_event_by_id_sqlite(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    query_str = f"User {event['user_id']} action {event['action_type']} {event['element']}"
    similar = vector_db.find_similar_patterns(query_str, n_results=3)

    event["rag_vector_context"] = similar
    return event

@router.post("/{event_id}/review", response_model=EventResponse)
async def review_event_human_in_loop(
    event_id: str,
    review: ReviewUpdate,
    background_tasks: BackgroundTasks
):
    """Human-in-the-loop admin override to mark event as Normal, Under Review, or Flagged."""
    existing = get_event_by_id_sqlite(event_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    if review.status not in ["Normal", "Under Review", "Flagged"]:
        raise HTTPException(status_code=400, detail="Invalid status. Must be Normal, Under Review, or Flagged.")

    updated_event = update_event_review_sqlite(
        event_id=event_id,
        status=review.status,
        notes=review.notes or "",
        reviewer=review.reviewer or "admin"
    )

    # Feed updated human label back into ChromaDB vector memory for continuous active learning
    vector_db.index_event(event_id, updated_event)

    # Broadcast review override update over WebSockets
    background_tasks.add_task(manager.broadcast, {
        "type": "EVENT_REVIEWED",
        "data": updated_event
    })

    return updated_event
