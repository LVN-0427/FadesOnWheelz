"""Pydantic schemas for FadesOnWheelz API."""

from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
)

from app.schemas.customer_profile import (
    CustomerProfileCreate,
    CustomerProfileUpdate,
    CustomerProfileResponse,
)

from app.schemas.barber_availability import (
    BarberAvailabilityCreate,
    BarberAvailabilityUpdate,
    BarberAvailabilityResponse,
)

from app.schemas.service import (
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
)

from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
)

from app.schemas.travel_expense import (
    TravelExpenseCreate,
    TravelExpenseUpdate,
    TravelExpenseResponse,
)