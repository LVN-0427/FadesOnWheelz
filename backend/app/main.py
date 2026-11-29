from fastapi import FastAPI

app = FastAPI(
    title="FadesOnWheelz API",
    description="Mobile barber booking and business management API",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to FadesOnWheelz API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }