import pytest
from pydantic import ValidationError

from app.schemas import BookingRequest, EventRequest, RegisterRequest


def test_registration_normalizes_name_and_email():
    registration = RegisterRequest(
        name="  Event User ",
        email=" USER@example.com ",
        password="secure-pass-123",
    )
    assert registration.name == "Event User"
    assert str(registration.email) == "user@example.com"


def test_registration_rejects_password_over_bcrypt_byte_limit():
    with pytest.raises(ValidationError):
        RegisterRequest(
            name="Event User",
            email="user@example.com",
            password="é" * 37,
        )


def test_event_rejects_blank_required_text_after_trimming():
    with pytest.raises(ValidationError):
        EventRequest(
            event_code="  ",
            name="Event Name",
            venue="Main Hall",
            category="concert",
            event_date="2030-01-01T10:00:00Z",
            ticket_price=10,
            seats_available=20,
        )


@pytest.mark.parametrize("ticket_price", [float("inf"), float("-inf"), float("nan")])
def test_event_rejects_non_finite_ticket_price(ticket_price):
    with pytest.raises(ValidationError):
        EventRequest(
            event_code="EVT-001",
            name="Event Name",
            venue="Main Hall",
            category="concert",
            event_date="2030-01-01T10:00:00Z",
            ticket_price=ticket_price,
            seats_available=20,
        )


def test_booking_requires_at_least_one_ticket():
    with pytest.raises(ValidationError):
        BookingRequest(event_id="507f1f77bcf86cd799439011", tickets=0)
