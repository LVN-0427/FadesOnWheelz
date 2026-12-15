from pathlib import Path


from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles


from app.api.v1.api import api_router


# Resolve the project and frontend directories.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


app = FastAPI(
    title="FadesOnWheelz API",
    description="Mobile barber booking and business management API",
    version="1.0.0",
)

# Serve frontend static assets.
app.mount(
    "/assets",
    StaticFiles(directory=FRONTEND_DIR / "assets"),
    name="assets",
)

# Serve frontend HTML pages.
app.mount(
    "/pages",
    StaticFiles(directory=FRONTEND_DIR / "pages"),
    name="pages",
)

# Register version 1 API endpoints.
app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/pages/auth/login.html")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
    }