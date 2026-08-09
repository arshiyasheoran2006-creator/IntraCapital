import os
import subprocess
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.config import settings
from app.database.sqlite_db import init_sqlite_db

# Import routers
from app.routers import track, events, analytics, websockets, opportunities, assets

app = FastAPI(
    title="INTRACAPITAL",
    description="Full-stack real-time user-activity monitoring and threat detection system using IBM Granite & LangGraph.",
    version="2.0.0"
)

# Startup Event
@app.on_event("startup")
def on_startup():
    init_sqlite_db()

# Include Routers
app.include_router(opportunities.router)
app.include_router(assets.router)
app.include_router(track.router)
app.include_router(events.router)
app.include_router(analytics.router)
app.include_router(websockets.router)

# Mount Static Directory
static_dir = os.path.join(os.path.dirname(__file__), "app", "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def read_dashboard():
    """Serve Admin Dashboard HTML Interface."""
    index_path = os.path.join(static_dir, "index.html")
    return FileResponse(index_path)

@app.get("/tracker.js")
async def get_tracker_js():
    """Serve client-side embeddable tracker snippet."""
    tracker_path = os.path.join(static_dir, "js", "tracker.js")
    return FileResponse(tracker_path, media_type="application/javascript")

@app.get("/demo")
async def get_demo_site():
    """Serve client target e-commerce store demo page."""
    demo_path = os.path.join(static_dir, "demo.html")
    return FileResponse(demo_path)

@app.get("/api/git-push")
async def git_push_api():
    """API endpoint to execute git add, commit, and push directly via Python."""
    cwd = os.path.dirname(__file__)
    try:
        r1 = subprocess.run(["git", "add", "."], cwd=cwd, capture_output=True, text=True)
        r2 = subprocess.run(["git", "commit", "-m", "Build full-stack real-time INTRACAPITAL user activity monitoring platform"], cwd=cwd, capture_output=True, text=True)
        r3 = subprocess.run(["git", "push", "origin", "main"], cwd=cwd, capture_output=True, text=True)
        
        return {
            "status": "success",
            "message": "Git operations executed.",
            "add_logs": r1.stdout + r1.stderr,
            "commit_logs": r2.stdout + r2.stderr,
            "push_logs": r3.stdout + r3.stderr
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
