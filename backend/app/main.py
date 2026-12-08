from fastapi import FastAPI

from app.api.v1.api import api_router


app = FastAPI(
    title="FadesOnWheelz API",
    description="Mobile barber booking and business management API",
    version="1.0.0",
)

# Register version 1 API endpoints.
app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/")
def root():
    return {
        "message": "Welcome to FadesOnWheelz API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
    }