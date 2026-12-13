from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from ..database import bookings_collection, events_collection
from ..schemas import BookingRequest
from ..security import get_current_user


router = APIRouter(prefix="/api", tags=["Bookings"])


def booking_response(booking):
    event = events_collection.find_one({"_id": booking["event_id"]})
    return {
        "id": str(booking["_id"]),
        "event_id": str(booking["event_id"]),
        "tickets": booking["tickets"],
        "total_price": booking["total_price"],
        "booking_date": booking["booking_date"].isoformat(),
        "status": booking["status"],
        "event_name": event["name"] if event else None,
        "venue": event["venue"] if event else None,
        "event_date": event["event_date"].isoformat() if event else None,
    }


@router.get("/bookings/me")
def my_bookings(user=Depends(get_current_user)):
    bookings = bookings_collection.find({"user_id": str(user["_id"])}).sort("booking_date", -1)
    return [booking_response(booking) for booking in bookings]


@router.get("/bookings/my")
def my_bookings_alias(user=Depends(get_current_user)):
    return my_bookings(user)


@router.post("/bookings/", status_code=status.HTTP_201_CREATED)
def create_booking(data: BookingRequest, user=Depends(get_current_user)):
    if not data.event_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="event_id is required")
    return book_event(data.event_id, data, user)


@router.post("/events/{event_id}/book", status_code=status.HTTP_201_CREATED)
def book_event(event_id: str, data: BookingRequest, user=Depends(get_current_user)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    event_object_id = ObjectId(event_id)
    event = events_collection.find_one({"_id": event_object_id})
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    event_date = event["event_date"]
    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)
    if event_date <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Past or started events cannot be booked")

    updated = events_collection.find_one_and_update(
        {
            "_id": event_object_id,
            "event_date": {"$gt": datetime.now(timezone.utc)},
            "seats_available": {"$gte": data.tickets},
        },
        {"$inc": {"seats_available": -data.tickets}},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Not enough seats available")

    total_price = round(float(updated["ticket_price"]) * data.tickets, 2)
    try:
        result = bookings_collection.insert_one({
            "user_id": str(user["_id"]),
            "event_id": event_object_id,
            "tickets": data.tickets,
            "total_price": total_price,
            "booking_date": datetime.now(timezone.utc),
            "status": "CONFIRMED",
        })
    except PyMongoError:
        events_collection.update_one(
            {"_id": event_object_id},
            {"$inc": {"seats_available": data.tickets}},
        )
        raise
    return {
        "bookingId": str(result.inserted_id),
        "tickets": data.tickets,
        "totalPrice": total_price,
        "message": "Booking confirmed",
    }


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, user=Depends(get_current_user)):
    if not ObjectId.is_valid(booking_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    booking = bookings_collection.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    if booking["user_id"] != str(user["_id"]):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only cancel your own booking")
    if booking["status"] != "CONFIRMED":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking is already cancelled")

    event = events_collection.find_one({"_id": booking["event_id"]})
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    event_date = event["event_date"]
    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)
    if event_date <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="An event that has started cannot be cancelled")

    updated = bookings_collection.update_one(
        {"_id": booking["_id"], "status": "CONFIRMED"},
        {"$set": {"status": "CANCELLED"}},
    )
    if not updated.matched_count:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking is already cancelled")
    try:
        events_collection.update_one(
            {"_id": booking["event_id"]},
            {"$inc": {"seats_available": booking["tickets"]}},
        )
    except PyMongoError:
        bookings_collection.update_one(
            {"_id": booking["_id"], "status": "CANCELLED"},
            {"$set": {"status": "CONFIRMED"}},
        )
        raise
    return {"message": "Booking cancelled and seats restored"}
