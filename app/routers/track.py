from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.models.schemas import EventCreate, EventResponse
from app.agents.classification import process_user_event
from app.routers.websockets import manager

router = APIRouter(prefix="/api", tags=["Tracking"])

@router.post("/track", response_model=EventResponse)
async def track_user_event(event: EventCreate, background_tasks: BackgroundTasks):
    try:
        raw_dict = event.dict()
        verdict = process_user_event(raw_dict)

        # Broadcast live event via WebSocket to connected dashboards
        background_tasks.add_task(manager.broadcast, {
            "type": "NEW_EVENT",
            "data": verdict
        })

        return verdict
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process tracking event: {str(e)}")
