"""Pydantic schemas for FadesOnWheelz API."""

# User Schemas
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
)

# Customer Profile Schemas
from app.schemas.customer_profile import (
    CustomerProfileCreate,
    CustomerProfileUpdate,
    CustomerProfileResponse,
)

# Barber Availability Schemas
from app.schemas.barber_availability import (
    BarberAvailabilityCreate,
    BarberAvailabilityUpdate,
    BarberAvailabilityResponse,
)

# Service Schemas
from app.schemas.service import (
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
)

# Appointment Schemas
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentStatusUpdate,
    AppointmentResponse,
)

# Travel Expense Schemas
from app.schemas.travel_expense import (
    TravelExpenseCreate,
    TravelExpenseUpdate,
    TravelExpenseResponse,
)

# Client Incident Schemas
from app.schemas.client_incident import (
    ClientIncidentCreate,
    ClientIncidentUpdate,
    ClientIncidentResponse,
)

# Authentication Schemas
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
)