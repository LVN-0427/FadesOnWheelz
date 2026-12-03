"""
Central registry for all FadesOnWheelz database models.

Importing this package registers every model with SQLAlchemy
and makes its metadata available to Alembic.
"""

from app.models.user import User
from app.models.customer_profile import CustomerProfile
from app.models.barber_availability import BarberAvailability
from app.models.service import Service
from app.models.travel_expense import TravelExpense
from app.models.appointment import Appointment
from app.models.client_incident import ClientIncident


__all__ = [
    "User",
    "CustomerProfile",
    "BarberAvailability",
    "Service",
    "TravelExpense",
    "Appointment",
    "ClientIncident",
]