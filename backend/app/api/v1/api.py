from fastapi import APIRouter

from app.api.v1.endpoints import (
    appointments,
    auth,
    barber_availability,
    client_incidents,
    customer_profiles,
    services,
    travel_expenses,
)

api_router = APIRouter()

# Authentication endpoints
api_router.include_router(auth.router)

# Customer profile endpoints
api_router.include_router(customer_profiles.router)

# Services endpoints
api_router.include_router(services.router)

# Barber availability endpoints
api_router.include_router(barber_availability.router)

# Appointment endpoints
api_router.include_router(appointments.router)

# Travel expense endpoints
api_router.include_router(travel_expenses.router)

# Client incident endpoints
api_router.include_router(client_incidents.router)
